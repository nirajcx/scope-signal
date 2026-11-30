"""Nomic-embed-text-v1.5 embedding provider with FastEmbed, Ollama, and test fallback."""

from __future__ import annotations

import hashlib
import math
import os
from collections.abc import Callable
from functools import lru_cache
from typing import Protocol

import httpx

DEFAULT_FASTEMBED_MODEL = "nomic-ai/nomic-embed-text-v1.5"
DEFAULT_OLLAMA_MODEL = "nomic-embed-text"
DEFAULT_DIMENSIONS = 768


class Embedder(Protocol):
    dimensions: int

    def embed_documents(
        self,
        texts: list[str],
        on_progress: Callable[[int, int], None] | None = None,
    ) -> list[list[float]]: ...

    def embed_query(self, query: str) -> list[float]: ...


def _normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0.0:
        return vec
    return [v / norm for v in vec]


class HashEmbedder:
    """Deterministic 768-d embedder for offline unit tests without model weights."""

    def __init__(self, dimensions: int = DEFAULT_DIMENSIONS) -> None:
        self.dimensions = dimensions

    def _encode(self, text: str) -> list[float]:
        vec = [0.0] * self.dimensions
        tokens = text.lower().split() or [text.lower()]
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            for i in range(0, len(digest), 4):
                idx = int.from_bytes(digest[i : i + 2], "little") % self.dimensions
                sign = 1.0 if digest[i + 2] % 2 == 0 else -1.0
                vec[idx] += sign
        return _normalize(vec)

    def embed_documents(
        self,
        texts: list[str],
        on_progress: Callable[[int, int], None] | None = None,
    ) -> list[list[float]]:
        out: list[list[float]] = []
        total = len(texts)
        for i, text in enumerate(texts, start=1):
            out.append(self._encode(text))
            if on_progress is not None:
                on_progress(i, total)
        return out

    def embed_query(self, query: str) -> list[float]:
        return self._encode(query)


@lru_cache(maxsize=2)
def _load_fastembed_model(model_name: str):
    cache_dir = os.getenv("FASTEMBED_CACHE_DIR", "/tmp/fastembed_cache")
    os.environ.setdefault("HF_HOME", "/tmp/huggingface")
    os.environ.setdefault("HF_HUB_CACHE", "/tmp/huggingface/hub")
    from fastembed import TextEmbedding

    return TextEmbedding(model_name=model_name, cache_dir=cache_dir)


class FastEmbedNomicEmbedder:
    """Local ONNX embedder using nomic-ai/nomic-embed-text-v1.5 (768 dims)."""

    def __init__(
        self,
        model_name: str = DEFAULT_FASTEMBED_MODEL,
        dimensions: int = DEFAULT_DIMENSIONS,
        batch_size: int = 32,
    ) -> None:
        self.model_name = model_name
        self.dimensions = dimensions
        self.batch_size = max(1, batch_size)

    def embed_documents(
        self,
        texts: list[str],
        on_progress: Callable[[int, int], None] | None = None,
    ) -> list[list[float]]:
        if not texts:
            return []
        model = _load_fastembed_model(self.model_name)
        prefixed = [f"search_document: {t}" for t in texts]
        vectors: list[list[float]] = []
        total = len(prefixed)
        for start in range(0, total, self.batch_size):
            batch = prefixed[start : start + self.batch_size]
            for vec in model.embed(batch):
                vectors.append([float(x) for x in vec[: self.dimensions]])
            if on_progress is not None:
                on_progress(min(start + len(batch), total), total)
        return vectors

    def embed_query(self, query: str) -> list[float]:
        model = _load_fastembed_model(self.model_name)
        vec = next(model.embed([f"search_query: {query}"]))
        return [float(x) for x in vec[: self.dimensions]]


class OllamaNomicEmbedder:
    """HTTP embedder calling Ollama's nomic-embed-text endpoint."""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model_name: str = DEFAULT_OLLAMA_MODEL,
        dimensions: int = DEFAULT_DIMENSIONS,
        batch_size: int = 32,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name
        self.dimensions = dimensions
        self.batch_size = max(1, batch_size)

    def _post_embed(self, inputs: list[str]) -> list[list[float]]:
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(
                f"{self.base_url}/api/embed",
                json={"model": self.model_name, "input": inputs},
            )
            resp.raise_for_status()
            data = resp.json()
        return [
            [float(x) for x in vec[: self.dimensions]] for vec in data["embeddings"]
        ]

    def embed_documents(
        self,
        texts: list[str],
        on_progress: Callable[[int, int], None] | None = None,
    ) -> list[list[float]]:
        if not texts:
            return []
        prefixed = [f"search_document: {t}" for t in texts]
        vectors: list[list[float]] = []
        total = len(prefixed)
        for start in range(0, total, self.batch_size):
            batch = prefixed[start : start + self.batch_size]
            vectors.extend(self._post_embed(batch))
            if on_progress is not None:
                on_progress(min(start + len(batch), total), total)
        return vectors

    def embed_query(self, query: str) -> list[float]:
        return self._post_embed([f"search_query: {query}"])[0]


def get_embedder() -> Embedder:
    """Resolve the configured embedder (fastembed, ollama, or mock)."""
    provider = os.getenv("EMBEDDING_PROVIDER", "fastembed").strip().lower()
    dims = int(os.getenv("EMBEDDING_DIMENSIONS", str(DEFAULT_DIMENSIONS)))
    batch_size = int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))
    if provider == "mock":
        return HashEmbedder(dimensions=dims)
    if provider == "ollama":
        model = os.getenv("EMBEDDING_MODEL", DEFAULT_OLLAMA_MODEL)
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        return OllamaNomicEmbedder(
            base_url=base_url,
            model_name=model,
            dimensions=dims,
            batch_size=batch_size,
        )
    model = os.getenv("EMBEDDING_MODEL", DEFAULT_FASTEMBED_MODEL)
    if "/" not in model:
        model = DEFAULT_FASTEMBED_MODEL
    return FastEmbedNomicEmbedder(
        model_name=model, dimensions=dims, batch_size=batch_size
    )
