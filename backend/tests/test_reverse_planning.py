import copy
import json
import sqlite3
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.agents.registry import find_agent
from app.core.errors import PolicyError
from app.database.models import Agent, AgentPermission, AgentTask, Contribution, utc_now
from app.discovery.planner import plan, rank_key
from app.evidence.engine import EvidenceEngine, logical_state, objective_facts
from app.evidence.hypotheses import HypothesisSpace
from app.evidence.rules import RULES, FactKind, backward_rules
from app.main import create_app


def state(evidence=None, objective='Missing item, packing, carrier delivery and dispatch discrepancy'):
    return {'case_id':'case-test','order_id':'ORDER-X','objective':objective,'available_evidence':evidence or []}


def observation(tool,kind,data,source,scope,identifier=None):
    identifier = identifier or str(uuid4())
    return {'evidence_id':identifier,'agent_id':'agent-test','order_id':'ORDER-X','tool':tool,'status':'ok','provenance':{'source':source,'scope':scope,'stale':False},'records':[{'record_id':identifier,'kind':kind,'scope':scope,'data':data,'observed_at':'2026-12-20T12:00:00+00:00'}]}


def tracking(event,identifier=None):
    return observation('get_tracking_events','event',{'parcel_id':'P-X','event_id':event,'event':event},'logistics','carrier:swift',identifier)


@pytest.mark.parametrize('positive,negative,expected',[(False,False,'UNKNOWN'),(True,False,'SUPPORTED'),(False,True,'CONTRADICTED'),(True,True,'CONFLICTING')])
def test_four_states(positive,negative,expected):
    assert logical_state(positive,negative)==expected


def test_precise_objective_requires_facts_without_a_fixed_tool_chain():
    assert set(objective_facts('Confirm carrier possession'))=={FactKind.CARRIER_POSSESSION_CONFIRMED,FactKind.PARCEL_MAPPED}
    assert set(objective_facts('Verify packed parcels'))=={FactKind.PACKED,FactKind.PARCEL_MAPPED}


def test_ordered_facts_distinguish_independent_skus_and_conflicting_quantities():
    one=observation('get_order_lines','line',{'sku':'A','product':'A','quantity':1},'retailer','retail:northstar')
    two=observation('get_order_lines','line',{'sku':'B','product':'B','quantity':0},'retailer','retail:northstar')
    engine=EvidenceEngine(state([one,two]))
    assert engine.facts['ORDERED|ORDER-X:A']['state']=='SUPPORTED'
    assert engine.facts['ORDERED|ORDER-X:B']['state']=='CONTRADICTED'
    other=observation('get_order_lines','line',{'sku':'A','product':'A','quantity':2},'retailer','retail:northstar')
    conflict=EvidenceEngine(state([one,other]))
    assert conflict.facts['ORDERED|ORDER-X:A']['state']=='CONFLICTING'


def test_label_dispatch_delivery_do_not_prove_possession_or_contents():
    evidence = [tracking('label_created'),tracking('delivered'),observation('get_dispatch_record','dispatch',{'parcel_id':'P-X','status':'handoff_claimed','confirmed_by_carrier':True},'warehouse','warehouse:atlas')]
    engine = EvidenceEngine(state(evidence))
    assert engine.facts['CARRIER_POSSESSION_CONFIRMED|P-X']['state']=='UNKNOWN'
    assert engine.facts['PACKED|P-X']['state']=='UNKNOWN'
    assert engine.facts['DELIVERY_RECORDED|P-X']['state']=='SUPPORTED'
    assert engine.facts['DISPATCH_RECORDED|P-X']['state']=='SUPPORTED'


