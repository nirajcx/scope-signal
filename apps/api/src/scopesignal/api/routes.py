import os
import socket
import urllib.request
from urllib.parse import urlparse

from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from ..schemas.cases import CaseDetail, CaseSummary, Health, TriageResult
from ..services.triage import triage_case
from .dependencies import CaseRepository, CurrentUser, Database

router = APIRouter()


def _check_tcp(url: str | None, default_port: int) -> str:
    if not url:
        return "unconfigured"
    parsed = urlparse(url)
    host = parsed.hostname
    port = parsed.port or default_port
    if not host:
        return "unconfigured"
    try:
        with socket.create_connection((host, port), timeout=1.5):
            return "ok"
    except OSError:
        return "unreachable"


def _check_http(url: str | None) -> str:
    if not url:
        return "unconfigured"
    try:
        with urllib.request.urlopen(url, timeout=1.5):
            return "ok"
    except urllib.error.HTTPError as exc:
        return "ok" if exc.code in (401, 403) else "unreachable"
    except (OSError, ValueError):
        return "unreachable"


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def readiness(request: Request, session: Database) -> Health:
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(503, detail="Database unavailable") from exc
    db_status = request.app.state.storage_mode
    services = {
        "database": db_status,
        "redis": _check_tcp(os.getenv("REDIS_URL"), 6379),
        "s3": _check_http(os.getenv("S3_ENDPOINT_URL")),
    }
    return Health(services=services)


@router.get("/api/cases", response_model=list[CaseSummary])
def list_cases(repository: CaseRepository) -> list[CaseSummary]:
    return repository.list_summaries()


@router.get("/api/cases/{case_id}")
def get_case(case_id: str, repository: CaseRepository) -> CaseDetail:
    detail = repository.get_detail(case_id)
    if detail is None:
        raise HTTPException(404, detail=f"Unknown fixture case '{case_id}'")
    return detail


@router.post("/api/cases/{case_id}/triage", response_model=TriageResult)
def post_case_triage(
    case_id: str, repository: CaseRepository, user: CurrentUser
) -> TriageResult:
    detail = repository.get_detail(case_id)
    if detail is None:
        raise HTTPException(404, detail=f"Unknown fixture case '{case_id}'")
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise HTTPException(503, detail="GROQ_API_KEY is not configured")
    try:
        return triage_case(detail, api_key)
    except (OSError, TimeoutError, ValueError, IndexError, KeyError) as exc:
        raise HTTPException(
            502, "Triage provider unavailable or returned an invalid response"
        ) from exc
