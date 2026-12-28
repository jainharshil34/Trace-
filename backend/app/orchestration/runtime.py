"""Persisted, bounded LangGraph proposal execution. No arbitrary model tools."""
import asyncio
from datetime import timedelta
from threading import RLock
from typing import Literal, TypedDict
from uuid import uuid4

import httpx
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import literal_column, select

from app.agents.registry import find_agent, require_permission
from app.core.errors import PolicyError
from app.database.models import Agent, AgentTask, AuditEvent, Investigation, utc_now
from app.orchestration.control import (
    ExecutionControl,
    ExecutionPaused,
    write_session,
)
from app.schemas.registry import MessageContent, MessageEnvelope


class Proposal(BaseModel):
    model_config = ConfigDict(extra='forbid')
    action: Literal['OBSERVE', 'INTERPRET', 'IDENTIFY_GAP', 'DISCOVER', 'REQUEST', 'ACCEPT', 'DECLINE', 'CLARIFY', 'EXECUTE_TOOL', 'SUBMIT_CLAIM', 'REVISE', 'ESCALATE', 'COMPLETE']
    explanation: str = Field(min_length=1, max_length=600)
    target: str = Field(default='', max_length=120)
    tool: str = Field(default='', max_length=80)
    references: list[str] = Field(default_factory=list, max_length=16)


class CaseRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    objective: str = Field(min_length=3, max_length=2000)
    order_id: str | None = Field(default=None, pattern=r'^ORD-\d{4}$')
    mode: Literal['LIGHT', 'BALANCED', 'ADVANCED'] = 'BALANCED'
    demonstration: bool = False
    max_steps: int = Field(default=12, ge=1, le=40)


class GraphState(TypedDict):
    case_id: str
    agent_id: str
    proposal: dict


