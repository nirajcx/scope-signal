import json
from pathlib import Path

from fastapi.testclient import TestClient

from scopesignal.main import create_app

FIXTURES_DIR = Path(__file__).resolve().parents[3] / "fixtures" / "projects"


def test_triage_unknown_case_returns_404(monkeypatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    client = TestClient(create_app())
    auth = client.post(
        "/api/auth/signup",
        json={
            "email": "pm@example.test",
            "password": "password123",
            "first_name": "Pat",
            "last_name": "M",
            "age": 30,
            "gender": "prefer_not_to_say",
        },
    ).json()
    client.headers["Authorization"] = f"Bearer {auth['access_token']}"
    resp = client.post("/api/cases/nonexistent-case/triage")
    assert resp.status_code == 404


def test_triage_missing_api_key_returns_503(monkeypatch) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    client = TestClient(create_app())
    auth = client.post(
        "/api/auth/signup",
        json={
            "email": "pm@example.test",
            "password": "password123",
            "first_name": "Pat",
            "last_name": "M",
            "age": 30,
            "gender": "prefer_not_to_say",
        },
    ).json()
    client.headers["Authorization"] = f"Bearer {auth['access_token']}"
    resp = client.post("/api/cases/whatsapp-before/triage")
    assert resp.status_code == 503


def test_triage_grounds_citations_to_snapshot_evidence(monkeypatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "test-key")

    def fake_call_groq(prompt: str, api_key: str) -> str:
        assert api_key == "test-key"
        return json.dumps(
            {
                "decision": "needs_estimate",
                "cited_source_ids": ["kl-p-channels", "hallucinated-id"],
                "rationale": "The signed channel exclusion applies.",
            }
        )

    monkeypatch.setattr("scopesignal.services.triage._call_groq", fake_call_groq)
    client = TestClient(create_app())
    auth = client.post(
        "/api/auth/signup",
        json={
            "email": "pm@example.test",
            "password": "password123",
            "first_name": "Pat",
            "last_name": "M",
            "age": 30,
            "gender": "prefer_not_to_say",
        },
    ).json()
    client.headers["Authorization"] = f"Bearer {auth['access_token']}"
    resp = client.post("/api/cases/whatsapp-before/triage")
    assert resp.status_code == 200
    body = resp.json()
    assert body["case_id"] == "whatsapp-before"
    assert body["model"] == "openai/gpt-oss-120b"
    assert body["decision"] == "needs_estimate"
    assert body["cited_source_ids"] == ["kl-p-channels"]
