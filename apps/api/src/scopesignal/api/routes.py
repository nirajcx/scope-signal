from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from ..repositories.cases import Cases, PostgresCases
from ..schemas.cases import CaseDetail, CaseSummary, Health

router = APIRouter()


def case_repository(request: Request) -> Iterator[Cases]:
    factory = request.app.state.session_factory
    if factory is None:
        yield request.app.state.fixture_cases
    else:
        with factory() as session:
            yield PostgresCases(session)


CaseRepository = Annotated[Cases, Depends(case_repository)]


@router.get("/health")
def health() -> Health:
    return Health()


@router.get("/api/cases", response_model=list[CaseSummary])
def list_cases(repository: CaseRepository) -> list[CaseSummary]:
    return repository.list_summaries()


@router.get("/api/cases/{case_id}")
def get_case(case_id: str, repository: CaseRepository) -> CaseDetail:
    detail = repository.get_detail(case_id)
    if detail is None:
        raise HTTPException(404, detail=f"Unknown fixture case '{case_id}'")
    return detail
