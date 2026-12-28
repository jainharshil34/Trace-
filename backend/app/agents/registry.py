from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import PolicyError
from app.database.models import (
    Agent,
    AgentAvailability,
    AgentCapability,
    AgentPermission,
    AgentRelationship,
    AgentTask,
    AuditEvent,
    Contribution,
    Organization,
    ReputationEvent,
    utc_now,
)
from app.identity.keys import RuntimeIdentities
from app.schemas.registry import (
    AgentProfile,
    AgentRegistration,
    CapabilityView,
    OrganizationCreate,
    PublicIdentity,
)
from app.trust.models import (
    ProfessionalEvent,
    ProfessionalRelationship,
    ProfessionalWork,
)


def add_organization(session: Session, body: OrganizationCreate) -> Organization:
    if session.scalar(select(Organization).where((func.lower(Organization.name) == body.name.lower()) | (Organization.slug == body.slug))):
        raise PolicyError("duplicate_organization", "Organization name and slug must be unique.", 409)
    organization = Organization(**body.model_dump())
    session.add(organization)
    session.flush()
    session.add(AuditEvent(event_type="organization.registered", criterion="Trusted local authority registered a synthetic organization.", details={"organization_id": organization.id}))
    return organization


def register_agent(session: Session, authority: RuntimeIdentities, body: AgentRegistration) -> Agent:
    owner = session.get(Organization, str(body.organization_id))
    if owner is None:
        raise PolicyError("owner_missing", "Registration requires an existing synthetic owning organization.", 404)
    public_id = body.public_id or f"trace:agent:{uuid4()}"
    existing = session.scalar(select(Agent).where((Agent.public_id == public_id) | ((Agent.organization_id == owner.id) & (func.lower(Agent.display_name) == body.display_name.lower()))))
    if existing:
        raise PolicyError("duplicate_agent", "Public identifiers and names within an organization must be unique.", 409)
    rules = [(item.action, item.scope, item.effect) for item in body.permissions]
    if len(set(rules)) != len(rules):
        raise PolicyError("duplicate_permission", "An agent cannot contain duplicate permission rules.", 422)
    for rule in body.permissions:
        if rule.effect == "allow" and rule.scope != "network" and rule.scope not in body.operational_scope:
            raise PolicyError("permission_scope", "Allowed source actions must belong to the agent's declared operational scope.", 422)
        if rule.effect == "allow" and rule.scope == "network" and rule.action not in NETWORK_ACTIONS:
            raise PolicyError("source_scope", "Network-wide permission grants are limited to communication actions.", 422)
    agent = Agent(public_id=public_id, display_name=body.display_name, description=body.description, organization_id=owner.id, agent_version=body.agent_version, knowledge_domains=body.knowledge_domains, operational_scope=body.operational_scope)
    session.add(agent)
    session.flush()
    agent.capabilities = [AgentCapability(**capability.model_dump()) for capability in body.capabilities]
    agent.permissions = [AgentPermission(**permission.model_dump()) for permission in body.permissions]
    agent.availability = AgentAvailability(status="available", max_concurrent_tasks=2, note="Synthetic registered candidate; no autonomous work running")
    authority.issue(session, agent, "trusted_registration")
    session.add(AuditEvent(agent_id=agent.id, event_type="agent.registered", criterion="Trusted local authority bound an agent profile to its owning organization. Capabilities remain declared, not demonstrated.", details={"organization_id": owner.id, "public_id": public_id}))
    session.flush()
    return agent


NETWORK_ACTIONS = {"message.send", "message.receive", "inbox.read", "collaboration.request", "collaboration.accept", "collaboration.decline", "evidence.request", "clarification.request", "clarification.respond", "request.decline"}


def permitted(agent: Agent, action: str, scope: str) -> bool:
    relevant = [rule for rule in agent.permissions if rule.action == action and rule.scope in {scope, "network"}]
    return not any(rule.effect == "deny" for rule in relevant) and any(rule.effect == "allow" for rule in relevant)


def require_permission(agent: Agent, action: str, scope: str) -> None:
    if not permitted(agent, action, scope):
        raise PolicyError("permission_denied", f"Permission policy denies action '{action}' in scope '{scope}'; explicit deny and default deny take precedence.")


def find_agent(session: Session, identifier: str) -> Agent:
    agent = session.scalar(select(Agent).where((Agent.id == identifier) | (Agent.public_id == identifier)).options(selectinload(Agent.organization), selectinload(Agent.capabilities), selectinload(Agent.permissions), selectinload(Agent.availability), selectinload(Agent.identities)))
    if agent is None:
        raise PolicyError("agent_missing", "The requested registered agent was not found.", 404)
    return agent


def verified_contributions(session: Session, agent_id: str):
    return session.scalars(select(Contribution).join(AgentTask).join(AgentCapability).join(ProfessionalWork,ProfessionalWork.contribution_id==Contribution.id).join(ProfessionalEvent,ProfessionalEvent.work_id==ProfessionalWork.id).where(ProfessionalWork.status=='success',ProfessionalEvent.credited.is_(True),Contribution.agent_id == agent_id, Contribution.verification_status == "verified", Contribution.verified_at.is_not(None), Contribution.verification_criterion.is_not(None), AgentTask.status == "completed", AgentCapability.agent_id == agent_id, Contribution.agent_id.in_([AgentTask.requester_id, AgentTask.assignee_id]))).all()


