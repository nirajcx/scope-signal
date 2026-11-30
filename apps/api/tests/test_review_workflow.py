from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from scopesignal.db.models import RevisionRow
from scopesignal.main import create_app


def account(client: TestClient, email: str) -> dict[str, str]:
    r = client.post(
        "/api/auth/signup",
        json={
            "email": email,
            "password": "development-only",
            "first_name": "Demo",
            "last_name": "Reviewer",
            "age": 32,
            "gender": "prefer_not_to_say",
        },
    )
    assert r.status_code == 200
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def test_project_membership_revision_and_tasks() -> None:
    with TestClient(create_app()) as client:
        owner = account(client, "owner@example.test")
        member = account(client, "pm@example.test")
        outsider = account(client, "outsider@example.test")
        project = client.post(
            "/api/projects", json={"name": "Client A"}, headers=owner
        ).json()
        base = "/api/projects/" + project["id"]
        assert client.get(base).status_code == 401
        assert client.get(base, headers=outsider).status_code == 404
        assert (
            client.post(
                base + "/members", json={"email": "pm@example.test"}, headers=owner
            ).status_code
            == 200
        )
        assert (
            client.post(
                base + "/members",
                json={"email": "outsider@example.test"},
                headers=member,
            ).status_code
            == 403
        )
        source = {
            "document_id": "proposal",
            "version": "1",
            "title": "Scope",
            "reference": "§ 3",
            "status": "signed",
            "source_type": "proposal",
            "applicability": "checkout",
            "excerpt": "Email is included.",
        }
        first = client.post(base + "/sources", json=source, headers=owner).json()[
            "source_id"
        ]
        assert (
            client.post(base + "/sources", json=source, headers=owner).json()[
                "source_id"
            ]
            == first
        )
        assert (
            client.post(
                base + "/sources",
                json={**source, "excerpt": "Different"},
                headers=owner,
            ).status_code
            == 409
        )
        draft = {
            "title": "Receipt",
            "request": "Please confirm the order.",
            "decision": "clarify",
            "rationale": "Which channel?",
            "evidence_ids": [],
        }
        review = (
            base
            + "/reviews/"
            + client.post(base + "/reviews", json=draft, headers=member).json()["id"]
        )
        edit = {
            "decision": "included",
            "rationale": "Signed email clause",
            "evidence_ids": [first],
            "revision": 1,
        }
        assert (
            client.put(
                review, json={**edit, "evidence_ids": ["another"]}, headers=owner
            ).status_code
            == 422
        )
        assert client.put(review, json=edit, headers=member).json()["revision"] == 2
        assert (
            client.post(
                review + "/resolve",
                json={"action": "approve", "revision": 1},
                headers=owner,
            ).status_code
            == 409
        )
        assert (
            client.post(
                review + "/resolve",
                json={"action": "approve", "revision": 2},
                headers=outsider,
            ).status_code
            == 404
        )
        for _ in range(2):
            assert (
                client.post(
                    review + "/resolve",
                    json={"action": "approve", "revision": 2},
                    headers=owner,
                ).status_code
                == 200
            )
        result = client.get(base, headers=owner).json()
        assert [x["outcome"] for x in result["reviews"][0]["history"]] == [
            "superseded",
            "approved",
        ]
        assert [t["kind"] for t in result["tasks"]] == ["implementation"]
        for decision, kind in [
            ("bug", "defect"),
            ("needs_estimate", "estimation"),
            ("clarify", "clarification"),
        ]:
            key = client.post(
                base + "/reviews",
                json={**draft, "decision": decision, "evidence_ids": [first]},
                headers=owner,
            ).json()["id"]
            client.post(
                base + "/reviews/" + key + "/resolve",
                json={"action": "approve", "revision": 1},
                headers=owner,
            ).raise_for_status()
            assert any(
                t["review_id"] == key and t["kind"] == kind
                for t in client.get(base, headers=owner).json()["tasks"]
            )
        for expired in [False, True]:
            key = client.post(base + "/reviews", json=draft, headers=owner).json()["id"]
            if expired:
                with client.app.state.session_factory.begin() as db:
                    db.get(RevisionRow, (key, 1)).expires_at = (
                        datetime.now(UTC) - timedelta(days=1)
                    ).isoformat()
            res = client.post(
                base + "/reviews/" + key + "/resolve",
                json={"action": "reject", "revision": 1},
                headers=owner,
            )
            assert res.status_code == (409 if expired else 200)
            assert not any(
                t["review_id"] == key
                for t in client.get(base, headers=owner).json()["tasks"]
            )


def test_public_demo_and_session_boundaries() -> None:
    with TestClient(create_app()) as client:
        assert client.post("/api/cases/whatsapp-before/triage").status_code == 401
        auth = account(client, "me@example.test")
        assert client.get("/api/auth/me", headers=auth).status_code == 200
        client.post(
            "/api/auth/change-password",
            headers=auth,
            json={
                "current_password": "development-only",
                "new_password": "another-password",
            },
        ).raise_for_status()
        assert client.get("/api/auth/me", headers=auth).status_code == 401
        assert client.get("/api/cases/whatsapp-before").status_code == 200
        assert client.get("/ready").status_code == 200


def test_unique_routes_and_openapi() -> None:
    from scopesignal.api import accounts, chats, projects, routes

    pairs = [
        (r.path, method)
        for module in (accounts, chats, projects, routes)
        for r in module.router.routes
        for method in r.methods
    ]
    assert len(pairs) == len(set(pairs))
    assert "/api/projects" in create_app().openapi()["paths"]
