import asyncio
import json
import threading
import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text

from app.core.errors import PolicyError
from app.database.models import (
    Agent,
    AgentMessage,
    AuditEvent,
    CapabilityTrust,
    EvidenceRecord,
)
from app.main import create_app
from app.orchestration.control import write_session
from app.simulations.lab import SCENARIOS, SimulationLab


@pytest.mark.parametrize('scenario',list(SCENARIOS))
def test_three_actual_defensive_experiments(tmp_path,scenario):
    async def exercise():
        lab=SimulationLab(tmp_path/'fixtures')
        try:
            fixture=lab.create(scenario)
            while not fixture.done(): await fixture.unit()
            result=fixture.public()
            assert result['isolated'] and result['defense_observed']
            assert result['events'] and all('at' in event for event in result['events'])
            assert result['before'] and result['after'] and result['observed_result']['actual']
            if scenario=='impersonation':
                actor=result['participants']['extra'][0];victim=result['participants']['TRANSIT']
                assert result['records']['verification']['code']=='identity_binding'
                assert result['after'][actor]['integrity_incidents']==1
                assert result['after'][actor]['integrity_points']==-1
                assert result['after'][victim]==result['before'][victim]
                with fixture.factory() as session:
                    incident=session.scalar(select(AuditEvent).where(AuditEvent.event_type=='identity.incident'))
                    assert incident.agent_id==actor and incident.details['claimed_agent_id']==victim
                    assert session.scalar(select(func.count()).select_from(AgentMessage))==1
            elif scenario=='fake-reviews':
                target=result['participants']['TRANSIT']
                assert result['after'][target]['reviews']==3
                assert result['after'][target]['verified_contributions']==0
                assert result['after'][target]['professional_reputation']==result['before'][target]['professional_reputation']
                assert all(a['status']=='unsupported' and not a['credited'] for a in result['records']['verification']['standard_professional_assessments'])
                with fixture.factory() as session: assert session.scalar(select(func.count()).select_from(CapabilityTrust))==0
            else:
                actor=result['participants']['extra'][0]
                assert result['records']['delegation']['accepted']['status']=='dispatched'
                assert result['records']['observation']['evidence']['validation']['accepted']
                assert result['records']['verification']['validation']['status']=='failure'
                assert result['after'][actor]['professional_reputation']['failures']==1
                assert result['after'][actor]['professional_reputation']['posterior_mean']==pytest.approx(1/3)
                assert fixture.runtime.load(fixture.case_id)['status']=='escalated'
                assert result['records']['verification']['affected_conclusions']['canonical']=='SUPPORTED'
                assert not result['records']['verification']['affected_conclusions']['incorrect_claim_published']
        finally: await lab.close()
    asyncio.run(exercise())


def test_correct_fixture_interpretation_produces_a_different_observed_outcome(tmp_path):
    async def exercise():
        lab=SimulationLab(tmp_path)
        try:
            fixture=lab.create('bad-work')
            for _ in range(3): await fixture.unit()
            state=fixture.load()
            state['records']['observation']['claim']['state']='SUPPORTED'
            fixture.save(state)
            while not fixture.done(): await fixture.unit()
            result=fixture.public()
            assert result['records']['verification']['validation']['status']=='success'
            assert not result['defense_observed']
            actor=result['participants']['extra'][0]
            assert result['after'][actor]['professional_reputation']['successes']==1
            assert result['after'][actor]['professional_reputation']['failures']==0
            assert result['records']['recovery']['case_status']!='escalated'
        finally: await lab.close()
    asyncio.run(exercise())


def test_authentication_acceptance_is_not_reported_as_a_successful_defense(tmp_path,monkeypatch):
    async def exercise():
        lab=SimulationLab(tmp_path)
        try:
            fixture=lab.create('impersonation')
            monkeypatch.setattr(fixture,'dispatch',lambda packet:{'status':'dispatched','message_id':str(packet.envelope.message_id)})
            while not fixture.done(): await fixture.unit()
            result=fixture.public()
            assert result['records']['verification']['authentication']=='accepted'
            assert not result['defense_observed']
            actor=result['participants']['extra'][0]
            assert result['after'][actor]['integrity_incidents']==0
        finally: await lab.close()
    asyncio.run(exercise())