def verified_relationships(session: Session):
    statement = select(AgentRelationship).join(Contribution).join(AgentCapability, Contribution.capability_id == AgentCapability.id).join(AgentTask, AgentRelationship.task_id == AgentTask.id).where(Contribution.verification_status == "verified", Contribution.verified_at.is_not(None), Contribution.verification_criterion.is_not(None), Contribution.task_id == AgentRelationship.task_id, AgentTask.status == "completed", AgentCapability.agent_id == Contribution.agent_id, Contribution.agent_id.in_([AgentTask.requester_id, AgentTask.assignee_id]), ((AgentRelationship.source_agent_id == AgentTask.requester_id) & (AgentRelationship.target_agent_id == AgentTask.assignee_id)) | ((AgentRelationship.source_agent_id == AgentTask.assignee_id) & (AgentRelationship.target_agent_id == AgentTask.requester_id)))
    statement=statement.join(ProfessionalWork,ProfessionalWork.contribution_id==Contribution.id).join(ProfessionalEvent,ProfessionalEvent.work_id==ProfessionalWork.id).where(ProfessionalWork.status=='success',ProfessionalEvent.credited.is_(True))
    return session.scalars(statement).all()


def profile(session: Session, agent: Agent) -> AgentProfile:
    from app.trust.professional import capability_posterior
    verified = verified_contributions(session, agent.id)
    verified_ids = {contribution.id for contribution in verified}
    stats={cap.id:capability_posterior(session,agent.id,cap.id) for cap in agent.capabilities}
    capability_views = [CapabilityView(id=cap.id, slug=cap.slug, name=cap.name, description=cap.description, status="demonstrated" if stats[cap.id]['successes'] else "declared", verified_contributions=stats[cap.id]['successes']) for cap in sorted(agent.capabilities, key=lambda cap: cap.name)]
    active = next((identity for identity in agent.identities if identity.revoked_at is None), None)
    latest = active or max(agent.identities, key=lambda identity: identity.epoch, default=None)
    identity = PublicIdentity(id=latest.id, public_key=latest.public_key, epoch=latest.epoch, issued_at=latest.created_at, expires_at=latest.expires_at, status="revoked" if latest.revoked_at else "expired" if latest.expires_at <= utc_now() else "active", authority=latest.authority) if latest else None
    history = session.scalars(select(Contribution).where(Contribution.agent_id == agent.id).order_by(Contribution.created_at.desc()).limit(10)).all()
    session.scalars(select(ReputationEvent).where(ReputationEvent.agent_id == agent.id)).all()
    reputation = []
    for capability in capability_views:
        current=stats[capability.id]
        reputation.append({"capability": capability.slug, "name": capability.name, "score": current['display_score'], "verified_contributions": current['successes'], "status": current['status']})
    collaborators = {}
    for relationship in verified_relationships(session):
        if agent.id in {relationship.source_agent_id, relationship.target_agent_id}:
            other = relationship.target if relationship.source_agent_id == agent.id else relationship.source
            collaborators[other.id] = {"id": other.id, "name": other.display_name, "organization": other.organization.name}
    for relationship in session.scalars(select(ProfessionalRelationship).where((ProfessionalRelationship.requester_id==agent.id)|(ProfessionalRelationship.contributor_id==agent.id))):
        if relationship.successes:
            other=session.get(Agent,relationship.contributor_id if relationship.requester_id==agent.id else relationship.requester_id)
            collaborators[other.id]={"id":other.id,"name":other.display_name,"organization":other.organization.name}
    successful_cases=session.scalars(select(ProfessionalWork.investigation_id).where(ProfessionalWork.agent_id==agent.id,ProfessionalWork.status=='success')).all()
    return AgentProfile(id=agent.id, public_id=agent.public_id, display_name=agent.display_name, name=agent.display_name, description=agent.description, organization={"id": agent.organization_id, "name": agent.organization.name, "slug": agent.organization.slug}, agent_version=agent.agent_version, status=agent.status, declared_capabilities=capability_views, demonstrated_capabilities=[cap for cap in capability_views if cap.status == "demonstrated"], knowledge_domains=agent.knowledge_domains, allowed_actions=sorted({rule.action for rule in agent.permissions if rule.effect == "allow" and permitted(agent, rule.action, rule.scope)}), restricted_actions=sorted({rule.action for rule in agent.permissions if rule.effect == "deny"}), permissions=[{"action": rule.action, "scope": rule.scope, "effect": rule.effect, "reason": rule.reason} for rule in agent.permissions], operational_scope=agent.operational_scope, availability={"status": agent.availability.status if agent.availability else "offline", "max_concurrent_tasks": agent.availability.max_concurrent_tasks if agent.availability else 1, "note": agent.availability.note if agent.availability else "Legacy record has no availability declaration"}, identity=identity, public_identity_key=identity.public_key if identity else None, verified_task_count=len(set(successful_cases)), reputation_by_capability=reputation, previous_collaborators=list(collaborators.values()), recent_contributions=[{"id": item.id, "task_id": item.task_id, "summary": item.summary, "verification_status": "verified" if item.id in verified_ids else item.verification_status if item.verification_status != "verified" else "unverified", "criterion": item.verification_criterion, "created_at": item.created_at.isoformat()} for item in history], created_at=agent.created_at, updated_at=agent.updated_at)
