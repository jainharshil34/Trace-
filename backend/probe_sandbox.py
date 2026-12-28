"""Exercise the live, read-only ORD-1042 mapping withdrawal and restoration."""
import json
from pathlib import Path

import httpx


def main():
    with httpx.Client(base_url='http://127.0.0.1:8000/api', trust_env=False, timeout=60) as client:
        def get(path):
            result = client.get(path)
            result.raise_for_status()
            return result.json()

        cases = get('/autonomy/completed?limit=100')['items']
        case = next(c for c in cases if c['order_id'] == 'ORD-1042')
        case_path = f"/autonomy/cases/{case['case_id']}"
        original_case = get(case_path)
        trust = get('/professional/dashboard')
        original = get(f'{case_path}/sandbox')
        mapping = next(e for e in original['evidence'] if e['kind'] == 'manifest' and any(i.get('sku') == 'SKU-3' for i in e['data'].get('items', [])))

        def compare(withdrawn, previous):
            result = client.post(f'{case_path}/sandbox', json={'snapshot_hash': original['snapshot_hash'], 'withdrawn_evidence': withdrawn, 'previous_withdrawn_evidence': previous})
            result.raise_for_status()
            return result.json()

        sandbox = compare([mapping['id']], [])
        restored = compare([], [mapping['id']])
        target = 'ITEM_PARCEL_MAPPED|ORD-1042:SKU-3@ORD-1042-P2'
        assert original['original']['facts'][target]['state'] == 'SUPPORTED'
        assert sandbox['sandbox']['facts'][target]['state'] == 'UNKNOWN'
        assert sandbox['sandbox']['facts']['ORDERED|ORD-1042:SKU-3']['state'] == 'SUPPORTED'
        assert sandbox['sandbox']['facts']['DELIVERY_RECORDED|ORD-1042-P1']['state'] == 'SUPPORTED'
        assert all(not e['withdrawn'] for e in sandbox['evidence'] if e['kind'] == 'event' and e['data']['parcel_id'] == 'ORD-1042-P2')
        assert sandbox['proposed_next_question']['tool'] == 'get_packing_manifest'
        assert restored['sandbox']['facts'] == original['original']['facts']
        assert restored['impact']['affected_nodes'] == []
        assert get(case_path) == original_case
        after = get('/professional/dashboard')
        assert all(trust[key] == after[key] for key in ('capabilities', 'history', 'relationships'))
        artifact = Path(__file__).resolve().parent.parent / '.tooling' / 'sandbox-demo.json'
        artifact.parent.mkdir(exist_ok=True)
        artifact.write_text(json.dumps({'original': original, 'withdrawal': sandbox, 'restored': restored}, indent=2), encoding='utf-8')
        print(json.dumps({'case_id': case['case_id'], 'order_id': case['order_id'], 'original_demonstration': original_case['demonstration'],
                          'conclusions_preserved': len(sandbox['impact']['conclusions_preserved']), 'conclusions_withdrawn': len(sandbox['impact']['conclusions_withdrawn']),
                          'new_unknowns': len(sandbox['impact']['new_unknowns']), 'proposed_collaborator': sandbox['proposed_next_question']['agent_name'],
                          'tool': sandbox['proposed_next_question']['tool'], 'revised_status': sandbox['sandbox']['status'],
                          'full_reevaluation_matches': sandbox['evaluation']['matches_full_reevaluation'], 'original_and_reputation_unchanged': True,
                          'restored': True, 'artifact': str(artifact)}, indent=2))


if __name__ == '__main__':
    main()
