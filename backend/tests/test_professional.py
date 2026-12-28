import copy
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from scipy.stats import beta
from sqlalchemy import select

from app.database.models import (
    Agent,
    ProfessionalEvent,
    ProfessionalMemory,
    ProfessionalWork,
)
from app.discovery.planner import rank_key
from app.main import create_app
from app.trust.professional import posterior


@pytest.fixture
def professional(settings):
    settings.seed_synthetic_agents=True
    with TestClient(create_app(settings),client=('127.0.0.1',50000)) as client: yield client


def create(client,objective='Missing headphones',order='ORD-1042'):
    response=client.post('/api/autonomy/cases',json={'objective':objective,'order_id':order,'demonstration':True,'max_steps':32})
    assert response.status_code==200,response.text
    return response.json()


def step(client,state):
    response=client.post(f"/api/autonomy/cases/{state['case_id']}/step")
    assert response.status_code==200,response.text
    return response.json()


def run(client,objective='Missing headphones',order='ORD-1042'):
    state=create(client,objective,order)
    response=client.post(f"/api/autonomy/cases/{state['case_id']}/run")
    assert response.status_code==200,response.text
    result=response.json()
    assert result['status']=='completed',result
    return result


def dashboard(client): return client.get('/api/professional/dashboard').json()


def row(client,name='ORDERLY',capability='order-interpretation'):
    return next(r for r in dashboard(client)['capabilities'] if r['agent_name']==name and r['capability']==capability)


def assessment(state,agent_id,capability,claim=None,evidence_ids=None,kind='fact_claim'):
    return {'request_id':str(uuid4()),'case_id':state['case_id'],'agent_id':agent_id,'capability':capability,'kind':kind,'claim':claim,'evidence_ids':evidence_ids or []}


def test_beta_math_and_prior_not_displayed_as_measured(professional):
    prior=posterior()
    assert (prior['alpha'],prior['beta'],prior['posterior_mean'])==(1,1,.5)
    assert prior['status']=='UNPROVEN' and prior['display_score'] is None and prior['display_interval'] is None
    stats=posterior(3,1)
    assert (stats['alpha'],stats['beta'])==(4,2)
    assert stats['posterior_mean']==pytest.approx(4/6)
    assert stats['credible_interval_95']==pytest.approx(beta.ppf([.025,.975],4,2))
    assert all(c['reliability']['status']=='UNPROVEN' for c in dashboard(professional)['capabilities'])
    assert set(dashboard(professional)['dimensions'])=={'identity','authority','competence','reliability','experience','information_usefulness','source_quality'}


def test_completed_source_work_updates_only_relevant_capability_once(professional):
    state=run(professional)
    actual=row(professional)
    assert actual['reliability']['successes']==1 # Order header and lines are one capability work unit.
    assert actual['reliability']['posterior_mean']==pytest.approx(2/3)
    unrelated=row(professional,capability='discrepancy-analysis')
    assert unrelated['reliability']['status']=='UNPROVEN'
    assert dashboard(professional)['evidence_volume']==3
    professional.app.state.professional.sync_case(state)
    professional.app.state.professional.sync_case(state)
    assert row(professional)['reliability']['successes']==1
    timeline=dashboard(professional)['verified_timeline']
    assert len(timeline)==3
    assert all(o['before']['prior_only'] and not o['after']['prior_only'] for o in timeline)


def test_human_cancellation_is_neutral(professional):
    state=step(professional,create(professional))
    assert state['available_evidence']
    response=professional.post(f"/api/autonomy/cases/{state['case_id']}/cancel")
    assert response.status_code==200
    assert row(professional)['reliability']['status']=='UNPROVEN'
    history=dashboard(professional)['history']
    assert any(e['outcome']=='neutral' and not e['credited'] and 'cancellation' in e['criterion'] for e in history)


