"""Backward requirements, authority-filtered discovery and exact minimax selection."""
from fractions import Fraction

from sqlalchemy import select

from app.agents.registry import permitted
from app.database.models import Agent, AgentTask, utc_now
from app.evidence.engine import EvidenceEngine
from app.evidence.hypotheses import HypothesisSpace
from app.evidence.rules import backward_rules
from app.sources.tools import TOOLS
from app.trust.professional import professional_signal

FIELDS = {
    'get_order_details':['order_id','warehouse_scope','carrier_scope','delivery_disputed'],
    'get_order_lines':['sku','product','quantity'],
    'get_packing_manifest':['parcel_id','items','warehouse_status'],
    'get_parcel_mapping':['parcel_id','warehouse_scope','carrier_scope'],
    'get_tracking_events':['parcel_id','event_id','event','occurred_at'],
    'get_dispatch_record':['parcel_id','status','confirmed_by_carrier'],
    'get_return_status':['order_id','status','items'],
    'get_product_information':['sku','canonical_sku','warehouse_code','name','unit_weight_g'],
}
CAPABILITIES = {
    'get_order_details':{'order-interpretation','discrepancy-analysis'},
    'get_order_lines':{'order-interpretation','discrepancy-analysis'},
    'get_packing_manifest':{'packing-reconciliation','parcel-verification','packing-record-analysis','dispatch-reconciliation'},
    'get_parcel_mapping':{'packing-reconciliation','sku-mapping','parcel-verification','dispatch-reconciliation'},
    'get_tracking_events':{'tracking-event-interpretation','shipment-status','shipment-tracking'},
    'get_dispatch_record':{'dispatch-reconciliation','packing-reconciliation','packing-record-analysis','parcel-verification'},
    'get_return_status':{'return-shipment-investigation'},
    'get_product_information':{'product-identification','sku-interpretation'},
}


def relevant_reliability(session,agent,tool,requester_id=None):
    return professional_signal(session,agent,tool,requester_id)


def rank_key(question):
    reliability = question['reliability']
    share = (Fraction(reliability['alpha'],reliability['alpha']+reliability['beta'])-Fraction(1,2)) if 'alpha' in reliability else Fraction(reliability['verified']-reliability.get('rejected',0),reliability['sample_size']) if reliability['sample_size'] else Fraction(0)
    relationship=reliability.get('relationship',{})
    worst = question['worst_case_remaining']
    return (worst if worst is not None else float('inf'),len(question['requested_fields']),-share,-(relationship.get('successes',0)-relationship.get('failures',0)),-relationship.get('verified_collaborations',0),question['agent_public_id'],question['tool'],question['scope'])


