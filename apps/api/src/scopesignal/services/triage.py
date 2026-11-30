"""Bounded scope-triage service backed by Groq."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from typing import Any

from ..schemas.cases import CaseDetail, TriageResult

TRIAGE_MODEL = "openai/gpt-oss-120b"
GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
VALID_DECISIONS = {"included", "bug", "needs_estimate", "clarify"}


def build_triage_prompt(detail: CaseDetail) -> str:
    """Build a scoped prompt using only the snapshot's own request and evidence."""
    excerpts = "\n".join(
        f"- [{s.source_id}] ({s.document_id}, {s.source_type}, {s.status}): {s.excerpt}"
        for s in detail.evidence
    )
    return (
        "You are ScopeSignal. Decide whether the client request is "
        "`included`, `bug`, `needs_estimate`, or `clarify`.\n"
        "Use `clarify` if the request is too vague or missing key details "
        "(such as which page, order, channel, or reproduction steps).\n"
        "Cite ONLY source_ids from the provided excerpts.\n\n"
        f"Client Request:\n{detail.request}\n\n"
        f"Available Excerpts:\n{excerpts}\n\n"
        "Respond ONLY with valid JSON with keys: decision, cited_source_ids, rationale."
    )


def _parse_json_object(raw: str) -> dict[str, Any]:
    cleaned = raw.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        return {}


def _call_groq(prompt: str, api_key: str) -> str:
    payload = json.dumps(
        {
            "model": os.getenv("GROQ_MODEL") or TRIAGE_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.0,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        GROQ_CHAT_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    return str(body["choices"][0]["message"]["content"] or "")


def triage_case(detail: CaseDetail, api_key: str) -> TriageResult:
    """Run bounded triage for a single case snapshot and ground citations."""
    raw = _call_groq(build_triage_prompt(detail), api_key)
    parsed = _parse_json_object(raw)

    decision = str(parsed.get("decision", "clarify")).strip().lower()
    if decision not in VALID_DECISIONS:
        decision = "clarify"

    allowed_ids = {s.source_id for s in detail.evidence}
    raw_cited = parsed.get("cited_source_ids", [])
    cited = [
        str(sid).strip()
        for sid in (raw_cited if isinstance(raw_cited, list) else [])
        if str(sid).strip() in allowed_ids
    ]
    rationale = str(parsed.get("rationale", "")).strip() or "No rationale returned."

    if not cited and decision != "clarify":
        decision = "clarify"
        rationale = (
            "Which applicable clause or observed delivery record supports this request?"
        )
    return TriageResult(
        case_id=detail.case_id,
        model=os.getenv("GROQ_MODEL") or TRIAGE_MODEL,
        decision=decision,  # type: ignore[arg-type]
        cited_source_ids=cited,
        rationale=rationale,
    )
