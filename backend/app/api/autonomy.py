from fastapi import APIRouter, Request

from app.api.registry import Authority
from app.orchestration.runtime import CaseRequest
from app.api.execution import single_step

router = APIRouter()


@router.get('/autonomy/rules')
def rules():
    from app.evidence.rules import RULES
    return {'items':[r.model_dump(mode='json') for r in RULES]}


@router.get('/autonomy/cases/{case_id}/graph')
def evidence_graph(case_id: str,request: Request):
    return request.app.state.runtime.load(case_id).get('planning',{}).get('graph',{'nodes':[],'edges':[]})


@router.get('/autonomy/orders')
def orders(request: Request):
    return {'items': request.app.state.sources.orders()}


@router.get('/autonomy/orders/{order_id}/records')
def records(order_id: str, request: Request):
    return {'items': request.app.state.sources.inventory(order_id)}


@router.get('/autonomy/models')
async def models(request: Request):
    return await request.app.state.models.status()


@router.post('/autonomy/cases')
def create(body: CaseRequest, request: Request, authority: Authority):
    return request.app.state.runtime.create(body)


@router.get('/autonomy/cases/{case_id}')
def read(case_id: str, request: Request):
    return request.app.state.runtime.load(case_id)


@router.post('/autonomy/cases/{case_id}/step')
async def step(case_id: str, request: Request, authority: Authority):
    return await single_step(request.app.state.runtime,case_id)


@router.post('/autonomy/cases/{case_id}/cancel')
def cancel(case_id: str, request: Request, authority: Authority):
    runtime = request.app.state.runtime
    return runtime.cancel(case_id)


@router.post('/autonomy/cases/{case_id}/run')
async def run(case_id: str, request: Request, authority: Authority):
    runtime=request.app.state.runtime
    if runtime.load(case_id)['status']=='active': runtime.control.change(case_id,'running')
    result=await runtime.run(case_id)
    if result['status']!='active' and not result['cancellation_state']: runtime.control.change(case_id,'completed')
    return result
