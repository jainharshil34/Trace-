import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.services import local_ai


@pytest.mark.parametrize("outcome", ["valid", "malformed", "unavailable"])
def test_local_model_output_is_validated_or_falls_back(settings, monkeypatch, outcome):
    settings.ollama_enabled = True
    original_client = httpx.AsyncClient

    def handler(request):
        assert str(request.url) == "http://127.0.0.1:11434/api/chat"
        if outcome == "unavailable":
            raise httpx.ConnectError("Local test model unavailable", request=request)
        content = ('{"capabilities":["general_review"],"reason":"Policy: general review requested."}'
                   if outcome == "valid" else '{"capabilities":["invented_tool"],"reason":"Invalid"}')
        return httpx.Response(200, json={"message": {"content": content}})

    monkeypatch.setattr(local_ai.httpx, "AsyncClient", lambda **kwargs: original_client(
        transport=httpx.MockTransport(handler), **kwargs
    ))
    with TestClient(create_app(settings)) as client:
        response = client.post("/api/assist/plan", json={"objective": "Review a synthetic objective"})
    assert response.status_code == 200
    result = response.json()
    assert result["mode"] == ("ollama" if outcome == "valid" else "deterministic")
    assert result["fallback_reason"] == (None if outcome == "valid" else "unavailable_or_invalid")
    assert result["executed"] is False