def test_explicit_negative_conflict_and_alternative_support():
    engine = EvidenceEngine(state([tracking('accepted'),tracking('acceptance_denied')]))
    assert engine.facts['CARRIER_POSSESSION_CONFIRMED|P-X']['state']=='CONFLICTING'
    negative = EvidenceEngine(state([tracking('acceptance_denied')]))
    assert negative.facts['CARRIER_POSSESSION_CONFIRMED|P-X']['state']=='CONTRADICTED'
    transit = EvidenceEngine(state([tracking('in_transit')]))
    fact = transit.facts['CARRIER_POSSESSION_CONFIRMED|P-X']
    assert fact['state']=='SUPPORTED'
    assert 'POSSESSION_FROM_TRANSIT' in fact['rule_ids']
    rules = {rule.rule_id for rule in backward_rules(FactKind.CARRIER_POSSESSION_CONFIRMED)}
    assert {'CARRIER_ACCEPTANCE','POSSESSION_FROM_TRANSIT','CARRIER_TRANSIT'} <= rules


def test_missing_and_unavailable_do_not_prune_negative_hypotheses():
    missing = tracking('label_created')
    missing.update(status='unavailable',records=[])
    engine = EvidenceEngine(state([missing]))
    assert all(f['state']=='UNKNOWN' for f in engine.facts.values() if f['kind']!='CONTENTS_DISPUTED')
    space = HypothesisSpace(engine.facts,engine.requirements)
    assert any(not h['CARRIER_POSSESSION_CONFIRMED|ORDER-X'] for h in space.assignments)
    assert any(h['CARRIER_POSSESSION_CONFIRMED|ORDER-X'] for h in space.assignments)


def test_compound_explanations_overlap_and_minimax_matches_explicit_partitions():
    facts = {key:{'state':'UNKNOWN'} for key in ('PACKED|P','CARRIER_POSSESSION_CONFIRMED|P','CONTENTS_DISPUTED|O')}
    space = HypothesisSpace(facts,list(facts))
    assert len(space.assignments)==8
    assert any(not h['PACKED|P'] and not h['CARRIER_POSSESSION_CONFIRMED|P'] and h['CONTENTS_DISPUTED|O'] for h in space.assignments)
    one,_ = space.score(['PACKED|P'])
    two,outcomes = space.score(['PACKED|P','CARRIER_POSSESSION_CONFIRMED|P'])
    assert one==4 and two==4 # A partial answer can establish just one of two requested facts.
    assert sum(o['compatible_hypotheses'] for o in outcomes if o['coverage']=='complete')==8
    assert two==max(o['compatible_hypotheses'] for o in outcomes)
    assert space.public()['probabilities'] is None


def test_derived_constraints_and_conflicting_inputs_do_not_explode():
    facts = {'RETURN_INITIATED|O':{'state':'UNKNOWN'},'RETURN_RECEIVED|O':{'state':'UNKNOWN'}}
    space = HypothesisSpace(facts,list(facts))
    assert len(space.assignments)==3
    facts['RETURN_RECEIVED|O']['state']='CONFLICTING'
    assert len(HypothesisSpace(facts,list(facts)).assignments)==3


def test_large_space_reports_minimax_limit_instead_of_inventing_counts():
    facts = {f'PACKED|P{i}':{'state':'UNKNOWN'} for i in range(19)}
    space = HypothesisSpace(facts,list(facts))
    assert space.score(list(facts))[0] is None
    assert space.public()['count'] is None
    assert space.public()['limitation']


def test_graph_preserves_all_originals_and_explicit_supersession():
    old = tracking('delivered','old-delivery')
    new = tracking('delivery_retracted','new-retraction')
    new['records'][0]['data']['supersedes_record_id']='old-delivery'
    engine = EvidenceEngine(state([old,new]))
    assert engine.facts['DELIVERY_RECORDED|P-X']['state']=='CONTRADICTED'
    graph = engine.public()['graph']
    assert {n['type'] for n in graph['nodes']}=={'AGENT','SOURCE_RECORD','OBSERVATION','FACT','CLAIM','CONCLUSION'}
    assert any(e['type']=='SUPERSEDES' for e in graph['edges'])
    assert any(n.get('provenance',{}).get('record_id')=='old-delivery' for n in graph['nodes'])
    assert any(n.get('superseded') for n in graph['nodes'])
    conflict = EvidenceEngine(state([tracking('delivered'),tracking('delivery_retracted')]))
    assert conflict.facts['DELIVERY_RECORDED|P-X']['state']=='CONFLICTING'
    assert {'SUPPORTS','CONTRADICTS','DERIVED_FROM','SUBMITTED_BY','DEPENDS_ON'} <= {e['type'] for e in conflict.public()['graph']['edges']}


