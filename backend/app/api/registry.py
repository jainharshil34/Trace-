from threading import RLock
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.agents.registry import (
    add_organization,
    find_agent,
    profile,
    register_agent,
    verified_relationships,
)
from app.core.errors import PolicyError
from app.database.models import (
    Agent,
    AgentAvailability,
    AgentCapability,
    AgentTask,
    AuditEvent,
    Organization,
)
from app.database.session import get_session
from app.schemas.registry import (
    AgentDirectory,
    AgentProfile,
    AgentRegistration,
    AvailabilityUpdate,
    OrganizationCreate,
    SignedInboxRequest,
    SignedMessage,
)
from app.trust.models import ProfessionalWork
from app.identity.keys import verify_envelope

router = APIRouter()
Db = Annotated[Session, Depends(get_session)]
_authority_lock = RLock()


def require_local_authority(request: Request):
    origin = request.headers.get("origin")
    if request.client is None or request.client.host not in {"127.0.0.1", "::1"}:
        raise PolicyError("authority_local_only", "Trusted registration writes require a local operator connection.")
    allowed_origins = set(request.app.state.settings.cors_origins) | {str(request.base_url).rstrip("/")}
    if origin and origin not in allowed_origins:
        raise PolicyError("authority_origin", "Registration writes require an explicitly allowed local UI origin.")
    if request.headers.get("sec-fetch-site") == "cross-site":
        raise PolicyError("authority_origin", "Cross-site authority requests are not accepted.")


Authority = Annotated[None, Depends(require_local_authority)]


@router.get("/registry/organizations")
def organizations(session: Db):
    rows = session.scalars(select(Organization).order_by(Organization.name)).all()
    return {"items": [{"id": row.id, "name": row.name, "slug": row.slug, "synthetic": row.synthetic, "agent_count": session.scalar(select(func.count()).select_from(Agent).where(Agent.organization_id == row.id))} for row in rows], "total": len(rows)}


@router.post("/registry/organizations", status_code=201)
def create_organization(body: OrganizationCreate, session: Db, authority: Authority):
    with _authority_lock:
        organization = add_organization(session, body)
        session.commit()
        return {"id": organization.id, "name": organization.name, "slug": organization.slug, "synthetic": organization.synthetic}


@router.get("/registry/capabilities")
def capabilities(session: Db):
    rows = session.execute(select(AgentCapability.slug, AgentCapability.name, func.count(AgentCapability.id)).group_by(AgentCapability.slug, AgentCapability.name).order_by(AgentCapability.name)).all()
    return {"items": [{"slug": slug, "name": name, "agents": count} for slug, name, count in rows]}


@router.get("/registry/agents", response_model=AgentDirectory)
def directory(session: Db, q: str = Query(default="", max_length=120), capability: str | None = None, organization_id: str | None = None, availability: Literal["available", "busy", "offline", "paused"] | None = None, demonstrated: bool = False, offset: int = Query(default=0, ge=0), limit: int = Query(default=100, ge=1, le=100)):
    statement = select(Agent)
    if q:
        escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        statement = statement.where(or_(Agent.display_name.ilike(pattern, escape="\\"), Agent.description.ilike(pattern, escape="\\"), Agent.public_id.ilike(pattern, escape="\\"), Agent.organization.has(Organization.name.ilike(pattern, escape="\\")), Agent.capabilities.any(AgentCapability.name.ilike(pattern, escape="\\"))))
    if capability:
        statement = statement.where(Agent.capabilities.any(AgentCapability.slug == capability))
    if organization_id:
        statement = statement.where(Agent.organization_id == organization_id)
    if availability:
        statement = statement.where(Agent.availability.has(AgentAvailability.status == availability))
    if demonstrated:
        verified = select(ProfessionalWork.agent_id).join(AgentCapability,ProfessionalWork.capability_id==AgentCapability.id).where(ProfessionalWork.status=='success')
        if capability:
            verified = verified.where(AgentCapability.slug == capability)
        statement = statement.where(Agent.id.in_(verified))
    total = session.scalar(select(func.count()).select_from(statement.subquery())) or 0
    rows = session.scalars(statement.order_by(Agent.display_name).offset(offset).limit(limit)).all()
    return AgentDirectory(items=[profile(session, row) for row in rows], total=total, offset=offset, limit=limit)


