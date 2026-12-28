"""Ed25519 through cryptography; private keys exist only in owned runtime handles."""

import base64
from dataclasses import dataclass, field
from datetime import timedelta
import json
import secrets

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import PolicyError
from app.database.models import Agent, AgentIdentity, AuditEvent, utc_now
from app.schemas.registry import InboxEnvelope, MessageEnvelope, SignedInboxRequest, SignedMessage


def canonical_bytes(envelope: BaseModel) -> bytes:
    return json.dumps(envelope.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


@dataclass(frozen=True)
class AgentSigner:
    agent_id: str
    identity_id: str
    _private_key: Ed25519PrivateKey = field(repr=False)

    def sign(self, envelope: MessageEnvelope | InboxEnvelope) -> SignedMessage | SignedInboxRequest:
        if str(envelope.sender_id) != self.agent_id or str(envelope.sender_identity_id) != self.identity_id:
            raise PolicyError("signer_binding", "A signer can authenticate only its own registered identity.")
        signature = base64.b64encode(self._private_key.sign(canonical_bytes(envelope))).decode("ascii")
        if isinstance(envelope, MessageEnvelope):
            return SignedMessage(envelope=envelope, signature=signature)
        return SignedInboxRequest(envelope=envelope, signature=signature)


class RuntimeIdentities:
    """Trusted registration authority storage, never exposed as an HTTP signing API."""

    def __init__(self):
        self._signers: dict[str, AgentSigner] = {}

    def issue(self, session: Session, agent: Agent, reason: str) -> AgentIdentity:
        active = session.scalars(select(AgentIdentity).where(AgentIdentity.agent_id == agent.id, AgentIdentity.revoked_at.is_(None))).all()
        for identity in active:
            identity.revoked_at = utc_now()
        session.flush()
        key = Ed25519PrivateKey.generate()
        challenge = secrets.token_bytes(32)
        key.public_key().verify(key.sign(challenge), challenge)
        epoch = (session.scalar(select(func.max(AgentIdentity.epoch)).where(AgentIdentity.agent_id == agent.id)) or 0) + 1
        identity = AgentIdentity(agent_id=agent.id, epoch=epoch, public_key=base64.b64encode(key.public_key().public_bytes_raw()).decode("ascii"), expires_at=utc_now() + timedelta(hours=24))
        session.add(identity)
        session.flush()
        self._signers[agent.id] = AgentSigner(agent.id, identity.id, key)
        session.add(AuditEvent(agent_id=agent.id, event_type="identity.issued", criterion="Trusted local authority generated an Ed25519 identity and verified possession.", details={"identity_id": identity.id, "epoch": epoch, "reason": reason}))
        return identity

    def signer_for(self, agent_id: str) -> AgentSigner:
        """Internal authority-to-owner handoff; never an agent tool or HTTP endpoint."""
        if agent_id not in self._signers:
            raise PolicyError("signer_unavailable", "This runtime has no active signing handle for the agent.")
        return self._signers[agent_id]

    def revoke(self, session: Session, agent: Agent) -> None:
        for identity in session.scalars(select(AgentIdentity).where(AgentIdentity.agent_id == agent.id, AgentIdentity.revoked_at.is_(None))):
            identity.revoked_at = utc_now()
        self._signers.pop(agent.id, None)
        session.add(AuditEvent(agent_id=agent.id, event_type="identity.revoked", criterion="Trusted local authority revoked the current identity.", details={}))

    def resume(self, session: Session) -> None:
        for agent in session.scalars(select(Agent).where(Agent.status != "disabled")):
            if agent.id in self._signers:
                continue
            identities = session.scalars(select(AgentIdentity).where(AgentIdentity.agent_id == agent.id)).all()
            if not identities or any(identity.revoked_at is None for identity in identities):
                self.issue(session, agent, "runtime_start")

    def close(self) -> None:
        self._signers.clear()


def verify_envelope(session: Session, envelope: MessageEnvelope | InboxEnvelope, signature: str) -> tuple[Agent, AgentIdentity]:
    agent = session.get(Agent, str(envelope.sender_id))
    identity = session.get(AgentIdentity, str(envelope.sender_identity_id))
    if agent is None or identity is None or identity.agent_id != agent.id or agent.status == "disabled":
        raise PolicyError("identity_binding", "Sender and signing identity must belong to the same registered active agent.", 401)
    now = utc_now()
    if identity.revoked_at is not None or identity.expires_at <= now:
        raise PolicyError("identity_inactive", "The registered identity is expired or revoked.", 401)
    if envelope.issued_at > now + timedelta(seconds=30) or envelope.expires_at <= now or envelope.expires_at <= envelope.issued_at or envelope.expires_at - envelope.issued_at > timedelta(minutes=5):
        raise PolicyError("message_freshness", "Signed requests require a valid UTC window of at most five minutes.", 401)
    try:
        public = Ed25519PublicKey.from_public_bytes(base64.b64decode(identity.public_key, validate=True))
        public.verify(base64.b64decode(signature, validate=True), canonical_bytes(envelope))
    except (InvalidSignature, ValueError, TypeError):
        raise PolicyError("signature_invalid", "The registered Ed25519 key did not authenticate this exact envelope.", 401) from None
    return agent, identity
