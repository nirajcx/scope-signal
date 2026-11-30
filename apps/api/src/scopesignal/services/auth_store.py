"""SQL-backed user sessions and private chat threads."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..db.models import ChatMessageRow, ChatRow, RevokedTokenRow, UserRow
from ..schemas.auth import (
    ChangePasswordRequest,
    ChatDetail,
    ChatMessage,
    ChatSummary,
    LoginRequest,
    SignupRequest,
    UpdateProfileRequest,
    UserProfile,
)
from .jwt_auth import create_access_token, create_refresh_token, decode_jwt


def _hash_password(password: str, salt: bytes | None = None) -> str:
    salt_bytes = salt or secrets.token_bytes(16)
    derived = hashlib.scrypt(
        password.encode("utf-8"), salt=salt_bytes, n=2**14, r=8, p=1
    )
    return f"{salt_bytes.hex()}:{derived.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    salt_hex, hash_hex = stored.split(":", 1)
    expected = _hash_password(password, bytes.fromhex(salt_hex))
    return hmac.compare_digest(expected, f"{salt_hex}:{hash_hex}")


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


class AuthAndChatStore:
    """PostgreSQL-backed tenant-isolated store for users, tokens, and chats."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def signup(self, req: SignupRequest) -> tuple[str, str, UserProfile]:
        email = req.email.strip().lower()
        existing = self._session.scalar(select(UserRow).where(UserRow.email == email))
        if existing is not None:
            raise ValueError("Email already registered")
        row = UserRow(
            user_id=f"usr_{secrets.token_hex(8)}",
            tenant_id=f"ten_{secrets.token_hex(8)}",
            email=email,
            password_hash=_hash_password(req.password),
            first_name=req.first_name.strip(),
            last_name=req.last_name.strip(),
            gender=req.gender,
            age=req.age,
            created_at=_now_iso(),
        )
        self._session.add(row)
        try:
            self._session.commit()
        except IntegrityError as exc:
            self._session.rollback()
            raise ValueError("Email already registered") from exc
        return (
            create_access_token(row.user_id, row.tenant_id, row.session_version),
            create_refresh_token(row.user_id, row.tenant_id, row.session_version),
            self._to_profile(row),
        )

    def login(self, req: LoginRequest) -> tuple[str, str, UserProfile]:
        email = req.email.strip().lower()
        row = self._session.scalar(select(UserRow).where(UserRow.email == email))
        if not row or not _verify_password(req.password, row.password_hash):
            raise PermissionError("Invalid email or password")
        return (
            create_access_token(row.user_id, row.tenant_id, row.session_version),
            create_refresh_token(row.user_id, row.tenant_id, row.session_version),
            self._to_profile(row),
        )

    def refresh(self, refresh_token: str) -> tuple[str, str, UserProfile]:
        payload = decode_jwt(refresh_token, expected_type="refresh")
        jti = str(payload.get("jti", ""))
        if self._session.get(RevokedTokenRow, jti) is not None:
            raise PermissionError("Refresh token revoked")
        row = self._session.get(UserRow, str(payload.get("sub", "")))
        if not row or payload.get("version", 0) != row.session_version:
            raise PermissionError("Session expired")
        self._session.add(RevokedTokenRow(jti=jti, revoked_at=_now_iso()))
        try:
            self._session.commit()
        except IntegrityError as exc:
            self._session.rollback()
            raise PermissionError("Refresh token revoked") from exc
        return (
            create_access_token(row.user_id, row.tenant_id, row.session_version),
            create_refresh_token(row.user_id, row.tenant_id, row.session_version),
            self._to_profile(row),
        )

    def logout(self, access_token: str, refresh_token: str | None = None) -> None:
        changed = False
        for tok, kind in ((access_token, "access"), (refresh_token, "refresh")):
            if not tok:
                continue
            try:
                payload = decode_jwt(tok, expected_type=kind)
                jti = payload.get("jti")
                if jti:
                    self._session.merge(
                        RevokedTokenRow(jti=str(jti), revoked_at=_now_iso())
                    )
                    changed = True
            except PermissionError:
                pass
        if changed:
            self._session.commit()

    def get_user_by_token(self, token: str) -> UserProfile | None:
        try:
            payload = decode_jwt(token, expected_type="access")
        except PermissionError:
            return None
        jti = str(payload.get("jti", ""))
        if self._session.get(RevokedTokenRow, jti) is not None:
            return None
        row = self._session.get(UserRow, str(payload.get("sub", "")))
        return (
            self._to_profile(row)
            if row and payload.get("version", 0) == row.session_version
            else None
        )

    def update_profile(self, user_id: str, req: UpdateProfileRequest) -> UserProfile:
        row = self._session.get(UserRow, user_id)
        if not row:
            raise PermissionError("User not found")
        row.first_name = req.first_name.strip()
        row.last_name = req.last_name.strip()
        row.gender = req.gender
        row.age = req.age
        self._session.commit()
        return self._to_profile(row)

    def change_password(self, user_id: str, req: ChangePasswordRequest) -> None:
        row = self._session.get(UserRow, user_id)
        if not row or not _verify_password(req.current_password, row.password_hash):
            raise PermissionError("Current password is incorrect")
        row.password_hash = _hash_password(req.new_password)
        row.session_version += 1
        self._session.commit()

    def list_chats(self, user_id: str) -> list[ChatSummary]:
        rows = self._session.scalars(
            select(ChatRow)
            .where(ChatRow.user_id == user_id)
            .order_by(ChatRow.created_at.desc())
        ).all()
        return [
            ChatSummary(chat_id=r.chat_id, title=r.title, created_at=r.created_at)
            for r in rows
        ]

    def create_chat(self, user_id: str, tenant_id: str, title: str) -> ChatDetail:
        row = ChatRow(
            chat_id=f"chat_{secrets.token_hex(8)}",
            user_id=user_id,
            tenant_id=tenant_id,
            title=title.strip() or "New Chat",
            created_at=_now_iso(),
        )
        self._session.add(row)
        self._session.commit()
        return ChatDetail(
            chat_id=row.chat_id,
            title=row.title,
            created_at=row.created_at,
            messages=[],
        )

    def get_chat(self, user_id: str, chat_id: str) -> ChatDetail | None:
        row = self._session.scalar(
            select(ChatRow).where(
                ChatRow.chat_id == chat_id, ChatRow.user_id == user_id
            )
        )
        if not row:
            return None
        msgs = self._session.scalars(
            select(ChatMessageRow)
            .where(ChatMessageRow.chat_id == chat_id)
            .order_by(ChatMessageRow.created_at.asc())
        ).all()
        return ChatDetail(
            chat_id=row.chat_id,
            title=row.title,
            created_at=row.created_at,
            messages=[
                ChatMessage(
                    message_id=m.message_id,
                    role=m.role,  # type: ignore[arg-type]
                    content=m.content,
                    citations=m.citations or [],
                    project_id=m.project_id,
                    created_at=m.created_at,
                )
                for m in msgs
            ],
        )

    def rename_chat(self, user_id: str, chat_id: str, title: str) -> ChatDetail | None:
        row = self._session.scalar(
            select(ChatRow).where(
                ChatRow.chat_id == chat_id, ChatRow.user_id == user_id
            )
        )
        if not row:
            return None
        row.title = title.strip()
        self._session.commit()
        return self.get_chat(user_id, chat_id)

    def delete_chat(self, user_id: str, chat_id: str) -> bool:
        row = self._session.scalar(
            select(ChatRow).where(
                ChatRow.chat_id == chat_id, ChatRow.user_id == user_id
            )
        )
        if not row:
            return False
        self._session.delete(row)
        self._session.commit()
        return True

    def append_message(
        self, user_id: str, chat_id: str, content: str
    ) -> ChatDetail | None:
        row = self._session.scalar(
            select(ChatRow).where(
                ChatRow.chat_id == chat_id, ChatRow.user_id == user_id
            )
        )
        if not row:
            return None
        text = content.strip()
        self._session.add(
            ChatMessageRow(
                message_id=f"msg_{secrets.token_hex(6)}",
                chat_id=chat_id,
                role="user",
                content=text,
                created_at=_now_iso(),
            )
        )
        if row.title == "New Chat":
            row.title = text[:40]
        self._session.commit()
        return self.get_chat(user_id, chat_id)

    def append_exchange(
        self,
        user_id: str,
        chat_id: str,
        user_content: str,
        assistant_content: str,
        *,
        citations: list[dict[str, Any]] | None = None,
        project_id: str | None = None,
    ) -> ChatDetail | None:
        row = self._session.scalar(
            select(ChatRow).where(
                ChatRow.chat_id == chat_id, ChatRow.user_id == user_id
            )
        )
        if not row:
            return None
        text = user_content.strip()
        self._session.add(
            ChatMessageRow(
                message_id=f"msg_{secrets.token_hex(6)}",
                chat_id=chat_id,
                role="user",
                content=text,
                citations=[],
                project_id=project_id,
                created_at=_now_iso(),
            )
        )
        self._session.add(
            ChatMessageRow(
                message_id=f"msg_{secrets.token_hex(6)}",
                chat_id=chat_id,
                role="assistant",
                content=assistant_content.strip(),
                citations=citations or [],
                project_id=project_id,
                created_at=_now_iso(),
            )
        )
        if row.title == "New Chat":
            row.title = text[:40]
        self._session.commit()
        return self.get_chat(user_id, chat_id)

    @staticmethod
    def _to_profile(row: UserRow) -> UserProfile:
        return UserProfile(
            user_id=row.user_id,
            tenant_id=row.tenant_id,
            email=row.email,
            first_name=row.first_name,
            last_name=row.last_name,
            gender=row.gender,
            age=row.age,
        )
