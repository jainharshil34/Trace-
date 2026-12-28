"""Sandbox endpoints are calculations only; no source or workspace writes."""
from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.core.errors import PolicyError
from app.database.models import Investigation
from app.evidence.sandbox import SandboxBranch

router = APIRouter()


class SandboxRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    withdrawn_evidence: list[str] = Field(default_factory=list, max_length=1000)
    previous_withdrawn_evidence: list[str] = Field(default_factory=list, max_length=1000)
    snapshot_hash: str | None = Field(default=None, pattern=r'^[a-f0-9]{64}$')


@router.get('/autonomy/completed')
def completed(request: Request, offset: int = Query(default=0, ge=0), limit: int = Query(default=50, ge=1, le=100)):
    runtime = request.app.state.runtime
    with runtime.factory() as session:
        rows = list(session.scalars(select(Investigation).where(Investigation.status == 'completed').order_by(Investigation.created_at.desc(), Investigation.id).offset(offset).limit(limit + 1)))
        items = []
        for row in rows[:limit]:
            state = runtime.load(row.id)
            if state.get('order_id'):
                items.append({'case_id': row.id, 'order_id': state['order_id'], 'objective': row.objective, 'status': row.status})
    return {'items': items, 'next_offset': offset + limit if len(rows) > limit else None}


def evaluate(request, case_id, body):
    runtime = request.app.state.runtime
    branch = SandboxBranch(runtime.load(case_id))
    if body.snapshot_hash and branch.snapshot != body.snapshot_hash:
        raise PolicyError('sandbox_snapshot_changed', 'The original snapshot changed; reopen the investigation before comparing.', 409)
    return branch.compare(body.withdrawn_evidence, body.previous_withdrawn_evidence, runtime.factory, request.app.state.sources)


@router.get('/autonomy/cases/{case_id}/sandbox')
def open_sandbox(case_id: str, request: Request):
    return evaluate(request, case_id, SandboxRequest())


@router.post('/autonomy/cases/{case_id}/sandbox')
def counterfactual(case_id: str, body: SandboxRequest, request: Request):
    return evaluate(request, case_id, body)