def test_wrong_authority_cannot_validate_carrier_fact():
    forged = tracking('accepted')
    forged['provenance']['source']='warehouse'
    engine = EvidenceEngine(state([forged]))
    assert engine.invalid_observations
    assert all(f['state']!='SUPPORTED' for f in engine.facts.values() if f['kind']=='CARRIER_POSSESSION_CONFIRMED')


def test_minimax_tie_order_is_fields_then_reliability_then_identity():
    base = {'worst_case_remaining':4,'requested_fields':['a','b'],'agent_public_id':'trace:agent:z','tool':'get_tracking_events','scope':'carrier:swift','reliability':{'verified':0,'sample_size':0}}
    fewer = base | {'requested_fields':['a']}
    reliable = base | {'reliability':{'verified':3,'sample_size':4}}
    stable = base | {'agent_public_id':'trace:agent:a'}
    informative = base | {'worst_case_remaining':2,'requested_fields':['a','b','c']}
    assert sorted([base,fewer,reliable,stable,informative],key=rank_key)==[informative,fewer,reliable,stable,base]
    failed=base | {'agent_public_id':'trace:agent:a','reliability':{'verified':0,'rejected':2,'sample_size':2}}
    assert rank_key(base)<rank_key(failed) # Unrated is neutral, not a fabricated failure rate.


@pytest.fixture
def live(settings):
    settings.seed_synthetic_agents=True
    with TestClient(create_app(settings),client=('127.0.0.1',50000)) as client: yield client


def create(live,objective='Missing headphones'):
    response=live.post('/api/autonomy/cases',json={'order_id':'ORD-1042','objective':objective,'demonstration':True,'max_steps':32})
    assert response.status_code==200,response.text
    return response.json()


def preload(live,case,tool,agent_name):
    with live.app.state.session_factory() as session:
        agent=session.scalar(select(Agent).where(Agent.display_name==agent_name))
        result=live.app.state.sources.call(agent,tool,case['order_id'])
        result['validation']=live.app.state.sources.validate_contribution(agent,tool,case['order_id'],result)
        case['available_evidence'].append(result)
        case['completed_tools'].append(tool)
        if tool=='get_order_details':
            data=result['records'][0]['data']
            case['source_scopes'].update(warehouse=data['warehouse_scope'],logistics=data['carrier_scope'])


def test_evidence_changes_next_question_and_avoids_redundant_retrieval(live):
    case=create(live)
    preload(live,case,'get_order_details','ORDERLY')
    preload(live,case,'get_order_lines','ORDERLY')
    with live.app.state.session_factory() as session:
        first=plan(case,session,live.app.state.sources)
    assert first['proposed_next_question']['tool']=='get_tracking_events'
    preload(live,case,'get_parcel_mapping','STOCKWISE')
    with live.app.state.session_factory() as session:
        second=plan(case,session,live.app.state.sources)
    assert second['proposed_next_question']['tool']=='get_packing_manifest'
    preload(live,case,'get_packing_manifest','PACKCHECK')
    with live.app.state.session_factory() as session:
        third=plan(case,session,live.app.state.sources)
    assert all(q['tool'] not in {'get_packing_manifest','get_parcel_mapping'} for q in third['eligible_questions'])


