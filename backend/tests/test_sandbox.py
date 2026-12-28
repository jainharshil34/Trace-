import copy
import hashlib
import itertools
import json
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database.models import Agent
from app.evidence.sandbox import SandboxBranch, normalised_facts
from app.main import create_app
from tests.test_reverse_planning import observation, state, tracking


def branch(evidence, objective='Investigate packing, carrier delivery and dispatch'):
    return SandboxBranch(state(evidence, objective) | {'status': 'completed'})


def check(compiler, withdrawn):
    incremental, _ = compiler.incremental(set(withdrawn))
    full = compiler.full(set(withdrawn))
    assert normalised_facts(incremental) == normalised_facts(full)
    assert compiler.project(incremental) == compiler.project(full)
    return compiler.project(incremental)


def test_independent_alternatives_and_all_sufficient_support_withdrawn():
    compiler = branch([tracking('accepted', 'accept'), tracking('in_transit', 'transit')])
    key = 'CARRIER_POSSESSION_CONFIRMED|P-X'
    units = list(compiler.units)
    original = compiler.project(compiler.original)['facts'][key]
    assert original['sufficient_sets_exact']
    assert len(original['minimal_sufficient_sets']) == 2
    assert all(len(path) == 1 for path in original['minimal_sufficient_sets'])
    for unit in units: assert check(compiler, [unit])['facts'][key]['state'] == 'SUPPORTED'
    assert check(compiler, units)['facts'][key]['state'] == 'UNKNOWN'


def test_duplicate_references_are_one_original_and_not_independent_confirmation():
    first = tracking('delivered', 'one-original')
    second = copy.deepcopy(first)
    second['evidence_id'] = str(uuid4())
    second['records'][0]['record_id'] = 'duplicate-copy'
    compiler = branch([first, second])
    assert len(compiler.units) == 1  # Same carrier scope/parcel/event ID.
    fact = compiler.project(compiler.original)['facts']['DELIVERY_RECORDED|P-X']
    assert len(fact['minimal_sufficient_sets']) == 1
    assert len(fact['minimal_sufficient_sets'][0]) == 1
    assert check(compiler, list(compiler.units))['facts'][fact['id']]['state'] == 'UNKNOWN'
    assert len(next(iter(compiler.units.values()))['record_ids']) == 2


def test_and_mapping_dependency_and_no_delivery_contents_inference():
    evidence = [observation('get_order_lines', 'line', {'sku': 'A', 'product': 'headphones', 'quantity': 1}, 'retailer', 'retail:northstar'),
                observation('get_packing_manifest', 'manifest', {'parcel_id': 'P-X', 'items': [{'sku': 'A', 'quantity': 1}], 'warehouse_status': 'packed'}, 'warehouse', 'warehouse:atlas'), tracking('delivered')]
    compiler = branch(evidence)
    projection = compiler.project(compiler.original)
    key = 'ITEM_DELIVERY_RECORDED|ORDER-X:A@P-X'
    fact = projection['facts'][key]
    assert fact['state'] == 'SUPPORTED'
    assert len(fact['minimal_sufficient_sets']) == 1
    assert len(fact['minimal_sufficient_sets'][0]) == 3
    assert len(fact['premises']) == 3
    for unit in fact['minimal_sufficient_sets'][0]: assert check(compiler, [unit])['facts'][key]['state'] == 'UNKNOWN'
    graph = compiler.proof_graph(projection)
    assert any(n.get('operator') == 'AND' and len(n['evidence']) == 3 for n in graph['nodes'])
    assert any(n.get('operator') == 'OR' for n in graph['nodes'])
    assert 'actual contents' in fact['limitations'][0]


def test_minimal_certificates_match_exhaustive_subset_reevaluation_in_bounded_demo():
    compiler = branch([
        observation('get_order_lines', 'line', {'sku': 'A', 'product': 'headphones', 'quantity': 1}, 'retailer', 'retail:northstar'),
        observation('get_packing_manifest', 'manifest', {'parcel_id': 'P-X', 'items': [{'sku': 'A', 'quantity': 1}], 'warehouse_status': 'packed'}, 'warehouse', 'warehouse:atlas'),
        tracking('accepted'), tracking('in_transit'), tracking('delivered'),
    ])
    baseline = compiler.project(compiler.original)
    units = set(compiler.units)
    for count in range(len(units) + 1):
        for retained in itertools.combinations(units, count):
            retained = set(retained)
            actual = compiler.project(compiler.full(units - retained))
            for key in baseline['supported']:
                paths = baseline['facts'][key]['minimal_sufficient_sets']
                assert any(set(path) <= retained for path in paths) == (actual['facts'][key]['state'] == 'SUPPORTED')
                for path in paths:
                    assert not any(set(other) < set(path) for other in paths)


def test_complaint_can_be_withdrawn_without_withdrawing_original_retailer_record():
    compiler = branch([observation('get_order_details', 'order', {'delivery_disputed': True}, 'retailer', 'retail:northstar')], objective='Missing headphones')
    key = 'CONTENTS_DISPUTED|ORDER-X'
    assert len(compiler.project(compiler.original)['facts'][key]['minimal_sufficient_sets']) == 2
    assert check(compiler, [compiler.complaint_id])['facts'][key]['state'] == 'SUPPORTED'
    assert check(compiler, list(compiler.units))['facts'][key]['state'] == 'UNKNOWN'


