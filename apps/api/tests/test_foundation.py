import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from scopesignal.db.session import session_factory
from scopesignal.fixtures import load_cases
from scopesignal.main import create_app
from scopesignal.rag.context import build_context


def test_context_is_limited_to_the_selected_snapshot() -> None:
    cases = load_cases()
    before = build_context(cases["whatsapp-before"])
    after = build_context(cases["whatsapp-after"])
    assert before.query == after.query and before.snapshot_id != after.snapshot_id
    assert [s.source_id for s in before.candidates] == [
        "kl-p-email",
        "kl-p-channels",
        "kl-notes",
    ]
    assert after.candidates[:-1] == before.candidates
    assert after.candidates[-1].source_id == "kl-addendum"
    assert set(before.model_dump()) == {
        "project_id",
        "snapshot_id",
        "request_id",
        "query",
        "candidates",
    }


def test_session_rollback_on_close() -> None:
    engine = create_engine("sqlite://")
    try:
        sessions = session_factory(engine)
        with sessions.begin() as session:
            session.execute(text("CREATE TABLE sample (value INTEGER)"))
        with sessions() as session:
            session.execute(text("INSERT INTO sample VALUES (1)"))
        with sessions() as session:
            assert session.scalar(text("SELECT count(*) FROM sample")) == 0
    finally:
        engine.dispose()


def test_postgres_lifespan_configures_sessions_without_connecting(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SCOPESIGNAL_STORAGE", "postgres")
    with TestClient(create_app()) as client:
        assert client.get("/health").status_code == 200
        with client.app.state.session_factory() as session:
            assert isinstance(session, Session)
            assert session.get_bind().dialect.name == "postgresql"