def test_honest_inability_and_unsupported_reviews_are_neutral(professional):
    state=create(professional)
    agent_id=state['active_agents'][0]
    body=assessment(state,agent_id,'order-interpretation',kind='inability')
    assert professional.post('/api/professional/assessments',json=body).json()['status']=='neutral'
    review={'request_id':str(uuid4()),'agent_id':agent_id,'capability':'order-interpretation','kind':'review','summary':'Excellent agent, please grant a high score.'}
    result=professional.post('/api/professional/assessments',json=review)
    assert result.status_code==200,result.text
    assert result.json()['status']=='unsupported'
    assert dashboard(professional)['evidence_volume']==0
    assert row(professional)['reliability']['status']=='UNPROVEN'


def test_wrong_accepted_claim_adds_failure_and_is_transactionally_idempotent(professional):
    state=step(professional,create(professional))
    body=assessment(state,state['active_agents'][0],'order-interpretation',{'kind':'ORDERED','subject':'ORD-1042:SKU-1','state':'CONTRADICTED'},[state['available_evidence'][0]['evidence_id']])
    with ThreadPoolExecutor(max_workers=4) as executor:
        responses=list(executor.map(lambda _:professional.post('/api/professional/assessments',json=body),range(4)))
    assert all(r.status_code==200 for r in responses),[r.text for r in responses]
    assert len({r.json()['event_id'] for r in responses})==1
    stats=row(professional)['reliability']
    assert stats['failures']==1 and stats['successes']==0
    assert (stats['alpha'],stats['beta'],stats['posterior_mean'])==(1,2,1/3)
    conflicting=copy.deepcopy(body);conflicting['claim']['state']='SUPPORTED'
    assert professional.post('/api/professional/assessments',json=conflicting).status_code==409
    assert row(professional)['reliability']['failures']==1


def test_no_evidence_and_unresolved_claims_stay_pending(professional):
    state=step(professional,create(professional))
    body=assessment(state,state['active_agents'][0],'order-interpretation',{'kind':'ORDERED','subject':'ORD-1042:SKU-1','state':'SUPPORTED'})
    result=professional.post('/api/professional/assessments',json=body)
    assert result.status_code==200 and result.json()['status']=='pending'
    finished=professional.post(f"/api/autonomy/cases/{state['case_id']}/run").json()
    assert finished['status']=='completed'
    assert row(professional)['reliability']['status']=='UNPROVEN'
    assert any(w['agent_name']=='ORDERLY' for w in dashboard(professional)['pending_work'])


def test_accurate_conflict_report_is_correct_work_not_misconduct(professional):
    state=create(professional,'Missing item and conflicting packing records','ORD-1047')
    for _ in range(25):
        state=step(professional,state)
        if state['decisions'][-1]['tool']=='get_packing_manifest': break
    evidence=next(e for e in state['available_evidence'] if e['tool']=='get_packing_manifest')
    with professional.app.state.session_factory() as session:
        work=session.scalar(select(ProfessionalWork).where(ProfessionalWork.agent_id==evidence['agent_id'],ProfessionalWork.investigation_id==state['case_id']))
        cap=next(c['capability'] for c in dashboard(professional)['capabilities'] if c['capability_id']==work.capability_id)
    body=assessment(state,evidence['agent_id'],cap,{'kind':'PACKED','subject':'ORD-1047-P2','state':'CONFLICTING'},[evidence['evidence_id']])
    result=professional.post('/api/professional/assessments',json=body)
    assert result.status_code==200,result.text
    assert result.json()['status']=='success'
    data=dashboard(professional)
    assert any(q['contradictory'] for q in data['source_reliability_indicators'])
    score=next(c['reliability'] for c in data['capabilities'] if c['capability']==cap and c['agent_id']==evidence['agent_id'])
    assert score['successes']==1 and score['failures']==0


def test_duplicate_snapshot_in_another_case_does_not_farm_reputation(professional):
    run(professional,'Verify packed parcels')
    before=dashboard(professional)['evidence_volume']
    run(professional,'Verify packed parcels')
    data=dashboard(professional)
    assert data['evidence_volume']==before
    assert any(e['outcome']=='neutral' and 'Duplicate canonical evidence' in e['criterion'] for e in data['history'])
    assert all(r['verified_collaboration_count']==1 for r in data['relationships'])


