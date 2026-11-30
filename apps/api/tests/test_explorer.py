import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from scopesignal.fixtures import PROJECTS, load_cases
from scopesignal.main import create_app


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def test_health_and_unknown_case(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
    response = client.get("/api/cases/missing")
    assert response.status_code == 404
    assert "missing" in response.json()["detail"]


def test_snapshot_revision(client: TestClient) -> None:
    before, after = [
        client.get(f"/api/cases/whatsapp-{stage}").json()
        for stage in ("before", "after")
    ]
    assert before["request"] == after["request"]
    assert before["request_id"] == after["request_id"]
    assert before["snapshot_id"] != after["snapshot_id"]
    assert [s["source_id"] for s in before["evidence"]] == [
        "kl-p-email",
        "kl-p-channels",
        "kl-notes",
    ]
    assert after["evidence"][:-1] == before["evidence"]
    assert after["evidence"][-1]["source_id"] == "kl-addendum"


def test_contracts_and_gold_references(client: TestClient) -> None:
    labels = json.loads((PROJECTS.parent / "evals" / "starter.json").read_text())
    gold = {label["case_id"]: label for label in labels}
    summaries = client.get("/api/cases").json()
    assert set(gold) == {row["case_id"] for row in summaries}
    for row in summaries:
        assert set(row) == {
            "project_name",
            "project_id",
            "request_id",
            "case_id",
            "snapshot_id",
            "title",
        }
        data = client.get(f"/api/cases/{row['case_id']}").json()
        assert set(data) == set(row) | {"request", "evidence"}
        project = json.loads((PROJECTS / f"{row['project_id']}.json").read_text())
        sources = {s["source_id"]: s for s in project["sources"]}
        snapshot = next(c for c in project["cases"] if c["case_id"] == row["case_id"])
        assert data["evidence"] == [sources[key] for key in snapshot["evidence_ids"]]
        for source in data["evidence"]:
            assert set(source) == {
                "source_id",
                "document_id",
                "title",
                "source_type",
                "version",
                "status",
                "reference",
                "applicability",
                "excerpt",
            }
        label = gold[row["case_id"]]
        assert set(label["required_evidence_ids"]) <= set(snapshot["evidence_ids"])
        assert label["rationale"] not in json.dumps(data)


def test_cross_project_reference_fails(tmp_path: Path) -> None:
    for path in PROJECTS.glob("*.json"):
        project = json.loads(path.read_text())
        if project["project_id"] == "kite-loom":
            project["cases"][0]["evidence_ids"].append("bf-p-channel")
        (tmp_path / path.name).write_text(json.dumps(project))
    with pytest.raises(
        ValueError, match="whatsapp-before.*missing project sources.*bf-p-channel"
    ):
        load_cases(tmp_path)


def test_forbidden_fixture_fields(tmp_path: Path) -> None:
    project = json.loads((PROJECTS / "kite-loom.json").read_text())
    project["sources"][0]["expected_decision"] = "included"
    (tmp_path / "invalid.json").write_text(json.dumps(project))
    with pytest.raises(
        ValueError, match=r"(?s)invalid.json.*sources.0.expected_decision"
    ):
        load_cases(tmp_path)
