"""Independent commands: python -m app.simulations.cli SCENARIO."""
import argparse
import asyncio
import json
from pathlib import Path

from app.simulations.lab import SCENARIOS, SimulationLab


async def run(args):
    lab=SimulationLab(args.root)
    try:
        fixture=lab.create(args.scenario)
        while not fixture.done(): await fixture.unit()
        result=fixture.public()
        rendered=json.dumps(result,indent=2)
        if args.output:
            args.output.parent.mkdir(parents=True,exist_ok=True)
            args.output.write_text(rendered,encoding='utf-8')
        print(json.dumps({'run_id':result['run_id'],'scenario':result['scenario'],'isolated':result['isolated'],'status':result['status'],
                          'observed_result':result['observed_result'],'before':result['before'],'after':result['after'],'limitations':result['definition']['limitations']},indent=2))
        return 0 if result['defense_observed'] else 2
    finally: await lab.close()


def main():
    parser=argparse.ArgumentParser(description='TRACE isolated Dumroo PS2 defensive simulations')
    parser.add_argument('scenario',choices=SCENARIOS)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]/'data'/'simulation-cli')
    parser.add_argument('--output',type=Path)
    raise SystemExit(asyncio.run(run(parser.parse_args())))


if __name__=='__main__': main()
