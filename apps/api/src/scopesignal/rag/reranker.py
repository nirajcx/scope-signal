"""Two-stage cross-encoder reranker for retrieved project chunks."""

from __future__ import annotations

import os
from dataclasses import replace
from functools import lru_cache
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from .retrieval import RetrievedChunk

DEFAULT_RERANKER_MODEL = "Xenova/ms-marco-MiniLM-L-6-v2"


class Reranker(Protocol):
    def rerank(
        self, query: str, chunks: list[RetrievedChunk], top_k: int
    ) -> list[RetrievedChunk]: ...


@lru_cache(maxsize=2)
def _load_cross_encoder(model_name: str):
    cache_dir = os.getenv("FASTEMBED_CACHE_DIR", "/tmp/fastembed_cache")
    os.environ.setdefault("HF_HOME", "/tmp/huggingface")
    os.environ.setdefault("HF_HUB_CACHE", "/tmp/huggingface/hub")
    from fastembed.rerank.cross_encoder import TextCrossEncoder

    return TextCrossEncoder(model_name=model_name, cache_dir=cache_dir)


class FastEmbedReranker:
    """Local ONNX cross-encoder reranker via fastembed."""

    def __init__(self, model_name: str = DEFAULT_RERANKER_MODEL) -> None:
        self.model_name = model_name

    def rerank(
        self, query: str, chunks: list[RetrievedChunk], top_k: int
    ) -> list[RetrievedChunk]:
        if len(chunks) <= 1:
            return chunks[:top_k]
        model = _load_cross_encoder(self.model_name)
        scores = list(model.rerank(query, [c.content for c in chunks]))
        reranked = [
            replace(chunk, score=round(float(score), 4))
            for chunk, score in zip(chunks, scores, strict=True)
        ]
        reranked.sort(key=lambda c: c.score, reverse=True)
        return reranked[:top_k]


class LexicalReranker:
    """Deterministic lexical + vector reranker for offline tests."""

    def rerank(
        self, query: str, chunks: list[RetrievedChunk], top_k: int
    ) -> list[RetrievedChunk]:
        if len(chunks) <= 1:
            return chunks[:top_k]
        terms = [t for t in query.lower().split() if len(t) > 2]
        reranked: list[RetrievedChunk] = []
        for chunk in chunks:
            lowered = chunk.content.lower()
            overlap = (
                sum(1 for t in terms if t in lowered) / len(terms) if terms else 0.0
            )
            combined = chunk.score + 0.5 * overlap
            reranked.append(replace(chunk, score=round(float(combined), 4)))
        reranked.sort(key=lambda c: c.score, reverse=True)
        return reranked[:top_k]


def get_reranker() -> Reranker | None:
    """Resolve the configured reranker (fastembed, mock, or none)."""
    provider = os.getenv("RERANKER_PROVIDER", "fastembed").strip().lower()
    if provider in {"none", "off", "false", "0"}:
        return None
    if provider == "mock":
        return LexicalReranker()
    model = os.getenv("RERANKER_MODEL", DEFAULT_RERANKER_MODEL).strip()
    return FastEmbedReranker(model_name=model or DEFAULT_RERANKER_MODEL)
