from typing import Annotated

from fastapi import APIRouter, Header, HTTPException

from ..schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    SignupRequest,
    UpdateProfileRequest,
    UserProfile,
)
from .dependencies import AuthStore, CurrentUser, _extract_bearer

router = APIRouter()


@router.post("/api/auth/signup", response_model=AuthResponse)
def signup(payload: SignupRequest, store: AuthStore) -> AuthResponse:
    try:
        access_token, refresh_token, user = store.signup(payload)
    except ValueError as exc:
        raise HTTPException(409, detail=str(exc)) from exc
    return AuthResponse(
        access_token=access_token, refresh_token=refresh_token, user=user
    )


@router.post("/api/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest, store: AuthStore) -> AuthResponse:
    try:
        access_token, refresh_token, user = store.login(payload)
    except PermissionError as exc:
        raise HTTPException(401, detail=str(exc)) from exc
    return AuthResponse(
        access_token=access_token, refresh_token=refresh_token, user=user
    )


@router.post("/api/auth/refresh", response_model=AuthResponse)
def refresh_tokens(payload: RefreshRequest, store: AuthStore) -> AuthResponse:
    try:
        access_token, refresh_token, user = store.refresh(payload.refresh_token)
    except PermissionError as exc:
        raise HTTPException(401, detail=str(exc)) from exc
    return AuthResponse(
        access_token=access_token, refresh_token=refresh_token, user=user
    )


@router.post("/api/auth/logout")
def logout(
    store: AuthStore,
    authorization: Annotated[str | None, Header()] = None,
    payload: LogoutRequest | None = None,
) -> dict[str, bool]:
    token = _extract_bearer(authorization)
    store.logout(token, payload.refresh_token if payload else None)
    return {"ok": True}


@router.get("/api/auth/me", response_model=UserProfile)
def get_me(user: CurrentUser) -> UserProfile:
    return user


@router.patch("/api/auth/me", response_model=UserProfile)
def update_me(
    payload: UpdateProfileRequest, user: CurrentUser, store: AuthStore
) -> UserProfile:
    return store.update_profile(user.user_id, payload)


@router.post("/api/auth/change-password")
def change_password(
    payload: ChangePasswordRequest, user: CurrentUser, store: AuthStore
) -> dict[str, bool]:
    try:
        store.change_password(user.user_id, payload)
    except PermissionError as exc:
        raise HTTPException(400, detail=str(exc)) from exc
    return {"ok": True}
