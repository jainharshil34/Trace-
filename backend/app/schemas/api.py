from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: Literal["trace"] = "trace"
    version: str


class ReadinessResponse(BaseModel):
    status: Literal["ready", "unavailable"]
    database: Literal["connected", "unavailable"]


class SummaryResponse(BaseModel):
    agents: int
    investigations: int
    evidence: int
    contributions: int
    simulations: int
    active_collaborations: int
    assessed_work: int
    verified_contributions: int


class CollectionResponse(BaseModel):
    items: list[dict[str, str | None]] = Field(default_factory=list)
    total: int = 0
    capability: Literal["read_only_foundation"] = "read_only_foundation"


class RuntimeSettings(BaseModel):
    app_name: str
    version: str
    synthetic_only: Literal[True] = True
    database: Literal["sqlite"] = "sqlite"
    ollama_enabled: bool
    ollama_model: str
    ollama_base_url: str
    ai_policy: str = "Validated local model output with deterministic fallback"
    autonomous_execution: Literal[True] = True
    stage: str = "Scoped synthetic operational investigations"


class ObjectiveRequest(BaseModel):
    objective: str = Field(min_length=3, max_length=2000)


class CapabilityPlan(BaseModel):
    capabilities: list[Literal["order_records", "packing_records", "carrier_records", "general_review"]] = Field(max_length=4)
    reason: str = Field(min_length=1, max_length=300)


class PlanResponse(CapabilityPlan):
    mode: Literal["ollama", "deterministic"]
    fallback_reason: Literal["disabled", "unavailable_or_invalid"] | None = None
    executed: Literal[False] = False
