import json
import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from ..rag.graph import stream_general_chat, stream_project_chat
from ..schemas.auth import (
    AppendMessageRequest,
    ChatDetail,
    ChatSummary,
    CreateChatRequest,
    RenameChatRequest,
    StreamChatRequest,
)
from .dependencies import AuthStore, CurrentUser, Database
from .projects import project_for

log = logging.getLogger(__name__)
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


@router.post("/api/chats/{chat_id}/stream")
def stream_chat_message(
    chat_id: str,
    payload: StreamChatRequest,
    user: CurrentUser,
    store: AuthStore,
    db: Database,
) -> StreamingResponse:
    chat = store.get_chat(user.user_id, chat_id)
    if chat is None:
        raise HTTPException(404, detail="Chat not found")
    if payload.project_id:
        project_for(payload.project_id, user, db)

    history = [(m.role, m.content) for m in chat.messages]
    question = payload.content.strip()
    try:
        if payload.project_id:
            stream_iter = stream_project_chat(
                db,
                payload.project_id,
                question,
                history=history,
                temperature=payload.temperature,
            )
        else:
            stream_iter = stream_general_chat(
                question,
                history=history,
                temperature=payload.temperature,
            )
        first_event = next(stream_iter, None)
    except RuntimeError as exc:
        raise HTTPException(503, detail=str(exc)) from exc
    except Exception as exc:
        log.exception("Sidebar chat failed")
        raise HTTPException(
            502, detail="AI assistant unavailable or returned an invalid response"
        ) from exc

    def event_generator():
        try:
            events = [first_event] if first_event is not None else []
            for kind, value in events:
                if kind == "token":
                    yield f"data: {json.dumps({'type': 'token', 'content': value})}\n\n"
                elif kind == "done":
                    answer, citations = value
                    citation_dicts = [
                        {
                            "index": c.index,
                            "file_id": c.file_id,
                            "filename": c.filename,
                            "chunk_id": c.chunk_id,
                            "chunk_index": c.chunk_index,
                            "excerpt": c.excerpt,
                            "score": c.score,
                        }
                        for c in citations
                    ]
                    updated = store.append_exchange(
                        user.user_id,
                        chat_id,
                        question,
                        answer,
                        citations=citation_dicts,
                        project_id=payload.project_id,
                    )
                    yield f"data: {json.dumps({'type': 'done', 'chat': updated.model_dump() if updated else None})}\n\n"
                    return
            for kind, value in stream_iter:
                if kind == "token":
                    yield f"data: {json.dumps({'type': 'token', 'content': value})}\n\n"
                elif kind == "done":
                    answer, citations = value
                    citation_dicts = [
                        {
                            "index": c.index,
                            "file_id": c.file_id,
                            "filename": c.filename,
                            "chunk_id": c.chunk_id,
                            "chunk_index": c.chunk_index,
                            "excerpt": c.excerpt,
                            "score": c.score,
                        }
                        for c in citations
                    ]
                    updated = store.append_exchange(
                        user.user_id,
                        chat_id,
                        question,
                        answer,
                        citations=citation_dicts,
                        project_id=payload.project_id,
                    )
                    yield f"data: {json.dumps({'type': 'done', 'chat': updated.model_dump() if updated else None})}\n\n"
        except Exception:
            log.exception("Sidebar chat stream failed")
            yield f"data: {json.dumps({'type': 'error', 'detail': 'Streaming failed.'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
