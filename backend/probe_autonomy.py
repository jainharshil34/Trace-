"""Opt-in real inference probe; writes no operational records."""
import asyncio
import json

from app.core.config import Settings
from app.orchestration.runtime import Proposal
from app.services.model_manager import ModelManager


async def main():
    manager = ModelManager(Settings())
    try:
        print(json.dumps(await manager.status()))
        proposal = await manager.generate(Proposal, 'You are ORDERLY, a retailer order investigator. You have no order identifier or source records. Choose the appropriate next action; do not fabricate facts.', {'objective': 'Investigate a missing item', 'evidence': []}, 'LIGHT')
        print(json.dumps({'decision': proposal.model_dump(), 'latency_ms': manager.latency_ms}))
    finally:
        await manager.close()


if __name__ == '__main__':
    asyncio.run(main())