def test_relevant_professional_history_changes_partner_without_changing_question(live):
    case=create(live,'Verify packed parcels')
    preload(live,case,'get_order_details','ORDERLY')
    with live.app.state.session_factory() as session:
        original=plan(case,session,live.app.state.sources)['proposed_next_question']
        assert original['agent_name']=='PACKCHECK'
        stock=session.scalar(select(Agent).where(Agent.display_name=='STOCKWISE'))
        starter=find_agent(session,case['current_agent'])
        capability=next(c for c in stock.capabilities if c.slug=='packing-reconciliation')
        task=AgentTask(requester_id=starter.id,assignee_id=stock.id,objective='Independent verified history fixture',scope='warehouse:atlas',status='completed')
        session.add(task);session.flush()
        session.add(Contribution(agent_id=stock.id,task_id=task.id,capability_id=capability.id,summary='Test-only verified source contribution',verification_status='verified',verified_at=utc_now(),verification_criterion='Test-only canonical source verification'))
        session.commit()
        changed=plan(case,session,live.app.state.sources)['proposed_next_question']
        assert changed['agent_name']=='PACKCHECK' # A legacy verified flag without an assessment is not competence evidence.
        pack=session.scalar(select(Agent).where(Agent.display_name=='PACKCHECK'))
        pack.availability.status='offline';session.commit()
    accepted=create(live,'Verify packed parcels')
    completed=live.post(f"/api/autonomy/cases/{accepted['case_id']}/run").json()
    assert completed['status']=='completed'
    with live.app.state.session_factory() as session:
        pack=session.scalar(select(Agent).where(Agent.display_name=='PACKCHECK'))
        pack.availability.status='available';session.commit()
        changed=plan(case,session,live.app.state.sources)['proposed_next_question']
        assert changed['tool']==original['tool'] and changed['agent_name']=='STOCKWISE'
        assert changed['reliability']['observed_verified_share']=='1/1'


def test_availability_owner_and_capacity_filters_are_live(live):
    case=create(live,'Verify packed parcels');preload(live,case,'get_order_details','ORDERLY')
    with live.app.state.session_factory() as session:
        pack=session.scalar(select(Agent).where(Agent.display_name=='PACKCHECK'))
        pack.availability.status='offline';session.commit()
        filtered=plan(case,session,live.app.state.sources)
        assert filtered['proposed_next_question']['agent_name']=='STOCKWISE'
        assert any(b['agent_public_id']==pack.public_id and 'unavailable' in b['reasons'] for b in filtered['blocked_candidates'])
        assert all(q['scope'] in find_agent(session,q['agent_id']).operational_scope for q in filtered['eligible_questions'])
        stock=session.scalar(select(Agent).where(Agent.display_name=='STOCKWISE'))
        stock.availability.max_concurrent_tasks=1
        session.add(AgentTask(requester_id=case['current_agent'],assignee_id=stock.id,scope='warehouse:atlas',objective='Other active case capacity fixture',status='active'))
        session.commit()
        saturated=plan(case,session,live.app.state.sources)
        assert not any(q['agent_id']==stock.id for q in saturated['eligible_questions'])
        assert any(b['agent_public_id']==stock.public_id and 'concurrent task capacity exhausted' in b['reasons'] for b in saturated['blocked_candidates'])


def test_tampered_contribution_rejected_before_fact_update(live):
    with live.app.state.session_factory() as session:
        agent=session.scalar(select(Agent).where(Agent.display_name=='TRANSIT'))
        result=live.app.state.sources.call(agent,'get_tracking_events','ORD-1042')
        forged=copy.deepcopy(result)
        forged['records'][-1]['data']['event']='accepted'
        with pytest.raises(PolicyError,match='canonical'):
            live.app.state.sources.validate_contribution(agent,'get_tracking_events','ORD-1042',forged)


