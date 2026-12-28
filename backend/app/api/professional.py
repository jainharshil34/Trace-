from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.api.registry import Authority, Db
from app.evidence.rules import FactKind, LogicalState
from app.trust.dashboard import dashboard

router=APIRouter()


class Claim(BaseModel):
    model_config=ConfigDict(extra='forbid')
    kind: FactKind
    subject: str=Field(min_length=1,max_length=200)
    state: LogicalState


class Assessment(BaseModel):
    model_config=ConfigDict(extra='forbid')
    request_id: UUID
    agent_id: UUID
    capability: str=Field(min_length=1,max_length=80)
    kind: Literal['fact_claim','inability','review']='fact_claim'
    case_id: UUID | None=None
    evidence_ids: list[UUID]=Field(default_factory=list,max_length=50)
    claim: Claim | None=None
    summary: str=Field(default='',max_length=2000)

    @model_validator(mode='after')
    def bound_case(self):
        if self.kind!='review' and self.case_id is None: raise ValueError('Accepted professional work requires a case.')
        return self


@router.get('/professional/dashboard')
def trust_dashboard(session: Db): return dashboard(session)


@router.get('/professional/agents/{agent_id}/memory')
def memory(agent_id: UUID,request: Request,limit: int=Query(default=40,ge=1,le=100),offset: int=Query(default=0,ge=0),category: Literal['demonstrated_capability','collaboration_outcome','source_limitation','unresolved_responsibility','verified_experience'] | None=None):
    return request.app.state.professional.memory(str(agent_id),limit,offset=offset,category=category)


@router.post('/professional/assessments')
def assess(body: Assessment,request: Request,authority: Authority): return request.app.state.professional.assess(body)
