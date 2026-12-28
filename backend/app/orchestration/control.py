"""Durable execution events, cooperative control and database commit fences."""
import asyncio
import copy
from contextlib import contextmanager
from contextvars import ContextVar

from sqlalchemy import event, literal_column, select

from app.core.errors import PolicyError
from app.database.models import AgentTask, AuditEvent, Investigation, utc_now

manual_step = ContextVar('trace_manual_step', default=False)


class ExecutionPaused(Exception):
    pass


def latest(session, key, kind):
    return session.scalar(select(AuditEvent).where(AuditEvent.criterion == key, AuditEvent.event_type == kind).order_by(literal_column('audit_events.rowid').desc()))


def ensure_live(session, key):
    control = latest(session, key, 'execution.control')
    state = latest(session, key, 'autonomy.state')
    if (control and control.details['status'] == 'cancelled') or (state and state.details.get('cancellation_state')):
        raise PolicyError('execution_cancelled', 'Cancellation won the commit boundary; the late result was discarded.', 409)


def install_guard(factory):
    @event.listens_for(factory, 'before_commit')
    def guard(session):
        key = session.info.get('trace_case_id')
        if key and not session.info.get('trace_cancel_settlement'):
            ensure_live(session, key)


@contextmanager
def write_session(factory, case_id=None, cancellation=False):
    engine = factory.kw['bind'].execution_options(trace_immediate=True)
    with factory(bind=engine) as session:
        session.info.update(trace_case_id=case_id, trace_cancel_settlement=cancellation)
        if case_id and not cancellation: ensure_live(session, case_id)
        yield session


class ExecutionControl:
    def __init__(self, factory):
        self.factory = factory
        self.jobs = {}
        self.locks = {}
        self.phase_hook = None
        install_guard(factory)

    def lock(self, key):
        return self.locks.setdefault(key, asyncio.Lock())

    @staticmethod
    def append(session, key, kind, message, data=None):
        session.add(AuditEvent(event_type='execution.event', criterion=key, details={'kind': kind, 'message': message, 'data': data or {}, 'at': utc_now().isoformat()}))

    def emit(self, key, kind, message, data=None):
        with write_session(self.factory, cancellation=True) as session:
            self.append(session, key, kind, message, data)
            session.commit()

    def state(self, key):
        with self.factory() as session:
            row = latest(session, key, 'execution.control')
            result = copy.deepcopy(row.details) if row else {'status': 'idle', 'phase': 'ready'}
        return result | {'worker_active': key in self.jobs and not self.jobs[key].done(), 'pause_policy': 'Pause at a cooperative boundary. In-flight read-only computation may finish; cancellation fences every result commit.'}

    def change(self, key, status, phase=None, message=None):
        with write_session(self.factory, cancellation=True) as session:
            previous = latest(session, key, 'execution.control')
            current = copy.deepcopy(previous.details) if previous else {'status': 'idle', 'phase': 'ready'}
            if current['status'] == 'cancelled' and status != 'cancelled':
                raise PolicyError('execution_cancelled', 'A cancelled execution cannot be resumed.', 409)
            current.update(status=status, phase=phase or current['phase'])
            session.add(AuditEvent(event_type='execution.control', criterion=key, details=current))
            self.append(session, key, status, message or f'Execution {status}.', {'phase': current['phase']})
            session.commit()
        return self.state(key)

    async def checkpoint(self, key, phase):
        with self.factory() as session: ensure_live(session, key)
        if self.state(key)['status'] == 'paused' and not manual_step.get(): raise ExecutionPaused()
        with write_session(self.factory,key) as session:
            old=latest(session,key,'execution.control')
            current=copy.deepcopy(old.details) if old else {'status':'idle'}
            current['phase']=phase
            session.add(AuditEvent(event_type='execution.control',criterion=key,details=current))
            self.append(session,key,'phase',f'{phase.capitalize()} started.',{'phase':phase})
            session.commit()
        if self.phase_hook: await self.phase_hook(key, phase)
        await asyncio.sleep(0)
        with self.factory() as session: ensure_live(session, key)
        if self.state(key)['status'] == 'paused' and not manual_step.get(): raise ExecutionPaused()

    async def launch(self, key, unit, done):
        self.change(key, 'running')
        if key in self.jobs and not self.jobs[key].done(): return self.state(key)

        async def drive():
            try:
                while not done():
                    if self.state(key)['status'] == 'paused': return
                    with self.factory() as session: ensure_live(session, key)
                    await unit()
                    await asyncio.sleep(0)
                if self.state(key)['status'] != 'cancelled': self.change(key, 'completed', 'finished')
            except ExecutionPaused:
                pass
            except PolicyError as error:
                if error.code == 'execution_cancelled': self.emit(key, 'discarded', error.criterion)
                else:
                    self.emit(key, 'error', error.criterion, {'code': error.code})
                    self.change(key, 'failed')
            except Exception as error:  # noqa: BLE001 - worker boundary records failure without claiming success
                self.emit(key, 'error', 'Execution failed; inspect the recorded error type.', {'type': type(error).__name__})
                if self.state(key)['status'] != 'cancelled': self.change(key, 'failed')
        self.jobs[key] = asyncio.create_task(drive())
        return self.state(key)

    def cancel(self, key):
        with write_session(self.factory, cancellation=True) as session:
            row = latest(session, key, 'autonomy.state')
            if row is None: raise PolicyError('case_missing', 'Investigation not found.', 404)
            state = copy.deepcopy(row.details)
            if state['status'] == 'completed' or session.scalar(select(AuditEvent).where(AuditEvent.event_type=='simulation.state', AuditEvent.details['case_id'].as_string()==key, AuditEvent.details['status'].as_string()=='completed')): raise PolicyError('execution_terminal', 'Publication already committed; completed investigations cannot be cancelled.', 409)
            if state['cancellation_state']: return state
            state.update(cancellation_state=True, status='cancelled')
            session.add(AuditEvent(event_type='autonomy.state', criterion=key, details=state))
            session.add(AuditEvent(event_type='execution.control', criterion=key, details={'status': 'cancelled', 'phase': 'cancelled'}))
            session.get(Investigation, key).status = 'cancelled'
            for task in session.scalars(select(AgentTask).where(AgentTask.investigation_id == key, AgentTask.status.in_(['pending', 'active']))): task.status = 'cancelled'
            self.append(session, key, 'cancelled', 'Human cancellation committed. Outstanding results cannot publish or earn competence credit.')
            session.commit()
        return state

    def events(self, key, after=0):
        with self.factory() as session:
            rows = session.execute(select(literal_column('audit_events.rowid'), AuditEvent).where(AuditEvent.event_type == 'execution.event', AuditEvent.criterion == key, literal_column('audit_events.rowid') > after).order_by(literal_column('audit_events.rowid')).limit(200)).all()
            return [{'id': number, **row.details} for number, row in rows]

    async def close(self):
        for key, job in self.jobs.items():
            if not job.done():
                try: self.cancel(key)
                except PolicyError: pass
        pending = [job for job in self.jobs.values() if not job.done()]
        if pending:
            _, running=await asyncio.wait(pending,timeout=2)
            for job in running: job.cancel()
            await asyncio.gather(*pending,return_exceptions=True)