def test_recalculation_graph_api_and_independent_supports_end_to_end(live):
    case=create(live)
    initial=case['planning']['hypotheses']['count']
    case=live.post(f"/api/autonomy/cases/{case['case_id']}/run").json()
    assert case['status']=='completed'
    assert case['planning']['hypotheses']['count']>1 # P2 carrier possession/delivery still unknown.
    facts={f['id']:f for f in case['planning']['facts']}
    assert facts['SPLIT_SHIPMENT|ORD-1042']['state']=='SUPPORTED'
    assert facts['CARRIER_POSSESSION_CONFIRMED|ORD-1042-P2']['state']=='UNKNOWN'
    assert facts['PACKED|ORD-1042-P2']['state']=='SUPPORTED'
    graph=live.get(f"/api/autonomy/cases/{case['case_id']}/graph").json()
    assert graph==case['planning']['graph']
    assert any(n['type']=='CONCLUSION' for n in graph['nodes'])
    assert initial>case['planning']['hypotheses']['count']
    assert all(e['validation']['accepted'] for e in case['available_evidence'])
    assert {r['rule_id'] for r in live.get('/api/autonomy/rules').json()['items']}=={r.rule_id for r in RULES}


def test_explicit_deny_cannot_be_bypassed_by_tool_alias(live):
    with live.app.state.session_factory() as session:
        agent=session.scalar(select(Agent).where(Agent.display_name=='PACKCHECK'))
        agent.permissions.append(AgentPermission(action='dispatch.read',scope='warehouse:atlas',effect='allow',reason='Test explicit alias allowance'))
        agent.permissions.append(AgentPermission(action='packing.read',scope='warehouse:atlas',effect='deny',reason='Test explicit denial takes precedence'))
        session.commit()
        assert 'get_packing_manifest' not in live.app.state.sources.available_tools(agent)
        with pytest.raises(PolicyError): live.app.state.sources.call(agent,'get_packing_manifest','ORD-1042')


def test_secondary_owned_scope_is_used_for_messages_and_tools(live):
    with live.app.state.session_factory() as session:
        agent=session.scalar(select(Agent).where(Agent.display_name=='PACKCHECK'))
        agent.operational_scope=['warehouse:another','warehouse:atlas']
        session.commit()
    case=create(live)
    case=live.post(f"/api/autonomy/cases/{case['case_id']}/run").json()
    assert case['status']=='completed'
    manifest=next(e for e in case['available_evidence'] if e['tool']=='get_packing_manifest')
    assert manifest['provenance']['scope']=='warehouse:atlas'


def test_split_carrier_discovered_from_missing_events_and_owner_mapping(live):
    sources=live.app.state.sources
    with sqlite3.connect(sources.repositories['logistics'].path) as db:
        rows=db.execute("SELECT id,payload FROM records WHERE order_id='ORD-1042' AND kind='event'").fetchall()
        for identifier,payload in rows:
            data=json.loads(payload)
            if data['parcel_id'].endswith('-P2'):
                data['carrier_scope']='carrier:orbit'
                db.execute('UPDATE records SET scope=?,payload=? WHERE id=?',('carrier:orbit',json.dumps(data),identifier))
        db.execute("INSERT INTO records SELECT 'orbit-freshness',order_id,'carrier:orbit',kind,payload,observed_at FROM records WHERE order_id='ORD-1042' AND kind='freshness'")
    with sqlite3.connect(sources.repositories['warehouse'].path) as db:
        rows=db.execute("SELECT id,payload FROM records WHERE order_id='ORD-1042' AND kind='parcel'").fetchall()
        for identifier,payload in rows:
            data=json.loads(payload)
            if data['parcel_id'].endswith('-P2'):
                data['carrier_scope']='carrier:orbit'
                db.execute('UPDATE records SET payload=? WHERE id=?',(json.dumps(data),identifier))
    case=create(live)
    case=live.post(f"/api/autonomy/cases/{case['case_id']}/run").json()
    assert case['status']=='completed',[(d['action'],d['tool'],d['result'].get('status')) for d in case['decisions']]
    assert 'get_parcel_mapping' in case['completed_tools'] # Discovered only after the default carrier has no P2 record.
    carrier_scopes={e['provenance']['scope'] for e in case['available_evidence'] if e['tool']=='get_tracking_events'}
    assert carrier_scopes=={'carrier:swift','carrier:orbit'}
    facts={f['id']:f['state'] for f in case['planning']['facts']}
    assert facts['CARRIER_POSSESSION_CONFIRMED|ORD-1042-P2']=='UNKNOWN'
