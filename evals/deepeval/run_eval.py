"""Offline DeepEval runner for comparing Groq models on ScopeSignal fixtures."""

from __future__ import annotations

import argparse
import json
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path

from deepeval.metrics import FaithfulnessMetric, GEval
from deepeval.models import DeepEvalBaseLLM
from deepeval.test_case import LLMTestCase, LLMTestCaseParams
from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[2]
PROJECTS_DIR = ROOT / "fixtures" / "projects"
EVAL_FILE = ROOT / "fixtures" / "evals" / "starter.json"
READABLE_EVAL_FILE = ROOT / "evals" / "deepeval" / "readable_dataset.json"

CANDIDATE_MODELS = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
]
JUDGE_MODEL = "openai/gpt-oss-120b"


class GroqJudgeLLM(DeepEvalBaseLLM):
    """DeepEval LLM wrapper backed by Groq's OpenAI-compatible API."""

    def __init__(self, client: OpenAI, model_name: str = JUDGE_MODEL) -> None:
        self.client = client
        self.model_name = model_name

    def load_model(self) -> OpenAI:
        return self.client

    def generate(self, prompt: str) -> str:
        resp = self.client.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
        )
        return resp.choices[0].message.content or ""

    async def a_generate(self, prompt: str) -> str:
        return self.generate(prompt)

    def get_model_name(self) -> str:
        return self.model_name


@dataclass
class CaseResult:
    case_id: str
    decision_acc: float
    citation_recall: float
    citation_faithfulness: float
    deepeval_faithfulness: float
    latency_s: float


def load_cases() -> dict[str, dict]:
    """Load public project snapshots keyed by case_id."""
    from scopesignal.fixtures import load_cases as load_public_cases

    return {
        key: {
            "case_id": key,
            "request": {"message": detail.request},
            "evidence": [
                {"source_id": source.source_id, "document_id": source.document_id, "text": source.excerpt}
                for source in detail.evidence
            ],
        }
        for key, detail in load_public_cases(PROJECTS_DIR).items()
    }


def load_golden() -> list[dict]:
    """Load golden evaluation cases from fixtures/evals/starter.json."""
    data = json.loads(EVAL_FILE.read_text(encoding="utf-8"))
    return data if isinstance(data, list) else data.get("cases", [])


def build_prompt(case: dict) -> str:
    """Build a scoped prompt using only the snapshot's own message and excerpts."""
    excerpts = "\n".join(
        f"- [{e['source_id']}] ({e.get('document_id', 'doc')}): {e['text']}"
        for e in case.get("evidence", [])
    )
    return (
        "You are ScopeSignal. Decide whether the client request is "
        "`included`, `bug`, `needs_estimate`, or `clarify`.\n"
        "Cite ONLY source_ids from the provided excerpts.\n\n"
        f"Client Message:\n{case['request']['message']}\n\n"
        f"Available Excerpts:\n{excerpts}\n\n"
        "Respond ONLY with valid JSON with keys: decision, cited_source_ids, rationale."
    )


def parse_model_json(raw: str) -> dict:
    """Extract JSON object from model output, stripping markdown code fences if present."""
    cleaned = raw.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        return {}


def score_case(
    case: dict,
    golden_item: dict,
    raw_output: str,
    latency_s: float,
    faithfulness_metric: FaithfulnessMetric,
) -> CaseResult:
    """Compute deterministic and DeepEval metrics for a single case."""
    parsed = parse_model_json(raw_output)
    predicted_decision = str(parsed.get("decision", "")).strip().lower()
    expected_decision = str(golden_item.get("expected_decision", "")).strip().lower()
    decision_acc = 1.0 if predicted_decision == expected_decision else 0.0

    cited = {str(s).strip() for s in parsed.get("cited_source_ids", []) if str(s).strip()}
    required = {str(s).strip() for s in golden_item.get("required_evidence_ids", [])}
    allowed = {str(e["source_id"]).strip() for e in case.get("evidence", [])}

    citation_recall = len(cited & required) / len(required) if required else 1.0
    citation_faithfulness = len(cited & allowed) / len(cited) if cited else 0.0

    retrieval_context = [
        f"[{e['source_id']}] {e['text']}" for e in case.get("evidence", [])
    ]
    test_case = LLMTestCase(
        input=case["request"]["message"],
        actual_output=parsed.get("rationale") or raw_output,
        expected_output=golden_item.get("rationale", ""),
        retrieval_context=retrieval_context,
    )
    try:
        faithfulness_metric.measure(test_case)
        de_faith = float(faithfulness_metric.score or 0.0)
    except Exception:
        de_faith = 0.0

    return CaseResult(
        case_id=golden_item["case_id"],
        decision_acc=decision_acc,
        citation_recall=citation_recall,
        citation_faithfulness=citation_faithfulness,
        deepeval_faithfulness=de_faith,
        latency_s=latency_s,
    )


