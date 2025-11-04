import os
import asyncio
from fastapi.testclient import TestClient

os.environ.setdefault("TEST_MODE", "1")
os.environ.setdefault("DISABLE_QDRANT", "1")
os.environ.setdefault("LITEMAAS_MOCK", "1")

from app.main import app  # noqa: E402


client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert "ok" in data


def test_ask():
    resp = client.post("/api/ask", json={"message": "What are Red Hat values?"})
    assert resp.status_code == 200
    data = resp.json()
    assert "answer" in data
    assert isinstance(data["answer"], str)


