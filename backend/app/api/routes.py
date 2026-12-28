import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import func, select, text, literal_column
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app import __version__
from app.database.models import (
    Agent,
    AgentTask,
    AuditEvent,
    ProfessionalEvent,
    EvidenceRecord,
    Investigation,
    ReputationEvent,
    SimulationRun,
)
from app.database.session import get_session
from app.schemas.api import (
    CollectionResponse,
    HealthResponse,
    ObjectiveRequest,
    PlanResponse,
    ReadinessResponse,
    RuntimeSettings,
    SummaryResponse,
)
from app.services.local_ai import suggest_capabilities

router = APIRouter()
DbSession = Annotated[Session, Depends(get_session)]
logger = logging.getLogger("trace.api")


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(version=__version__)


@router.get("/ready", response_model=ReadinessResponse)
def ready(session: DbSession, response: Response) -> ReadinessResponse:
    try:
        session.execute(text("SELECT 1"))
        return ReadinessResponse(status="ready", database="connected")
    except SQLAlchemyError:
        logger.error("Database readiness check failed")
        response.status_code = 503
        return ReadinessResponse(status="unavailable", database="unavailable")


@router.get("/overview", response_model=SummaryResponse)
def overview(session: DbSession) -> SummaryResponse:
    def count(model) -> int:
        return session.scalar(select(func.count()).select_from(model)) or 0

    return SummaryResponse(
        agents=count(Agent),
        investigations=count(Investigation),
        evidence=count(EvidenceRecord),
        contributions=count(ReputationEvent),
        simulations=count(SimulationRun),
        active_collaborations=session.scalar(
            select(func.count()).select_from(AgentTask).where(AgentTask.status == "active")
        ),
        assessed_work=session.scalar(
            select(func.count()).select_from(ProfessionalEvent).where(ProfessionalEvent.credited.is_(True))
        ),
        verified_contributions=session.scalar(
            select(func.count()).select_from(ProfessionalEvent).where(
                ProfessionalEvent.credited.is_(True), ProfessionalEvent.status == "success"
            )
        ),
    )


def collection(session: Session, model) -> CollectionResponse:
    rows = session.scalars(
        select(model).order_by(model.created_at.desc()).limit(100)
    ).all()
    items = [
        {
            column.name: str(value)
            if (value := getattr(row, column.name)) is not None
            else None
            for column in model.__table__.columns
        }
        for row in rows
    ]
    total = session.scalar(select(func.count()).select_from(model)) or 0
    return CollectionResponse(items=items, total=total)


@router.get("/agents", response_model=CollectionResponse)
def agents(session: DbSession) -> CollectionResponse:
    rows = session.scalars(
        select(Agent).order_by(Agent.created_at.desc()).limit(100)
    ).all()
    return CollectionResponse(
        items=[
            {
                "id": row.id,
                "name": row.display_name,
                "owner": row.organization.name,
                "organization_id": row.organization_id,
                "description": row.description,
                "status": row.status,
                "public_id": row.public_id,
                "created_at": row.created_at.isoformat(),
            }
            for row in rows
        ],
        total=session.scalar(select(func.count()).select_from(Agent)) or 0,
    )


@router.get("/investigations", response_model=CollectionResponse)
def investigations(session: DbSession) -> CollectionResponse:
    result = collection(session, Investigation)
    cases = {row["id"]: row for row in result.items}
    if not cases:
        return result
    names = dict(session.execute(select(Agent.id, Agent.display_name)).all())
    latest = select(func.max(literal_column("audit_events.rowid"))).where(
        AuditEvent.event_type == "autonomy.state", AuditEvent.criterion.in_(cases)
    ).group_by(AuditEvent.criterion)
    for event in session.scalars(select(AuditEvent).where(literal_column("audit_events.rowid").in_(latest))):
        row = cases[event.criterion]
        row["participants"] = ", ".join(names.get(key, key) for key in event.details.get("active_agents", []))
        row["last_activity"] = event.created_at.isoformat()
        row["order_id"] = event.details.get("order_id")
    for key, count in session.execute(
        select(EvidenceRecord.investigation_id, func.count())
        .where(EvidenceRecord.investigation_id.in_(cases)).group_by(EvidenceRecord.investigation_id)
    ):
        cases[key]["evidence_count"] = str(count)
    for row in result.items:
        row.setdefault("evidence_count", "0")
    return result


@router.get("/evidence", response_model=CollectionResponse)
def evidence(session: DbSession) -> CollectionResponse:
    return collection(session, EvidenceRecord)


@router.get("/trust", response_model=CollectionResponse)
def trust(session: DbSession) -> CollectionResponse:
    return collection(session, ReputationEvent)


@router.get("/simulations", response_model=CollectionResponse)
def simulations(session: DbSession) -> CollectionResponse:
    return collection(session, SimulationRun)


@router.get("/settings", response_model=RuntimeSettings)
def runtime_settings(request: Request) -> RuntimeSettings:
    settings = request.app.state.settings
    from app.services.model_configuration import ModelConfiguration

    model = ModelConfiguration.from_settings(settings)
    return RuntimeSettings(
        app_name=settings.app_name,
        version=__version__,
        ollama_enabled=model.execution_mode != "deterministic",
        ollama_model=model.active_model,
        ollama_base_url=model.base_url,
    )


@router.post("/assist/plan", response_model=PlanResponse)
async def plan(body: ObjectiveRequest, request: Request) -> PlanResponse:
    return await suggest_capabilities(body.objective, request.app.state.settings)