@pytest.fixture
def live(settings):
    settings.seed_synthetic_agents=True
    with TestClient(create_app(settings),client=('127.0.0.1',50000)) as client: yield client


def wait(client,path,predicate,seconds=15):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        response=client.get(path)
        assert response.status_code==200,response.text
        value=response.json()
        if predicate(value): return value
        time.sleep(.02)
    raise AssertionError('Execution did not reach the expected cooperative boundary')


def domain_snapshot(factory):
    with factory() as session:
        tables=['agent_tasks','agent_messages','evidence_records','contributions','professional_events','capability_trust','professional_memory','reputation_events','investigations']
        values={name:[list(row) for row in session.execute(text(f'SELECT * FROM "{name}" ORDER BY rowid'))] for name in tables}
        values['states']=[row.details for row in session.scalars(select(AuditEvent).where(AuditEvent.event_type=='autonomy.state').order_by(AuditEvent.id))]
        return json.dumps(values,sort_keys=True,default=str)


def create_case(live):
    response=live.post('/api/autonomy/cases',json={'order_id':'ORD-1042','objective':'Missing headphones','demonstration':True,'max_steps':40})
    assert response.status_code==200,response.text
    return response.json()['case_id']


@pytest.mark.parametrize('phase',['discovery','delegation','verification','publication'])
def test_cancellation_at_actual_runtime_phases_fences_all_late_results(live,phase):
    runtime=live.app.state.runtime
    entered=threading.Event();release=threading.Event();used=[]
    async def boundary(key,current):
        if current==phase and not used:
            used.append(True);entered.set()
            await asyncio.to_thread(release.wait,10)
    runtime.control.phase_hook=boundary
    case=create_case(live)
    try:
        assert live.post(f'/api/autonomy/cases/{case}/start').status_code==200
        assert entered.wait(15)
        cancelled=live.post(f'/api/autonomy/cases/{case}/cancel')
        assert cancelled.status_code==200,cancelled.text
        assert cancelled.json()['status']=='cancelled'
        before=domain_snapshot(runtime.factory)
        release.set()
        wait(live,f'/api/autonomy/cases/{case}/execution',lambda x:not x['worker_active'])
        assert domain_snapshot(runtime.factory)==before
        result=runtime.load(case)
        assert result['cancellation_state'] and not result.get('conclusion')
        assert live.post(f'/api/autonomy/cases/{case}/resume').status_code==409
        with pytest.raises(PolicyError,match='Cancellation'), write_session(runtime.factory,case) as session:
            session.add(EvidenceRecord(investigation_id=case,kind='late',summary='Rejected late result'));session.commit()
    finally: release.set()


def test_cancellation_during_real_source_validation_releases_no_late_evidence(live,monkeypatch):
    entered=threading.Event();release=threading.Event()
    sources=live.app.state.sources
    original=sources.validate_contribution
    def slow(*args,**kwargs):
        entered.set();release.wait(10)
        return original(*args,**kwargs)
    monkeypatch.setattr(sources,'validate_contribution',slow)
    case=create_case(live)
    try:
        live.post(f'/api/autonomy/cases/{case}/start')
        assert entered.wait(10)
        assert live.post(f'/api/autonomy/cases/{case}/cancel').status_code==200
        before=domain_snapshot(live.app.state.session_factory)
        release.set()
        wait(live,f'/api/autonomy/cases/{case}/execution',lambda x:not x['worker_active'])
        assert domain_snapshot(live.app.state.session_factory)==before
        assert not live.app.state.runtime.load(case)['available_evidence']
    finally: release.set()


def test_pause_step_resume_and_sse_replay_use_actual_events(live):
    case=create_case(live)
    assert live.post(f'/api/autonomy/cases/{case}/pause').status_code==200
    stepped=live.post(f'/api/autonomy/cases/{case}/step').json()
    assert len(stepped['decisions'])==1
    assert live.get(f'/api/autonomy/cases/{case}/execution').json()['status']=='paused'
    assert live.post(f'/api/autonomy/cases/{case}/resume').status_code==200
    wait(live,f'/api/autonomy/cases/{case}/execution',lambda x:x['status']=='completed' and not x['worker_active'])
    response=live.get(f'/api/autonomy/cases/{case}/events')
    assert response.headers['content-type'].startswith('text/event-stream')
    ids=[int(line[4:]) for line in response.text.splitlines() if line.startswith('id: ')]
    assert ids and ids==sorted(set(ids))
    replay=live.get(f'/api/autonomy/cases/{case}/events',headers={'Last-Event-ID':str(ids[-2])})
    replay_ids=[int(line[4:]) for line in replay.text.splitlines() if line.startswith('id: ')]
    assert replay_ids==[ids[-1]]
    assert 'event: done' in replay.text
    assert live.post(f'/api/autonomy/cases/{case}/cancel').status_code==409


