# ScopeSignal DeepEval Benchmark

Optional hosted LLM evaluation suite for comparing candidate Groq models on ScopeSignal's evidence-first scope triage task.

## Candidate Models
- `openai/gpt-oss-120b`
- `openai/gpt-oss-20b`
- `qwen/qwen3.8-27b`

## Data & Isolation
- **Inputs**: Read from `fixtures/projects/*.json` (client message + allowed snapshot source excerpts).
- **Golden Labels**: Read from `fixtures/evals/starter.json` (gold decision, rationale, and required citation IDs).
- **Boundary**: `evals/` is separate from the application and never imported by `apps/api` or `apps/web`.

## Running
```sh
# 1. Install deepeval & openai in a local venv or uv tool
uv --directory apps/api sync --locked

# 2. Run evaluation (uses GROQ_API_KEY from .env)
PYTHONPATH=apps/api/src uv run --project apps/api --with deepeval --with openai --with python-dotenv python evals/deepeval/run_eval.py
```
