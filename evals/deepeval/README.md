# ScopeSignal DeepEval Benchmark

Offline LLM evaluation suite for comparing candidate Groq models on ScopeSignal's evidence-first scope triage task.

## Candidate Models
- `openai/gpt-oss-120b`
- `openai/gpt-oss-20b`
- `qwen/qwen3.8-27b`

## Data & Isolation
- **Inputs**: Read from `fixtures/projects/*.json` (client message + allowed snapshot source excerpts).
- **Golden Labels**: Read from `fixtures/evals/starter.json` (gold decision, rationale, and required citation IDs).
- **Boundary**: `evals/` is strictly offline and never imported by `apps/api` or `apps/web`.

## Running
```sh
# 1. Install deepeval & openai in a local venv or uv tool
uv pip install deepeval openai python-dotenv

# 2. Run evaluation (uses GROQ_API_KEY from .env)
uv run python evals/deepeval/run_eval.py
```
