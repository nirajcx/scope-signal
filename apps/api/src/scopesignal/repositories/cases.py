from collections.abc import Mapping
from typing import Protocol

from sqlalchemy import text
from sqlalchemy.orm import Session

from ..db.models import FixtureSnapshot
from ..schemas.cases import CaseDetail, CaseSummary


class Cases(Protocol):
    def list_summaries(self) -> list[CaseSummary]: ...
    def get_detail(self, case_id: str) -> CaseDetail | None: ...


class FixtureCases:
    def __init__(self, cases: Mapping[str, CaseDetail]) -> None:
        self.cases = cases

    def list_summaries(self) -> list[CaseSummary]:
        return list(self.cases.values())

    def get_detail(self, case_id: str) -> CaseDetail | None:
        return self.cases.get(case_id)


class PostgresCases:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_summaries(self) -> list[CaseSummary]:
        payloads = self.session.scalars(
            text(
                "SELECT payload - 'request' - 'evidence' FROM fixture_snapshots "
                "ORDER BY project_id, case_id"
            )
        )
        return [CaseSummary.model_validate(payload) for payload in payloads]

    def get_detail(self, case_id: str) -> CaseDetail | None:
        row = self.session.get(FixtureSnapshot, case_id)
        return CaseDetail.model_validate(row.payload) if row else None
