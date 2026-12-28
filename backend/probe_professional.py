"""Read-only live professional snapshot and restart comparison."""
import argparse
import json
from pathlib import Path

import httpx


def snapshot():
    with httpx.Client(base_url='http://127.0.0.1:8000',trust_env=False,timeout=15) as client:
        response=client.get('/api/professional/dashboard');response.raise_for_status()
        data=response.json()
        memory={}
        for identifier in sorted({c['agent_id'] for c in data['capabilities']}):
            response=client.get(f'/api/professional/agents/{identifier}/memory');response.raise_for_status()
            memory[identifier]=response.json()
        return {'capabilities':[{'agent_id':c['agent_id'],'capability':c['capability'],'reliability':c['reliability'],'competence':c['competence'],'experience':c['experience']} for c in data['capabilities']],'history':data['history'],'relationships':data['relationships'],'source_reliability_indicators':data['source_reliability_indicators'],'evidence_volume':data['evidence_volume'],'memory':memory}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--snapshot',type=Path)
    parser.add_argument('--compare',type=Path)
    args=parser.parse_args()
    current=snapshot()
    if args.snapshot:
        args.snapshot.parent.mkdir(parents=True,exist_ok=True)
        args.snapshot.write_text(json.dumps(current,indent=2),encoding='utf-8')
    if args.compare:
        previous=json.loads(args.compare.read_text(encoding='utf-8'))
        if previous!=current:
            print(json.dumps({'restart_persistence':'changed','changed_sections':[key for key in current if previous.get(key)!=current[key]]}))
            raise SystemExit(1)
    print(json.dumps({'restart_persistence':'identical' if args.compare else 'captured','verified_outcomes':current['evidence_volume'],'capability_rows':len(current['capabilities']),'relationships':len(current['relationships']),'memory_records':sum(len(m['items']) for m in current['memory'].values())}))


if __name__=='__main__': main()
