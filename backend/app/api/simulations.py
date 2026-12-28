from typing import Literal

from fastapi import APIRouter, Header, Request
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select

from app.api.execution import stream_events
from app.api.registry import Authority
from app.core.errors import PolicyError
from app.database.models import SimulationRun
from app.simulations.lab import SCENARIOS

router=APIRouter()


class RunRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    scenario: Literal['impersonation','fake-reviews','bad-work']


@router.get('/simulation-lab')
def catalogue(request: Request):
    with request.app.state.session_factory() as session:
        runs=session.scalars(select(SimulationRun).order_by(SimulationRun.created_at.desc()).limit(100)).all()
        return {'scenarios':[{'id':key,**value} for key,value in SCENARIOS.items()],'runs':[{'id':r.id,'scenario':r.scenario,'status':r.status,'created_at':r.created_at.isoformat()} for r in runs]}


@router.post('/simulation-lab/runs')
def create(body: RunRequest,request: Request,authority: Authority):
    return request.app.state.simulations.create(body.scenario).public()


@router.get('/simulation-lab/runs/{identifier}')
def read(identifier: str,request: Request):
    lab=request.app.state.simulations;fixture=lab.get(identifier)
    return fixture.public()


@router.post('/simulation-lab/runs/{identifier}/{action}')
async def control(identifier: str,action: Literal['start','pause','resume','step','cancel','reset'],request: Request,authority: Authority):
    lab=request.app.state.simulations;fixture=lab.get(identifier)
    if action in {'start','resume'}: await fixture.start()
    elif action=='pause':
        if fixture.done(): raise PolicyError('simulation_terminal','The simulation has completed.',409)
        fixture.control.change(fixture.case_id,'paused')
    elif action=='step': await fixture.step()
    elif action=='cancel': fixture.cancel()
    else:
        if not fixture.done() and fixture.control.state(fixture.case_id)['status']!='cancelled': fixture.cancel()
        lab.record(fixture)
        return lab.create(fixture.load()['scenario']).public()
    lab.record(fixture)
    return fixture.public()


@router.get('/simulation-lab/runs/{identifier}/events')
def events(identifier: str,request: Request,after: int=0,last_event_id: str | None=Header(default=None)):
    fixture=request.app.state.simulations.get(identifier)
    try: cursor=max(0,int(last_event_id or after))
    except ValueError: raise PolicyError('event_cursor','Invalid event cursor.',422) from None
    return stream_events(request,fixture.control,fixture.case_id,cursor,lambda:fixture.done() or fixture.runtime.load(fixture.case_id)['cancellation_state'] or fixture.control.state(fixture.case_id)['status']=='failed')
