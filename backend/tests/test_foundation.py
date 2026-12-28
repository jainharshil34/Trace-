import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import inspect

from app import __version__
from app.core.config import Settings
from app.database.models import Agent, Base
from app.agents.registry import add_organization, register_agent
from app.schemas.registry import OrganizationCreate, AgentRegistration
from app.main import create_app


@pytest.mark.parametrize("path", ["/health", "/api/health"])
def test_health(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "trace", "version": __version__}


def test_database_initialization_and_persistence(settings):
    for iteration in range(2):
        with TestClient(create_app(settings)) as client:
            assert client.get("/api/ready").json() == {"status": "ready", "database": "connected"}
            with client.app.state.session_factory() as session:
                assert set(inspect(session.bind).get_table_names()) == set(Base.metadata.tables) | {"alembic_version"}
                if iteration == 0:
                    organization = add_organization(session, OrganizationCreate(name="Fictional owner", slug="fictional-owner"))
                    register_agent(session, client.app.state.identities, AgentRegistration(organization_id=organization.id, display_name="Synthetic agent", description="Synthetic persistence test", capabilities=[{"slug": "general-review", "name": "General review"}], knowledge_domains=["synthetic"], operational_scope=["test:local"], permissions=[{"action": "message.receive", "scope": "network", "effect": "allow", "reason": "Test inbox policy"}]))
                    session.commit()
            assert client.get("/api/overview").json()["agents"] == 1
    assert settings.database_path.exists()


@pytest.mark.parametrize("resource", ["agents", "investigations", "evidence", "trust", "simulations"])
def test_collections_are_empty_without_seeded_data(client, resource):
    response = client.get(f"/api/{resource}")
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "capability": "read_only_foundation"}


def test_overview_has_real_zero_counts(client):
    assert client.get("/api/overview").json() == {
        "agents": 0, "investigations": 0, "evidence": 0, "contributions": 0, "simulations": 0,
        "active_collaborations": 0, "assessed_work": 0, "verified_contributions": 0
    }


def test_cors_allows_only_explicit_local_origin(client):
    allowed = client.options("/api/assist/plan", headers={
        "Origin": "http://127.0.0.1:5173", "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    })
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"
    rejected = client.options("/api/assist/plan", headers={
        "Origin": "https://example.com", "Access-Control-Request-Method": "POST",
    })
    assert rejected.status_code == 400
    assert "access-control-allow-origin" not in rejected.headers


@pytest.mark.parametrize("kwargs", [
    {"ollama_base_url": "https://example.com"},
    {"ollama_base_url": "http://person:secret@localhost:11434"},
    {"cors_origins": ["*"]},
    {"cors_origins": ["https://example.com"]},
])
def test_configuration_rejects_remote_or_credentialed_origins(kwargs):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **kwargs)


def test_default_fallback_is_explicit_and_does_not_execute(client):
    response = client.post("/api/assist/plan", json={"objective": "Review a missing item in an order"})
    assert response.status_code == 200
    assert response.json()["mode"] == "deterministic"
    assert response.json()["fallback_reason"] == "disabled"
    assert response.json()["executed"] is False
    assert response.json()["capabilities"] == ["order_records", "packing_records", "carrier_records"]
    assert client.get("/api/overview").json()["investigations"] == 0


def test_settings_expose_configuration_without_secrets(client):
    data = client.get("/api/settings").json()
    assert data["synthetic_only"] is True
    assert data["autonomous_execution"] is True
    assert data["ollama_model"] == "qwen3.5:4b"
    assert not any(key in data for key in ("password", "api_key", "database_path"))


def test_planner_rejects_empty_objective(client):
    assert client.post("/api/assist/plan", json={"objective": ""}).status_code == 422
