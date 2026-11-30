"""Schemas for tenant-isolated authentication, user profile, and chats."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class SignupRequest(StrictModel):
    email: str = Field(
        min_length=3, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$"
    )
    password: str = Field(min_length=6, max_length=256)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    gender: Literal["male", "female", "non-binary", "prefer_not_to_say"]
    age: int = Field(ge=13, le=120)


class LoginRequest(StrictModel):
    email: str = Field(
        min_length=3, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$"
    )
    password: str = Field(min_length=1)


class UpdateProfileRequest(StrictModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    gender: Literal["male", "female", "non-binary", "prefer_not_to_say"]
    age: int = Field(ge=13, le=120)


class ChangePasswordRequest(StrictModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=6, max_length=256)


class UserProfile(StrictModel):
    user_id: str
    tenant_id: str
    email: str
    first_name: str
    last_name: str
    gender: str
    age: int


class AuthResponse(StrictModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserProfile


class RefreshRequest(StrictModel):
    refresh_token: str = Field(min_length=1)


class LogoutRequest(StrictModel):
    refresh_token: str | None = None


class ChatMessage(StrictModel):
    message_id: str
    role: Literal["user", "assistant"]
    content: str
    citations: list[dict[str, Any]] = Field(default_factory=list)
    project_id: str | None = None
    created_at: str


class ChatSummary(StrictModel):
    chat_id: str
    title: str
    created_at: str


class ChatDetail(ChatSummary):
    messages: list[ChatMessage]


class CreateChatRequest(StrictModel):
    title: str = Field(default="New Chat", min_length=1)


class RenameChatRequest(StrictModel):
    title: str = Field(min_length=1)


class AppendMessageRequest(StrictModel):
    content: str = Field(min_length=1, max_length=65536)


class StreamChatRequest(StrictModel):
    content: str = Field(min_length=1, max_length=65536)
    project_id: str | None = None
    temperature: float = Field(default=0.1, ge=0.0, le=1.0)