def test_proof_bound_never_silently_claims_an_exact_empty_set_list(monkeypatch):
    monkeypatch.setattr('app.evidence.sandbox.PATH_LIMIT', 1)
    compiler = branch([
        observation('get_order_lines', 'line', {'sku': 'A', 'quantity': 1}, 'retailer', 'retail:northstar'),
        observation('get_order_lines', 'line', {'sku': 'A', 'quantity': 1}, 'retailer', 'retail:northstar'),
        observation('get_packing_manifest', 'manifest', {'parcel_id': 'P-X', 'items': [{'sku': 'A', 'quantity': 1}], 'warehouse_status': 'packed'}, 'warehouse', 'warehouse:atlas'),
    ])
    fact = compiler.project(compiler.original)['facts']['ITEM_PACKING_RECORDED|ORDER-X:A@P-X']
    assert fact['state'] == 'SUPPORTED'
    assert fact['minimal_sufficient_sets'] == []
    assert not fact['sufficient_sets_exact']
    assert 'limit exceeded' in fact['sufficient_sets_limitation']


def test_split_requires_two_distinct_mappings_and_duplicate_alias_is_not_a_second_parcel():
    one = observation('get_parcel_mapping', 'parcel', {'parcel_id': 'P1'}, 'warehouse', 'warehouse:atlas')
    alias = copy.deepcopy(one) | {'evidence_id': str(uuid4())}
    two = observation('get_parcel_mapping', 'parcel', {'parcel_id': 'P2'}, 'warehouse', 'warehouse:atlas')
    compiler = branch([one, alias, two])
    fact = compiler.project(compiler.original)['facts']['SPLIT_SHIPMENT|ORDER-X']
    assert len(fact['minimal_sufficient_sets']) == 1
    assert len(fact['minimal_sufficient_sets'][0]) == 2
    assert check(compiler, [next(u for u, r in compiler.units.items() if r['data']['parcel_id'] == 'P2')])['facts'][fact['id']]['state'] == 'UNKNOWN'


@pytest.mark.parametrize('events', [('accepted', 'acceptance_denied', 'in_transit'), ('delivered', 'delivery_retracted', 'label_created'), ('label_created', 'delivered', 'delivered')])
def test_every_subset_incremental_equals_full_for_conflicts_and_overlapping_support(events):
    compiler = branch([tracking(event, str(index)) for index, event in enumerate(events)])
    for count in range(len(compiler.units) + 1):
        for withdrawn in itertools.combinations(compiler.units, count): check(compiler, withdrawn)


def test_supersession_reactivates_original_and_restoration_matches_full():
    old = tracking('delivered', 'old')
    new = tracking('delivery_retracted', 'new')
    new['records'][0]['data']['supersedes_record_id'] = 'old'
    compiler = branch([old, new])
    unit = next(u for u, r in compiler.units.items() if r['data']['event'] == 'delivery_retracted')
    assert check(compiler, [unit])['facts']['DELIVERY_RECORDED|P-X']['state'] == 'SUPPORTED'
    assert check(compiler, [])['facts']['DELIVERY_RECORDED|P-X']['state'] == 'CONTRADICTED'


def test_incremental_reuses_independent_components_and_changed_component_only():
    compiler = branch([tracking('delivered'), observation('get_order_lines', 'line', {'sku': 'A', 'quantity': 1}, 'retailer', 'retail:northstar')])
    compiler.incremental(set())
    event = next(u for u, r in compiler.units.items() if r['kind'] == 'event')
    _, metrics = compiler.incremental({event})
    assert len(metrics['components_recomputed']) == 1
    assert len(metrics['components_reused']) == 1
    _, unchanged = compiler.incremental({event})
    assert unchanged['components_recomputed'] == []


@pytest.fixture
def live(settings):
    settings.seed_synthetic_agents = True
    with TestClient(create_app(settings), client=('127.0.0.1', 50000)) as client:
        yield client


def completed(live, order='ORD-1042'):
    created = live.post('/api/autonomy/cases', json={'order_id': order, 'objective': 'Missing headphones; investigate packing and delivery', 'demonstration': True, 'max_steps': 40})
    assert created.status_code == 200, created.text
    result = live.post(f"/api/autonomy/cases/{created.json()['case_id']}/run")
    assert result.status_code == 200, result.text
    assert result.json()['status'] == 'completed', result.text
    return result.json()


def database_snapshot(live):
    with live.app.state.session_factory() as session:
        tables = live.app.state.session_factory.kw['bind'].dialect.get_table_names(session.connection())
        from sqlalchemy import text
        return {name: [list(row) for row in session.execute(text(f'SELECT * FROM "{name}" ORDER BY rowid'))] for name in tables}


