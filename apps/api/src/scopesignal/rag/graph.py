"""LangGraph + LangChain-Groq RAG workflow with verified file citations."""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, TypedDict

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from .embeddings import Embedder
from .retrieval import RetrievedChunk, retrieve_project_chunks


@dataclass(frozen=True)
class CitationItem:
    index: int
    file_id: str | None
    filename: str
    chunk_id: str
    chunk_index: int
    excerpt: str
    score: float


class ProjectChatState(TypedDict, total=False):
    project_id: str
    question: str
    history: list[tuple[str, str]]
    retrieved: list[RetrievedChunk]
    raw_answer: str
    answer: str
    citations: list[CitationItem]


def _default_groq_llm(temperature: float = 0.1) -> BaseChatModel:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not configured")
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()
    max_tokens = int(os.getenv("GROQ_MAX_COMPLETION_TOKENS", "2048"))
    return ChatGroq(
        api_key=api_key,
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
    )


def _build_rag_messages(
    question: str,
    chunks: list[RetrievedChunk],
    history: list[tuple[str, str]],
) -> list[Any]:
    context_lines = []
    for idx, chunk in enumerate(chunks, start=1):
        meta_bits = [chunk.filename]
        if "page" in chunk.metadata:
            meta_bits.append(f"p.{chunk.metadata['page']}")
        if "sheet" in chunk.metadata:
            meta_bits.append(f"sheet:{chunk.metadata['sheet']}")
        label = ", ".join(meta_bits)
        context_lines.append(f"[{idx}] ({label})\n{chunk.content}")
    context_block = "\n\n---\n\n".join(context_lines)

    system = SystemMessage(
        content=(
            "You are ScopeSignal, an evidence-first project assistant. "
            "Answer the user's question using ONLY the numbered project evidence excerpts below. "
            "Respond in the same language as the user (English or Hinglish). "
            "Whenever you state a fact from an excerpt, cite it inline using its bracketed number like [1] or [2]. "
            "If the excerpts do not contain the answer, say clearly what is missing. "
            "Never invent clauses or cite numbers outside the provided list.\n\n"
            f"Project Evidence:\n{context_block}"
        )
    )
    messages: list[Any] = [system]
    for role, content in history[-6:]:
        if role == "user":
            messages.append(HumanMessage(content=content))
        else:
            messages.append(
                SystemMessage(content=f"Previous assistant answer: {content}")
            )
    messages.append(HumanMessage(content=question))
    return messages


def _extract_citations(
    raw_answer: str, chunks: list[RetrievedChunk]
) -> list[CitationItem]:
    found_indices: list[int] = []
    for match in re.finditer(r"\[(\d+)\]", raw_answer):
        num = int(match.group(1))
        if 1 <= num <= len(chunks) and num not in found_indices:
            found_indices.append(num)
    if not found_indices and chunks and "could not find" not in raw_answer.lower():
        found_indices = [1]

    citations: list[CitationItem] = []
    for idx in found_indices:
        chunk = chunks[idx - 1]
        excerpt = chunk.content[:280].strip()
        if len(chunk.content) > 280:
            excerpt += "…"
        citations.append(
            CitationItem(
                index=idx,
                file_id=chunk.file_id,
                filename=chunk.filename,
                chunk_id=chunk.chunk_id,
                chunk_index=chunk.chunk_index,
                excerpt=excerpt,
                score=chunk.score,
            )
        )
    return citations


def build_project_chat_graph(
    db: Session,
    *,
    temperature: float = 0.1,
    embedder: Embedder | None = None,
    llm: BaseChatModel | None = None,
    top_k: int = 5,
):
    """Build a LangGraph workflow: retrieve -> generate -> validate_citations."""

    def retrieve_node(state: ProjectChatState) -> dict[str, Any]:
        chunks = retrieve_project_chunks(
            db,
            state["project_id"],
            state["question"],
            embedder=embedder,
            top_k=top_k,
        )
        return {"retrieved": chunks}

    def generate_node(state: ProjectChatState) -> dict[str, Any]:
        chunks = state.get("retrieved", [])
        active_llm = llm or _default_groq_llm(temperature=temperature)
        if not chunks:
            messages = _build_general_messages(
                state["question"],
                state.get("history", []),
                no_project_files=True,
            )
            response = active_llm.invoke(messages)
            text = (
                response.content
                if isinstance(response.content, str)
                else str(response.content)
            )
            return {"raw_answer": text.strip()}
        messages = _build_rag_messages(
            state["question"], chunks, state.get("history", [])
        )
        response = active_llm.invoke(messages)
        text = (
            response.content
            if isinstance(response.content, str)
            else str(response.content)
        )
        return {"raw_answer": text.strip()}

    def validate_citations_node(state: ProjectChatState) -> dict[str, Any]:
        chunks = state.get("retrieved", [])
        raw_answer = state.get("raw_answer", "")
        return {
            "answer": raw_answer,
            "citations": _extract_citations(raw_answer, chunks),
        }

    graph = StateGraph(ProjectChatState)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("generate", generate_node)
    graph.add_node("validate_citations", validate_citations_node)
    graph.add_edge(START, "retrieve")
    graph.add_edge("retrieve", "generate")
    graph.add_edge("generate", "validate_citations")
    graph.add_edge("validate_citations", END)
    return graph.compile()


