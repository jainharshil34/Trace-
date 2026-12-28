"""Evidence-backed Bayesian capability history. No reputation from unsupported opinions."""
import hashlib
import json
from contextlib import contextmanager

from scipy.stats import beta as beta_distribution
from sqlalchemy import func, select

from app.agents.registry import find_agent
from app.core.errors import PolicyError
from app.database.models import (
    AgentCapability,
    AgentRelationship,
    AgentTask,
    AuditEvent,
    Contribution,
    EvidenceRecord,
    utc_now,
)
from app.evidence.engine import EvidenceEngine
from app.trust.models import (
    CapabilityTrust,
    ProfessionalEvent,
    ProfessionalMemory,
    ProfessionalRelationship,
    ProfessionalWork,
)

TOOL_CAPABILITIES = {
    'get_order_details':('order-interpretation','discrepancy-analysis'),
    'get_order_lines':('order-interpretation','discrepancy-analysis'),
    'get_packing_manifest':('packing-reconciliation','packing-record-analysis','parcel-verification','dispatch-reconciliation'),
    'get_parcel_mapping':('parcel-verification','sku-mapping','packing-reconciliation','dispatch-reconciliation'),
    'get_dispatch_record':('dispatch-reconciliation','packing-reconciliation','packing-record-analysis','parcel-verification'),
    'get_tracking_events':('tracking-event-interpretation','shipment-tracking','shipment-status'),
    'get_return_status':('return-shipment-investigation',),
    'get_product_information':('product-identification','sku-interpretation'),
}


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()


def posterior(successes=0,failures=0):
    alpha,beta=1+successes,1+failures
    lo,hi=beta_distribution.ppf([.025,.975],alpha,beta)
    count=successes+failures
    return {'status':'EVIDENCE_BACKED' if count else 'UNPROVEN','successes':successes,'failures':failures,'evidence_volume':count,'alpha':alpha,'beta':beta,'posterior_mean':alpha/(alpha+beta),'credible_interval_95':[float(lo),float(hi)],'interval_method':'equal-tailed Beta posterior, scipy.stats.beta.ppf([0.025, 0.975])','prior_only':not bool(count),'display_score':alpha/(alpha+beta) if count else None,'display_interval':[float(lo),float(hi)] if count else None,'explanation':('Capability-specific model based on verified correct/incorrect accepted work. It does not establish identity, authority, usefulness or source truth.' if count else 'UNPROVEN: Beta(1,1) is a prior only. No measured reliability or demonstrated competence is claimed.')}


def capability_for(agent,tool):
    for slug in TOOL_CAPABILITIES.get(tool,()):
        for capability in agent.capabilities:
            if capability.slug==slug: return capability
    raise PolicyError('capability_missing','No declared capability matches this source work.')


def capability_posterior(session,agent_id,capability_id):
    row=session.scalar(select(CapabilityTrust).where(CapabilityTrust.agent_id==agent_id,CapabilityTrust.capability_id==capability_id))
    return posterior(row.successes,row.failures) if row else posterior()


def professional_signal(session,agent,tool,requester_id=None):
    capability=capability_for(agent,tool)
    result=capability_posterior(session,agent.id,capability.id)
    relation=session.scalar(select(ProfessionalRelationship).where(ProfessionalRelationship.requester_id==requester_id,ProfessionalRelationship.contributor_id==agent.id,ProfessionalRelationship.capability_slug==capability.slug)) if requester_id else None
    return result | {'capability':capability.slug,'verified':result['successes'],'rejected':result['failures'],'sample_size':result['evidence_volume'],'observed_verified_share':f"{result['successes']}/{result['evidence_volume']}" if result['evidence_volume'] else None,'relationship':{'verified_collaborations':relation.successes+relation.failures,'successes':relation.successes,'failures':relation.failures,'last_interaction':relation.last_interaction.isoformat(),'evidence_ids':relation.evidence_ids} if relation else {'verified_collaborations':0,'successes':0,'failures':0,'last_interaction':None,'evidence_ids':[]}}


