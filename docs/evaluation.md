# Evaluation protocol

The fictional starter cases exercise boundaries and illustrate labels. They establish no benchmark result. Gold decisions, short rationales and required evidence IDs live in fixtures/evals. Join them to outputs by case ID only in the offline scorer after inference.

| Layer | Metric and measurement |
| --- | --- |
| Retrieval | Clause Recall@3 for each case equals the count of required evidence IDs in the top three divided by the number required. Macro-average over cases with required evidence. Report zero-evidence cases separately. |
| Model | Supported decision accuracy counts cases with the gold decision, all required IDs cited, and no unsupported citation, divided by all scored cases. Adjudicate equivalent citations before scoring. |
| Model | Incorrect extra-charge rate counts gold included or bug cases predicted needs_estimate, divided by all gold included or bug cases. Inspect clarify cases separately for premature estimates. |
| End to end | Count duplicate downstream actions per approved revision and actions lacking valid approval. Count across all attempted workflows, including replays, rejection, expiry and concurrent submissions. Report workflow count and raw violation counts. |
| Human review | Time from opening the evidence to submitting review, measured in seconds per completed review. Report median and p90, sample size and abandoned reviews separately. |

First score a deterministic rules baseline using only authorized inputs. Apply matching signed amendments, then explicit inclusion/exclusion rules and documented regressions. Abstain with clarify on ambiguity or unresolved conflict. Log citations and failures.

Freeze identical evidence, order, model version, decoding settings and output schema for a paired prompt V1/V2 experiment. V1 requests a decision and citations. V2 also requires applicability, observed delivery and a missing-fact check. Compare per-case changes and the extra-charge rate at fixed token limits.

Compare single and paired agents on the same held-out projects, model, evidence access and total tool-call/token budget including synthesis. Record latency, cost, calls, unsupported citations and decision changes. When data grows, split by project before tuning. Keep snapshot pairs and paraphrases in the same partition. Report small denominators and disagreements.

During review record `new_evidence_added` when a newly available record changes a judgment and `existing_evidence_missed` when the earlier snapshot already contained the decisive clause. Retain snapshot IDs for both. Only the second is evidence of an earlier retrieval or reasoning miss.


## Model Selection with DeepEval

To choose the best LLM for ScopeSignal's evidence-first triage, we benchmark candidate Groq models (`openai/gpt-oss-120b`, `openai/gpt-oss-20b`, and `qwen/qwen3.8-27b`) offline using **DeepEval** in `evals/deepeval/`:

- **Decision Accuracy**: Exact match against the gold decision (`included`, `bug`, `needs_estimate`, `clarify`).
- **Citation Faithfulness & Recall**: Whether all required `source_id`s are cited without hallucinating foreign or non-existent IDs.
- **Latency & Cost**: Token usage and response time per snapshot.

See [evals/deepeval/README.md](../evals/deepeval/README.md) for setup and execution.
