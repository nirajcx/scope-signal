from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from scopesignal.db.models import TaskRow
from scopesignal.main import create_app
from scopesignal.services.dispatch import dispatch_tasks


def test_webhook_replay_and_uncertain_delivery(monkeypatch) -> None:
    with TestClient(create_app()) as client:
        user = client.post(
            "/api/auth/signup",
            json={
                "email": "out@example.test",
                "password": "secret123",
                "first_name": "Local",
                "last_name": "QA",
                "age": 30,
                "gender": "prefer_not_to_say",
            },
        ).json()
        client.headers["Authorization"] = "Bearer " + user["access_token"]
        base = (
            "/api/projects/"
            + client.post("/api/projects", json={"name": "Dispatch"}).json()["id"]
        )
        receiver = MagicMock()
        receiver.open.return_value.__enter__.return_value.status = 200
        monkeypatch.setattr("urllib.request.build_opener", lambda *args: receiver)
        for expected in ("sent", "uncertain"):
            key = client.post(
                base + "/reviews",
                json={
                    "title": "Question",
                    "request": "Which channel?",
                    "decision": "clarify",
                    "rationale": "Which channel needs a confirmation?",
                    "evidence_ids": [],
                },
            ).json()["id"]
            client.post(
                base + "/reviews/" + key + "/resolve",
                json={"action": "approve", "revision": 1},
            ).raise_for_status()
            if expected == "uncertain":
                receiver.open.side_effect = TimeoutError()
            sessions = client.app.state.session_factory
            dispatch_tasks(sessions, "https://receiver.invalid/hook")
            count = receiver.open.call_count
            assert (
                receiver.open.call_args.args[0].get_header("Idempotency-key")
                == f"{key}:1"
            )
            assert dispatch_tasks(sessions, "https://receiver.invalid/hook") == 0
            assert receiver.open.call_count == count
            with sessions() as db:
                assert db.get_one(TaskRow, key).delivery == expected