def print_summary_table(summaries: list[dict[str, float | str]]) -> None:
    """Print a markdown-style comparison table across candidate models."""
    header = (
        f"{'Model':<24} | {'Decision Acc':>12} | {'Citation Recall':>15} | "
        f"{'Cite Faith':>10} | {'DE Faith':>8} | {'Avg Latency':>11}"
    )
    print("\n" + "=" * len(header))
    print(header)
    print("-" * len(header))
    for row in summaries:
        print(
            f"{row['model']:<24} | "
            f"{row['decision_acc']:>11.1%} | "
            f"{row['citation_recall']:>14.1%} | "
            f"{row['citation_faithfulness']:>9.1%} | "
            f"{row['deepeval_faithfulness']:>7.2f} | "
            f"{row['avg_latency_s']:>9.2f}s"
        )
    print("=" * len(header))


def load_readable_dataset() -> tuple[dict[str, dict], list[dict]]:
    """Load self-contained human-readable cases and golden labels."""
    items = json.loads(READABLE_EVAL_FILE.read_text(encoding="utf-8"))
    cases: dict[str, dict] = {}
    golden: list[dict] = []
    for item in items:
        cid = item["case_id"]
        cases[cid] = {
            "case_id": cid,
            "request": {"message": item["request_message"]},
            "evidence": item["evidence"],
        }
        golden.append(item)
    return cases, golden


def main() -> None:
    parser = argparse.ArgumentParser(description="ScopeSignal DeepEval benchmark")
    parser.add_argument(
        "--dataset",
        choices=["starter", "readable"],
        default="starter",
        help="Which eval dataset to run (default: starter).",
    )
    args = parser.parse_args()

    load_dotenv(ROOT / ".env")
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set in .env")

    client = OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")
    judge_llm = GroqJudgeLLM(client=client, model_name=JUDGE_MODEL)
    faithfulness_metric = FaithfulnessMetric(
        threshold=0.7, model=judge_llm, include_reason=False
    )

    if args.dataset == "readable":
        cases, golden = load_readable_dataset()
    else:
        cases = load_cases()
        golden = load_golden()
    print(f"Loaded {len(cases)} public cases and {len(golden)} golden evals ({args.dataset}).")

    summaries: list[dict[str, float | str]] = []
    for model in CANDIDATE_MODELS:
        print(f"\n=== Evaluating {model} ===")
        results: list[CaseResult] = []
        for item in golden:
            case_id = item["case_id"]
            case = cases.get(case_id)
            if not case:
                print(f"  [SKIP] {case_id} not found in fixtures/projects")
                continue

            t0 = time.perf_counter()
            resp = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": build_prompt(case)}],
                temperature=0.0,
            )
            latency_s = time.perf_counter() - t0
            output = resp.choices[0].message.content or ""

            res = score_case(case, item, output, latency_s, faithfulness_metric)
            results.append(res)
            print(
                f"  [{case_id}] acc={res.decision_acc:.0f} "
                f"recall={res.citation_recall:.2f} "
                f"cite_faith={res.citation_faithfulness:.2f} "
                f"de_faith={res.deepeval_faithfulness:.2f} "
                f"({res.latency_s:.2f}s)"
            )
            time.sleep(2.0)

        if results:
            n = len(results)
            summaries.append(
                {
                    "model": model,
                    "decision_acc": sum(r.decision_acc for r in results) / n,
                    "citation_recall": sum(r.citation_recall for r in results) / n,
                    "citation_faithfulness": sum(r.citation_faithfulness for r in results) / n,
                    "deepeval_faithfulness": sum(r.deepeval_faithfulness for r in results) / n,
                    "avg_latency_s": sum(r.latency_s for r in results) / n,
                }
            )

    print_summary_table(summaries)


if __name__ == "__main__":
    main()
