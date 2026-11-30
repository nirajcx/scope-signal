"""Project-scoped AI chat endpoint backed by LangGraph + Groq + Nomic citations."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, select

from ..db.models import ProjectChatMessage
from ..rag.graph import run_project_chat, stream_project_chat
from .dependencies import CurrentUser, Database
from .projects import project_for

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api/projects/{project_id}/chat", tags=["project chat"])


class CitationOut(BaseModel):
    index: int
    file_id: str | None = None
    filename: str
    chunk_id: str
    chunk_index: int
    excerpt: str
    score: float


class ProjectChatMessageOut(BaseModel):
    id: str
    role: str
    content: str
    citations: list[CitationOut] = Field(default_factory=list)
    created_at: str


class AskProjectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    question: str = Field(min_length=1, max_length=4000)
    temperature: float = Field(default=0.1, ge=0.0, le=1.0)


class AskProjectResponse(BaseModel):
    user_message: ProjectChatMessageOut
    assistant_message: ProjectChatMessageOut


@router.get("", response_model=list[ProjectChatMessageOut])
def list_project_chat(
    project_id: str, user: CurrentUser, db: Database
) -> list[ProjectChatMessage]:
    project_for(project_id, user, db)
    return list(
        db.scalars(
            select(ProjectChatMessage)
            .where(
                ProjectChatMessage.project_id == project_id,
                ProjectChatMessage.user_id == user.user_id,
            )
            .order_by(ProjectChatMessage.created_at.asc())
        ).all()
    )


@router.post("", response_model=AskProjectResponse)
def ask_project_chat(
    project_id: str,
    payload: AskProjectRequest,
    user: CurrentUser,
    db: Database,
) -> AskProjectResponse:
    project_for(project_id, user, db)
    prior_rows = list(
        db.scalars(
            select(ProjectChatMessage)
            .where(
                ProjectChatMessage.project_id == project_id,
                ProjectChatMessage.user_id == user.user_id,
            )
            .order_by(ProjectChatMessage.created_at.asc())
        ).all()
    )
    history = [(row.role, row.content) for row in prior_rows]
    try:
        answer, citations = run_project_chat(
            db,
            project_id,
            payload.question.strip(),
            history=history,
            temperature=payload.temperature,
        )
    except RuntimeError as exc:
        raise HTTPException(503, detail=str(exc)) from exc
    except Exception as exc:
        log.exception("Project chat failed")
        raise HTTPException(
            502, detail="AI assistant unavailable or returned an invalid response"
        ) from exc

    return _persist_exchange(
        db, project_id, user.user_id, payload.question.strip(), answer, citations
    )


def _persist_exchange(
    db: Database,
    project_id: str,
    user_id: str,
    question: str,
    answer: str,
    citations: list,
) -> AskProjectResponse:
    now_user = datetime.now(UTC).isoformat()
    user_row = ProjectChatMessage(
        id=uuid4().hex,
        project_id=project_id,
        user_id=user_id,
        role="user",
        content=question,
        citations=[],
        created_at=now_user,
    )
    now_assistant = datetime.now(UTC).isoformat()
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
    assistant_row = ProjectChatMessage(
        id=uuid4().hex,
        project_id=project_id,
        user_id=user_id,
        role="assistant",
        content=answer,
        citations=citation_dicts,
        created_at=now_assistant,
    )
    db.add(user_row)
    db.add(assistant_row)
    db.commit()
    db.refresh(user_row)
    db.refresh(assistant_row)
    return AskProjectResponse(
        user_message=ProjectChatMessageOut(
            id=user_row.id,
            role=user_row.role,
            content=user_row.content,
            citations=[],
            created_at=user_row.created_at,
        ),
        assistant_message=ProjectChatMessageOut(
            id=assistant_row.id,
            role=assistant_row.role,
            content=assistant_row.content,
            citations=[CitationOut(**c) for c in citation_dicts],
            created_at=assistant_row.created_at,
        ),
    )


@router.post("/stream")
def stream_project_chat_route(
    project_id: str,
    payload: AskProjectRequest,
    user: CurrentUser,
    db: Database,
) -> StreamingResponse:
    project_for(project_id, user, db)
    prior_rows = list(
        db.scalars(
            select(ProjectChatMessage)
            .where(
                ProjectChatMessage.project_id == project_id,
                ProjectChatMessage.user_id == user.user_id,
            )
            .order_by(ProjectChatMessage.created_at.asc())
        ).all()
    )
    history = [(row.role, row.content) for row in prior_rows]
    question = payload.question.strip()
    try:
        stream_iter = stream_project_chat(
            db,
            project_id,
            question,
            history=history,
            temperature=payload.temperature,
        )
        first_event = next(stream_iter, None)
    except RuntimeError as exc:
        raise HTTPException(503, detail=str(exc)) from exc
    except Exception as exc:
        log.exception("Project chat failed")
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
                    saved = _persist_exchange(
                        db, project_id, user.user_id, question, answer, citations
                    )
                    yield f"data: {json.dumps({'type': 'done', **saved.model_dump()})}\n\n"
                    return
            for kind, value in stream_iter:
                if kind == "token":
                    yield f"data: {json.dumps({'type': 'token', 'content': value})}\n\n"
                elif kind == "done":
                    answer, citations = value
                    saved = _persist_exchange(
                        db, project_id, user.user_id, question, answer, citations
                    )
                    yield f"data: {json.dumps({'type': 'done', **saved.model_dump()})}\n\n"
        except Exception:
            yield f"data: {json.dumps({'type': 'error', 'detail': 'Streaming failed.'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.delete("")
def clear_project_chat(
    project_id: str, user: CurrentUser, db: Database
) -> dict[str, bool]:
    project_for(project_id, user, db)
    db.execute(
        delete(ProjectChatMessage).where(
            ProjectChatMessage.project_id == project_id,
            ProjectChatMessage.user_id == user.user_id,
        )
    )
    db.commit()
    return {"ok": True}