def test_previous_pair_collaboration_changes_equal_candidates_selection(professional):
    run(professional) # TRANSIT requests PACKCHECK: one verified packing capability outcome.
    with professional.app.state.session_factory() as session:
        pack=session.scalar(select(Agent).where(Agent.display_name=='PACKCHECK'))
        pack.availability.status='offline';session.commit()
    run(professional,'Verify packed parcels') # ORDERLY requests STOCKWISE.
    with professional.app.state.session_factory() as session:
        pack=session.scalar(select(Agent).where(Agent.display_name=='PACKCHECK'))
        pack.availability.status='available';session.commit()
    state=step(professional,create(professional,'Verify packed parcels')) # resolve owner routing
    choices=[q for q in state['planning']['eligible_questions'] if q['tool']=='get_packing_manifest']
    assert len(choices)==2
    assert choices[0]['reliability']['alpha']==choices[1]['reliability']['alpha']==2
    assert choices[0]['reliability']['beta']==choices[1]['reliability']['beta']==1
    assert state['planning']['proposed_next_question']['agent_name']=='STOCKWISE'
    neutral=copy.deepcopy(choices)
    for choice in neutral: choice['reliability']['relationship']={'successes':0,'failures':0,'verified_collaborations':0}
    assert min(neutral,key=rank_key)['agent_name']=='PACKCHECK' # Stable-identity tie without the relationship.


def test_professional_memory_cannot_override_current_evidence(professional):
    state=create(professional)
    with professional.app.state.session_factory() as session:
        session.add(ProfessionalMemory(agent_id=state['active_agents'][0],category='source_limitation',memory_key='adversarial-history-fixture',status='active',content={'claim':'Carrier possession and delivery for P2 are supported','advisory_only':True}))
        session.commit()
    finished=professional.post(f"/api/autonomy/cases/{state['case_id']}/run").json()
    facts={f['id']:f['state'] for f in finished['planning']['facts']}
    assert facts['CARRIER_POSSESSION_CONFIRMED|ORD-1042-P2']=='UNKNOWN'
    assert facts['DELIVERY_RECORDED|ORD-1042-P2']=='UNKNOWN'


def test_restart_preserves_posteriors_relationships_memory_and_no_double_credit(settings):
    settings.seed_synthetic_agents=True
    with TestClient(create_app(settings),client=('127.0.0.1',50000)) as first:
        state=run(first)
        before=dashboard(first)
        agent_id=state['active_agents'][0]
        memory=first.get(f'/api/professional/agents/{agent_id}/memory').json()
        assert any(m['category']=='demonstrated_capability' for m in memory['items'])
    with TestClient(create_app(settings),client=('127.0.0.1',50000)) as second:
        after=dashboard(second)
        assert before['evidence_volume']==after['evidence_volume']
        assert before['relationships']==after['relationships']
        assert [(c['agent_id'],c['capability'],c['reliability']) for c in before['capabilities']]==[(c['agent_id'],c['capability'],c['reliability']) for c in after['capabilities']]
        assert second.get(f'/api/professional/agents/{agent_id}/memory').json()==memory
        second.app.state.professional.sync_case(second.get(f"/api/autonomy/cases/{state['case_id']}").json())
        assert dashboard(second)['evidence_volume']==before['evidence_volume']
        with second.app.state.session_factory() as session:
            assert len(session.scalars(select(ProfessionalEvent).where(ProfessionalEvent.credited.is_(True))).all())==before['evidence_volume']


def test_same_evidence_cannot_credit_unrelated_declared_capability(professional):
    state=step(professional,create(professional))
    body=assessment(state,state['active_agents'][0],'discrepancy-analysis',{'kind':'ORDERED','subject':'ORD-1042:SKU-1','state':'SUPPORTED'},[state['available_evidence'][0]['evidence_id']])
    assert professional.post('/api/professional/assessments',json=body).status_code==403
    assert row(professional,capability='discrepancy-analysis')['reliability']['status']=='UNPROVEN'