class Runtime:
    def __init__(self, factory, manager, identities=None, broker=None):
        self.factory, self.manager = factory, manager
        self.identities, self.broker = identities, broker
        self.lock = asyncio.Lock()
        self.persistence_lock = RLock()
        self.control = ExecutionControl(factory)
        graph = StateGraph(GraphState)
        graph.add_node('decide', self.decide)
        graph.add_node('execute', self.execute)
        graph.add_edge(START, 'decide')
        graph.add_conditional_edges('decide', lambda s: END if not s['proposal'] else 'execute')
        graph.add_edge('execute', END)
        self.graph = graph.compile()

    def load(self, case_id):
        with self.factory() as session:
            row = session.scalar(select(AuditEvent).where(AuditEvent.event_type == 'autonomy.state', AuditEvent.criterion == case_id).order_by(literal_column('audit_events.rowid').desc()))
            if not row:
                raise PolicyError('case_missing', 'Investigation not found.', 404)
            return row.details

    def save(self, state, *, stage=None):
        with self.persistence_lock, write_session(self.factory, state['case_id']) as session:
            latest = session.scalar(select(AuditEvent).where(AuditEvent.event_type == 'autonomy.state', AuditEvent.criterion == state['case_id']).order_by(literal_column('audit_events.rowid').desc()))
            if latest and latest.details.get('cancellation_state'):
                state.clear();state.update(latest.details)
                return False
            if state['cancellation_state'] or state['status'] in {'escalated','limit_reached'}:
                for task in session.scalars(select(AgentTask).where(AgentTask.investigation_id == state['case_id'], AgentTask.status.in_(['pending', 'active']))):
                    task.status = 'cancelled'
            session.add(AuditEvent(event_type='autonomy.state', criterion=state['case_id'], details=state))
            case = session.get(Investigation, state['case_id'])
            case.status = state['status']
            if state['status']=='completed':
                for task in session.scalars(select(AgentTask).where(AgentTask.investigation_id==state['case_id'],AgentTask.status.in_(['pending','active']))): task.status='completed'
            if stage: stage(session)
            session.commit()
        self.control.emit(state['case_id'],'state','Investigation state committed.',{'status':state['status'],'decisions':len(state['decisions']),'remaining_steps':state['remaining_steps']})
        return True

    def cancel(self, case_id):
        state=self.control.cancel(case_id)
        if hasattr(self,'professional'): self.professional.sync_case(state)
        return state

    def create(self, body):
        with self.factory() as session:
            candidates = list(session.scalars(select(Agent).where(Agent.status != 'disabled')))
            words = set(body.objective.lower().split())
            candidates = [a for a in candidates if a.availability and a.availability.status == 'available']
            candidates.sort(key=lambda a: (-sum(word in (' '.join(a.knowledge_domains) + a.description).lower() for word in words), a.public_id))
            if not candidates:
                raise PolicyError('no_agents', 'No available registered candidates.', 409)
            case = Investigation(id=str(uuid4()), objective=body.objective, status='active')
            session.add(case)
            session.commit()
            state = {'case_id': case.id, 'objective': body.objective, 'mode': body.mode, 'demonstration': body.demonstration, 'active_agents': [candidates[0].id], 'available_evidence': [], 'missing_evidence': ['Owner-scoped source records have not been supplied.'], 'candidate_explanations': [], 'requested_actions': [], 'verified_contributions': [], 'rejected_contributions': [], 'status': 'active', 'remaining_steps': body.max_steps, 'cancellation_state': False, 'decisions': [], 'memories': {}}
        self.save(state)
        return state

    async def decide(self, graph):
        await self.control.checkpoint(graph['case_id'],'discovery')
        state = self.load(graph['case_id'])
        if state['cancellation_state'] or state['remaining_steps'] <= 0 or state['status'] != 'active':
            return {'proposal': {}}
        with self.factory() as session:
            agent = find_agent(session, graph['agent_id'])
            context = {'objective': state['objective'], 'role': agent.description, 'domains': agent.knowledge_domains, 'scope': agent.operational_scope, 'capabilities': [c.slug for c in agent.capabilities], 'tools': [p.action for p in agent.permissions if p.effect == 'allow' and p.scope != 'network'], 'memory': state['memories'].get(agent.id, [])[-8:], 'evidence': [e for e in state['available_evidence'] if e.get('agent_id') == agent.id], 'missing_evidence': state['missing_evidence']}
            instructions = f'You are {agent.display_name}, independently owned by {agent.organization.name}. {agent.description} Decline work outside your scope; clarify missing identifiers; discover capabilities when another owner is needed. Completion requires recorded verified evidence. Never infer parcel contents from delivery scans.'
        try:
            if state['demonstration']:
                proposal = Proposal(action='CLARIFY', explanation='Deterministic demonstration fallback: request synthetic source records and an order or parcel identifier.')
                source = 'deterministic demonstration fallback'
            else:
                proposal = await self.manager.generate(Proposal, instructions, context, state['mode'])
                source = 'ollama'
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            proposal = Proposal(action='ESCALATE', explanation='Local inference unavailable or invalid. Human review is required; no factual conclusion was generated.')
            source = 'model unavailable or invalid'
        return {'proposal': dict(**proposal.model_dump(), source=source, latency_ms=self.manager.latency_ms)}

    async def execute(self, graph):
        action=graph['proposal']['action']
        await self.control.checkpoint(graph['case_id'],'delegation' if action in {'REQUEST','ACCEPT','DECLINE'} else 'publication' if action=='COMPLETE' else 'verification')
        state = self.load(graph['case_id'])
        if state['cancellation_state']:
            return {}
        proposal = graph['proposal']
        action = proposal['action']
        result = {'status': 'recorded', 'summary': 'Structured proposal recorded; factual content remains unverified.'}
        with write_session(self.factory, state['case_id']) as session:
            agent = find_agent(session, graph['agent_id'])
            try:
                if agent.status == 'disabled' or not agent.availability or agent.availability.status != 'available':
                    raise PolicyError('unavailable', 'Agent is unavailable.')
                if action == 'EXECUTE_TOOL':
                    scope = agent.operational_scope[0]
                    require_permission(agent, proposal['tool'], scope)
                    if proposal['tool'] not in {'orders.read','packing.read','carrier.read','catalog.read','returns.read','dispatch.read','sku.map','sku.interpret','parcel.verify'}:
                        raise PolicyError('unknown_tool', 'No such restricted tool exists.')
                    result = {'status': 'unknown', 'summary': 'No synthetic source adapter records supplied for this case. No observation can be verified.'}
                elif action == 'DISCOVER':
                    result = {'status': 'ok', 'candidates': [{'id': a.id, 'capabilities': [c.slug for c in a.capabilities]} for a in session.scalars(select(Agent)) if a.id != agent.id and a.availability and a.availability.status == 'available' and any(proposal['target'].lower() in c.slug for c in a.capabilities)]}
                elif action in {'REQUEST', 'ACCEPT', 'DECLINE'}:
                    if action == 'REQUEST':
                        target = find_agent(session, proposal['target'])
                        scope = proposal.get('requested_scope') or target.operational_scope[0]
                        if scope not in target.operational_scope: raise PolicyError('recipient_scope','Requested source owner scope is not held by the selected collaborator.')
                        task_id, recipient = str(uuid4()), target.id
                        message_action = 'collaboration.request'
                    else:
                        task = session.scalar(select(AgentTask).where(AgentTask.investigation_id == state['case_id'], AgentTask.assignee_id == agent.id, AgentTask.status == 'pending'))
                        if not task:
                            raise PolicyError('no_request', 'No pending request belongs to this agent.')
                        task_id, recipient, scope = task.id, task.requester_id, task.scope
                        message_action = 'collaboration.accept' if action == 'ACCEPT' else 'collaboration.decline'
                    signer = self.identities.signer_for(agent.id)
                    now = utc_now()
                    envelope = MessageEnvelope(message_id=uuid4(), sender_id=agent.id, recipient_id=recipient, sender_identity_id=signer.identity_id, task_id=task_id, scope=scope, action=message_action, issued_at=now, expires_at=now + timedelta(minutes=2), content=MessageContent(summary=proposal['explanation']))
                    receipt = self.broker.dispatch(session, signer.sign(envelope), investigation_id=state['case_id'])
                    task = session.get(AgentTask, task_id)
                    task.investigation_id = state['case_id']
                    session.commit()
                    state['requested_actions'].append(receipt.model_dump())
                    if action == 'REQUEST' and recipient not in state['active_agents']:
                        state['active_agents'].append(recipient)
                    result = receipt.model_dump()
                elif action == 'SUBMIT_CLAIM':
                    state['rejected_contributions'].append({'agent_id': agent.id, 'reason': 'No trusted source observations to validate this claim.'})
                    result = {'status': 'rejected', 'summary': 'Claims require trusted source verification.'}
                elif action == 'COMPLETE':
                    if not state['verified_contributions']:
                        raise PolicyError('unverified_completion', 'Completion requires verified contributions.')
                    state['status'] = 'completed'
                elif action in {'CLARIFY', 'ESCALATE', 'DECLINE'}:
                    state['status'] = 'awaiting_input' if action == 'CLARIFY' else 'escalated'
            except PolicyError as error:
                result = {'status': 'denied', 'summary': error.criterion}
        entry = dict(agent_id=graph['agent_id'], **proposal, result=result)
        state['decisions'].append(entry)
        state['memories'].setdefault(graph['agent_id'], []).append(entry)
        state['remaining_steps'] -= 1
        if state['remaining_steps'] == 0 and state['status'] == 'active':
            state['status'] = 'limit_reached'
        self.save(state)
        self.control.emit(state['case_id'],'decision','Agent action committed.',entry)
        return {}

    async def run(self, case_id):
        for _ in range(40):
            state = await self.step(case_id)
            if state['status'] != 'active' or state['cancellation_state']:
                return state
        return self.load(case_id)

    async def step(self, case_id):
        async with self.control.lock(case_id):
            state = self.load(case_id)
            try:
                await self.graph.ainvoke({'case_id': case_id, 'agent_id': state['active_agents'][-1], 'proposal': {}})
            except ExecutionPaused:
                pass
            except PolicyError as error:
                if error.code!='execution_cancelled': raise
                self.control.emit(case_id,'discarded',error.criterion)
            return self.load(case_id)
