"""Background indexing pipeline for uploaded evidence files."""

from __future__ import annotations

import logging
from contextlib import closing
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import delete, update
from sqlalchemy.orm import Session, sessionmaker

from ..db.models import EvidenceChunk, EvidenceFile
from ..services.dispatch import object_store
from .chunker import chunk_sections, extract_text
from .embeddings import Embedder, get_embedder

log = logging.getLogger(__name__)


def _load_file_bytes(row: EvidenceFile) -> bytes:
    if row.content is not None:
        return row.content
    client, bucket = object_store()
    obj = client.get_object(Bucket=bucket, Key=row.object_key)
    with closing(obj["Body"]) as stream:
        return stream.read()


def _set_progress(
    sessions: sessionmaker[Session],
    file_id: str,
    status: str,
    progress: int,
    *,
    chunk_count: int | None = None,
    error: str | None = None,
) -> None:
    values: dict[str, object] = {
        "embedding_status": status,
        "embedding_progress": max(0, min(100, progress)),
        "embedding_error": error,
    }
    if chunk_count is not None:
        values["chunk_count"] = chunk_count
    with sessions.begin() as db:
        db.execute(
            update(EvidenceFile).where(EvidenceFile.id == file_id).values(**values)
        )


def index_evidence_file(
    sessions: sessionmaker[Session],
    file_id: str,
    embedder: Embedder | None = None,
) -> int:
    """Extract, chunk, and embed one EvidenceFile, updating progress along the way."""
    with sessions() as db:
        row = db.get(EvidenceFile, file_id)
        if row is None:
            return 0
        project_id = row.project_id
        filename = row.filename
        raw_bytes = _load_file_bytes(row)

    _set_progress(sessions, file_id, "processing", 10)
    try:
        sections = extract_text(filename, raw_bytes)
        _set_progress(sessions, file_id, "processing", 35)

        chunks = chunk_sections(sections, filename)
        _set_progress(sessions, file_id, "processing", 50)

        active_embedder = embedder or get_embedder()

        def on_batch(done: int, total: int) -> None:
            pct = 50 + int((done / max(1, total)) * 40)
            _set_progress(sessions, file_id, "processing", pct)

        vectors = active_embedder.embed_documents(
            [c.embed_text for c in chunks], on_progress=on_batch
        )
        now = datetime.now(UTC).isoformat()

        with sessions.begin() as db:
            db.execute(delete(EvidenceChunk).where(EvidenceChunk.file_id == file_id))
            for chunk, vector in zip(chunks, vectors, strict=True):
                db.add(
                    EvidenceChunk(
                        id=uuid4().hex,
                        project_id=project_id,
                        file_id=file_id,
                        source_id=None,
                        filename=filename,
                        chunk_index=chunk.index,
                        content=chunk.content,
                        metadata_json=chunk.metadata,
                        embedding=vector,
                        created_at=now,
                    )
                )
        _set_progress(
            sessions,
            file_id,
            "ready",
            100,
            chunk_count=len(chunks),
            error=None,
        )
        return len(chunks)
    except Exception as exc:
        log.exception("Failed embedding evidence file %s", file_id)
        _set_progress(
            sessions,
            file_id,
            "failed",
            0,
            error=str(exc)[:500] or "Embedding failed",
        )
        return 0
