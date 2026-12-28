import hashlib
from threading import RLock

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents.registry import require_permission
from app.core.errors import PolicyError
from app.database.models import Agent, AgentMessage, AgentTask, AuditEvent
from app.identity.keys import canonical_bytes, verify_envelope
from app.schemas.registry import MessageReceipt, SignedInboxRequest, SignedMessage


class MessageBroker:
    def __init__(self):
        self._lock = RLock()
        self._inbox_reads: dict[tuple[str, str], list[dict]] = {}

    def dispatch(self, session: Session, packet: SignedMessage, *, investigation_id=None) -> MessageReceipt:
        with self._lock:
            envelope = packet.envelope
            sender, identity = verify_envelope(session, envelope, packet.signature)
            recipient = session.get(Agent, str(envelope.recipient_id))
            if recipient is None or recipient.status == "disabled" or recipient.id == sender.id:
                raise PolicyError("recipient_binding", "Recipient must be a different registered active agent.", 404)
            require_permission(sender, "message.send", envelope.scope)
            require_permission(sender, envelope.action, envelope.scope)
            require_permission(recipient, "message.receive", envelope.scope)
            digest = hashlib.sha256(canonical_bytes(envelope)).hexdigest()
            previous = session.get(AgentMessage, str(envelope.message_id))
            if previous:
                if previous.digest != digest or previous.sender_id != sender.id or previous.identity_id != identity.id:
                    raise PolicyError("message_id_conflict", "A message identifier cannot be reused for a different authenticated envelope.", 409)
                return MessageReceipt(message_id=previous.id, task_id=previous.task_id, duplicate=True, criterion="Identical authenticated message already committed; no second inbox delivery.")
            task = session.get(AgentTask, str(envelope.task_id))
            if envelope.action == "collaboration.request":
                if task is not None:
                    raise PolicyError("task_id_conflict", "New collaboration requests require a unique task identifier.", 409)
                if envelope.scope not in recipient.operational_scope:
                    raise PolicyError("recipient_scope", "The requested task scope must be owned by the selected recipient.")
                availability = recipient.availability
                occupied = session.scalar(select(func.count()).select_from(AgentTask).where(AgentTask.assignee_id == recipient.id, AgentTask.status.in_(["pending", "active"]))) or 0
                if availability is None or availability.status != "available" or occupied >= availability.max_concurrent_tasks:
                    raise PolicyError("recipient_unavailable", "Recipient availability and concurrent-task capacity do not permit a new request.", 409)
                task = AgentTask(id=str(envelope.task_id), requester_id=sender.id, assignee_id=recipient.id, scope=envelope.scope, objective=envelope.content.summary, status="pending",investigation_id=investigation_id)
                session.add(task)
                session.flush()
            else:
                if task is None:
                    raise PolicyError("task_missing", "Follow-up messages require an existing task.", 404)
                if {sender.id, recipient.id} != {task.requester_id, task.assignee_id} or envelope.scope != task.scope:
                    raise PolicyError("task_scope", "Sender, recipient and immutable scope must match the task participants.")
                if envelope.action == "collaboration.accept":
                    if sender.id != task.assignee_id or task.status != "pending":
                        raise PolicyError("task_transition", "Only the requested assignee can accept a pending collaboration.")
                    if sender.availability is None or sender.availability.status != "available":
                        raise PolicyError("sender_unavailable", "An unavailable agent cannot accept a collaboration.")
                    task.status = "active"
                elif envelope.action == "collaboration.decline":
                    if sender.id != task.assignee_id or task.status != "pending":
                        raise PolicyError("task_transition", "Only the requested assignee can decline a pending collaboration.")
                    task.status = "declined"
                elif task.status != "active":
                    raise PolicyError("task_not_active", "Evidence and clarification messages require an accepted active task.")
                if envelope.action == "evidence.provide" and envelope.scope not in sender.operational_scope:
                    raise PolicyError("source_scope", "Evidence claims must remain within the sender's own operational scope.")
            message = AgentMessage(id=str(envelope.message_id), task_id=task.id, sender_id=sender.id, recipient_id=recipient.id, identity_id=identity.id, action=envelope.action, scope=envelope.scope, envelope=envelope.model_dump(mode="json"), signature=packet.signature, digest=digest)
            if task.investigation_id: session.info['trace_case_id']=task.investigation_id
            session.add(message)
            session.add(AuditEvent(agent_id=sender.id, event_type="message.dispatched", criterion="Registered identities, Ed25519 integrity, freshness, task membership and permission policy validated before one inbox delivery.", details={"message_id": message.id, "task_id": task.id, "recipient_id": recipient.id, "action": envelope.action}))
            session.commit()
            return MessageReceipt(message_id=message.id, task_id=task.id, duplicate=False, criterion="Authenticated envelope committed to the scoped recipient inbox. Its content remains an unvalidated claim.")

    def read_inbox(self, session: Session, packet: SignedInboxRequest) -> list[dict]:
        with self._lock:
            agent, _identity = verify_envelope(session, packet.envelope, packet.signature)
            require_permission(agent, "inbox.read", "network")
            key = (agent.id, str(packet.envelope.request_id))
            if key in self._inbox_reads:
                return self._inbox_reads[key]
            messages = session.scalars(select(AgentMessage).where(AgentMessage.recipient_id == agent.id).order_by(AgentMessage.created_at.desc(), AgentMessage.id).limit(packet.envelope.limit)).all()
            result = [{"id": message.id, "envelope": message.envelope, "signature": message.signature, "identity_id": message.identity_id} for message in messages]
            if len(self._inbox_reads) >= 256:
                self._inbox_reads.pop(next(iter(self._inbox_reads)))
            self._inbox_reads[key] = result
            return result
