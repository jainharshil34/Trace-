"""Isolated end-to-end real inference runner; outputs reviewable evidence ledger."""
import argparse
import json
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--demo', action='store_true')
    parser.add_argument('--order', default='ORD-1042')
    parser.add_argument('--complaint', default='Missing headphones: I received keyboard and mouse only.')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='trace-operational-') as directory:
        settings = Settings(database_path=Path(directory)/'trace.db', seed_synthetic_agents=True, inference_timeout=120, _env_file=None)
        with TestClient(create_app(settings), client=('127.0.0.1',50000)) as client:
            state = client.post('/api/autonomy/cases', json={'order_id':args.order, 'objective':args.complaint, 'mode':'LIGHT', 'demonstration':args.demo, 'max_steps':32}).json()
            while state['status'] == 'active':
                response = client.post(f"/api/autonomy/cases/{state['case_id']}/step")
                response.raise_for_status()
                state = response.json()
                decision = state['decisions'][-1]
                print(json.dumps({k:decision[k] for k in ('action','tool','target','source','explanation')}, ensure_ascii=True), flush=True)
            print(json.dumps({'status':state['status'], 'completed_tools':state['completed_tools'], 'conclusion':state.get('conclusion')}, indent=2), flush=True)
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(json.dumps(state, indent=2), encoding='utf-8')
            if state['status'] != 'completed': raise SystemExit(1)


if __name__ == '__main__': main()