@router.get("/registry/agents/{identifier}", response_model=AgentProfile)
def agent_profile(identifier: str, session: Db):
    return profile(session, find_agent(session, identifier))


@router.post("/registry/agents", response_model=AgentProfile, status_code=201)
def create_agent(body: AgentRegistration, request: Request, session: Db, authority: Authority):
    with _authority_lock:
        agent = register_agent(session, request.app.state.identities, body)
        session.commit()
        return profile(session, agent)


@router.patch("/registry/agents/{identifier}/availability", response_model=AgentProfile)
def availability(identifier: str, body: AvailabilityUpdate, session: Db, authority: Authority):
    with _authority_lock:
        agent = find_agent(session, identifier)
        agent.availability.status = body.status
        agent.availability.note = body.note
        agent.availability.max_concurrent_tasks = body.max_concurrent_tasks
        session.add(AuditEvent(agent_id=agent.id, event_type="availability.changed", criterion="Trusted local owner operator updated availability; identity and reputation were not changed.", details=body.model_dump()))
        session.commit()
        return profile(session, agent)


@router.post("/registry/agents/{identifier}/identity/rotate", response_model=AgentProfile)
def rotate(identifier: str, request: Request, session: Db, authority: Authority):
    with _authority_lock:
        agent = find_agent(session, identifier)
        request.app.state.identities.issue(session, agent, "operator_rotation")
        session.commit()
        session.expire_all()
        return profile(session, find_agent(session, identifier))


@router.post("/registry/agents/{identifier}/identity/revoke", response_model=AgentProfile)
def revoke(identifier: str, request: Request, session: Db, authority: Authority):
    with _authority_lock:
        agent = find_agent(session, identifier)
        request.app.state.identities.revoke(session, agent)
        session.commit()
        session.expire_all()
        return profile(session, find_agent(session, identifier))


@router.get("/network")
def network(session: Db):
    agents = session.scalars(select(Agent).order_by(Agent.organization_id, Agent.display_name)).all()
    relationships = verified_relationships(session)
    requests = session.scalars(select(AgentTask).where(AgentTask.status.in_(["pending", "active"]))).all()
    return {"agents": [{"id": agent.id, "public_id": agent.public_id, "name": agent.display_name, "organization_id": agent.organization_id, "organization": agent.organization.name, "availability": agent.availability.status if agent.availability else "offline", "status": agent.status} for agent in agents], "organizations": [{"id": organization.id, "name": organization.name} for organization in session.scalars(select(Organization).order_by(Organization.name))], "relationships": [{"id": edge.id, "source": edge.source_agent_id, "target": edge.target_agent_id, "task_id": edge.task_id, "verified_at": edge.verified_at.isoformat()} for edge in relationships], "requests": [{"id": task.id, "source": task.requester_id, "target": task.assignee_id, "status": task.status, "scope": task.scope} for task in requests]}


@router.post("/network/messages")
def dispatch(packet: SignedMessage, request: Request, session: Db):
    try:
        return request.app.state.broker.dispatch(session, packet)
    except PolicyError as error:
        session.rollback()
        authenticated=None
        try: authenticated=verify_envelope(session,packet.envelope,packet.signature)[0].id
        except PolicyError: pass
        session.add(AuditEvent(agent_id=authenticated, event_type="message.rejected", criterion=error.criterion, details={"code": error.code, "message_id": str(packet.envelope.message_id),'claimed_sender_id':str(packet.envelope.sender_id),'attribution':'authenticated sender' if authenticated else 'unattributed claim; no penalty to claimed identity'}))
        session.commit()
        raise


@router.post("/network/inbox/read")
def inbox(packet: SignedInboxRequest, request: Request, session: Db):
    return {"items": request.app.state.broker.read_inbox(session, packet)}


@router.get("/registry/audit")
def audit(session: Db, limit: int = Query(default=100, ge=1, le=100)):
    rows = session.scalars(select(AuditEvent).order_by(AuditEvent.created_at.desc(), AuditEvent.id).limit(limit)).all()
    return {"items": [{"id": row.id, "agent_id": row.agent_id, "event_type": row.event_type, "criterion": row.criterion, "created_at": row.created_at.isoformat(), "details": row.details} for row in rows]}
