from fastapi import APIRouter, HTTPException

from ..schemas.auth import (
    AppendMessageRequest,
    ChatDetail,
    ChatSummary,
    CreateChatRequest,
    RenameChatRequest,
)
from .dependencies import AuthStore, CurrentUser

router = APIRouter()


@router.get("/api/chats", response_model=list[ChatSummary])
def list_chats(user: CurrentUser, store: AuthStore) -> list[ChatSummary]:
    return store.list_chats(user.user_id)


@router.post("/api/chats", response_model=ChatDetail)
def create_chat(
    payload: CreateChatRequest, user: CurrentUser, store: AuthStore
) -> ChatDetail:
    return store.create_chat(user.user_id, user.tenant_id, payload.title)


@router.get("/api/chats/{chat_id}", response_model=ChatDetail)
def get_chat(chat_id: str, user: CurrentUser, store: AuthStore) -> ChatDetail:
    chat = store.get_chat(user.user_id, chat_id)
    if chat is None:
        raise HTTPException(404, detail="Chat not found")
    return chat


@router.patch("/api/chats/{chat_id}", response_model=ChatDetail)
def rename_chat(
    chat_id: str, payload: RenameChatRequest, user: CurrentUser, store: AuthStore
) -> ChatDetail:
    chat = store.rename_chat(user.user_id, chat_id, payload.title)
    if chat is None:
        raise HTTPException(404, detail="Chat not found")
    return chat


@router.delete("/api/chats/{chat_id}")
def delete_chat(chat_id: str, user: CurrentUser, store: AuthStore) -> dict[str, bool]:
    if not store.delete_chat(user.user_id, chat_id):
        raise HTTPException(404, detail="Chat not found")
    return {"ok": True}


@router.post("/api/chats/{chat_id}/messages", response_model=ChatDetail)
def append_chat_message(
    chat_id: str, payload: AppendMessageRequest, user: CurrentUser, store: AuthStore
) -> ChatDetail:
    chat = store.append_message(user.user_id, chat_id, payload.content)
    if chat is None:
        raise HTTPException(404, detail="Chat not found")
    return chat