class ProfessionalService:
    def __init__(self,factory,sources):
        self.factory,self.sources=factory,sources

    @contextmanager
    def write(self):
        # Reserve the SQLite writer before reading counters; the event, counter,
        # relationship and memory changes commit or roll back together.
        engine=self.factory.kw['bind'].execution_options(trace_immediate=True)
        with self.factory(bind=engine) as session,session.begin(): yield session

    @staticmethod
    def case_state(session,case_id):
        from sqlalchemy import literal_column
        row=session.scalar(select(AuditEvent).where(AuditEvent.event_type=='autonomy.state',AuditEvent.criterion==case_id).order_by(literal_column('audit_events.rowid').desc()))
        if not row: raise PolicyError('case_missing','Professional work requires an existing investigation.',404)
        return row.details

    @staticmethod
    def remember(session,agent_id,category,key,content,status='active'):
        row=session.scalar(select(ProfessionalMemory).where(ProfessionalMemory.agent_id==agent_id,ProfessionalMemory.category==category,ProfessionalMemory.memory_key==key))
        if row is None:
            row=ProfessionalMemory(agent_id=agent_id,category=category,memory_key=key)
            session.add(row)
        row.content=content;row.status=status

    def work(self,session,state,agent,capability):
        key=f"{state['case_id']}:{agent.id}:{capability.id}"
        row=session.scalar(select(ProfessionalWork).where(ProfessionalWork.work_key==key))
        if row: return row
        task=session.scalar(select(AgentTask).where(AgentTask.investigation_id==state['case_id'],AgentTask.assignee_id==agent.id,AgentTask.status.in_(['active','completed'])).order_by(AgentTask.created_at))
        human=bool(state.get('active_agents')) and state['active_agents'][0]==agent.id
        if task is None and not human: raise PolicyError('work_not_accepted','Professional credit requires accepted scoped work, not an unsolicited review.')
        contribution=None
        if task:
            contribution=Contribution(agent_id=agent.id,task_id=task.id,capability_id=capability.id,summary='Pending bounded source contribution; no credit before assessment.',verification_status='unverified')
            session.add(contribution);session.flush()
        row=ProfessionalWork(work_key=key,agent_id=agent.id,capability_id=capability.id,requester_id=task.requester_id if task else None,investigation_id=state['case_id'],task_id=task.id if task else None,contribution_id=contribution.id if contribution else None,accepted=True,status='pending',proof='pending',evidence_ids=[],tools=[],source_quality=[],usefulness={})
        session.add(row);session.flush()
        return row

    def record_source(self,state,agent_id,tool,result,question=None):
        with self.write() as session:
            session.info['trace_case_id']=state['case_id']
            from app.orchestration.control import ensure_live
            ensure_live(session,state['case_id'])
            agent=find_agent(session,agent_id)
            capability=capability_for(agent,tool)
            row=self.work(session,state,agent,capability)
            if row.finalized_at: return row.id
            evidence=session.get(EvidenceRecord,result['evidence_id'])
            if not evidence or evidence.agent_id!=agent.id or evidence.investigation_id!=state['case_id']: raise PolicyError('evidence_binding','Source assessment requires an original persisted owner observation.')
            raw={k:v for k,v in result.items() if k!='validation'}
            self.sources.validate_contribution(agent,tool,state['order_id'],raw)
            if evidence.id in row.evidence_ids: return row.id
            row.evidence_ids=[*row.evidence_ids,evidence.id]
            row.tools=sorted(set(row.tools)|{tool})
            contextual=dict(state)
            contextual['available_evidence']=[*state.get('available_evidence',[])]
            if not any(e['evidence_id']==evidence.id for e in contextual['available_evidence']): contextual['available_evidence'].append(result)
            engine=EvidenceEngine(contextual)
            conflicts=[f['id'] for f in engine.facts.values() if f['state']=='CONFLICTING' and any(evidence.id in ref for ref in f['support']+f['opposition'])]
            quality={'evidence_id':evidence.id,'source':result['provenance']['source'],'scope':result['provenance']['scope'],'tool':tool,'status':result['status'],'stale':result['provenance'].get('stale'),'as_of':result['provenance'].get('as_of'),'conflicting_facts':conflicts,'truth_accuracy':'UNPROVEN; canonical agreement is not independent source truth verification.'}
            row.source_quality=[*row.source_quality,quality]
            def belongs(key,visited=None):
                visited=set() if visited is None else visited
                if key in visited or key not in engine.facts: return False
                fact=engine.facts[key]
                return any(ref.startswith(f'observation:{evidence.id}:') or belongs(ref,visited|{key}) for ref in fact['support']+fact['opposition'])
            facts=[f['id'] for f in engine.facts.values() if belongs(f['id'])]
            selected=question or state.get('planning',{}).get('proposed_next_question') or {}
            requested={key.split('|',1)[0] for key in selected.get('fact_keys',[])}
            informative=bool(facts) and (not requested or any(engine.facts[key]['kind'] in requested for key in facts))
            routing=not requested and selected.get('tool')==tool
            if row.usefulness.get('pending_claim'): row.proof='pending'
            elif result['records'] and result['status']=='ok' and (informative or routing): row.proof='correct'
            elif row.proof!='correct': row.proof='inability'
            # Usefulness is recorded separately; it never increments alpha/beta.
            row.usefulness=row.usefulness | {'verified_record_count':sum(len(json.loads(session.get(EvidenceRecord,e).summary)['records']) for e in row.evidence_ids),'fact_references':sorted(set(row.usefulness.get('fact_references',[]))|set(facts)),'interpretation':'Observed information contribution, not a competence score or business-resolution claim.'}
            row.criterion='Exact canonical source observation comparison; assessment is limited to the declared source capability.'
            if result['status']!='ok' or quality['stale'] or conflicts:
                self.remember(session,agent.id,'source_limitation',f"{quality['scope']}:{tool}:{state['case_id']}",quality | {'case_id':state['case_id'],'advisory_only':True})
            return row.id

    def credit_fingerprint(self,session,work):
        observations=[]
        for identifier in work.evidence_ids:
            evidence=session.get(EvidenceRecord,identifier)
            if not evidence: continue
            raw=json.loads(evidence.summary)
            observations.append({'order':raw['order_id'],'tool':raw['tool'],'scope':raw['provenance']['scope'],'as_of':raw['provenance'].get('as_of'),'records':raw['records']})
        return digest({'agent':work.agent_id,'capability':work.capability_id,'observations':sorted(observations,key=lambda o:(o['tool'],o['scope'],json.dumps(o['records'],sort_keys=True)))})

    def settle(self,session,work,status,criterion,request_key,payload=None):
        payload_hash=digest(payload or {'work_id':work.id,'status':status,'evidence_ids':work.evidence_ids})
        previous=session.scalar(select(ProfessionalEvent).where(ProfessionalEvent.request_key==request_key))
        if previous:
            if previous.payload_hash!=payload_hash: raise PolicyError('assessment_id_conflict','Idempotency key is already bound to a different assessment.',409)
            return self.event_view(previous,True)
        if work.finalized_at:
            old=session.scalar(select(ProfessionalEvent).where(ProfessionalEvent.work_id==work.id,ProfessionalEvent.status==work.status).order_by(ProfessionalEvent.created_at.desc()))
            return self.event_view(old,True) if old else {'work_id':work.id,'status':work.status,'duplicate':True}
        before=capability_posterior(session,work.agent_id,work.capability_id)
        credited=status in {'success','failure'}
        if credited and (not work.accepted or not work.evidence_ids):
            status='unsupported';credited=False
            criterion='Competence credit requires accepted work and verified evidence references.'
        fingerprint=digest({'snapshot':self.credit_fingerprint(session,work),'outcome':status}) if credited else None
        if credited and session.scalar(select(ProfessionalEvent.id).where(ProfessionalEvent.credit_key==fingerprint)):
            status='neutral';credited=False;fingerprint=None
            criterion='Duplicate canonical evidence: professional credit already awarded for this agent/capability snapshot.'
        if credited:
            counters=session.scalar(select(CapabilityTrust).where(CapabilityTrust.capability_id==work.capability_id))
            if counters is None:
                counters=CapabilityTrust(agent_id=work.agent_id,capability_id=work.capability_id,successes=0,failures=0)
                session.add(counters)
            if status=='success': counters.successes+=1
            else: counters.failures+=1
            session.flush()
        after=capability_posterior(session,work.agent_id,work.capability_id)
        event=ProfessionalEvent(request_key=request_key,payload_hash=payload_hash,work_id=work.id,status=status,criterion=criterion,credited=credited,credit_key=fingerprint,before=before,after=after,evidence_ids=list(work.evidence_ids))
        session.add(event)
        work.status=status;work.criterion=criterion
        if status!='pending': work.finalized_at=utc_now()
        capability=session.get(AgentCapability,work.capability_id)
        if work.contribution_id:
            contribution=session.get(Contribution,work.contribution_id)
            contribution.verification_status='verified' if status=='success' else 'rejected' if status=='failure' else 'unverified'
            contribution.verified_at=utc_now() if status=='success' else None
            contribution.verification_criterion=criterion
        if credited and work.requester_id:
            relationship=session.scalar(select(ProfessionalRelationship).where(ProfessionalRelationship.requester_id==work.requester_id,ProfessionalRelationship.contributor_id==work.agent_id,ProfessionalRelationship.capability_slug==capability.slug))
            if relationship is None:
                relationship=ProfessionalRelationship(requester_id=work.requester_id,contributor_id=work.agent_id,capability_slug=capability.slug,successes=0,failures=0,last_interaction=utc_now(),evidence_ids=[])
                session.add(relationship)
            if status=='success': relationship.successes+=1
            else: relationship.failures+=1
            relationship.last_interaction=utc_now()
            relationship.evidence_ids=sorted(set(relationship.evidence_ids)|set(work.evidence_ids))
            if status=='success' and work.task_id and work.contribution_id:
                existing=session.scalar(select(AgentRelationship).where(AgentRelationship.source_agent_id==work.requester_id,AgentRelationship.target_agent_id==work.agent_id,AgentRelationship.task_id==work.task_id))
                if existing is None: session.add(AgentRelationship(source_agent_id=work.requester_id,target_agent_id=work.agent_id,task_id=work.task_id,contribution_id=work.contribution_id,verified_at=utc_now()))
        self.remember(session,work.agent_id,'collaboration_outcome',work.id,{'work_id':work.id,'requester_id':work.requester_id,'capability':capability.slug,'outcome':status,'case_id':work.investigation_id,'evidence_ids':work.evidence_ids,'criterion':criterion},'resolved' if status!='pending' else 'active')
        if status=='success': self.remember(session,work.agent_id,'demonstrated_capability',capability.slug,{'capability':capability.slug,'verified_work_id':work.id,'evidence_ids':work.evidence_ids,'scope':'Bounded source observation/claim correctness, not universal expertise.'})
        if credited: self.remember(session,work.agent_id,'verified_experience',work.id,{'work_id':work.id,'capability':capability.slug,'outcome':status,'evidence_ids':work.evidence_ids,'before':before,'after':after},'resolved')
        session.flush()
        return self.event_view(event,False)

    @staticmethod
    def event_view(event,duplicate=False):
        return {'event_id':event.id,'work_id':event.work_id,'status':event.status,'criterion':event.criterion,'credited':event.credited,'before':event.before,'after':event.after,'evidence_ids':event.evidence_ids,'duplicate':duplicate}

    def sync_case(self,state):
        if not state.get('order_id'): return
        with self.write() as session:
            session.info.update(trace_case_id=state['case_id'],trace_cancel_settlement=state['cancellation_state'])
            if state.get('active_agents'):
                outstanding=bool(state.get('missing_evidence') or state.get('conclusion',{}).get('questions'))
                phase='neutral' if state['cancellation_state'] else 'pending' if outstanding or state['status']!='completed' else 'resolved'
                self.remember(session,state['active_agents'][0],'unresolved_responsibility',f"objective:{state['case_id']}",{'case_id':state['case_id'],'objective':state['objective'],'case_status':state['status'],'responsibility':'Coordinate source checks and retain unresolved follow-up, without claiming business resolution.','current_evidence_overrides_memory':True},phase)
            for task in session.scalars(select(AgentTask).where(AgentTask.investigation_id==state['case_id'])):
                self.remember(session,task.assignee_id,'unresolved_responsibility',f'task:{task.id}',{'case_id':state['case_id'],'task_id':task.id,'scope':task.scope,'requester_id':task.requester_id,'objective':task.objective,'task_status':task.status,'current_evidence_overrides_memory':True},'resolved' if task.status=='completed' else 'neutral' if task.status in {'cancelled','declined'} else task.status)
            engine=EvidenceEngine(state)
            works=session.scalars(select(ProfessionalWork).where(ProfessionalWork.investigation_id==state['case_id'])).all()
            for work in works:
                if not work.finalized_at:
                    if state['cancellation_state'] or state['status']=='cancelled': self.settle(session,work,'neutral','Human cancellation is neutral; no success or failure is inferred.',f'close:{work.id}:cancelled')
                    elif state['status']=='completed' and work.proof in {'correct','inability'}:
                        status='success' if work.proof=='correct' else 'neutral'
                        self.settle(session,work,status,work.criterion if status=='success' else 'Honest source inability/missing/unavailable data is neutral.',f'close:{work.id}')
                domains={q['source'] for q in work.source_quality}
                kind_domains={'ORDERED':'retailer','CONTENTS_DISPUTED':'retailer','PACKED':'warehouse','PARCEL_MAPPED':'warehouse','SPLIT_SHIPMENT':'warehouse','DISPATCH_RECORDED':'warehouse','CARRIER_POSSESSION_CONFIRMED':'logistics','IN_TRANSIT':'logistics','DELIVERY_RECORDED':'logistics','RETURN_INITIATED':'returns','RETURN_RECEIVED':'returns','PRODUCT_IDENTIFIED':'catalogue'}
                own_scopes={q['scope'] for q in work.source_quality}
                unresolved=[f['id'] for f in state.get('planning',{}).get('missing_evidence',[]) if kind_domains.get(f['kind']) in domains and (engine.parcel_owners.get(f['subject'],{}).get(kind_domains.get(f['kind'])) or state['source_scopes'].get(kind_domains.get(f['kind']))) in own_scopes]
                self.remember(session,work.agent_id,'unresolved_responsibility',work.id,{'case_id':state['case_id'],'fact_ids':unresolved,'case_status':state['status'],'evidence_ids':work.evidence_ids,'current_evidence_overrides_memory':True},'neutral' if state['cancellation_state'] else 'pending' if unresolved or work.status=='pending' else 'resolved')

    def assess(self,body):
        """Structured local-operator adjudication; caller cannot supply a score/verdict."""
        with self.write() as session:
            if body.case_id:
                session.info['trace_case_id']=str(body.case_id)
                from app.orchestration.control import ensure_live
                ensure_live(session,str(body.case_id))
            previous=session.scalar(select(ProfessionalEvent).where(ProfessionalEvent.request_key==str(body.request_id)))
            payload=body.model_dump(mode='json')
            if previous:
                if previous.payload_hash!=digest(payload): raise PolicyError('assessment_id_conflict','Assessment key is bound to another payload.',409)
                return self.event_view(previous,True)
            agent=find_agent(session,str(body.agent_id))
            capability=next((c for c in agent.capabilities if c.slug==body.capability),None)
            if capability is None: raise PolicyError('capability_missing','Assessment must target a declared agent capability.')
            if body.kind=='review':
                work=ProfessionalWork(work_key=f'review:{body.request_id}',agent_id=agent.id,capability_id=capability.id,status='pending',proof='unsupported',accepted=False,evidence_ids=[],tools=[],source_quality=[],usefulness={})
                session.add(work);session.flush()
                return self.settle(session,work,'unsupported','Unstructured or unsupported reviews cannot generate competence credit.',str(body.request_id),payload)
            state=self.case_state(session,str(body.case_id))
            session.info['trace_case_id']=state['case_id']
            from app.orchestration.control import ensure_live
            ensure_live(session,state['case_id'])
            work=self.work(session,state,agent,capability)
            if work.finalized_at:
                final=session.scalar(select(ProfessionalEvent).where(ProfessionalEvent.work_id==work.id,ProfessionalEvent.status==work.status))
                return self.event_view(final,True)
            if state['cancellation_state']: return self.settle(session,work,'neutral','Human cancellation is neutral.',str(body.request_id),payload)
            if body.kind=='inability': return self.settle(session,work,'neutral','Honest inability to answer is neutral.',str(body.request_id),payload)
            evidence=[]
            for identifier in body.evidence_ids:
                record=session.get(EvidenceRecord,str(identifier))
                if not record or record.agent_id!=agent.id or record.investigation_id!=state['case_id']: raise PolicyError('evidence_binding','Evidence must belong to the contributor and accepted investigation.')
                raw=json.loads(record.summary)
                if capability_for(agent,raw['tool']).id!=capability.id: raise PolicyError('capability_scope','Evidence does not demonstrate this assigned capability; the same observation cannot credit every declared skill.')
                if not raw.get('validation',{}).get('accepted'): raise PolicyError('evidence_unverified','Evidence has no canonical validation receipt.')
                evidence.append(raw)
            work.evidence_ids=sorted(set(work.evidence_ids)|{e['evidence_id'] for e in evidence})
            if not evidence:
                work.proof='pending'
                work.usefulness=work.usefulness | {'pending_claim':body.claim.model_dump(mode='json') if body.claim else {'requires':'verified evidence'}}
                return self.settle(session,work,'pending','No verified supporting evidence; responsibility remains pending.',str(body.request_id),payload)
            engine=EvidenceEngine(state | {'available_evidence':evidence})
            claim=body.claim
            if claim is None:
                work.proof='pending'
                work.usefulness=work.usefulness | {'pending_claim':{'requires':'structured claim'}}
                return self.settle(session,work,'pending','A structured claim is required; review prose is not proof.',str(body.request_id),payload)
            fact=engine.facts.get(f'{claim.kind}|{claim.subject}')
            actual=fact['state'] if fact else 'UNKNOWN'
            def source_backed(target,visited=None):
                visited=set() if visited is None else visited
                if target in visited or target not in engine.facts: return False
                refs=engine.facts[target]['support']+engine.facts[target]['opposition']
                return any(any(ref.startswith(f"observation:{e['evidence_id']}:") for e in evidence) or source_backed(ref,visited|{target}) for ref in refs)
            if fact and not source_backed(fact['id']): actual='UNKNOWN'
            if claim.state=='UNKNOWN': status,reason='neutral','Honest uncertainty is neutral.'
            elif actual=='UNKNOWN': status,reason='pending','Evidence remains unresolved; no competence update.'
            elif actual=='CONFLICTING' and claim.state!='CONFLICTING': status,reason='pending','Conflicting evidence is unresolved, not proof of misconduct.'
            elif actual==claim.state: status,reason='success','Structured claim matches canonical verified evidence, including accurately reported contradictions.'
            elif {actual,claim.state}=={'SUPPORTED','CONTRADICTED'}: status,reason='failure','Accepted work asserted the opposite of an unambiguous verified source fact.'
            else: status,reason='pending','Insufficient authoritative support for the asserted logical state.'
            if status=='pending':
                work.proof='pending'
                work.usefulness=work.usefulness | {'pending_claim':claim.model_dump(mode='json')}
            return self.settle(session,work,status,reason,str(body.request_id),payload)

    def memory(self,agent_id,limit=40,*,offset=0,category=None):
        with self.factory() as session:
            criteria=[ProfessionalMemory.agent_id==agent_id]
            if category: criteria.append(ProfessionalMemory.category==category)
            total=session.scalar(select(func.count()).select_from(ProfessionalMemory).where(*criteria))
            rows=session.scalars(select(ProfessionalMemory).where(*criteria).order_by(ProfessionalMemory.updated_at.desc(),ProfessionalMemory.id).offset(offset).limit(limit)).all()
            return {'agent_id':agent_id,'advisory_only':True,'policy':'Historical memory never overrides current verified evidence.','total':total,'offset':offset,'next_offset':offset+limit if offset+limit<total else None,'items':[{'id':r.id,'category':r.category,'status':r.status,'content':r.content,'updated_at':r.updated_at.isoformat()} for r in rows]}

    def reconcile_pending(self):
        """Recover committed terminal cases after interruption before assessment."""
        with self.factory() as session:
            identifiers=session.scalars(select(ProfessionalWork.investigation_id).where(ProfessionalWork.status=='pending',ProfessionalWork.investigation_id.is_not(None)).distinct()).all()
            states=[]
            for identifier in identifiers:
                try:
                    state=self.case_state(session,identifier)
                except PolicyError:
                    continue
                if state['status'] in {'completed','cancelled'}: states.append(state)
        for state in states: self.sync_case(state)