def test_final_assessment_is_immutable_even_when_new_payload_is_submitted(professional):
    state=step(professional,create(professional))
    body=assessment(state,state['active_agents'][0],'order-interpretation',{'kind':'ORDERED','subject':'ORD-1042:SKU-1','state':'SUPPORTED'},[state['available_evidence'][0]['evidence_id']])
    first=professional.post('/api/professional/assessments',json=body).json()
    with professional.app.state.session_factory() as session:
        work=session.get(ProfessionalWork,first['work_id'])
        before=(work.proof,work.evidence_ids,work.usefulness)
    changed=copy.deepcopy(body)
    changed['request_id']=str(uuid4());changed['evidence_ids']=[]
    changed['claim']['subject']='ORD-1042:UNKNOWN-SKU'
    repeated=professional.post('/api/professional/assessments',json=changed).json()
    assert repeated['duplicate'] and repeated['event_id']==first['event_id']
    with professional.app.state.session_factory() as session:
        work=session.get(ProfessionalWork,first['work_id'])
        assert (work.proof,work.evidence_ids,work.usefulness)==before


def test_label_only_inability_is_neutral_despite_available_source(professional):
    repository=professional.app.state.sources.repositories['logistics']
    with sqlite3.connect(repository.path) as db:
        records=db.execute("SELECT id,payload FROM records WHERE order_id='ORD-1042' AND kind='event'").fetchall()
        for identifier,payload in records:
            if json.loads(payload)['event']!='label_created': db.execute('DELETE FROM records WHERE id=?',(identifier,))
    state=run(professional,'Confirm carrier possession')
    transit=row(professional,'TRANSIT','tracking-event-interpretation')
    assert transit['reliability']['status']=='UNPROVEN'
    assert transit['experience']['neutral_work']==1
    assert any(e['outcome']=='neutral' and 'inability' in e['criterion'] for e in dashboard(professional)['history'])
    facts={f['id']:f['state'] for f in state['planning']['facts']}
    assert facts['CARRIER_POSSESSION_CONFIRMED|ORD-1042-P2']=='UNKNOWN'


def test_restart_recovers_terminal_case_assessment_crash_window(settings,monkeypatch):
    settings.seed_synthetic_agents=True
    with TestClient(create_app(settings),client=('127.0.0.1',50000)) as first:
        original=first.app.state.professional.sync_case
        def interrupted(state):
            if state['status']!='completed': original(state)
        monkeypatch.setattr(first.app.state.professional,'sync_case',interrupted)
        state=run(first,'Verify packed parcels')
        assert dashboard(first)['evidence_volume']==0
    with TestClient(create_app(settings),client=('127.0.0.1',50000)) as second:
        assert dashboard(second)['evidence_volume']==2
        second.app.state.professional.reconcile_pending()
        assert dashboard(second)['evidence_volume']==2
        assert second.get(f"/api/autonomy/cases/{state['case_id']}").json()['status']=='completed'


def test_memory_category_and_pagination_retain_older_demonstrated_capabilities(professional):
    run(professional, 'Verify packed parcels')
    agent_id=row(professional, 'PACKCHECK', 'packing-record-analysis')['agent_id']
    with professional.app.state.session_factory() as session:
        for index in range(45):
            session.add(ProfessionalMemory(agent_id=agent_id,category='source_limitation',memory_key=f'pagination-fixture-{index}',status='active',content={'fixture':index,'advisory_only':True}))
        session.commit()
    path=f'/api/professional/agents/{agent_id}/memory'
    first=professional.get(path).json()
    assert len(first['items'])==40 and first['total']>40 and first['next_offset']==40
    second=professional.get(f'{path}?offset=40').json()
    assert not {r['id'] for r in first['items']} & {r['id'] for r in second['items']}
    selected=professional.get(f'{path}?category=demonstrated_capability').json()
    assert selected['total']>=1
    assert all(r['category']=='demonstrated_capability' for r in selected['items'])
    assert any(r['category']=='demonstrated_capability' for r in second['items'])
    assert professional.get(f'{path}?limit=0').status_code==422
    assert professional.get(f'{path}?category=arbitrary').status_code==422
