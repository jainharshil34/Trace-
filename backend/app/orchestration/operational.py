"""Stateful reverse evidence planning with minimax collaborator discovery."""
import asyncio
import json

import httpx
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.agents.registry import find_agent, require_permission
from app.core.errors import PolicyError
from app.database.models import Agent, AgentTask, EvidenceRecord, utc_now
from app.discovery.planner import plan
from app.evidence.engine import objective_facts
from app.orchestration.control import ExecutionPaused, write_session
from app.orchestration.runtime import Proposal, Runtime
from app.sources.verification import findings, questions


class Choice(BaseModel):
    model_config = ConfigDict(extra='forbid')
    option: int = Field(ge=0, le=32)
    explanation: str = Field(min_length=1, max_length=500)


class OperationalRuntime(Runtime):
    def __init__(self, factory, manager, identities, broker, sources):
        self.sources = sources
        super().__init__(factory, manager, identities, broker)

    def create(self, body):
        if body.order_id and not any(row['order_id'] == body.order_id for row in self.sources.orders()):
            raise PolicyError('order_missing', 'Select an existing synthetic order.', 404)
        state = super().create(body)
        if not body.order_id: return state
        with self.factory() as session:
            candidates = [a for a in session.scalars(select(Agent)) if 'get_order_details' in self.sources.available_tools(a) and a.availability and a.availability.status == 'available']
            if not candidates: raise PolicyError('retailer_unavailable', 'No available retailer owner can resolve this order.', 409)
            starter = min(candidates,key=lambda a:a.public_id).id
            state.update(order_id=body.order_id, goal_facts=objective_facts(body.objective), required_tools=[], completed_tools=[], active_agents=[starter], current_agent=starter, source_scopes={'retailer': 'retail:northstar', 'catalogue': 'catalog:northstar', 'returns': 'returns:reverse'}, pending_question=None, declined_agents=[])
        self.save(state)
        return state

    def save(self,state,*,stage=None):
        if state.get('order_id') and state.get('source_scopes'):
            with self.factory() as session: state['planning'] = plan(state,session,self.sources)
            state['goal_facts'] = state['planning']['goal_facts']
            state['required_tools'] = sorted(set(state['completed_tools']) | {q['tool'] for q in state['planning']['eligible_questions']})
            state['missing_evidence'] = [f"{f['kind']} · {f['subject']}: {f['state']}" for f in state['planning']['missing_evidence']]
            state['candidate_explanations'] = state['planning']['hypotheses']['examples']
        committed=super().save(state,stage=stage)
        if committed and hasattr(self,'professional'): self.professional.sync_case(state)
        return committed

    def frontier(self, state, agent, session):
        pending = session.scalar(select(AgentTask).where(AgentTask.investigation_id == state['case_id'], AgentTask.assignee_id == agent.id, AgentTask.status == 'pending'))
        if pending:
            if agent.status=='disabled' or not any(i.revoked_at is None and i.expires_at>utc_now() for i in agent.identities):
                return [Proposal(action='ESCALATE',explanation='The requested owner identity is no longer active; no source action can run.')]
            if not agent.availability or agent.availability.status!='available':
                return [Proposal(action='DECLINE',explanation='Owner availability changed after the request; decline so discovery can select another eligible collaborator.')]
            return [Proposal(action='ACCEPT', explanation='Accept this owner-scoped synthetic collaboration request.'), Proposal(action='DECLINE', explanation='Decline because available information is insufficient for this owner policy.')]
        planning = plan(state,session,self.sources)
        state['planning'] = planning
        chosen = planning['proposed_next_question']
        if chosen:
            if chosen['agent_id']==agent.id:
                return [Proposal(action='EXECUTE_TOOL',tool=chosen['tool'],explanation=f"Minimax selected {chosen['tool']} to resolve {', '.join(chosen['fact_keys']) or 'source ownership routing'}."[:600])]
            if chosen['agent_id'] in state['active_agents']:
                return [Proposal(action='OBSERVE',target=chosen['agent_id'],explanation='Continue with an existing authorized collaborator selected by the current evidence requirements.')]
            return [Proposal(action='REQUEST',target=chosen['agent_id'],explanation=f"{chosen['question']} Selected by worst-case hypothesis reduction, field cost, relevant reliability and stable identity."[:600])]
        if planning['blocked_candidates']:
            return [Proposal(action='ESCALATE',explanation='Unresolved facts have no unqueried eligible owner: scope, permission, availability, refusal or capacity filters blocked remaining questions.')]
        return [Proposal(action='COMPLETE',explanation='No further informative eligible question remains in the current sources. Report supported facts, contradictions and truthful unknowns.')]

    async def decide(self, graph):
        state = self.load(graph['case_id'])
        if not state.get('order_id'): return await super().decide(graph)
        await self.control.checkpoint(graph['case_id'],'discovery')
        if state['status'] != 'active' or state['cancellation_state'] or state['remaining_steps'] <= 0: return {'proposal': {}}
        with self.factory() as session:
            agent = find_agent(session, graph['agent_id'])
            options = self.frontier(state, agent, session)
            selected = state['planning']['proposed_next_question']
            # Full minimax tables and signed envelopes stay in persistence/UI,
            # not in the bounded local-model context window.
            own = [{'tool':e['tool'],'status':e['status'],'scope':e['provenance']['scope'],'record_count':len(e['records']),'record_sample':[{'record_id':r['record_id'],'data':r['data']} for r in e['records'][:3]]} for e in state['available_evidence'] if e['agent_id']==agent.id][-3:]
            memory = [{'action':m['action'],'tool':m.get('tool'),'result_status':m.get('result_status',m.get('result',{}).get('status'))} for m in state['memories'].get(agent.id, [])[-3:]]
            context = {'objective': state['objective'], 'order_id': state['order_id'], 'role': agent.description, 'owner': agent.organization.name, 'scope': agent.operational_scope, 'options': [dict(index=i, **p.model_dump()) for i,p in enumerate(options)], 'own_evidence_sample':own,'shared_validated_findings':[{'code':f['code'],'summary':f['summary']} for f in findings(state['available_evidence'])][-8:], 'remaining_hypotheses':state['planning']['hypotheses']['count'], 'next_question':{key:selected[key] for key in ('tool','scope','fact_keys','worst_case_remaining','requested_fields')} if selected else None, 'recent_memory':memory}
            if hasattr(self,'professional'):
                historical=self.professional.memory(agent.id,limit=5)
                context['professional_memory']={'advisory_only':True,'policy':'Current verified evidence and permissions always override historical memory.','items':[{'category':m['category'],'status':m['status'],'capability':m['content'].get('capability'),'outcome':m['content'].get('outcome'),'source_scope':m['content'].get('scope'),'as_of':m['content'].get('as_of'),'case_status':m['content'].get('case_status')} for m in historical['items']]}
        if state['demonstration']:
            proposal, source = options[0], 'deterministic demonstration fallback'
        else:
            try:
                choice = await self.manager.generate(Choice, 'Choose the next appropriate option using the complaint, your independent owner role and evidence. Options are permission-filtered proposals, not facts. Accept scoped requests when feasible. Do not decline merely because a tool has not run yet. Explain the evidence or policy basis concisely.', context, state['mode'])
                if choice.option >= len(options): raise ValueError('out_of_range_option')
                # Model prose is unverified. Never turn it into a factual broker
                # message or replace the backend's source/policy explanation.
                proposal = options[choice.option]
                source = 'ollama'
            except (httpx.HTTPError, ValueError, KeyError, TypeError):
                proposal = Proposal(action='ESCALATE', explanation='Inference unavailable or invalid; retry with local service available or select the labelled deterministic demonstration.')
                source = 'model unavailable or invalid'
        selected = state['planning']['proposed_next_question']
        return {'proposal': dict(**proposal.model_dump(), source=source, latency_ms=self.manager.latency_ms, model_proposal_explanation=choice.explanation if source == 'ollama' else None, planning_selection=selected, requested_scope=selected['scope'] if selected else None, partner_selection_explanation=state['planning']['partner_selection_explanation'])}

    async def execute(self, graph):
        state = self.load(graph['case_id'])
        if not state.get('order_id'): return await super().execute(graph)
        if state['cancellation_state'] or state['status'] != 'active': return {}
        proposal = graph['proposal']
        action = proposal['action']
        if action in {'REQUEST', 'ACCEPT', 'DECLINE'}:
            await super().execute(graph)
            state = self.load(graph['case_id'])
            if action == 'REQUEST' and state['decisions'][-1]['result']['status'] == 'dispatched': state['current_agent'] = proposal['target']
            elif action == 'DECLINE':
                state['declined_agents'].append(graph['agent_id'])
                with self.factory() as session:
                    task = session.scalar(select(AgentTask).where(AgentTask.investigation_id==state['case_id'],AgentTask.assignee_id==graph['agent_id'],AgentTask.status=='declined'))
                    if task: state['current_agent'] = task.requester_id
                state['status'] = 'active'
            self.save(state)
            return {}
        await self.control.checkpoint(graph['case_id'],'publication' if action=='COMPLETE' else 'verification')
        result=None
        if action=='EXECUTE_TOOL':
            with self.factory() as read_session:
                agent=find_agent(read_session,graph['agent_id'])
                selected=plan(state,read_session,self.sources)['proposed_next_question']
                if not selected or selected['agent_id']!=agent.id or selected['tool']!=proposal['tool']: raise PolicyError('stale_question','The selected source question changed.')
            result=await asyncio.to_thread(self.sources.call,agent,proposal['tool'],state['order_id'],selected['scope'])
            receipt=await asyncio.to_thread(self.sources.validate_contribution,agent,proposal['tool'],state['order_id'],result)
            await self.control.checkpoint(graph['case_id'],'verification')
            result['validation']=receipt
        with write_session(self.factory,state['case_id']) as session:
            agent = find_agent(session, graph['agent_id'])
            try:
                if action == 'EXECUTE_TOOL':
                    current_plan = plan(state,session,self.sources)
                    selected = current_plan['proposed_next_question']
                    if not selected or selected['agent_id']!=agent.id or selected['tool']!=proposal['tool']: raise PolicyError('stale_question','The executable question no longer matches the eligible minimax selection.')
                    require_permission(agent, 'evidence.provide', result['provenance']['scope'])
                    session.add(EvidenceRecord(id=result['evidence_id'], investigation_id=state['case_id'], agent_id=agent.id, kind='observation', summary=json.dumps(result)))
                    session.commit()
                    state['available_evidence'].append(result)
                    if hasattr(self,'professional'): self.professional.record_source(state,agent.id,proposal['tool'],result,selected)
                    state['completed_tools'].append(proposal['tool'])
                    if proposal['tool'] == 'get_order_details' and result['records']:
                        data = result['records'][0]['data']
                        state['source_scopes'].update(warehouse=data['warehouse_scope'], logistics=data['carrier_scope'])
                    state['verified_contributions'] = findings(state['available_evidence'])
                    state['missing_evidence'] = [t for t in state['required_tools'] if t not in state['completed_tools']] + [f"{e['tool']}: {e['status']}" for e in state['available_evidence'] if e['status'] != 'ok']
                elif action == 'OBSERVE':
                    if proposal['target'] not in state['active_agents']: raise PolicyError('participant_binding','Only an existing accepted collaborator can resume source work.')
                    state['current_agent'] = proposal['target']
                    result = {'status':'resumed','agent_id':proposal['target']}
                elif action == 'COMPLETE':
                    final_plan = plan(state,session,self.sources)
                    if final_plan['proposed_next_question']: raise PolicyError('incomplete','An eligible informative question remains.')
                    state['verified_contributions'] = findings(state['available_evidence'])
                    state['status'] = 'completed'
                    state['conclusion'] = {'findings': state['verified_contributions'], 'limitations': state['missing_evidence'], 'questions': questions(state['available_evidence']), 'facts':final_plan['facts'],'hypotheses':final_plan['hypotheses'],'basis': 'Declarative source-authoritative rules and deterministic source comparisons. Unknowns are not negative evidence.'}
                    result = state['conclusion']
                else:
                    state['status'] = 'awaiting_input' if action == 'CLARIFY' else 'escalated'
                    state['pending_question'] = proposal['explanation']
                    result = {'status': state['status'], 'summary': proposal['explanation']}
            except PolicyError as error:
                if error.code=='execution_cancelled': raise
                result = {'status':'denied', 'summary': error.criterion}
                state['status'] = 'active' if error.code=='stale_question' else 'escalated'
        state['decisions'].append(dict(agent_id=graph['agent_id'], **proposal, result=result))
        state['memories'].setdefault(graph['agent_id'], []).append({'action': action, 'tool': proposal['tool'], 'result_status': result.get('status', state['status'])})
        state['remaining_steps'] -= 1
        if not state['remaining_steps'] and state['status'] == 'active': state['status'] = 'limit_reached'
        # Cancellation wins over a model response that was already in flight.
        if self.load(graph['case_id'])['cancellation_state']: return {}
        self.save(state)
        self.control.emit(state['case_id'],'decision','Agent decision and tool result committed.',state['decisions'][-1])
        return {}

    async def step(self, case_id):
        state = self.load(case_id)
        if not state.get('order_id'): return await super().step(case_id)
        async with self.control.lock(case_id):
            state = self.load(case_id)
            try:
                await self.graph.ainvoke({'case_id':case_id, 'agent_id':state['current_agent'], 'proposal':{}})
            except ExecutionPaused:
                pass
            except PolicyError as error:
                if error.code!='execution_cancelled': raise
                self.control.emit(case_id,'discarded',error.criterion)
            return self.load(case_id)

    async def run(self, case_id):
        for _ in range(40):
            state = await self.step(case_id)
            if state['status'] != 'active' or state['cancellation_state']: return state
            await asyncio.sleep(0)
        return self.load(case_id)