def plan(state, session, sources, *, engine=None, retry_tools=frozenset(), tool_constraints=None):
    agents = list(session.scalars(select(Agent).order_by(Agent.public_id)))
    engine = engine or EvidenceEngine(state,{a.id:a.display_name for a in agents})
    space = HypothesisSpace(engine.facts,engine.requirements)
    queries = {}
    unknown_routing = False
    for required in engine.requirements:
        fact = engine.facts[required]
        if fact['state'] in {'SUPPORTED','CONTRADICTED'}: continue
        for rule in backward_rules(fact['kind']):
            for tool in rule.tools:
                if tool_constraints and required in tool_constraints and tool not in tool_constraints[required]: continue
                domain = TOOLS[tool][0]
                scope = engine.parcel_owners.get(fact['subject'],{}).get(domain) or state['source_scopes'].get(domain)
                if scope is None:
                    unknown_routing = True
                    continue
                question = queries.setdefault((tool,scope),{'tool':tool,'scope':scope,'fact_keys':set(),'rule_ids':set()})
                question['fact_keys'].add(required)
                question['rule_ids'].add(rule.rule_id)
    if unknown_routing:
        scope = state['source_scopes']['retailer']
        queries.setdefault(('get_order_details',scope),{'tool':'get_order_details','scope':scope,'fact_keys':set(),'rule_ids':{'OWNER_ROUTING'}})
    # A failed/unknown response is not a negative answer. Do not repeatedly ask
    # another agent to read the identical owner snapshot in the same run.
    attempted = {(e['tool'],e['provenance']['scope']) for e in state['available_evidence']} - set(retry_tools)
    # If the default carrier has no record for a known parcel, ask for its
    # explicit owner mapping rather than assume the default owns every parcel.
    for required in engine.requirements:
        fact = engine.facts[required]
        if fact['kind'] not in {'CARRIER_POSSESSION_CONFIRMED','IN_TRANSIT','DELIVERY_RECORDED'} or fact['state'] not in {'UNKNOWN','CONFLICTING'}: continue
        subject = fact['subject']
        owners = engine.parcel_owners.get(subject,{})
        default = state['source_scopes'].get('logistics')
        if subject in engine.parcels and not owners.get('logistics') and ('get_tracking_events',default) in attempted:
            scope = owners.get('warehouse') or state['source_scopes'].get('warehouse')
            if scope: queries.setdefault(('get_parcel_mapping',scope),{'tool':'get_parcel_mapping','scope':scope,'fact_keys':set(),'rule_ids':{'OWNER_ROUTING'}})
    questions, blocked = [], []
    tasks = list(session.scalars(select(AgentTask).where(AgentTask.status.in_(['pending','active']))))
    for (tool,scope), query in sorted(queries.items()):
        if (tool,scope) in attempted: continue
        for agent in agents:
            reasons = []
            relevant_capabilities = [c.slug for c in agent.capabilities if c.slug in CAPABILITIES[tool]]
            if not relevant_capabilities: continue
            if agent.id in state.get('declined_agents',[]): reasons.append('owner declined this investigation')
            if scope not in agent.operational_scope: reasons.append('different operational owner scope')
            if tool not in sources.available_tools(agent): reasons.append('tool permission or source authority denied')
            if agent.status=='disabled' or not agent.availability or agent.availability.status!='available': reasons.append('unavailable')
            if not any(i.revoked_at is None and i.expires_at>utc_now() for i in agent.identities): reasons.append('no current owner identity')
            if not permitted(agent,'evidence.provide',scope): reasons.append('source contribution permission denied')
            existing = agent.id in state['active_agents']
            occupied = sum(task.assignee_id==agent.id for task in tasks)
            if not existing and agent.availability and occupied>=agent.availability.max_concurrent_tasks: reasons.append('concurrent task capacity exhausted')
            actor = next((a for a in agents if a.id==state['current_agent']),None)
            if not existing and actor and (not permitted(actor,'collaboration.request',scope) or not permitted(actor,'message.send',scope) or not permitted(agent,'message.receive',scope)):
                reasons.append('collaboration message policy denied')
            if reasons:
                blocked.append({'agent_id':agent.id,'agent_public_id':agent.public_id,'tool':tool,'scope':scope,'reasons':reasons})
                continue
            worst,outcomes = space.score(query['fact_keys'])
            fields = FIELDS[tool]
            facts = sorted(query['fact_keys'])
            questions.append({'id':f"question:{tool}:{scope}:{agent.public_id}",'tool':tool,'scope':scope,'agent_id':agent.id,'agent_public_id':agent.public_id,'agent_name':agent.display_name,'organisation':agent.organization.name,'capabilities':relevant_capabilities,'fact_keys':facts,'rule_ids':sorted(query['rule_ids']),'requested_fields':fields,'worst_case_remaining':worst,'informative_answers':outcomes,'uninformative_answer':{'state':'UNKNOWN','compatible_hypotheses':len(space.assignments) if space.exact else None,'effect':'No hypotheses removed.'},'reliability':relevant_reliability(session,agent,tool,state['current_agent']),'question':f"Supply {', '.join(fields)} from {tool} in {scope} for {state['order_id']}.",'selection_basis':'Minimum maximum compatible hypotheses over complete AND partial informative answers; then fewer requested fields, capability-specific Beta evidence, verified pair history and stable public identity.','outcome_model':'Authoritative support/opposition signatures, including every worst-case singleton partial answer. Omitted fields are UNKNOWN. Completely missing and unavailable answers remove no hypotheses.'})
    questions.sort(key=rank_key)
    chosen = questions[0] if questions else None
    public = engine.public()
    public.update(objective=state['objective'],goal_facts=sorted(engine.goals),hypotheses=space.public(),eligible_questions=questions,blocked_candidates=blocked,proposed_next_question=chosen,partner_selection_explanation=(f"{chosen['agent_name']} owns {chosen['scope']} and may execute {chosen['tool']}. Worst informative answer retains {chosen['worst_case_remaining']} compatible hypotheses; {len(chosen['requested_fields'])} requested fields; capability history {chosen['reliability']['status']} ({chosen['reliability']['verified']} verified, {chosen['reliability']['rejected']} rejected). Pair history: {chosen['reliability']['relationship']['verified_collaborations']} verified collaborations; prior-only capabilities are UNPROVEN. Remaining ties use stable identity {chosen['agent_public_id']}." if chosen else 'No unqueried eligible source question remains. Unknown or conflicting facts remain unresolved; no negative evidence is inferred.'),active_collaborators=[{'agent_id':a.id,'name':a.display_name,'owner':a.organization.name,'availability':a.availability.status if a.availability else 'offline','task_ids':[t.id for t in tasks if t.investigation_id==state['case_id'] and a.id in {t.requester_id,t.assignee_id}]} for a in agents if a.id in state['active_agents']])
    return public
