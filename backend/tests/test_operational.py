import json
import sqlite3
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.errors import PolicyError
from app.database.models import Agent
from app.main import create_app
from app.orchestration.operational import Choice
from app.sources.generate import generate


@pytest.fixture
def operational(settings):
    settings.seed_synthetic_agents = True
    with TestClient(create_app(settings), client=('127.0.0.1', 50000)) as client:
        yield client


def run(client, objective, order='ORD-1042', demo=True):
    response = client.post('/api/autonomy/cases', json={'order_id':order, 'objective':objective, 'demonstration':demo, 'max_steps':32, 'mode':'LIGHT'})
    assert response.status_code == 200, response.text
    identifier = response.json()['case_id']
    response = client.post(f'/api/autonomy/cases/{identifier}/run')
    assert response.status_code == 200, response.text
    return response.json()


def test_generated_stores_are_deterministic_and_complete(tmp_path):
    first, second = tmp_path/'one', tmp_path/'two'
    generate(first); generate(second)
    for domain in ('retailer','warehouse','logistics','catalogue','returns'):
        with sqlite3.connect(first/f'{domain}.sqlite3') as a, sqlite3.connect(second/f'{domain}.sqlite3') as b:
            assert a.execute('SELECT * FROM records ORDER BY id').fetchall() == b.execute('SELECT * FROM records ORDER BY id').fetchall()
    with sqlite3.connect(first/'retailer.sqlite3') as db:
        assert db.execute("SELECT count(*) FROM records WHERE kind='order'").fetchone()[0] == 120
        assert db.execute("SELECT count(*) FROM records WHERE kind='line'").fetchone()[0] == 360
    with sqlite3.connect(first/'warehouse.sqlite3') as db:
        assert db.execute("SELECT count(*) FROM records WHERE kind='parcel'").fetchone()[0] == 240
    with sqlite3.connect(first/'logistics.sqlite3') as db:
        assert db.execute("SELECT count(*) FROM records WHERE kind='event'").fetchone()[0] >= 300


def test_tool_scopes_provenance_unavailability_and_labels(operational):
    tools = operational.app.state.sources
    with operational.app.state.session_factory() as session:
        agents = {a.display_name:a for a in session.scalars(select(Agent))}
        evidence = tools.call(agents['ORDERLY'], 'get_order_lines', 'ORD-1042')
        assert len(evidence['records']) == 3
        assert evidence['provenance']['scope'] == 'retail:northstar'
        with pytest.raises(PolicyError): tools.call(agents['ORDERLY'], 'get_tracking_events', 'ORD-1042')
        with pytest.raises(PolicyError): tools.call(agents['TRANSIT'], 'get_tracking_events', 'ORD-1042', 'carrier:orbit')
        with pytest.raises(PolicyError): tools.call(agents['ORDERLY'], '../../evaluation/heldout_labels.json', 'ORD-1042')
        assert tools.call(agents['ROUTEIQ'], 'get_tracking_events', 'ORD-1052')['status'] == 'unavailable'
        assert tools.call(agents['ROUTEIQ'], 'get_source_freshness', 'ORD-1052')['records'][0]['data']['available'] is False


def test_demo_case_generic_interpretation(operational):
    state = run(operational, 'Missing headphones: received keyboard and mouse')
    assert state['status'] == 'completed', json.dumps(state)
    summaries = ' '.join(f['summary'] for f in state['conclusion']['findings'])
    assert 'headphones quantity 1 is recorded in ORD-1042-P2' in summaries
    assert 'ORD-1042-P2: carrier possession remains unconfirmed' in summaries
    assert len(state['active_agents']) == 3
    assert all(e['provenance']['synthetic'] for e in state['available_evidence'])


def test_complaints_change_tools_collaborators_and_questions(operational):
    missing = run(operational, 'Missing headphones')
    returns = run(operational, 'Check return status and refund', 'ORD-1051')
    mapping = run(operational, 'Wrong product mapping and SKU', 'ORD-1046')
    assert returns['status'] == mapping['status'] == 'completed'
    assert missing['completed_tools'] != returns['completed_tools'] != mapping['completed_tools']
    assert missing['active_agents'] != returns['active_agents'] != mapping['active_agents']
    assert 'get_return_status' in returns['completed_tools']
    assert 'get_product_information' in mapping['completed_tools']
    assert missing['conclusion']['questions'] != returns['conclusion']['questions'] != mapping['conclusion']['questions']


@pytest.mark.parametrize('number', range(1043,1051))
def test_additional_cases(operational, number):
    state = run(operational, 'Investigate missing items, delivery and packing discrepancies', f'ORD-{number}')
    assert state['status'] == 'completed', [(d['action'],d['tool'],d['result']) for d in state['decisions']]
    assert state['conclusion']['findings']
    labels = json.loads((Path(__file__).parents[1] / 'evaluation' / 'heldout_labels.json').read_text())
    assert set(labels[f'ORD-{number}']) <= {f['code'] for f in state['conclusion']['findings']}


def test_model_choice_validation_and_unavailable(operational):
    operational.app.state.models.generate = AsyncMock(return_value=Choice(option=32, explanation='invalid option'))
    state = run(operational, 'Missing headphones', demo=False)
    assert state['status'] == 'escalated'
    assert state['decisions'][-1]['source'] == 'model unavailable or invalid'


def test_real_policy_refusal_is_terminal_without_fabricated_completion(operational):
    def independent_refusal(_schema,_instructions,context,_mode):
        return Choice(option=1 if any(option['action']=='DECLINE' for option in context['options']) else 0,explanation='Decline owner request when offered; otherwise follow the eligible plan.')
    operational.app.state.models.generate = AsyncMock(side_effect=independent_refusal)
    state = run(operational, 'Missing headphones', demo=False)
    assert state['status'] == 'escalated'
    assert any(d['action']=='DECLINE' and d['result']['status']=='dispatched' for d in state['decisions'])
    assert state['decisions'][-1]['action'] == 'ESCALATE'
    assert 'conclusion' not in state


def test_completion_not_keyed_by_order_id(operational):
    # Copy the fixture's source records under a previously nonexistent ID.
    for repo in operational.app.state.sources.repositories.values():
        with sqlite3.connect(repo.path) as db:
            rows = db.execute("SELECT * FROM records WHERE order_id='ORD-1042'").fetchall()
            for identifier, _, scope, kind, payload, stamp in rows:
                db.execute('INSERT INTO records VALUES (?,?,?,?,?,?)', ('copy:'+identifier, 'ORD-9999', scope, kind, payload.replace('ORD-1042','ORD-9999'), stamp))
    state = run(operational, 'Missing headphones', 'ORD-9999')
    assert state['status'] == 'completed'
    assert any(f['code'] == 'possession_unconfirmed' and 'ORD-9999-P2' in f['summary'] for f in state['conclusion']['findings'])
