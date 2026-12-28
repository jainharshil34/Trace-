from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class OrganizationCreate(StrictModel):
    name: str = Field(min_length=2, max_length=160)
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=80)
    description: str = Field(default="Synthetic organization", max_length=1000)


class CapabilityInput(StrictModel):
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=80)
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=1000)


class PermissionInput(StrictModel):
    action: str = Field(pattern=r"^[a-z]+(?:[._][a-z]+)+$", max_length=80)
    scope: str = Field(min_length=2, max_length=120)
    effect: Literal["allow", "deny"]
    reason: str = Field(min_length=3, max_length=500)


class AgentRegistration(StrictModel):
    organization_id: UUID
    public_id: str | None = Field(default=None, pattern=r"^trace:agent:[a-zA-Z0-9-]+$", max_length=100)
    display_name: str = Field(min_length=2, max_length=120)
    description: str = Field(min_length=3, max_length=2000)
    agent_version: str = Field(default="1.0.0", min_length=1, max_length=40)
    capabilities: list[CapabilityInput] = Field(min_length=1, max_length=24)
    knowledge_domains: list[str] = Field(min_length=1, max_length=24)
    operational_scope: list[str] = Field(min_length=1, max_length=8)
    permissions: list[PermissionInput] = Field(min_length=1, max_length=64)

    @field_validator("capabilities")
    @classmethod
    def unique_capabilities(cls, value):
        if len({item.slug for item in value}) != len(value):
            raise ValueError("Capabilities must have unique slugs")
        return value

    @field_validator("knowledge_domains", "operational_scope")
    @classmethod
    def bounded_terms(cls, value):
        if any(not item.strip() or len(item) > 120 for item in value):
            raise ValueError("Terms must contain 1 to 120 characters")
        if len(set(value)) != len(value):
            raise ValueError("Terms must be unique")
        return value


class AvailabilityUpdate(StrictModel):
    status: Literal["available", "busy", "offline", "paused"]
    max_concurrent_tasks: int = Field(default=2, ge=1, le=16)
    note: str = Field(default="Synthetic local agent", max_length=240)


class PublicIdentity(BaseModel):
    id: str
    public_key: str
    algorithm: Literal["Ed25519"] = "Ed25519"
    epoch: int
    issued_at: datetime
    expires_at: datetime
    status: Literal["active", "expired", "revoked"]
    authority: str


class CapabilityView(BaseModel):
    id: str
    slug: str
    name: str
    description: str
    status: Literal["declared", "demonstrated"]
    verified_contributions: int


class AgentProfile(BaseModel):
    id: str
    public_id: str
    display_name: str
    name: str
    description: str
    organization: dict[str, str]
    agent_version: str
    status: str
    declared_capabilities: list[CapabilityView]
    demonstrated_capabilities: list[CapabilityView]
    knowledge_domains: list[str]
    allowed_actions: list[str]
    restricted_actions: list[str]
    permissions: list[dict[str, str]]
    operational_scope: list[str]
    availability: dict[str, str | int]
    identity: PublicIdentity | None
    public_identity_key: str | None
    verified_task_count: int
    reputation_by_capability: list[dict[str, str | float | int | None]]
    previous_collaborators: list[dict[str, str]]
    recent_contributions: list[dict[str, str | None]]
    created_at: datetime
    updated_at: datetime


class AgentDirectory(BaseModel):
    items: list[AgentProfile]
    total: int
    offset: int
    limit: int


MessageAction = Literal["collaboration.request", "collaboration.accept", "collaboration.decline", "evidence.request", "evidence.provide", "clarification.request", "clarification.respond", "request.decline"]


class MessageContent(StrictModel):
    summary: str = Field(min_length=1, max_length=2000)
    references: list[Annotated[str, Field(min_length=1, max_length=120)]] = Field(default_factory=list, max_length=16)
    claim_type: Literal["unknown", "observation", "claim", "clarification", "capability_request"] = "unknown"


class MessageEnvelope(StrictModel):
    protocol: Literal["trace.message.v1"] = "trace.message.v1"
    message_id: UUID
    sender_id: UUID
    recipient_id: UUID
    sender_identity_id: UUID
    task_id: UUID
    scope: str = Field(min_length=2, max_length=120)
    action: MessageAction
    issued_at: datetime
    expires_at: datetime
    content: MessageContent

    @field_validator("issued_at", "expires_at")
    @classmethod
    def timezone_required(cls, value):
        if value.tzinfo is None:
            raise ValueError("Protocol timestamps must include a timezone")
        return value


class SignedMessage(StrictModel):
    envelope: MessageEnvelope
    signature: str = Field(min_length=80, max_length=96)


class MessageReceipt(BaseModel):
    message_id: str
    task_id: str
    status: Literal["dispatched"] = "dispatched"
    duplicate: bool
    criterion: str


class InboxEnvelope(StrictModel):
    protocol: Literal["trace.inbox.v1"] = "trace.inbox.v1"
    sender_id: UUID
    sender_identity_id: UUID
    request_id: UUID
    issued_at: datetime
    expires_at: datetime
    limit: int = Field(default=50, ge=1, le=100)

    @field_validator("issued_at", "expires_at")
    @classmethod
    def timezone_required(cls, value):
        if value.tzinfo is None:
            raise ValueError("Protocol timestamps must include a timezone")
        return value


class SignedInboxRequest(StrictModel):
    envelope: InboxEnvelope
    signature: str = Field(min_length=80, max_length=96)