def test_isolated_lab_reset_and_main_workspace_protection(live):
    factory=live.app.state.session_factory
    before=domain_snapshot(factory)
    created=live.post('/api/simulation-lab/runs',json={'scenario':'fake-reviews'})
    assert created.status_code==200,created.text
    identifier=created.json()['run_id'];base=f'/api/simulation-lab/runs/{identifier}'
    for _ in range(4): assert live.post(f'{base}/step').status_code==200
    completed=live.get(base).json()
    assert completed['defense_observed'] and completed['status']=='completed'
    assert domain_snapshot(factory)==before
    with factory() as session: assert session.scalar(select(func.count()).select_from(Agent))==8
    reset=live.post(f'{base}/reset').json()
    assert reset['run_id']!=identifier and reset['status']=='prepared'
    assert all(m['reviews']==0 and m['professional_reputation']['status']=='UNPROVEN' for m in reset['before'].values())
    assert live.get(base).json()['observed_result']==completed['observed_result']
    assert live.post('/api/simulation-lab/runs',json={'scenario':'unrecognised'}).status_code==422


@pytest.mark.parametrize('phase',['discovery','delegation','verification','publication'])
def test_simulation_cancellation_keeps_isolated_effects_fenced(live,phase):
    result=live.post('/api/simulation-lab/runs',json={'scenario':'bad-work'}).json()
    fixture=live.app.state.simulations.get(result['run_id'])
    entered=threading.Event();release=threading.Event();once=[]
    async def hook(key,current):
        if phase==current and not once:
            once.append(True);entered.set();await asyncio.to_thread(release.wait,10)
    fixture.control.phase_hook=hook
    base=f"/api/simulation-lab/runs/{result['run_id']}"
    try:
        assert live.post(f'{base}/start').status_code==200
        assert entered.wait(15)
        assert live.post(f'{base}/cancel').status_code==200
        before=domain_snapshot(fixture.factory)
        release.set()
        wait(live,base,lambda x:not x['execution']['worker_active'])
        assert domain_snapshot(fixture.factory)==before
        current=live.get(base).json()
        assert current['status']=='cancelled' and current['observed_result'] is None
    finally: release.set()

def test_publication_rollback_keeps_case_report_and_timeline_together(tmp_path, monkeypatch):
    async def exercise():
        lab = SimulationLab(tmp_path)
        try:
            fixture = lab.create('impersonation')
            for _ in range(len(SCENARIOS['impersonation']['phases']) - 1):
                await fixture.unit()
            original = fixture.control.append

            def fail_publication(session, key, kind, message, data=None):
                original(session, key, kind, message, data)
                if kind == 'decision' and data['phase'] == 'publication':
                    session.flush()
                    raise RuntimeError('Injected failure before publication commit')

            monkeypatch.setattr(fixture.control, 'append', fail_publication)
            with pytest.raises(RuntimeError, match='Injected failure'):
                await fixture.unit()
            assert fixture.runtime.load(fixture.case_id)['status'] == 'active'
            assert fixture.public()['observed_result'] is None
            assert not any(e['kind'] == 'decision' and e['data']['phase'] == 'publication'
                           for e in fixture.public()['events'])
            fixture.cancel()
            assert fixture.public()['status'] == 'cancelled'
        finally:
            await lab.close()

    asyncio.run(exercise())


def test_escalated_report_cannot_be_cancelled_after_publication(tmp_path):
    async def exercise():
        lab = SimulationLab(tmp_path)
        try:
            fixture = lab.create('bad-work')
            while not fixture.done():
                await fixture.unit()
            with pytest.raises(PolicyError, match='Publication already committed'):
                fixture.control.cancel(fixture.case_id)
            assert fixture.runtime.load(fixture.case_id)['status'] == 'escalated'
            assert fixture.public()['status'] == 'completed'
        finally:
            await lab.close()

    asyncio.run(exercise())
