"""Creates synthetic accounts and a project. Run only against a disposable stack."""

import json
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4


def call(path, data=None, token=None, method=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    request = Request(
        "http://127.0.0.1:8000/api" + path,
        data=json.dumps(data).encode() if data is not None else None,
        headers=headers,
        method=method,
    )
    try:
        with urlopen(request, timeout=10) as result:
            return result.status, json.load(result)
    except HTTPError as exc:
        return exc.code, json.load(exc)


def race(operation):
    with ThreadPoolExecutor(max_workers=2) as workers:
        return list(workers.map(lambda _: operation(), range(2)))


def main():
    identity = {
        "email": f"qa-{uuid4().hex}@example.test",
        "first_name": "Test",
        "last_name": "Reviewer",
        "age": 30,
        "gender": "prefer_not_to_say",
        "password": uuid4().hex,
    }
    signups = race(lambda: call("/auth/signup", identity))
    assert sorted(status for status, _ in signups) == [200, 409]
    auth = next(body for status, body in signups if status == 200)
    rotations = race(
        lambda: call("/auth/refresh", {"refresh_token": auth["refresh_token"]})
    )
    assert sorted(status for status, _ in rotations) == [200, 401]
    token = auth["access_token"]
    status, project = call("/projects", {"name": "Release verification"}, token)
    assert status == 201
    base = "/projects/" + project["id"]
    source = {
        "document_id": "proposal",
        "title": "Scope",
        "version": "1",
        "reference": "Section 3",
        "source_type": "proposal",
        "status": "signed",
        "applicability": "Pilot",
        "excerpt": "Email receipts included.",
    }
    _, record = call(base + "/sources", source, token)
    receipt = record["source_id"]
    draft = {
        "title": "Receipts",
        "request": "Please send a receipt.",
        "decision": "included",
        "rationale": "Signed scope",
        "evidence_ids": [receipt],
    }
    _, review = call(base + "/reviews", draft, token)
    url = base + "/reviews/" + review["id"]
    _, later = call(
        base + "/sources",
        {**source, "version": "2", "excerpt": "SMS also included."},
        token,
    )
    _, first = call(url + "/revisions/1/context", token=token)
    assert [s["source_id"] for s in first["candidates"]] == [receipt]
    status, _ = call(
        url,
        {
            "decision": "included",
            "rationale": "Revised scope",
            "evidence_ids": [later["source_id"]],
            "revision": 1,
        },
        token,
        "PUT",
    )
    assert status == 200
    _, second = call(url + "/revisions/2/context", token=token)
    assert len(second["candidates"]) == 2 and "decision" not in second
    votes = race(
        lambda: call(url + "/resolve", {"revision": 2, "action": "approve"}, token)
    )
    assert 200 in [status for status, _ in votes]
    assert all(status in (200, 409) for status, _ in votes)
    assert call(url + "/resolve", {"revision": 2, "action": "approve"}, token)[0] == 200
    _, result = call(base, token=token)
    assert [t["kind"] for t in result["tasks"]] == ["implementation"]
    print(
        "Verified PostgreSQL signup and refresh races, frozen contexts, concurrent approval and replay."
    )


if __name__ == "__main__":
    main()
