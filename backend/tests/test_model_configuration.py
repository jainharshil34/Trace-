from app.core.config import Settings
from app.services.model_configuration import ModelConfiguration, choose_default_model


def test_new_environment_names_and_old_settings_are_supported(monkeypatch):
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    monkeypatch.setenv("TRACE_MODEL", "qwen3.5:2b")
    monkeypatch.setenv("TRACE_LIGHT_MODEL", "qwen3.5:2b")
    monkeypatch.setenv("TRACE_PRIMARY_MODEL", "qwen3.5:4b")
    monkeypatch.setenv("TRACE_ADVANCED_MODEL", "qwen3.5:9b")
    monkeypatch.setenv("TRACE_INFERENCE_TIMEOUT", "120")
    monkeypatch.setenv("TRACE_EXECUTION_MODE", "auto")
    config = ModelConfiguration.from_settings(
        Settings(ollama_enabled=True, _env_file=None)
    )
    assert config.active_model == "qwen3.5:2b"
    assert config.inference_timeout == 120
    assert config.max_loaded_models == 1
    assert config.keep_alive == 0


def test_default_selection_requires_two_measured_successes():
    results = [
        {
            "model": "qwen3.5:4b",
            "status": "passed",
            "text": {"success": True, "latency_seconds": 8},
            "structured": {"success": False, "latency_seconds": 8},
        },
        {
            "model": "qwen3.5:2b",
            "status": "passed",
            "text": {"success": True, "latency_seconds": 5},
            "structured": {"success": True, "latency_seconds": 6},
        },
    ]
    assert choose_default_model(results)[0] == "qwen3.5:2b"
    assert choose_default_model([])[0] is None


def test_explicit_ollama_mode_and_active_model_are_reported(settings):
    from app.main import create_app
    from fastapi.testclient import TestClient

    settings.execution_mode = "ollama"
    settings.active_model = "qwen3.5:2b"
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/settings").json()
    assert response["ollama_enabled"] is True
    assert response["ollama_model"] == "qwen3.5:2b"


def test_deterministic_mode_is_explicit_without_a_model():
    assert (
        ModelConfiguration.from_settings(Settings(_env_file=None)).execution_mode
        == "deterministic"
    )
    assert (
        ModelConfiguration.from_settings(
            Settings(
                ollama_enabled=True, execution_mode="deterministic", _env_file=None
            )
        ).execution_mode
        == "deterministic"
    )