def test_ord1042_read_only_demo_mapping_withdrawal_preserves_order_p1_and_p2_tracking(live):
    case = completed(live)
    path = f"/api/autonomy/cases/{case['case_id']}/sandbox"
    before = database_snapshot(live)
    source_before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in live.app.state.sources.repositories['warehouse'].path.parent.glob('*.sqlite3')}
    opened = live.get(path)
    assert opened.status_code == 200, opened.text
    original = opened.json()
    mapping = next(r for r in original['evidence'] if r['kind'] == 'manifest' and r['data']['parcel_id'].endswith('P2'))
    withdrawn = live.post(path, json={'snapshot_hash': original['snapshot_hash'], 'withdrawn_evidence': [mapping['id']]} )
    assert withdrawn.status_code == 200, withdrawn.text
    result = withdrawn.json()
    mapped = 'ITEM_PARCEL_MAPPED|ORD-1042:SKU-3@ORD-1042-P2'
    dependent = 'ITEM_PACKING_RECORDED|ORD-1042:SKU-3@ORD-1042-P2'
    assert result['original']['facts'][mapped]['state'] == 'SUPPORTED'
    assert result['sandbox']['facts'][mapped]['state'] == 'UNKNOWN'
    assert {mapped, dependent} <= set(result['impact']['conclusions_withdrawn'])
    assert result['sandbox']['facts']['ORDERED|ORD-1042:SKU-3']['state'] == 'SUPPORTED'
    assert result['sandbox']['facts']['DELIVERY_RECORDED|ORD-1042-P1']['state'] == 'SUPPORTED'
    tracking = [r for r in result['evidence'] if r['kind'] == 'event' and r['data']['parcel_id'].endswith('P2')]
    assert tracking and all(not r['withdrawn'] for r in tracking)
    assert result['sandbox']['facts']['CARRIER_POSSESSION_CONFIRMED|ORD-1042-P2']['state'] == 'UNKNOWN'
    assert result['sandbox']['status'] == 'EVIDENCE_REQUIRED'
    assert result['proposed_next_question']['tool'] == 'get_packing_manifest'
    assert result['proposed_next_question']['agent_name'] in {'STOCKWISE', 'PACKCHECK', 'DISPATCH'}
    assert result['evaluation']['matches_full_reevaluation']
    assert result['impact']['affected_nodes']
    assert result['impact']['affected_edges']
    # Original graph has no mutation annotations and stays byte-equivalent.
    assert result['original'] == original['original']
    restored = live.post(path, json={'withdrawn_evidence': [], 'previous_withdrawn_evidence': [mapping['id']]}).json()
    assert restored['sandbox']['facts'] == original['original']['facts']
    assert restored['impact']['conclusions_withdrawn'] == []
    assert restored['impact']['affected_nodes'] == []
    assert restored['impact']['affected_edges'] == []
    assert restored['sandbox']['status'] == 'completed'
    assert live.get(f"/api/autonomy/cases/{case['case_id']}").json() == case
    assert database_snapshot(live) == before
    assert {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in source_before} == source_before
    assert live.get('/api/autonomy/completed').json()['items'][0]['case_id'] == case['case_id']


def test_sandbox_input_gates_snapshot_and_untrusted_payloads(live):
    case = completed(live)
    path = f"/api/autonomy/cases/{case['case_id']}/sandbox"
    assert live.post(path, json={'withdrawn_evidence': ['outside-case']}).status_code == 422
    assert live.post(path, json={'snapshot_hash': '0' * 64}).status_code == 409
    assert live.post(path, json={'evidence': [{'fake': 'fact'}]}).status_code == 422
    assert live.post(path, json={'withdrawn_evidence': [1]}).status_code == 422
    active = live.post('/api/autonomy/cases', json={'order_id': 'ORD-1042', 'objective': 'Packing', 'demonstration': True}).json()
    assert live.get(f"/api/autonomy/cases/{active['case_id']}/sandbox").status_code == 409
    assert live.get('/api/autonomy/cases/nonexistent/sandbox').status_code == 404


def test_sandbox_discovery_honours_current_permission_and_availability(live):
    case = completed(live)
    path = f"/api/autonomy/cases/{case['case_id']}/sandbox"
    original = live.get(path).json()
    unit = next(r['id'] for r in original['evidence'] if r['kind'] == 'manifest' and r['data']['parcel_id'].endswith('P2'))
    with live.app.state.session_factory() as session:
        for agent in session.scalars(select(Agent)):
            if 'get_packing_manifest' in live.app.state.sources.available_tools(agent): agent.availability.status = 'offline'
        session.commit()
    result = live.post(path, json={'withdrawn_evidence': [unit]})
    assert result.status_code == 200, result.text
    assert result.json()['proposed_next_question'] is None
    assert any('unavailable' in c['reasons'] for c in result.json()['blocked_candidates'])


@pytest.mark.parametrize('order', ['ORD-1045', 'ORD-1047', 'ORD-1051', 'ORD-1053'])
def test_other_completed_cases_and_each_record_removal_match_full(live, order):
    case = completed(live, order)
    compiler = SandboxBranch(case)
    for unit in compiler.units: check(compiler, [unit])
    check(compiler, list(compiler.units))
    assert json.dumps(case, sort_keys=True) == json.dumps(live.app.state.runtime.load(case['case_id']), sort_keys=True)
