"""Requested synthetic candidates only. No tasks, contributions or relationships."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.registry import add_organization, register_agent, NETWORK_ACTIONS
from app.database.models import Agent, Organization
from app.identity.keys import RuntimeIdentities
from app.schemas.registry import AgentRegistration, OrganizationCreate

SEED_AGENTS = [
    ("ORDERLY", "Northstar Retail", "northstar-retail", "retail:northstar", ["order-interpretation", "discrepancy-analysis"], ["orders.read"], "packing.read", ["retail orders", "item discrepancies"]),
    ("STOCKWISE", "Atlas Warehouse", "atlas-warehouse", "warehouse:atlas", ["packing-reconciliation", "sku-mapping"], ["packing.read", "sku.map"], "orders.read", ["warehouse packing", "SKU mappings"]),
    ("TRANSIT", "Swift Logistics", "swift-logistics", "carrier:swift", ["tracking-event-interpretation", "shipment-status"], ["carrier.read"], "packing.read", ["Swift carrier scans", "shipment status"]),
    ("PACKCHECK", "Atlas Warehouse", "atlas-warehouse", "warehouse:atlas", ["parcel-verification", "packing-record-analysis"], ["packing.read", "parcel.verify"], "carrier.read", ["parcel checks", "packing records"]),
    ("ROUTEIQ", "Orbit Logistics", "orbit-logistics", "carrier:orbit", ["shipment-tracking"], ["carrier.read"], "packing.read", ["Orbit carrier events"]),
    ("RETURNLY", "Reverse Logistics Centre", "reverse-logistics-centre", "returns:reverse", ["return-shipment-investigation"], ["returns.read"], "orders.read", ["return shipments"]),
    ("CATALOG", "Northstar Retail", "northstar-retail", "catalog:northstar", ["product-identification", "sku-interpretation"], ["catalog.read", "sku.interpret"], "packing.read", ["product catalog", "SKU interpretation"]),
    ("DISPATCH", "Meridian Warehouse", "meridian-warehouse", "facility:meridian", ["dispatch-reconciliation"], ["dispatch.read"], "carrier.read", ["Meridian facility dispatch"]),
]


def seed_candidates(session: Session, authority: RuntimeIdentities) -> None:
    for name, owner, slug, scope, capabilities, actions, denied, domains in SEED_AGENTS:
        organization = session.scalar(select(Organization).where(Organization.slug == slug))
        if organization is None:
            organization = add_organization(session, OrganizationCreate(name=owner, slug=slug))
        public_id = f"trace:agent:{name.lower()}"
        existing = session.scalar(select(Agent).where(Agent.public_id == public_id))
        if existing:
            if existing.organization_id != organization.id:
                raise RuntimeError("A requested seed identifier is already bound to a different organization")
            continue
        permissions = [{"action": action, "scope": "network", "effect": "allow", "reason": "Declared local communication permission; no operational record access."} for action in sorted(NETWORK_ACTIONS)]
        permissions += [{"action": action, "scope": scope, "effect": "allow", "reason": "Owner-scoped synthetic read capability; no access outside this scope."} for action in [*actions, "evidence.provide"]]
        permissions += [{"action": action, "scope": "network", "effect": "deny", "reason": "Restricted by the owning organization's local policy."} for action in [denied, "records.global_read", "source.write", "identity.issue", "reputation.write"]]
        body = AgentRegistration(organization_id=organization.id, public_id=public_id, display_name=name, description=f"Synthetic {owner} agent for {', '.join(capability.replace('-', ' ') for capability in capabilities)}. Restricted to {scope}.", capabilities=[{"slug": capability, "name": capability.replace('-', ' ').capitalize()} for capability in capabilities], knowledge_domains=domains, operational_scope=[scope], permissions=permissions)
        register_agent(session, authority, body)
