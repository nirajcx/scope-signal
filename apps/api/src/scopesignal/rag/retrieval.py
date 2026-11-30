"""Project-scoped vector retrieval over EvidenceChunk rows."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import cast, select
from sqlalchemy.orm import Session

from ..db.models import EvidenceChunk
from .embeddings import Embedder, get_embedder
from .reranker import Reranker, get_reranker


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    file_id: str | None
    source_id: str | None
    filename: str
    chunk_index: int
    content: str
    metadata: dict[str, Any]
    score: float


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def _keyword_boost(query: str, text: str) -> float:
    terms = [t for t in query.lower().split() if len(t) > 2]
    if not terms:
        return 0.0
    lowered = text.lower()
    hits = sum(1 for t in terms if t in lowered)
    return 0.15 * (hits / len(terms))


def retrieve_project_chunks(
    db: Session,
    project_id: str,
    query: str,
    embedder: Embedder | None = None,
    reranker: Reranker | None = None,
    top_k: int = 5,
    candidate_k: int | None = None,
) -> list[RetrievedChunk]:
    """Retrieve and rerank top-k matching chunks strictly inside the authorized project."""
    active_embedder = embedder or get_embedder()
    active_reranker = reranker if reranker is not None else get_reranker()
    fetch_k = candidate_k or (max(top_k * 4, 20) if active_reranker else top_k)
    query_vec = active_embedder.embed_query(query)

    bind = db.get_bind()
    if bind is not None and bind.dialect.name == "postgresql":
        distance = cast(EvidenceChunk.embedding, Vector(768)).cosine_distance(query_vec)
        stmt = (
            select(EvidenceChunk, distance.label("distance"))
            .where(
                EvidenceChunk.project_id == project_id,
                EvidenceChunk.embedding.is_not(None),
            )
            .order_by(distance.asc())
            .limit(fetch_k)
        )
        rows = db.execute(stmt).all()
        candidates = [
            RetrievedChunk(
                chunk_id=chunk.id,
                file_id=chunk.file_id,
                source_id=chunk.source_id,
                filename=chunk.filename,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                metadata=chunk.metadata_json or {},
                score=max(0.0, 1.0 - float(dist)),
            )
            for chunk, dist in rows
        ]
        if active_reranker is not None and len(candidates) > 1:
            return active_reranker.rerank(query, candidates, top_k=top_k)
        return candidates[:top_k]

    chunks = db.scalars(
        select(EvidenceChunk).where(
            EvidenceChunk.project_id == project_id,
            EvidenceChunk.embedding.is_not(None),
        )
    ).all()
    scored: list[tuple[float, EvidenceChunk]] = []
    for chunk in chunks:
        if not chunk.embedding:
            continue
        sim = _cosine_similarity(query_vec, chunk.embedding) + _keyword_boost(
            query, chunk.content
        )
        scored.append((sim, chunk))
    scored.sort(key=lambda item: item[0], reverse=True)
    candidates = [
        RetrievedChunk(
            chunk_id=chunk.id,
            file_id=chunk.file_id,
            source_id=chunk.source_id,
            filename=chunk.filename,
            chunk_index=chunk.chunk_index,
            content=chunk.content,
            metadata=chunk.metadata_json or {},
            score=round(float(score), 4),
        )
        for score, chunk in scored[:fetch_k]
    ]
    if active_reranker is not None and len(candidates) > 1:
        return active_reranker.rerank(query, candidates, top_k=top_k)
    return candidates[:top_k]
