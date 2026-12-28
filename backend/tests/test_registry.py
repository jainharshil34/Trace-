import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from uuid import uuid4

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.agents.registry import find_agent, permitted
from app.database.models import Agent, AgentIdentity, AgentMessage, AgentPermission, AgentRelationship, AgentTask, AuditEvent, Contribution, ReputationEvent, utc_now
from app.identity.keys import AgentSigner, canonical_bytes
from app.main import create_app
from app.schemas.registry import InboxEnvelope, MessageEnvelope


@pytest.fixture
def registry_client(settings):
    settings.seed_synthetic_agents = True
    with TestClient(create_app(settings), client=("127.0.0.1", 50000)) as client:
        yield client


def agents(client):
    return {row["display_name"]: row for row in client.get("/api/registry/agents").json()["items"]}


def signed(client, sender, recipient, action="collaboration.request", task_id=None, scope=None, message_id=None, **changes):
    body = dict(message_id=message_id or uuid4(), sender_id=sender["id"], recipient_id=recipient["id"], sender_identity_id=sender["identity"]["id"], task_id=task_id or uuid4(), scope=scope or recipient["operational_scope"][0], action=action, issued_at=utc_now(), expires_at=utc_now() + timedelta(minutes=2), content={"summary": "Review fictional source observations", "claim_type": "unknown"})
    body.update(changes)
    envelope = MessageEnvelope(**body)
    return client.app.state.identities.signer_for(sender["id"]).sign(envelope)


def accepted_task(client):
    rows = agents(client)
    sender, recipient = rows["ORDERLY"], rows["STOCKWISE"]
    first = signed(client, sender, recipient)
    assert client.post("/api/network/messages", json=first.model_dump(mode="json")).status_code == 200
    reply = signed(client, recipient, sender, "collaboration.accept", task_id=first.envelope.task_id, scope=first.envelope.scope)
    assert client.post("/api/network/messages", json=reply.model_dump(mode="json")).status_code == 200
    return sender, recipient, first.envelope.task_id, first.envelope.scope


def registration_body(client):
    owner = client.get("/api/registry/organizations").json()["items"][0]
    return {"organization_id": owner["id"], "display_name": "LOCALTEST", "description": "Synthetic registration test agent", "agent_version": "1.2.0", "capabilities": [{"slug": "general-review", "name": "General review"}], "knowledge_domains": ["fictional records"], "operational_scope": ["test:local"], "permissions": [{"action": "message.receive", "scope": "network", "effect": "allow", "reason": "Local inbox receipt"}]}


def test_requested_seeds_are_idempotent_and_unrated(registry_client):
    rows = agents(registry_client)
    assert set(rows) == {"ORDERLY", "STOCKWISE", "TRANSIT", "PACKCHECK", "ROUTEIQ", "RETURNLY", "CATALOG", "DISPATCH"}
    assert len(registry_client.get("/api/registry/organizations").json()["items"]) == 6
    assert rows["ORDERLY"]["organization"]["name"] == "Northstar Retail"
    assert rows["STOCKWISE"]["organization"]["name"] == "Atlas Warehouse"
    assert rows["TRANSIT"]["organization"]["name"] == "Swift Logistics"
    assert len({tuple(row["allowed_actions"] + row["operational_scope"]) for row in rows.values()}) == 8
    for row in rows.values():
        assert row["identity"]["status"] == "active"
        assert row["identity"]["algorithm"] == "Ed25519"
        assert row["demonstrated_capabilities"] == []
        assert row["verified_task_count"] == 0
        assert row["previous_collaborators"] == row["recent_contributions"] == []
        assert all(value["score"] is None for value in row["reputation_by_capability"])
        assert "private_key" not in str(row)
    graph = registry_client.get("/api/network").json()
    assert graph["relationships"] == graph["requests"] == []


