from unittest.mock import AsyncMock

import pytest

from app.orchestration.runtime import Proposal


def case(client, **kwargs):
    return client.post('/api/autonomy/cases', json=dict(objective='Investigate a synthetic order', **kwargs))


def test_strict_proposal():
    with pytest.raises(ValueError):
        Proposal(action='SHELL', explanation='invalid')
    with pytest.raises(ValueError):
        Proposal(action='OBSERVE', explanation='ok', shell='whoami')


def test_empty_registry_refuses(client):
    assert case(client).status_code == 409


def test_persisted_fallback_cancel_and_limit(settings):
    from fastapi.testclient import TestClient

    from app.main import create_app
    settings.seed_synthetic_agents = True
    with TestClient(create_app(settings), client=('127.0.0.1', 50000)) as client:
        state = case(client, demonstration=True, max_steps=1).json()
        identifier = state['case_id']
        stepped = client.post(f'/api/autonomy/cases/{identifier}/step').json()
        assert stepped['decisions'][0]['source'] == 'deterministic demonstration fallback'
        assert stepped['remaining_steps'] == 0
        assert len(client.post(f'/api/autonomy/cases/{identifier}/step').json()['decisions']) == 1
        assert client.post(f'/api/autonomy/cases/{identifier}/cancel').json()['cancellation_state']
    with TestClient(create_app(settings), client=('127.0.0.1', 50000)) as client:
        assert client.get(f'/api/autonomy/cases/{identifier}').json()['cancellation_state']


def test_unavailable_inference_escalates(settings):
    from fastapi.testclient import TestClient

    from app.main import create_app
    settings.seed_synthetic_agents = True
    with TestClient(create_app(settings), client=('127.0.0.1', 50000)) as client:
        client.app.state.models.generate = AsyncMock(side_effect=ValueError('invalid'))
        identifier = case(client).json()['case_id']
        state = client.post(f'/api/autonomy/cases/{identifier}/step').json()
        assert state['status'] == 'escalated'
        assert not state['verified_contributions']


def test_permissions_and_signed_collaboration(settings):
    from fastapi.testclient import TestClient
    from sqlalchemy import select
    from app.main import create_app
    from app.database.models import Agent, AgentMessage
    settings.seed_synthetic_agents = True
    with TestClient(create_app(settings), client=('127.0.0.1', 50000)) as client:
        identifier = case(client).json()['case_id']
        state = client.get(f'/api/autonomy/cases/{identifier}').json()
        manager = client.app.state.models
        manager.generate = AsyncMock(return_value=Proposal(action='EXECUTE_TOOL', explanation='Attempt forbidden access.', tool='records.global_read'))
        denied = client.post(f'/api/autonomy/cases/{identifier}/step').json()
        assert denied['decisions'][-1]['result']['status'] == 'denied'
        with client.app.state.session_factory() as session:
            target = session.scalar(select(Agent).where(Agent.id != state['active_agents'][0]))
            target_id = target.id
        manager.generate = AsyncMock(return_value=Proposal(action='REQUEST', explanation='Request owner-scoped reconciliation.', target=target_id))
        requested = client.post(f'/api/autonomy/cases/{identifier}/step').json()
        assert requested['decisions'][-1]['result']['status'] == 'dispatched'
        manager.generate = AsyncMock(return_value=Proposal(action='DECLINE', explanation='Insufficient source identifiers.'))
        declined = client.post(f'/api/autonomy/cases/{identifier}/step').json()
        assert declined['decisions'][-1]['result']['status'] == 'dispatched'
        with client.app.state.session_factory() as session:
            assert len(session.scalars(select(AgentMessage)).all()) == 2
