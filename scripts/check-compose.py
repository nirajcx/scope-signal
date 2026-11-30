"""Run inside the Compose API container against the live API and its database."""

import json
from urllib.error import HTTPError
from urllib.request import urlopen

import psycopg

from scopesignal.fixtures import load_cases


def read(path: str) -> object:
    with urlopen(f"http://127.0.0.1:8000{path}", timeout=5) as response:
        return json.load(response)


def main() -> None:
    expected = load_cases()
    assert read("/health") == {"status": "ok"}
    summaries = read("/api/cases")
    assert isinstance(summaries, list)
    assert {row["case_id"] for row in summaries} >= expected.keys()
    for row in summaries:
        assert not {"evidence", "request", "expected_decision"} & row.keys()
    for key, case in expected.items():
        assert read(f"/api/cases/{key}") == case.model_dump()
    try:
        read("/api/cases/not-a-real-case")
    except HTTPError as exc:
        assert exc.code == 404
    else:
        raise AssertionError("Unknown case should return 404")
    with psycopg.connect() as conn:
        row = conn.execute(
            "SELECT '[1,0]'::vector <-> '[1,0]'::vector, count(*) FROM fixture_snapshots"
        ).fetchone()
        assert row and row[0] == 0 and row[1] >= len(expected)
    print(f"Verified {len(expected)} API snapshots, 404 handling, SQL storage and vector distance.")


if __name__ == "__main__":
    main()
