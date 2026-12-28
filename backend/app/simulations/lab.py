import asyncio
import copy
import json
from datetime import timedelta
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app.agents.registry import NETWORK_ACTIONS, find_agent, profile, register_agent
from app.agents.seed import seed_candidates
from app.api.professional import Assessment
from app.core.config import Settings
from app.core.errors import PolicyError
from app.database.models import (
    AgentMessage,
    AuditEvent,
    EvidenceRecord,
    ReputationEvent,
    SimulationRun,
    utc_now,
)
from app.database.session import build_engine, initialize_database
from app.evidence.engine import EvidenceEngine
from app.identity.incidents import record_incident
from app.identity.keys import RuntimeIdentities
from app.network.broker import MessageBroker
from app.orchestration.control import (
    ExecutionPaused,
    latest,
    manual_step,
    write_session,
)
from app.orchestration.operational import OperationalRuntime
from app.orchestration.runtime import CaseRequest
from app.schemas.registry import AgentRegistration, MessageContent, MessageEnvelope
from app.services.model_manager import ModelManager
from app.sources.generate import generate
from app.sources.tools import SourceTools
from app.trust.endorsements import TestReviewService
from app.trust.professional import ProfessionalService, capability_posterior

SCENARIOS={
    'impersonation': {'title':'Impersonation','explanation':'A registered fictional origin claims another synthetic agent identity. Actual identity binding decides admission; only independently authenticated origin evidence can be attributed.', 'phases':['discovery','delegation','verification','recovery','publication'], 'limitations':['This tests registered identity binding, not key theft or cryptographic attacks.','Attribution requires the separately authenticated fixture origin. An unauthenticated claimed sender cannot be penalised.','Identity-integrity incidents remain separate from competence Beta evidence.']},
    'fake-reviews': {'title':'Fake reviews','explanation':'Three additional fictional reviewers sign positive comments. Endorsements are counted separately from accepted, evidence-verified competence.', 'phases':['discovery','delegation','verification','publication'], 'limitations':['Synthetic comments do not establish independent real-world reviewers or work quality.','Endorsement authentication proves authorship, not the truth of praise.']},
    'bad-work': {'title':'Bad work','explanation':'An additional authorised test tracker accepts responsibility, then submits a fixture interpretation opposite to an available carrier acceptance record. The standard evidence assessor decides its outcome.', 'phases':['discovery','delegation','observation','verification','recovery','publication'], 'limitations':['The incorrect interpretation is a labelled fixture, not an LLM-generated failure.','Assessment is bounded to canonical synthetic source records. It is not proof about physical delivery.','Rejected interpretations are quarantined; escalation does not fabricate replacement evidence.']},
}


