from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from ..repositories.cases import Cases, PostgresCases
from ..schemas.auth import (
    UserProfile,
)
from ..services.auth_store import AuthAndChatStore


def case_repository(request: Request) -> Iterator[Cases]:
    factory = request.app.state.session_factory
    if request.app.state.storage_mode == "fixtures":
        yield request.app.state.fixture_cases
    else:
        with factory() as session:
            yield PostgresCases(session)


CaseRepository = Annotated[Cases, Depends(case_repository)]


def db_session(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as session:
        yield session


Database = Annotated[Session, Depends(db_session)]


def auth_store(session: Database) -> AuthAndChatStore:
    return AuthAndChatStore(session)


AuthStore = Annotated[AuthAndChatStore, Depends(auth_store)]


def _extract_bearer(authorization: str | None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, detail="Missing or invalid Authorization header")
    return authorization.removeprefix("Bearer ").strip()


def current_user(
    store: AuthStore,
    authorization: Annotated[str | None, Header()] = None,
) -> UserProfile:
    token = _extract_bearer(authorization)
    user = store.get_user_by_token(token)
    if user is None:
        raise HTTPException(401, detail="Invalid or expired session")
    return user


CurrentUser = Annotated[UserProfile, Depends(current_user)]
