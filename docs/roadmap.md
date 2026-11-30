# Target milestones

Use [checkpoints](checkpoints.md) for the current implementation status. Weeks below describe the original targets. Advance each step when its criterion is observable.

| Target | Milestone | Depends on | Acceptance criterion |
| --- | --- | --- | --- |
| Week 1 | Synthetic fixtures, shadcn explorer and Compose snapshot store (current) | Project and snapshot contracts | The same WhatsApp request shows three records before amendment and four after it. |
| Week 1 | Normalized PostgreSQL schema and full-text retrieval baseline | Fixture contracts and eval IDs | An integration test imports the fixtures via a migrated schema and returns the signed channel clause in the top three for the before request, with no foreign or future records. |
| Week 1 | One bounded agent | Scoped retrieval and read-only MCP tools | A local trace ends within budget with a cited decision or clarification. |
| Week 1 | Durable human review | Revision storage and agent output | Replaying approval creates one correctly typed task while stale approval creates none. |
| Week 1 | Working review UI | Review API and persisted interrupts | A PM can amend and approve a revision, refresh, and see the stored outcome. |
| Week 1 | Initial local eval | Frozen cases and working review flow | A reproducible report lists retrieval, decision and action metrics with denominators. |
| Week 2 | Prompt ablation | Frozen evidence and initial eval | Paired V1/V2 results identify which cases change. |
| Week 2 | Hybrid retrieval and reranking | Text baseline and project split | A held-out comparison reports Recall@3 and latency for each retrieval variant. |
| Week 2 | Single vs paired agents | Shared tools and budget tracking | A paired run reports supported accuracy and cost under the same total budget. |
| Week 2 | Post-approval n8n integration | Transactional outbox and idempotent destination | Replayed delivery yields one external task of the approved type. |
| Week 2 | User feedback | Review UI and consented pilot | A PM walkthrough records review time and categorizes each correction by evidence availability. |