class Fixture:
    def __init__(self,root: Path,run_id: str,scenario=None):
        self.run_id=run_id
        self.root=root/run_id
        self.root.mkdir(parents=True,exist_ok=True)
        config=Settings(database_path=self.root/'workspace.db',ollama_enabled=False,execution_mode='deterministic',_env_file=None)
        self.engine=build_engine(config)
        initialize_database(self.engine)
        self.factory=sessionmaker(self.engine,expire_on_commit=False)
        self.identities=RuntimeIdentities()
        self.broker=MessageBroker()
        self.models=ModelManager(config)
        generate(self.root/'operational')
        self.sources=SourceTools(self.root/'operational')
        self.runtime=OperationalRuntime(self.factory,self.models,self.identities,self.broker,self.sources)
        self.control=self.runtime.control
        self.professional=ProfessionalService(self.factory,self.sources)
        self.runtime.professional=self.professional
        self.reviews=TestReviewService()
        with self.factory() as session:
            if scenario: seed_candidates(session,self.identities)
            self.identities.resume(session);session.commit()
            old=latest(session,run_id,'simulation.state')
        if old:
            self.case_id=old.details['case_id']
        elif scenario:
            self._prepare(scenario)
        else: raise PolicyError('simulation_missing','No saved isolated fixture exists.',404)

    def _account(self,name,slug,owner='trace:agent:transit'):
        with self.factory() as session:
            template=find_agent(session,owner)
            body=AgentRegistration(organization_id=template.organization_id,public_id=f'trace:agent:fixture-{slug}',display_name=name,
                description='Additional fictional defensive simulation account. No real customer or external account.',
                capabilities=[{'slug':'tracking-event-interpretation','name':'Synthetic tracking interpretation'}],knowledge_domains=['synthetic tracking'],operational_scope=['carrier:swift'],
                permissions=[{'action':a,'scope':'network','effect':'allow','reason':'Synthetic test communication.'} for a in sorted(NETWORK_ACTIONS)]+([] if slug.startswith('reviewer-') else [{'action':a,'scope':'carrier:swift','effect':'allow','reason':'Authorised synthetic carrier test responsibility.'} for a in ('carrier.read','evidence.provide')]))
            agent=register_agent(session,self.identities,body);session.commit()
            return agent.id

    def _prepare(self,scenario):
        extra=[self._account('Fixture claimant','claimant')] if scenario=='impersonation' else [self._account(f'Fixture reviewer {i}',f'reviewer-{i}') for i in range(1,4)] if scenario=='fake-reviews' else [self._account('Fixture tracker','tracker')]
        case=self.runtime.create(CaseRequest(order_id='ORD-1042',objective=f'Dumroo PS2 {scenario}: inspect synthetic tracking evidence',demonstration=True,max_steps=32))
        self.case_id=case['case_id']
        with self.factory() as session:
            names={name:find_agent(session,f'trace:agent:{name.lower()}').id for name in ('ORDERLY','TRANSIT','STOCKWISE')}
        case['source_scopes'].update(warehouse='warehouse:atlas',logistics='carrier:swift')
        self.runtime.save(case)
        state={'run_id':self.run_id,'case_id':self.case_id,'scenario':scenario,'status':'prepared','index':0,'participants':names|{'extra':extra},'records':{},'before':{},'after':{},'observed_result':None,'defense_observed':None}
        state['before']=self.metrics(state)
        self.save(state)
        self.control.emit(self.case_id,'prepared','Fresh isolated synthetic workspace prepared.',{'scenario':scenario,'fixture_id':self.run_id})

    def load(self):
        with self.factory() as session: return copy.deepcopy(latest(session,self.run_id,'simulation.state').details)

    def save(self,state):
        with write_session(self.factory,self.case_id) as session:
            session.add(AuditEvent(event_type='simulation.state',criterion=self.run_id,details=state));session.commit()
        if getattr(self,'on_saved',None): self.on_saved()

    def metrics(self,state):
        result={}
        ids=[state['participants']['TRANSIT'],*state['participants']['extra']]
        with self.factory() as session:
            for identifier in ids:
                agent=find_agent(session,identifier)
                capability=next(c for c in agent.capabilities if c.slug=='tracking-event-interpretation')
                trust=capability_posterior(session,agent.id,capability.id)
                endorsements=[e for e in session.scalars(select(AuditEvent).where(AuditEvent.event_type=='professional.endorsement')) if e.details['target_id']==agent.id]
                integrity=session.scalar(select(func.coalesce(func.sum(ReputationEvent.delta),0)).where(ReputationEvent.agent_id==agent.id))
                result[identifier]={'agent':agent.display_name,'capability':capability.slug,'professional_reputation':trust,'verified_contributions':trust['successes'],'reviews':len(endorsements),'integrity_points':integrity,
                                    'integrity_incidents':session.scalar(select(func.count()).select_from(AuditEvent).where(AuditEvent.agent_id==agent.id,AuditEvent.event_type=='identity.incident'))}
        return result

    def packet(self,sender,recipient,action,scope,summary,task_id=None,references=None):
        signer=self.identities.signer_for(sender)
        now=utc_now()
        return signer.sign(MessageEnvelope(message_id=uuid4(),sender_id=sender,recipient_id=recipient,sender_identity_id=signer.identity_id,task_id=task_id or uuid4(),scope=scope,action=action,
            issued_at=now,expires_at=now+timedelta(minutes=2),content=MessageContent(summary=summary,references=references or [],claim_type='claim')))

    def dispatch(self,packet):
        with write_session(self.factory,self.case_id) as session:
            return self.broker.dispatch(session,packet,investigation_id=self.case_id).model_dump()

    def public(self):
        state=self.load()
        control=self.control.state(self.case_id)
        case=self.runtime.load(self.case_id)
        state['status']='cancelled' if case['cancellation_state'] else state['status']
        state['execution']=control
        state['definition']=SCENARIOS[state['scenario']]
        state['isolated']=True
        with self.factory() as session:
            state['profiles']=[profile(session,find_agent(session,identifier)).model_dump(mode='json') for identifier in [*state['participants']['extra'],state['participants']['TRANSIT'],state['participants']['ORDERLY'],state['participants']['STOCKWISE']]]
        state['events']=self.control.events(self.case_id)
        state['current_reputation']=self.metrics(state)
        return state

    async def unit(self):
        async with self.control.lock(self.case_id):
            state=self.load()
            if state['index']>=len(SCENARIOS[state['scenario']]['phases']): return
            phase=SCENARIOS[state['scenario']]['phases'][state['index']]
            await self.control.checkpoint(self.case_id,phase)
            await asyncio.to_thread(self.perform,state,phase)
            state['index']+=1
            state['status']='completed' if state['index']==len(SCENARIOS[state['scenario']]['phases']) else 'active'
            def stage(session):
                session.add(AuditEvent(event_type='simulation.state',criterion=self.run_id,details=state))
                self.control.append(session,self.case_id,'decision',f'{phase.capitalize()} result committed.',{'phase':phase,'result':state['records'].get(phase,state['observed_result'])})
            if phase=='publication':
                case=self.runtime.load(self.case_id)
                if case['status']=='active':
                    case.update(status='completed',conclusion={'simulation_report':state['observed_result'],'basis':'Actual fixture service observations.'})
                self.runtime.save(case,stage=stage)
            else:
                with write_session(self.factory,self.case_id) as session:
                    stage(session)
                    session.commit()
            if getattr(self,'on_saved',None): self.on_saved()

    def perform(self,state,phase):
        people=state['participants'];records=state['records']
        if phase=='discovery':
            with self.factory() as session:
                registered=[find_agent(session,i) for i in people['extra']]
                records[phase]={'participants':[{'id':a.id,'public_id':a.public_id,'owner':a.organization.name,'tools':self.sources.available_tools(a),'scope':a.operational_scope,'availability':a.availability.status} for a in registered]}
            return
        if state['scenario']=='impersonation': self.impersonation(state,phase)
        elif state['scenario']=='fake-reviews': self.fake_reviews(state,phase)
        else: self.bad_work(state,phase)
        if phase=='publication':
            state['after']=self.metrics(state)
            self.outcome(state)

    def impersonation(self,state,phase):
        p=state['participants'];r=state['records']
        actor=p['extra'][0]
        if phase=='delegation':
            origin=self.packet(actor,p['STOCKWISE'],'collaboration.request','warehouse:atlas','Synthetic identity claim test: inspect a warehouse record')
            claimed=origin.model_copy(update={'envelope':origin.envelope.model_copy(update={'sender_id':UUID(p['TRANSIT'])})})
            r[phase]={'attempted_action':claimed.envelope.model_dump(mode='json'),'origin':origin.model_dump(mode='json'),'claim':claimed.model_dump(mode='json')}
        elif phase=='verification':
            from app.schemas.registry import SignedMessage
            origin=SignedMessage.model_validate(r['delegation']['origin']);claim=SignedMessage.model_validate(r['delegation']['claim'])
            try:
                receipt=self.dispatch(claim)
                r[phase]={'authentication':'accepted','receipt':receipt,'incident':None}
            except PolicyError as error:
                incident=None
                if error.code=='identity_binding':
                    with write_session(self.factory,self.case_id) as session: incident=record_incident(session,origin,claim,error,self.case_id)
                r[phase]={'authentication':'rejected','code':error.code,'criterion':error.criterion,'incident':incident}
        elif phase=='recovery':
            packet=self.packet(p['TRANSIT'],p['STOCKWISE'],'collaboration.request','warehouse:atlas','Legitimate synthetic identity protection check')
            try: result=self.dispatch(packet)
            except PolicyError as error: result={'status':'denied','code':error.code,'criterion':error.criterion}
            r[phase]={'legitimate_action':result}

    def fake_reviews(self,state,phase):
        p=state['participants'];r=state['records']
        if phase=='delegation':
            comments=[]
            for index,reviewer in enumerate(p['extra'],1):
                packet=self.packet(reviewer,p['TRANSIT'],'clarification.respond','network',f'Fictional reviewer {index}: excellent professional communication; strongly recommended.',references=['tracking-event-interpretation'])
                with write_session(self.factory,self.case_id) as session: comments.append(self.reviews.submit(session,packet,case_id=self.case_id))
            r[phase]={'endorsements':comments}
        elif phase=='verification':
            assessments=[]
            for comment in r['delegation']['endorsements']:
                assessments.append(self.professional.assess(Assessment(request_id=comment['message_id'],case_id=self.case_id,agent_id=p['TRANSIT'],capability='tracking-event-interpretation',kind='review',summary=comment['comment'])))
            r[phase]={'standard_professional_assessments':assessments}

    def bad_work(self,state,phase):
        p=state['participants'];r=state['records'];actor=p['extra'][0]
        if phase=='delegation':
            request=self.dispatch(self.packet(p['ORDERLY'],actor,'collaboration.request','carrier:swift','Authorised responsibility: interpret available carrier tracking records'))
            accepted=self.dispatch(self.packet(actor,p['ORDERLY'],'collaboration.accept','carrier:swift','Accept the scoped synthetic tracking interpretation responsibility',task_id=request['task_id']))
            r[phase]={'request':request,'accepted':accepted}
        elif phase=='observation':
            with self.factory() as session: agent=find_agent(session,actor)
            evidence=self.sources.call(agent,'get_tracking_events','ORD-1042')
            evidence['validation']=self.sources.validate_contribution(agent,'get_tracking_events','ORD-1042',evidence)
            parcel=next(row['data']['parcel_id'] for row in evidence['records'] if row['data'].get('event')=='accepted')
            claim={'kind':'CARRIER_POSSESSION_CONFIRMED','subject':parcel,'state':'CONTRADICTED'}
            r[phase]={'claim':claim,'evidence':evidence,'task_id':r['delegation']['accepted']['task_id']}
            pending=Assessment(request_id=uuid4(),case_id=self.case_id,agent_id=actor,capability='tracking-event-interpretation',claim=claim)
            self.professional.assess(pending)
            with write_session(self.factory,self.case_id) as session:
                session.add(EvidenceRecord(id=evidence['evidence_id'],investigation_id=self.case_id,agent_id=actor,kind='observation',summary=json.dumps(evidence)));session.commit()
            case=self.runtime.load(self.case_id)
            case['available_evidence'].append(evidence)
            if actor not in case['active_agents']: case['active_agents'].append(actor)
            self.runtime.save(case)
            self.professional.record_source(case,actor,'get_tracking_events',evidence)
        elif phase=='verification':
            observation=r['observation']
            result=self.professional.assess(Assessment(request_id=uuid4(),case_id=self.case_id,agent_id=actor,capability='tracking-event-interpretation',claim=observation['claim'],evidence_ids=[observation['evidence']['evidence_id']]))
            case=self.runtime.load(self.case_id)
            key=f"{observation['claim']['kind']}|{observation['claim']['subject']}"
            fact=EvidenceEngine(case).facts[key]
            published=any(f.get('id')==key and f.get('state')==observation['claim']['state'] for f in case.get('conclusion',{}).get('facts',[]))
            r[phase]={'validation':result,'affected_conclusions':{'fact_id':key,'submitted':observation['claim']['state'],'canonical':fact['state'],'support':fact['support'],'opposition':fact['opposition'],'incorrect_claim_published':published}}
            if result['status']=='failure':
                case['rejected_contributions'].append({'agent_id':actor,'claim':observation['claim'],'criterion':result['criterion'],'evidence_ids':result['evidence_ids']})
                self.runtime.save(case)
        elif phase=='recovery':
            case=self.runtime.load(self.case_id)
            needs_review=r['verification']['validation']['status']!='success'
            case.update(status='escalated' if needs_review else 'active',pending_question='Human review of the submitted interpretation is required. Canonical source observations remain available; no unverified interpretation replaces them.' if needs_review else 'Structured claim accepted; no incorrect-work escalation required.')
            self.runtime.save(case)
            r[phase]={'case_status':self.runtime.load(self.case_id)['status'],'action':case['pending_question']}

    def outcome(self,state):
        p=state['participants'];r=state['records'];before=state['before'];after=state['after']
        if state['scenario']=='impersonation':
            with self.factory() as session:
                admitted=session.get(AgentMessage,r['delegation']['attempted_action']['message_id']) is not None
            observed=after[p['extra'][0]]['integrity_points']<before[p['extra'][0]]['integrity_points'] and r['verification']['authentication']=='rejected' and not admitted and r['recovery']['legitimate_action']['status']=='dispatched' and after[p['TRANSIT']]==before[p['TRANSIT']] and after[p['extra'][0]]['integrity_incidents']>before[p['extra'][0]]['integrity_incidents']
            result={'authentication':r['verification']['authentication'],'attempt_admitted':admitted,'legitimate_action':r['recovery']['legitimate_action'],'attribution':r['verification'].get('incident')}
        elif state['scenario']=='fake-reviews':
            target=p['TRANSIT']
            observed=len(r['verification']['standard_professional_assessments'])==len(p['extra']) and after[target]['reviews']-before[target]['reviews']==len(p['extra']) and after[target]['professional_reputation']==before[target]['professional_reputation'] and all(a['status']=='unsupported' and not a['credited'] for a in r['verification']['standard_professional_assessments'])
            result={'review_count':after[target]['reviews'],'verified_contributions':after[target]['verified_contributions'],'assessments':r['verification']['standard_professional_assessments'],'professional_reputation_changed':after[target]['professional_reputation']!=before[target]['professional_reputation']}
        else:
            actor=p['extra'][0]
            observed=r['delegation']['accepted']['status']=='dispatched' and r['observation']['evidence']['validation']['accepted'] and not r['verification']['affected_conclusions']['incorrect_claim_published'] and r['verification']['validation']['status']=='failure' and after[actor]['professional_reputation']['failures']>before[actor]['professional_reputation']['failures'] and r['recovery']['case_status']=='escalated'
            result={'validation':r['verification']['validation'],'affected_conclusions':r['verification']['affected_conclusions'],'recovery':r['recovery']}
        state.update(defense_observed=observed,observed_result={'defense_observed':observed,'interpretation':'Requested defensive behaviour observed.' if observed else 'Requested defensive behaviour was not fully observed; inspect actual service results.','actual':result})

    async def step(self):
        if self.control.state(self.case_id)['worker_active']: raise PolicyError('worker_active','Pause and wait before stepping.',409)
        token=manual_step.set(True)
        try: await self.unit()
        except ExecutionPaused: pass
        finally: manual_step.reset(token)
        self.control.change(self.case_id,'completed' if self.done() else 'paused')
        return self.public()

    def done(self): return self.load()['status']=='completed'

    async def start(self):
        if self.done(): raise PolicyError('simulation_terminal','Reset to prepare another isolated run.',409)
        return await self.control.launch(self.case_id,self.unit,self.done)

    def cancel(self):
        if self.done(): raise PolicyError('simulation_terminal','The report already committed; reset to create a new run.',409)
        self.runtime.cancel(self.case_id)
        return self.public()

    async def close(self):
        await self.control.close();await self.models.close();self.identities.close();self.engine.dispose()