def test_registration_owner_and_duplicates(registry_client):
    body = registration_body(registry_client)
    created = registry_client.post("/api/registry/agents", json=body)
    assert created.status_code == 201
    profile = created.json()
    assert profile["organization"]["id"] == body["organization_id"]
    assert profile["agent_version"] == "1.2.0"
    assert profile["identity"]["public_key"] == profile["public_identity_key"]
    assert registry_client.post("/api/registry/agents", json=body).status_code == 409
    body["display_name"] = "localtest"
    assert registry_client.post("/api/registry/agents", json=body).status_code == 409
    body["display_name"] = "OTHER NAME"
    body["public_id"] = profile["public_id"]
    assert registry_client.post("/api/registry/agents", json=body).status_code == 409


@pytest.mark.parametrize("variant", ["owner", "duplicate_capability", "foreign_scope", "global_source", "verification_claim"])
def test_invalid_registration_is_atomic(registry_client, variant):
    body = registration_body(registry_client)
    if variant == "owner": body["organization_id"] = str(uuid4())
    if variant == "duplicate_capability": body["capabilities"] *= 2
    if variant == "foreign_scope": body["permissions"] = [{"action": "orders.read", "scope": "foreign:scope", "effect": "allow", "reason": "Invalid scope"}]
    if variant == "global_source": body["permissions"] = [{"action": "orders.read", "scope": "network", "effect": "allow", "reason": "Invalid broad access"}]
    if variant == "verification_claim": body["demonstrated_capabilities"] = ["general-review"]
    response = registry_client.post("/api/registry/agents", json=body)
    assert response.status_code in {404, 422}
    assert registry_client.get("/api/registry/agents").json()["total"] == 8


