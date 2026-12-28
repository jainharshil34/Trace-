import asyncio
import json

from fastapi import APIRouter, Header, Request
from fastapi.responses import StreamingResponse

from app.api.registry import Authority
from app.core.errors import PolicyError
from app.orchestration.control import manual_step

router=APIRouter()


def stream_events(request,control,key,after,terminal):
    async def events():
        cursor=after
        idle=0
        while not await request.is_disconnected():
            rows=await asyncio.to_thread(control.events,key,cursor)
            for row in rows:
                cursor=row['id']
                yield f"id: {cursor}\nevent: trace\ndata: {json.dumps(row)}\n\n"
            if not rows and terminal() and not control.state(key)['worker_active']:
                yield f"event: done\ndata: {json.dumps(control.state(key))}\n\n"
                return
            idle+=1
            if idle%30==0: yield ': heartbeat\n\n'
            await asyncio.sleep(.15)
    return StreamingResponse(events(),media_type='text/event-stream',headers={'Cache-Control':'no-cache','X-Accel-Buffering':'no'})


@router.get('/autonomy/cases/{case_id}/events')
def events(case_id: str,request: Request,after: int=0,last_event_id: str | None=Header(default=None)):
    runtime=request.app.state.runtime
    runtime.load(case_id)
    try: cursor=max(0,int(last_event_id or after))
    except ValueError: raise PolicyError('event_cursor','Invalid event cursor.',422) from None
    return stream_events(request,runtime.control,case_id,cursor,lambda:runtime.load(case_id)['status']!='active')


@router.get('/autonomy/cases/{case_id}/execution')
def execution(case_id: str,request: Request):
    request.app.state.runtime.load(case_id)
    return request.app.state.runtime.control.state(case_id)


@router.post('/autonomy/cases/{case_id}/start')
@router.post('/autonomy/cases/{case_id}/resume')
async def start(case_id: str,request: Request,authority: Authority):
    runtime=request.app.state.runtime
    if runtime.load(case_id)['status']!='active': raise PolicyError('execution_terminal','Only an active investigation can start or resume.',409)
    return await runtime.control.launch(case_id,lambda:runtime.step(case_id),lambda:runtime.load(case_id)['status']!='active')


@router.post('/autonomy/cases/{case_id}/pause')
def pause(case_id: str,request: Request,authority: Authority):
    runtime=request.app.state.runtime
    if runtime.load(case_id)['status']!='active': raise PolicyError('execution_terminal','Investigation is no longer active.',409)
    return runtime.control.change(case_id,'paused',message='Pause requested. The next cooperative boundary will stop execution.')


async def single_step(runtime,case_id):
    if runtime.control.state(case_id)['worker_active']: raise PolicyError('worker_active','Pause and wait for the current boundary before stepping.',409)
    token=manual_step.set(True)
    try: result=await runtime.step(case_id)
    finally: manual_step.reset(token)
    if not result['cancellation_state']: runtime.control.change(case_id,'paused' if result['status']=='active' else 'completed')
    return result