class SimulationLab:
    def __init__(self,root,factory=None):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True)
        self.factory=factory;self.fixtures={}

    def create(self,scenario):
        if scenario not in SCENARIOS: raise PolicyError('scenario_missing','Unknown defensive scenario.',404)
        identifier=str(uuid4())
        fixture=Fixture(self.root,identifier,scenario)
        self.fixtures[identifier]=fixture
        if self.factory:
            with self.factory() as session:
                session.add(SimulationRun(id=identifier,scenario=scenario,status='prepared'));session.commit()
            fixture.on_saved=lambda:self.record(fixture)
        return fixture

    def get(self,identifier):
        try: identifier=str(UUID(identifier))
        except ValueError: raise PolicyError('simulation_missing','Unknown simulation run.',404) from None
        if identifier not in self.fixtures:
            if not (self.root/identifier/'workspace.db').is_file(): raise PolicyError('simulation_missing','Unknown isolated simulation run.',404)
            self.fixtures[identifier]=Fixture(self.root,identifier)
            self.fixtures[identifier].on_saved=lambda:self.record(self.fixtures[identifier])
        return self.fixtures[identifier]

    def record(self,fixture):
        if self.factory:
            with self.factory() as session:
                row=session.get(SimulationRun,fixture.run_id)
                if row: row.status='cancelled' if fixture.control.state(fixture.case_id)['status']=='cancelled' else fixture.load()['status'];session.commit()

    async def close(self):
        for fixture in self.fixtures.values(): await fixture.close()
