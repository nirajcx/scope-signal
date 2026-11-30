"""Tests for evidence file embedding progress, project-isolated retrieval, and LangGraph chat."""

from __future__ import annotations

import base64

from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from scopesignal.main import create_app
from scopesignal.rag.chunker import chunk_sections, extract_text
from scopesignal.rag.reranker import LexicalReranker
from scopesignal.rag.retrieval import RetrievedChunk


def _signup(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post(
        "/api/auth/signup",
        json={
            "email": email,
            "password": "development-only",
            "first_name": "Test",
            "last_name": "User",
            "age": 28,
            "gender": "prefer_not_to_say",
        },
    )
    assert resp.status_code == 200
    return {"Authorization": "Bearer " + resp.json()["access_token"]}


def test_chunk_sections_preserves_paragraphs() -> None:
    content = b"Section 1\n\nWhatsApp receipt is included in phase 1.\n\nSection 2\n\nSMS requires estimate."
    sections = extract_text("addendum.txt", content)
    chunks = chunk_sections(sections, "addendum.txt", max_chars=70, overlap=10)
    assert len(chunks) >= 2
    assert all(c.embed_text.startswith("File: addendum.txt") for c in chunks)


def test_reranker_reorders_candidates() -> None:
    chunks = [
        RetrievedChunk(
            chunk_id="c1",
            file_id="f1",
            source_id=None,
            filename="notes.txt",
            chunk_index=0,
            content="General meeting schedule for Tuesday.",
            metadata={},
            score=0.80,
        ),
        RetrievedChunk(
            chunk_id="c2",
            file_id="f2",
            source_id=None,
            filename="addendum.txt",
            chunk_index=0,
            content="WhatsApp receipt template is included in Phase 1.",
            metadata={},
            score=0.75,
        ),
    ]
    reranked = LexicalReranker().rerank("WhatsApp receipt phase 1", chunks, top_k=1)
    assert len(reranked) == 1
    assert reranked[0].chunk_id == "c2"


def test_upload_embedding_progress_and_project_chat(monkeypatch) -> None:
    monkeypatch.setenv("EMBEDDING_PROVIDER", "mock")
    monkeypatch.setenv("RERANKER_PROVIDER", "mock")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    with TestClient(create_app()) as client:
        owner = _signup(client, "rag-owner@example.test")
        outsider = _signup(client, "rag-outsider@example.test")

        proj_a = client.post(
            "/api/projects", json={"name": "Alpha"}, headers=owner
        ).json()
        proj_b = client.post(
            "/api/projects", json={"name": "Beta"}, headers=owner
        ).json()

        upload_resp = client.post(
            f"/api/projects/{proj_a['id']}/files?filename=scope.txt",
            content=b"Phase 1 covers one WhatsApp receipt template after payment.",
            headers={**owner, "Content-Type": "application/octet-stream"},
        )
        assert upload_resp.status_code == 201
        file_id = upload_resp.json()["id"]

        files = client.get(f"/api/projects/{proj_a['id']}/files", headers=owner).json()
        assert len(files) == 1
        assert files[0]["id"] == file_id
        assert files[0]["embedding_status"] == "ready"
        assert files[0]["embedding_progress"] == 100
        assert files[0]["chunk_count"] >= 1

        # Outsider cannot access project chat
        assert (
            client.get(
                f"/api/projects/{proj_a['id']}/chat", headers=outsider
            ).status_code
            == 404
        )
        assert (
            client.post(
                f"/api/projects/{proj_a['id']}/chat",
                json={"question": "What is covered?"},
                headers=outsider,
            ).status_code
            == 404
        )

        # Missing GROQ_API_KEY returns 503
        assert (
            client.post(
                f"/api/projects/{proj_a['id']}/chat",
                json={"question": "Is WhatsApp included?"},
                headers=owner,
            ).status_code
            == 503
        )

        # Mock Groq LLM for offline LangGraph verification
        fake_llm = GenericFakeChatModel(
            messages=iter(
                [
                    AIMessage(
                        content="Yes, one WhatsApp receipt template is covered [1]."
                    )
                ]
            )
        )
        monkeypatch.setattr(
            "scopesignal.rag.graph._default_groq_llm",
            lambda temperature=0.1: fake_llm,
        )

        chat_resp = client.post(
            f"/api/projects/{proj_a['id']}/chat",
            json={"question": "Is WhatsApp included?"},
            headers=owner,
        )
        assert chat_resp.status_code == 200
        body = chat_resp.json()
        assert "[1]" in body["assistant_message"]["content"]
        citations = body["assistant_message"]["citations"]
        assert len(citations) == 1
        assert citations[0]["file_id"] == file_id
        assert citations[0]["filename"] == "scope.txt"
        assert "WhatsApp receipt" in citations[0]["excerpt"]

        # Project B has no files -> no citations from Project A
        fake_llm_b = GenericFakeChatModel(messages=iter([AIMessage(content="Unused")]))
        monkeypatch.setattr(
            "scopesignal.rag.graph._default_groq_llm",
            lambda temperature=0.1: fake_llm_b,
        )
        chat_b = client.post(
            f"/api/projects/{proj_b['id']}/chat",
            json={"question": "Is WhatsApp included?"},
            headers=owner,
        )
        assert chat_b.status_code == 200
        assert chat_b.json()["assistant_message"]["citations"] == []

        # History persists and clears cleanly
        history = client.get(f"/api/projects/{proj_a['id']}/chat", headers=owner).json()
        assert len(history) == 2

        # Streaming endpoint with custom temperature
        stream_llm = GenericFakeChatModel(
            messages=iter(
                [AIMessage(content="Phase 1 covers one WhatsApp template [1].")]
            )
        )
        monkeypatch.setattr(
            "scopesignal.rag.graph._default_groq_llm",
            lambda temperature=0.1: stream_llm,
        )
        stream_resp = client.post(
            f"/api/projects/{proj_a['id']}/chat/stream",
            json={"question": "Confirm WhatsApp?", "temperature": 0.6},
            headers=owner,
        )
        assert stream_resp.status_code == 200
        assert "text/event-stream" in stream_resp.headers["content-type"]
        body_text = stream_resp.text
        assert '"type": "token"' in body_text
        assert '"type": "done"' in body_text
        assert '"filename": "scope.txt"' in body_text

        assert (
            client.delete(
                f"/api/projects/{proj_a['id']}/chat", headers=owner
            ).status_code
            == 200
        )
        assert (
            client.get(f"/api/projects/{proj_a['id']}/chat", headers=owner).json() == []
        )

        # Sidebar /api/chats/{chat_id}/stream works for both general and project-scoped chat
        chat = client.post(
            "/api/chats", json={"title": "New Chat"}, headers=owner
        ).json()
        sidebar_llm = GenericFakeChatModel(
            messages=iter(
                [
                    AIMessage(
                        content="Hello! Based on your file [1], WhatsApp is in Phase 1."
                    )
                ]
            )
        )
        monkeypatch.setattr(
            "scopesignal.rag.graph._default_groq_llm",
            lambda temperature=0.1: sidebar_llm,
        )
        sidebar_stream = client.post(
            f"/api/chats/{chat['chat_id']}/stream",
            json={
                "content": "Hi, check WhatsApp?",
                "project_id": proj_a["id"],
                "temperature": 0.4,
            },
            headers=owner,
        )
        assert sidebar_stream.status_code == 200
        assert "text/event-stream" in sidebar_stream.headers["content-type"]
        assert '"type": "token"' in sidebar_stream.text
        assert '"type": "done"' in sidebar_stream.text
        assert '"filename": "scope.txt"' in sidebar_stream.text


def test_audio_transcribe_endpoint(monkeypatch) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    sample_b64 = base64.b64encode(b"fake-webm-bytes").decode("ascii")

    with TestClient(create_app()) as client:
        assert (
            client.post(
                "/api/audio/transcribe", json={"audio_base64": sample_b64}
            ).status_code
            == 401
        )
        owner = _signup(client, "voice-owner@example.test")
        assert (
            client.post(
                "/api/audio/transcribe",
                json={"audio_base64": sample_b64},
                headers=owner,
            ).status_code
            == 503
        )

        monkeypatch.setenv("GROQ_API_KEY", "test-key")

        class _FakeResponse:
            def raise_for_status(self) -> None:
                return None

            def json(self) -> dict[str, str]:
                return {"text": "Is WhatsApp included in phase 1?"}

        class _FakeClient:
            def __init__(self, *args, **kwargs) -> None:
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args) -> None:
                return None

            def post(self, *args, **kwargs):
                return _FakeResponse()

        monkeypatch.setattr("scopesignal.api.audio.httpx.Client", _FakeClient)
        resp = client.post(
            "/api/audio/transcribe",
            json={"audio_base64": sample_b64, "filename": "voice.webm"},
            headers=owner,
        )
        assert resp.status_code == 200
        assert resp.json() == {"text": "Is WhatsApp included in phase 1?"}
