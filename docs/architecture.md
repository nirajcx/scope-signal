# Architecture

## Running foundation

The [backend guide](backend-foundation.md) maps the route, schema, repository, session and retrieval modules. The API uses SQLAlchemy sessions over psycopg in PostgreSQL mode. A separate offline context builder prepares eligible excerpts for the first retrieval experiment.

A browser requests a case URL from the Next.js App Router. Its server component reads GET /api/cases and GET /api/cases/{case_id} from FastAPI on the configured local origin. Loading, empty-data and unavailable-API states live in the web app. GET /health exposes readiness after startup validation.

In native fixture mode FastAPI parses fixtures/projects at startup. In Compose the seed validates the same inputs before writing immutable snapshot payloads to PostgreSQL. The API then queries the database per request. Each project owns its source index. Each selectable case identifies a request revision and explicitly lists the available excerpts. Both WhatsApp snapshots reference the same message. Only the second references the addendum. File order and upload time confer no authority. Source IDs identify immutable excerpts while document IDs group sections and versions. Summaries omit message and evidence bodies. The scoring directory is outside the loader root.

## Runtime and data ownership

```mermaid
flowchart LR
    B[Browser] --> W[Next.js server]
    W --> A[FastAPI read routes]
    A --> P[(PostgreSQL 17 + pgvector)]
    F[Project fixture JSON] --> S[Validate and seed]
    S --> P
    E[Evaluation labels] --> T[Offline tests]
```

A case selection changes the URL query parameter. The Next.js server requests the summary list and one detail from the internal API address. A small client component filters case summaries by title, project or snapshot ID. Source excerpts render on the server. Database credentials stay in the database, seed and API containers.

On first database initialization, infra/postgres creates the vector extension and fixture_snapshots. Each row stores the validated public response as JSONB and has a unique case ID and project/snapshot pair. This deliberately small read model preserves exactly what was visible at a revision. The importer validates all references within each project before opening one transaction. It accepts an identical replay and rejects a conflicting payload. The list query drops evidence and request fields in SQL. The detail query takes a bound case parameter. These demo records are public. The private workspace uses separate member-scoped project routes, source rows and frozen review revisions.

PostgreSQL owns structured records. pgvector adds vector columns and distance operators inside the same database, so future retrieval can share project filters and snapshot membership with text search. Enablement is implemented. Embedding generation, ranking and retrieval quality evaluation follow the lexical baseline. [pgvector documentation](https://github.com/pgvector/pgvector)

## Intended product flow

1. A PM submits a request under an authenticated project. The API records the original message and captures eligible document and delivery versions in a revision.
2. A retrieval worker searches only this revision’s sources. The investigator identifies applicable signed terms, contextual notes and observed delivery evidence separately. Every cited ID must belong to the revision.
3. The reviewer sees the recommendation, supporting excerpts and any clarification question. A new signed addendum creates a fresh revision so the earlier conclusion remains explainable.
4. An authorized reviewer approves or rejects the current revision. Only a committed approval can enqueue downstream work. The transaction and retry rules below preserve that boundary.

For example, the first WhatsApp revision would recommend an estimate. If the PM later approves the revised included decision after reading the signed addendum, the resulting work item is an implementation task. The demo snapshots demonstrate the evidence change through the API. Project uploads enter PostgreSQL transactionally. The worker writes each original to S3 and clears the staged bytes after S3 acknowledges the write. Membership is checked on upload, listing and download. Private projects implement manual revisions, human approval, local tasks and optional webhook delivery.

## Workspace persistence

| Record | Relationship and purpose |
| --- | --- |
| Project membership | Connect an authenticated reviewer to authorized projects |
| Document, version and excerpt | Preserve identity, signing status, amendment target, applicability and stable citations |
| Request, revision and revision source | Freeze the original client message and the exact evidence set at decision time |
| Recommendation and review event | Store decision, rationale, citations, reviewer identity and state transitions |
| Task and outbox event | Tie a single typed action and its delivery history to an approved revision |

## Planned investigation

PostgreSQL persists project membership, source versions, frozen evidence IDs, revision outcomes and approved tasks. Extend the existing Alembic schema for ranked retrieval and model runs. Derive project access from authenticated membership on the server and verify the request and revision belong to it. A supplied project ID alone grants no access.

Start retrieval with Postgres full-text search restricted to authorized project and snapshot membership before ranking. Evaluate pgvector with local sentence-transformers embeddings for paraphrase recall, then a cross-encoder for ordering the short list. Keep signed status, document identity, version, amendment target and applicability available for reasoning. Joining a meeting discussion to a proposal does not turn the discussion into a signed change.

The MCP Python SDK will expose read-only tools such as `search_scope_docs`, `get_signed_addenda` and `find_delivery_tickets` with server-enforced scope. Use a configurable LLM provider for live runs. Record the selected model and run configuration since availability and quotas change. LangGraph will bound tool calls, persist review interrupts and resume the matching revision. LangSmith can optionally compare traces and experiments. Local evaluation must remain possible.

| Design | Reads | Returns |
| --- | --- | --- |
| Single agent | Authorized snapshot commitments, notes and delivery tickets through scoped tools | One decision, citation IDs, rationale and missing facts |
| Scope agent in two-agent experiment | Proposal sections, signed amendments and contextual meeting notes | Applicable commitments, exclusions, conflicts and cited source IDs |
| Delivery agent in two-agent experiment | Delivery tickets, acceptance observations and the submitted claim | Observed behavior, expected behavior, evidence gaps and ticket IDs |

In the paired design a bounded synthesis step validates both sets of citations against the snapshot. Unresolved disagreement produces clarify with both accounts and a focused question for the PM. Neither design can call action tools.

## Approval transaction and future agent integration

A submitted private request starts a pending revision with a reviewer-authored proposal. A future investigator can contribute a recommendation before review. Edits and newly attached evidence supersede the old revision and create a new one, preserving the original inputs, outputs and review trail. Approval, rejection and expiration are terminal for a pending revision. Reopening starts a fresh revision.

Within one database transaction, verify reviewer identity and project membership, lock the current request, and compare the posted revision with the still-pending active revision and expiry. A stale approval returns a conflict so the PM can reload. Store the approved decision, reviewer event, task or clarification follow-up, and any integration outbox row together. A unique constraint on request and approved revision permits one follow-up. A repeat of an identical approved command returns the stored result. Conflicting or expired commands create nothing.

Route included to implementation, bug to defect triage, needs_estimate to estimation, and clarify to a PM question. Rejection and expiration record the transition without queuing work. The Celery dispatcher claims pending committed task rows and optionally sends a webhook with a stable idempotency key. Retry only through an idempotent destination or reconcile an uncertain delivery first.