def test_authority_is_local_and_not_cross_site(registry_client, settings):
    body = registration_body(registry_client)
    assert registry_client.post("/api/registry/agents", json=body, headers={"Origin": "https://example.com"}).status_code == 403
    assert registry_client.post("/api/registry/agents", json=body, headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
    settings.seed_synthetic_agents = False
    with TestClient(create_app(settings), client=("198.51.100.20", 50000)) as remote:
        assert remote.post("/api/registry/agents", json=body).status_code == 403


def test_filters_availability_and_distinct_owner_scopes(registry_client):
    rows = agents(registry_client)
    assert registry_client.get("/api/registry/agents", params={"q": "packing"}).json()["total"] == 2
    assert registry_client.get("/api/registry/agents", params={"capability": "sku-mapping"}).json()["items"][0]["display_name"] == "STOCKWISE"
    assert registry_client.get("/api/registry/agents", params={"demonstrated": True}).json()["total"] == 0
    assert registry_client.get("/api/registry/agents", params={"organization_id": rows["STOCKWISE"]["organization"]["id"]}).json()["total"] == 2
    path = f"/api/registry/agents/{rows['ROUTEIQ']['id']}/availability"
    assert registry_client.patch(path, json={"status": "busy", "note": "Owner-declared synthetic capacity"}).status_code == 200
    assert registry_client.get("/api/registry/agents", params={"availability": "busy"}).json()["items"][0]["display_name"] == "ROUTEIQ"
    with registry_client.app.state.session_factory() as session:
        orbit = find_agent(session, rows["ROUTEIQ"]["id"])
        assert permitted(orbit, "carrier.read", "carrier:orbit")
        assert not permitted(orbit, "carrier.read", "carrier:swift")
        assert not permitted(orbit, "orders.read", "retail:northstar")


def test_message_integrity_and_single_delivery(registry_client):
    rows = agents(registry_client)
    packet = signed(registry_client, rows["ORDERLY"], rows["STOCKWISE"])
    public = Ed25519PublicKey.from_public_bytes(base64.b64decode(rows["ORDERLY"]["public_identity_key"]))
    public.verify(base64.b64decode(packet.signature), canonical_bytes(packet.envelope))
    tampered = packet.model_dump(mode="json")
    tampered["envelope"]["content"]["summary"] = "Altered fictional claim"
    assert registry_client.post("/api/network/messages", json=tampered).status_code == 401
    assert registry_client.get("/api/network").json()["requests"] == []
    response = registry_client.post("/api/network/messages", json=packet.model_dump(mode="json"))
    assert response.status_code == 200
    assert response.json()["duplicate"] is False
    duplicate = registry_client.post("/api/network/messages", json=packet.model_dump(mode="json"))
    assert duplicate.json()["duplicate"] is True
    with registry_client.app.state.session_factory() as session:
        assert session.scalar(select(func.count()).select_from(AgentMessage)) == 1
        assert session.scalar(select(func.count()).select_from(AuditEvent).where(AuditEvent.event_type == "message.dispatched")) == 1
        assert session.scalar(select(func.count()).select_from(Contribution)) == 0


def test_concurrent_identical_messages_are_idempotent(registry_client):
    rows = agents(registry_client)
    packet = signed(registry_client, rows["ORDERLY"], rows["STOCKWISE"]).model_dump(mode="json")
    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(pool.map(lambda _: registry_client.post("/api/network/messages", json=packet), range(4)))
    assert [response.status_code for response in responses] == [200] * 4
    assert sum(not response.json()["duplicate"] for response in responses) == 1


def test_reused_message_identifier_with_different_content_conflicts(registry_client):
    rows = agents(registry_client)
    first = signed(registry_client, rows["ORDERLY"], rows["STOCKWISE"])
    assert registry_client.post("/api/network/messages", json=first.model_dump(mode="json")).status_code == 200
    changed = first.envelope.model_copy(update={"content": first.envelope.content.model_copy(update={"summary": "Different request"})})
    second = registry_client.app.state.identities.signer_for(rows["ORDERLY"]["id"]).sign(changed)
    assert registry_client.post("/api/network/messages", json=second.model_dump(mode="json")).status_code == 409


@pytest.mark.parametrize("variant", ["expired", "future", "unknown_recipient", "wrong_scope", "unknown_task"])
def test_rejected_envelopes_do_not_dispatch(registry_client, variant):
    rows = agents(registry_client)
    changes = {}
    if variant == "expired": changes.update(issued_at=utc_now() - timedelta(minutes=4), expires_at=utc_now() - timedelta(minutes=1))
    if variant == "future": changes.update(issued_at=utc_now() + timedelta(minutes=1), expires_at=utc_now() + timedelta(minutes=2))
    if variant == "unknown_recipient": changes["recipient_id"] = str(uuid4())
    if variant == "wrong_scope": changes["scope"] = "carrier:orbit"
    if variant == "unknown_task": changes["action"] = "evidence.request"
    packet = signed(registry_client, rows["ORDERLY"], rows["STOCKWISE"], **changes)
    response = registry_client.post("/api/network/messages", json=packet.model_dump(mode="json"))
    assert response.status_code in {401, 403, 404}
    with registry_client.app.state.session_factory() as session:
        assert session.scalar(select(func.count()).select_from(AgentMessage)) == 0


def test_nonparticipant_and_explicit_deny_override_valid_identity(registry_client):
    sender, recipient, task_id, scope = accepted_task(registry_client)
    outsider = agents(registry_client)["TRANSIT"]
    packet = signed(registry_client, outsider, recipient, "clarification.request", task_id=task_id, scope=scope)
    assert registry_client.post("/api/network/messages", json=packet.model_dump(mode="json")).status_code == 403
    with registry_client.app.state.session_factory() as session:
        session.add(AgentPermission(agent_id=recipient["id"], action="evidence.provide", scope=scope, effect="deny", reason="Owner explicitly paused evidence supply"))
        session.commit()
    packet = signed(registry_client, recipient, sender, "evidence.provide", task_id=task_id, scope=scope)
    assert registry_client.post("/api/network/messages", json=packet.model_dump(mode="json")).status_code == 403
    assert registry_client.get(f"/api/registry/agents/{recipient['id']}").json()["verified_task_count"] == 0


def test_recipient_availability_blocks_requests(registry_client):
    rows = agents(registry_client)
    recipient = rows["STOCKWISE"]
    assert registry_client.patch(f"/api/registry/agents/{recipient['id']}/availability", json={"status": "paused"}).status_code == 200
    packet = signed(registry_client, rows["ORDERLY"], recipient)
    assert registry_client.post("/api/network/messages", json=packet.model_dump(mode="json")).status_code == 409


def test_inbox_reads_are_bound_to_owner(registry_client):
    rows = agents(registry_client)
    packet = signed(registry_client, rows["ORDERLY"], rows["STOCKWISE"])
    registry_client.post("/api/network/messages", json=packet.model_dump(mode="json"))
    def inbox(agent):
        envelope = InboxEnvelope(sender_id=agent["id"], sender_identity_id=agent["identity"]["id"], request_id=uuid4(), issued_at=utc_now(), expires_at=utc_now() + timedelta(minutes=1))
        return registry_client.app.state.identities.signer_for(agent["id"]).sign(envelope)
    own = inbox(rows["STOCKWISE"])
    assert len(registry_client.post("/api/network/inbox/read", json=own.model_dump(mode="json")).json()["items"]) == 1
    sender_read = inbox(rows["ORDERLY"])
    assert registry_client.post("/api/network/inbox/read", json=sender_read.model_dump(mode="json")).json()["items"] == []
    tampered = sender_read.model_dump(mode="json")
    tampered["envelope"]["sender_id"] = rows["STOCKWISE"]["id"]
    assert registry_client.post("/api/network/inbox/read", json=tampered).status_code == 401


def test_key_rotation_and_revocation_do_not_change_permissions_or_reputation(registry_client):
    rows = agents(registry_client)
    sender = rows["ORDERLY"]
    old_packet = signed(registry_client, sender, rows["STOCKWISE"])
    rotated = registry_client.post(f"/api/registry/agents/{sender['id']}/identity/rotate").json()
    assert rotated["identity"]["epoch"] == sender["identity"]["epoch"] + 1
    assert rotated["public_identity_key"] != sender["public_identity_key"]
    assert rotated["permissions"] == sender["permissions"]
    assert rotated["reputation_by_capability"] == sender["reputation_by_capability"]
    assert registry_client.post("/api/network/messages", json=old_packet.model_dump(mode="json")).status_code == 401
    current = signed(registry_client, rotated, rows["STOCKWISE"])
    assert registry_client.post(f"/api/registry/agents/{sender['id']}/identity/revoke").json()["identity"]["status"] == "revoked"
    assert registry_client.post("/api/network/messages", json=current.model_dump(mode="json")).status_code == 401


def test_profiles_and_availability_persist_while_keys_rotate(settings):
    settings.seed_synthetic_agents = True
    with TestClient(create_app(settings), client=("127.0.0.1", 50000)) as first:
        row = agents(first)["ORDERLY"]
        old_key = row["public_identity_key"]
        first.patch(f"/api/registry/agents/{row['id']}/availability", json={"status": "busy", "note": "Persistent owner note"})
    with TestClient(create_app(settings), client=("127.0.0.1", 50000)) as second:
        rows = agents(second)
        assert len(rows) == 8
        assert rows["ORDERLY"]["id"] == row["id"]
        assert rows["ORDERLY"]["public_id"] == row["public_id"]
        assert rows["ORDERLY"]["public_identity_key"] != old_key
        assert rows["ORDERLY"]["availability"]["note"] == "Persistent owner note"


def test_unverified_relationships_and_contributions_never_become_verified_history(registry_client):
    sender, recipient, task_id, _scope = accepted_task(registry_client)
    with registry_client.app.state.session_factory() as session:
        recipient_model = find_agent(session, recipient["id"])
        capability = recipient_model.capabilities[0]
        contribution = Contribution(agent_id=recipient["id"], task_id=str(task_id), capability_id=capability.id, summary="Synthetic verifier fixture: no operational result", verification_status="unverified")
        session.add(contribution); session.flush()
        session.add(AgentRelationship(source_agent_id=sender["id"], target_agent_id=recipient["id"], task_id=str(task_id), contribution_id=contribution.id, verified_at=utc_now()))
        session.commit()
        contribution_id = contribution.id
    assert registry_client.get("/api/network").json()["relationships"] == []
    assert registry_client.get(f"/api/registry/agents/{recipient['id']}").json()["demonstrated_capabilities"] == []
    # An internal fixture represents a future trusted validator, never an agent claim.
    with registry_client.app.state.session_factory() as session:
        contribution = session.get(Contribution, contribution_id)
        contribution.verification_status = "verified"
        contribution.verification_criterion = "Explicit synthetic test-only validator fixture"
        contribution.verified_at = utc_now()
        session.get(AgentTask, str(task_id)).status = "completed"
        session.add(ReputationEvent(agent_id=recipient["id"], contribution_id=contribution_id, criterion="Synthetic verified contribution fixture", delta=2))
        session.commit()
    assert registry_client.get("/api/network").json()["relationships"] == [] # Legacy status flags without an evidence-backed assessment cannot grant competence.
    row = registry_client.get(f"/api/registry/agents/{recipient['id']}").json()
    assert row["verified_task_count"] == 0
    assert row["demonstrated_capabilities"] == []
    assert row["previous_collaborators"] == []
    assert all(c['status']=='UNPROVEN' for c in row['reputation_by_capability'])


def test_unknown_sender_cannot_self_assert_registration(registry_client):
    recipient = agents(registry_client)["STOCKWISE"]
    unauthorized = AgentSigner(str(uuid4()), str(uuid4()), Ed25519PrivateKey.generate())
    envelope = MessageEnvelope(message_id=uuid4(), sender_id=unauthorized.agent_id, sender_identity_id=unauthorized.identity_id, recipient_id=recipient["id"], task_id=uuid4(), scope=recipient["operational_scope"][0], action="collaboration.request", issued_at=utc_now(), expires_at=utc_now() + timedelta(minutes=1), content={"summary": "Unregistered synthetic sender"})
    response = registry_client.post("/api/network/messages", json=unauthorized.sign(envelope).model_dump(mode="json"))
    assert response.status_code == 401
    assert response.json()["code"] == "identity_binding"


def test_expired_identity_rejects_otherwise_fresh_message(registry_client):
    rows = agents(registry_client)
    packet = signed(registry_client, rows["ORDERLY"], rows["STOCKWISE"])
    with registry_client.app.state.session_factory() as session:
        session.get(AgentIdentity, rows["ORDERLY"]["identity"]["id"]).expires_at = utc_now() - timedelta(seconds=1)
        session.commit()
    response = registry_client.post("/api/network/messages", json=packet.model_dump(mode="json"))
    assert response.status_code == 401
    assert response.json()["code"] == "identity_inactive"


def test_pending_requests_consume_declared_capacity(registry_client):
    rows = agents(registry_client)
    responses = [registry_client.post("/api/network/messages", json=signed(registry_client, rows["ORDERLY"], rows["STOCKWISE"]).model_dump(mode="json")) for _ in range(3)]
    assert [response.status_code for response in responses] == [200, 200, 409]
    assert len(registry_client.get("/api/network").json()["requests"]) == 2


def test_organization_registration_rejects_duplicate_identity(registry_client):
    body = {"name": "Synthetic Test Organization", "slug": "synthetic-test-organization"}
    assert registry_client.post("/api/registry/organizations", json=body, headers={"Origin": "http://testserver"}).status_code == 201
    assert registry_client.post("/api/registry/organizations", json=body).status_code == 409
    body.update(slug="another-slug", name="synthetic test organization")
    assert registry_client.post("/api/registry/organizations", json=body).status_code == 409


def test_committed_messages_survive_runtime_restart_and_new_keys(settings):
    settings.seed_synthetic_agents = True
    with TestClient(create_app(settings), client=("127.0.0.1", 50000)) as first:
        rows = agents(first)
        packet = signed(first, rows["ORDERLY"], rows["STOCKWISE"])
        assert first.post("/api/network/messages", json=packet.model_dump(mode="json")).status_code == 200
        recipient_id = rows["STOCKWISE"]["id"]
    with TestClient(create_app(settings), client=("127.0.0.1", 50000)) as second:
        recipient = agents(second)["STOCKWISE"]
        assert recipient["id"] == recipient_id
        envelope = InboxEnvelope(sender_id=recipient_id, sender_identity_id=recipient["identity"]["id"], request_id=uuid4(), issued_at=utc_now(), expires_at=utc_now() + timedelta(minutes=1))
        read = second.app.state.identities.signer_for(recipient_id).sign(envelope)
        result = second.post("/api/network/inbox/read", json=read.model_dump(mode="json")).json()["items"]
        assert len(result) == 1
        assert result[0]["id"] == str(packet.envelope.message_id)
        assert second.post("/api/network/messages", json=packet.model_dump(mode="json")).status_code == 401
