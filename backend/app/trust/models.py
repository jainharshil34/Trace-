"""Persistent professional evidence. Identity, source quality and competence stay separate."""
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.entities import Base, RecordMixin, UTCDateTime


class ProfessionalWork(RecordMixin, Base):
    __tablename__ = 'professional_work'
    work_key: Mapped[str] = mapped_column(String(200),unique=True)
    agent_id: Mapped[str] = mapped_column(ForeignKey('agents.id'))
    capability_id: Mapped[str] = mapped_column(ForeignKey('agent_capabilities.id'))
    requester_id: Mapped[str | None] = mapped_column(ForeignKey('agents.id'),nullable=True)
    investigation_id: Mapped[str | None] = mapped_column(ForeignKey('investigations.id'),nullable=True)
    task_id: Mapped[str | None] = mapped_column(ForeignKey('agent_tasks.id'),nullable=True)
    contribution_id: Mapped[str | None] = mapped_column(ForeignKey('contributions.id'),nullable=True,unique=True)
    status: Mapped[str] = mapped_column(String(20),default='pending')
    proof: Mapped[str] = mapped_column(String(20),default='pending')
    criterion: Mapped[str] = mapped_column(Text,default='Awaiting verified evidence.')
    evidence_ids: Mapped[list] = mapped_column(JSON,default=list)
    tools: Mapped[list] = mapped_column(JSON,default=list)
    source_quality: Mapped[list] = mapped_column(JSON,default=list)
    usefulness: Mapped[dict] = mapped_column(JSON,default=dict)
    accepted: Mapped[bool] = mapped_column(Boolean,default=False)
    finalized_at: Mapped[datetime | None] = mapped_column(UTCDateTime(),nullable=True)
    __table_args__ = (CheckConstraint("status IN ('pending','success','failure','neutral','unsupported')",name='ck_professional_status'),)


class CapabilityTrust(RecordMixin, Base):
    __tablename__ = 'capability_trust'
    agent_id: Mapped[str] = mapped_column(ForeignKey('agents.id'))
    capability_id: Mapped[str] = mapped_column(ForeignKey('agent_capabilities.id'),unique=True)
    successes: Mapped[int] = mapped_column(Integer,default=0)
    failures: Mapped[int] = mapped_column(Integer,default=0)
    __table_args__ = (CheckConstraint('successes >= 0 AND failures >= 0',name='ck_trust_nonnegative'),)


class ProfessionalEvent(RecordMixin, Base):
    __tablename__ = 'professional_events'
    request_key: Mapped[str] = mapped_column(String(200),unique=True)
    payload_hash: Mapped[str] = mapped_column(String(64))
    work_id: Mapped[str] = mapped_column(ForeignKey('professional_work.id'))
    status: Mapped[str] = mapped_column(String(20))
    criterion: Mapped[str] = mapped_column(Text)
    credited: Mapped[bool] = mapped_column(Boolean,default=False)
    credit_key: Mapped[str | None] = mapped_column(String(64),unique=True,nullable=True)
    before: Mapped[dict] = mapped_column(JSON)
    after: Mapped[dict] = mapped_column(JSON)
    evidence_ids: Mapped[list] = mapped_column(JSON,default=list)
    __table_args__ = (Index('uq_professional_credit_work','work_id',unique=True,sqlite_where=text('credited = 1')),)


class ProfessionalRelationship(RecordMixin, Base):
    __tablename__ = 'professional_relationships'
    requester_id: Mapped[str] = mapped_column(ForeignKey('agents.id'))
    contributor_id: Mapped[str] = mapped_column(ForeignKey('agents.id'))
    capability_slug: Mapped[str] = mapped_column(String(80))
    successes: Mapped[int] = mapped_column(Integer,default=0)
    failures: Mapped[int] = mapped_column(Integer,default=0)
    last_interaction: Mapped[datetime] = mapped_column(UTCDateTime())
    evidence_ids: Mapped[list] = mapped_column(JSON,default=list)
    __table_args__ = (UniqueConstraint('requester_id','contributor_id','capability_slug',name='uq_professional_pair_capability'),CheckConstraint('requester_id != contributor_id',name='ck_professional_pair_distinct'))


class ProfessionalMemory(RecordMixin, Base):
    __tablename__ = 'professional_memory'
    agent_id: Mapped[str] = mapped_column(ForeignKey('agents.id'))
    category: Mapped[str] = mapped_column(String(40))
    memory_key: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20),default='active')
    content: Mapped[dict] = mapped_column(JSON,default=dict)
    __table_args__ = (UniqueConstraint('agent_id','category','memory_key',name='uq_professional_memory'),)
