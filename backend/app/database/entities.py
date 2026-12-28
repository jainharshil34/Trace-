"""Persistent registry and protocol records. Keys and agent policies are not stored here."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import JSON, Boolean, CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class UTCDateTime(TypeDecorator):
    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Timestamps must include a timezone")
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    def process_result_value(self, value, dialect):
        return value.replace(tzinfo=timezone.utc) if value is not None else None


class Base(DeclarativeBase):
    pass


class RecordMixin:
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now, server_default=text("CURRENT_TIMESTAMP"), index=True)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now, onupdate=utc_now, server_default=text("CURRENT_TIMESTAMP"))


class Organization(RecordMixin, Base):
    __tablename__ = "organizations"
    slug: Mapped[str] = mapped_column(String(80), unique=True)
    name: Mapped[str] = mapped_column(String(160, collation="NOCASE"), unique=True)
    description: Mapped[str] = mapped_column(Text, default="")
    synthetic: Mapped[bool] = mapped_column(Boolean, default=True)
    agents: Mapped[list["Agent"]] = relationship(back_populates="organization")
    __table_args__ = (CheckConstraint("synthetic = 1", name="ck_organization_synthetic"),)


class Agent(RecordMixin, Base):
    __tablename__ = "agents"
    public_id: Mapped[str] = mapped_column(String(100), unique=True)
    display_name: Mapped[str] = mapped_column(String(120, collation="NOCASE"), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    organization_id: Mapped[str] = mapped_column(ForeignKey("organizations.id", ondelete="RESTRICT"), index=True)
    agent_version: Mapped[str] = mapped_column(String(40), default="1.0.0")
    knowledge_domains: Mapped[list[str]] = mapped_column(JSON, default=list)
    operational_scope: Mapped[list[str]] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(24), default="registered", index=True)
    organization: Mapped[Organization] = relationship(back_populates="agents")
    capabilities: Mapped[list["AgentCapability"]] = relationship(back_populates="agent", cascade="all, delete-orphan")
    permissions: Mapped[list["AgentPermission"]] = relationship(back_populates="agent", cascade="all, delete-orphan")
    availability: Mapped["AgentAvailability"] = relationship(back_populates="agent", cascade="all, delete-orphan", uselist=False)
    identities: Mapped[list["AgentIdentity"]] = relationship(back_populates="agent")
    contributions: Mapped[list["Contribution"]] = relationship(back_populates="agent", foreign_keys="Contribution.agent_id")
    tasks_requested: Mapped[list["AgentTask"]] = relationship(back_populates="requester", foreign_keys="AgentTask.requester_id")
    tasks_received: Mapped[list["AgentTask"]] = relationship(back_populates="assignee", foreign_keys="AgentTask.assignee_id")
    messages_sent: Mapped[list["AgentMessage"]] = relationship(back_populates="sender", foreign_keys="AgentMessage.sender_id")
    inbox: Mapped[list["AgentMessage"]] = relationship(back_populates="recipient", foreign_keys="AgentMessage.recipient_id")
    reputation_events: Mapped[list["ReputationEvent"]] = relationship(back_populates="agent")
    __table_args__ = (UniqueConstraint("organization_id", "display_name", name="uq_agent_owner_name"),)

    @property
    def name(self) -> str:
        return self.display_name

    @property
    def owner(self) -> str:
        return self.organization.name


class AgentCapability(RecordMixin, Base):
    __tablename__ = "agent_capabilities"
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), index=True)
    slug: Mapped[str] = mapped_column(String(80), index=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default="")
    agent: Mapped[Agent] = relationship(back_populates="capabilities")
    contributions: Mapped[list["Contribution"]] = relationship(back_populates="capability")
    __table_args__ = (UniqueConstraint("agent_id", "slug", name="uq_agent_capability"),)


class AgentPermission(RecordMixin, Base):
    __tablename__ = "agent_permissions"
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), index=True)
    action: Mapped[str] = mapped_column(String(80), index=True)
    scope: Mapped[str] = mapped_column(String(120))
    effect: Mapped[str] = mapped_column(String(8))
    reason: Mapped[str] = mapped_column(Text)
    agent: Mapped[Agent] = relationship(back_populates="permissions")
    __table_args__ = (UniqueConstraint("agent_id", "action", "scope", "effect", name="uq_permission_rule"), CheckConstraint("effect IN ('allow','deny')", name="ck_permission_effect"))


class AgentAvailability(RecordMixin, Base):
    __tablename__ = "agent_availability"
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), unique=True)
    status: Mapped[str] = mapped_column(String(16), default="available", index=True)
    max_concurrent_tasks: Mapped[int] = mapped_column(Integer, default=2)
    note: Mapped[str] = mapped_column(String(240), default="Synthetic local agent")
    agent: Mapped[Agent] = relationship(back_populates="availability")
    __table_args__ = (CheckConstraint("status IN ('available','busy','offline','paused')", name="ck_availability_status"), CheckConstraint("max_concurrent_tasks BETWEEN 1 AND 16", name="ck_availability_capacity"))


class AgentIdentity(RecordMixin, Base):
    __tablename__ = "agent_identities"
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="RESTRICT"), index=True)
    public_key: Mapped[str] = mapped_column(String(64), unique=True)
    algorithm: Mapped[str] = mapped_column(String(16), default="Ed25519")
    epoch: Mapped[int] = mapped_column(Integer)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime())
    revoked_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    authority: Mapped[str] = mapped_column(String(80), default="trusted-local-registration")
    agent: Mapped[Agent] = relationship(back_populates="identities")
    messages: Mapped[list["AgentMessage"]] = relationship(back_populates="identity")
    __table_args__ = (UniqueConstraint("agent_id", "epoch", name="uq_identity_epoch"), Index("uq_active_agent_identity", "agent_id", unique=True, sqlite_where=text("revoked_at IS NULL")), CheckConstraint("algorithm = 'Ed25519'", name="ck_identity_algorithm"))


class Investigation(RecordMixin, Base):
    __tablename__ = "investigations"
    objective: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(24), default="draft", index=True)
    tasks: Mapped[list["AgentTask"]] = relationship(back_populates="investigation")
    evidence: Mapped[list["EvidenceRecord"]] = relationship(back_populates="investigation")


class AgentTask(RecordMixin, Base):
    __tablename__ = "agent_tasks"
    requester_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="RESTRICT"), index=True)
    assignee_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="RESTRICT"), index=True)
    investigation_id: Mapped[str | None] = mapped_column(ForeignKey("investigations.id"), nullable=True, index=True)
    objective: Mapped[str] = mapped_column(Text)
    scope: Mapped[str] = mapped_column(String(120), index=True)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    requester: Mapped[Agent] = relationship(back_populates="tasks_requested", foreign_keys=[requester_id])
    assignee: Mapped[Agent] = relationship(back_populates="tasks_received", foreign_keys=[assignee_id])
    investigation: Mapped[Investigation | None] = relationship(back_populates="tasks")
    messages: Mapped[list["AgentMessage"]] = relationship(back_populates="task")
    contributions: Mapped[list["Contribution"]] = relationship(back_populates="task")
    __table_args__ = (CheckConstraint("requester_id != assignee_id", name="ck_task_distinct_agents"), CheckConstraint("status IN ('pending','active','declined','cancelled','completed')", name="ck_task_status"))


class AgentMessage(RecordMixin, Base):
    __tablename__ = "agent_messages"
    task_id: Mapped[str] = mapped_column(ForeignKey("agent_tasks.id", ondelete="RESTRICT"), index=True)
    sender_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="RESTRICT"), index=True)
    recipient_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="RESTRICT"), index=True)
    identity_id: Mapped[str] = mapped_column(ForeignKey("agent_identities.id", ondelete="RESTRICT"))
    action: Mapped[str] = mapped_column(String(80))
    scope: Mapped[str] = mapped_column(String(120))
    envelope: Mapped[dict] = mapped_column(JSON)
    signature: Mapped[str] = mapped_column(String(96))
    digest: Mapped[str] = mapped_column(String(64))
    sender: Mapped[Agent] = relationship(back_populates="messages_sent", foreign_keys=[sender_id])
    recipient: Mapped[Agent] = relationship(back_populates="inbox", foreign_keys=[recipient_id])
    identity: Mapped[AgentIdentity] = relationship(back_populates="messages")
    task: Mapped[AgentTask] = relationship(back_populates="messages")
    __table_args__ = (CheckConstraint("sender_id != recipient_id", name="ck_message_distinct_agents"), Index("ix_inbox_order", "recipient_id", "created_at"))


class Contribution(RecordMixin, Base):
    __tablename__ = "contributions"
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="RESTRICT"), index=True)
    task_id: Mapped[str] = mapped_column(ForeignKey("agent_tasks.id", ondelete="RESTRICT"), index=True)
    capability_id: Mapped[str] = mapped_column(ForeignKey("agent_capabilities.id", ondelete="RESTRICT"), index=True)
    summary: Mapped[str] = mapped_column(Text)
    verification_status: Mapped[str] = mapped_column(String(16), default="unverified", index=True)
    verified_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    verification_criterion: Mapped[str | None] = mapped_column(Text, nullable=True)
    agent: Mapped[Agent] = relationship(back_populates="contributions", foreign_keys=[agent_id])
    task: Mapped[AgentTask] = relationship(back_populates="contributions")
    capability: Mapped[AgentCapability] = relationship(back_populates="contributions")
    reputation_events: Mapped[list["ReputationEvent"]] = relationship(back_populates="contribution")
    __table_args__ = (CheckConstraint("verification_status IN ('unverified','verified','rejected')", name="ck_contribution_status"), CheckConstraint("verification_status != 'verified' OR (verified_at IS NOT NULL AND verification_criterion IS NOT NULL)", name="ck_verified_contribution_basis"))


class AgentRelationship(RecordMixin, Base):
    __tablename__ = "agent_relationships"
    source_agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="RESTRICT"), index=True)
    target_agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="RESTRICT"), index=True)
    task_id: Mapped[str] = mapped_column(ForeignKey("agent_tasks.id", ondelete="RESTRICT"))
    contribution_id: Mapped[str] = mapped_column(ForeignKey("contributions.id", ondelete="RESTRICT"))
    verified_at: Mapped[datetime] = mapped_column(UTCDateTime())
    source: Mapped[Agent] = relationship(foreign_keys=[source_agent_id])
    target: Mapped[Agent] = relationship(foreign_keys=[target_agent_id])
    task: Mapped[AgentTask] = relationship()
    contribution: Mapped[Contribution] = relationship()
    __table_args__ = (UniqueConstraint("source_agent_id", "target_agent_id", "task_id", name="uq_collaboration_edge"), CheckConstraint("source_agent_id != target_agent_id", name="ck_relationship_distinct_agents"))


class ReputationEvent(RecordMixin, Base):
    __tablename__ = "reputation_events"
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="RESTRICT"), index=True)
    contribution_id: Mapped[str | None] = mapped_column(ForeignKey("contributions.id", ondelete="RESTRICT"), nullable=True, unique=True)
    criterion: Mapped[str] = mapped_column(Text)
    delta: Mapped[float] = mapped_column(Float, default=0)
    agent: Mapped[Agent] = relationship(back_populates="reputation_events")
    contribution: Mapped[Contribution | None] = relationship(back_populates="reputation_events")


class EvidenceRecord(RecordMixin, Base):
    __tablename__ = "evidence_records"
    investigation_id: Mapped[str] = mapped_column(ForeignKey("investigations.id", ondelete="RESTRICT"), index=True)
    agent_id: Mapped[str | None] = mapped_column(ForeignKey("agents.id"), nullable=True)
    parent_id: Mapped[str | None] = mapped_column(ForeignKey("evidence_records.id"), nullable=True)
    kind: Mapped[str] = mapped_column(String(24), default="observation", index=True)
    summary: Mapped[str] = mapped_column(Text)
    investigation: Mapped[Investigation] = relationship(back_populates="evidence")
    agent: Mapped[Agent | None] = relationship()
    parent: Mapped["EvidenceRecord | None"] = relationship(remote_side="EvidenceRecord.id")


class AuditEvent(RecordMixin, Base):
    __tablename__ = "audit_events"
    agent_id: Mapped[str | None] = mapped_column(ForeignKey("agents.id"), nullable=True, index=True)
    event_type: Mapped[str] = mapped_column(String(80), index=True)
    criterion: Mapped[str] = mapped_column(Text)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    agent: Mapped[Agent | None] = relationship()


class SimulationRun(RecordMixin, Base):
    __tablename__ = "simulation_runs"
    scenario: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(24), default="pending")