def run_project_chat(
    db: Session,
    project_id: str,
    question: str,
    *,
    history: list[tuple[str, str]] | None = None,
    temperature: float = 0.1,
    embedder: Embedder | None = None,
    llm: BaseChatModel | None = None,
) -> tuple[str, list[CitationItem]]:
    """Execute the LangGraph RAG pipeline and return (answer, verified_citations)."""
    app = build_project_chat_graph(
        db, temperature=temperature, embedder=embedder, llm=llm
    )
    result = app.invoke(
        {
            "project_id": project_id,
            "question": question,
            "history": history or [],
        }
    )
    return str(result.get("answer", "")), list(result.get("citations", []))


def stream_project_chat(
    db: Session,
    project_id: str,
    question: str,
    *,
    history: list[tuple[str, str]] | None = None,
    temperature: float = 0.1,
    embedder: Embedder | None = None,
    llm: BaseChatModel | None = None,
    top_k: int = 5,
) -> Iterator[tuple[str, Any]]:
    """Stream tokens from Groq and yield a final ('done', (answer, citations)) event."""
    active_llm = llm or _default_groq_llm(temperature=temperature)
    chunks = retrieve_project_chunks(
        db, project_id, question, embedder=embedder, top_k=top_k
    )
    if not chunks:
        messages = _build_general_messages(
            question, history or [], no_project_files=True
        )
        parts: list[str] = []
        for chunk in active_llm.stream(messages):
            piece = (
                chunk.content if isinstance(chunk.content, str) else str(chunk.content)
            )
            if piece:
                parts.append(piece)
                yield ("token", piece)
        yield ("done", ("".join(parts).strip(), []))
        return

    messages = _build_rag_messages(question, chunks, history or [])
    parts: list[str] = []
    for chunk in active_llm.stream(messages):
        piece = chunk.content if isinstance(chunk.content, str) else str(chunk.content)
        if piece:
            parts.append(piece)
            yield ("token", piece)
    full_answer = "".join(parts).strip()
    yield ("done", (full_answer, _extract_citations(full_answer, chunks)))


def _build_general_messages(
    question: str,
    history: list[tuple[str, str]],
    *,
    no_project_files: bool = False,
) -> list[Any]:
    note = (
        "No indexed evidence files were found in the selected project yet. "
        "If the user is asking about specific project files or clauses, let them know they can upload files in the Evidence tab. "
        if no_project_files
        else "If the user asks about specific client contracts or uploaded files, remind them they can select a project in the Project dropdown. "
    )
    messages: list[Any] = [
        SystemMessage(
            content=(
                "You are ScopeSignal, a helpful assistant for agencies and project managers. "
                "Answer general and conversational questions naturally and concisely in the same language as the user (English or Hinglish). "
                + note
            )
        )
    ]
    for role, content in history[-6:]:
        if role == "user":
            messages.append(HumanMessage(content=content))
        else:
            messages.append(
                SystemMessage(content=f"Previous assistant answer: {content}")
            )
    messages.append(HumanMessage(content=question))
    return messages


def stream_general_chat(
    question: str,
    *,
    history: list[tuple[str, str]] | None = None,
    temperature: float = 0.1,
    llm: BaseChatModel | None = None,
) -> Iterator[tuple[str, Any]]:
    """Stream a general ScopeSignal assistant response when no project is selected."""
    active_llm = llm or _default_groq_llm(temperature=temperature)
    messages = _build_general_messages(question, history or [])

    parts: list[str] = []
    for chunk in active_llm.stream(messages):
        piece = chunk.content if isinstance(chunk.content, str) else str(chunk.content)
        if piece:
            parts.append(piece)
            yield ("token", piece)
    yield ("done", ("".join(parts).strip(), []))
