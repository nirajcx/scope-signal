# FastAPI and retrieval foundation

Start here when working on the backend in Antigravity. Open the repository root. The current application reads synthetic project snapshots. You can inspect the API contracts, run the tests and prepare a retrieval context with all services stopped.

## Where each change belongs

Paths below are relative to `apps/api/src/scopesignal/`.

| File | Responsibility | Example change |
| --- | --- | --- |
| `main.py` | Application factory, storage selection and engine lifecycle | Register a new router |
| `api/routes.py` | HTTP paths, request dependency and status codes | Translate a missing case into HTTP 404 |
| `schemas/cases.py` | Pydantic contracts for validated fixture input and public responses | Add a citation field to the source schema |
| `db/models.py` | SQLAlchemy mapping for the existing PostgreSQL table | Map a new persisted column alongside its migration |
| `db/session.py` | Engine and reusable session factory | Configure pooling for a deployment |
| `db/seed.py` | Atomic, replayable import of validated snapshots | Import a new fixture revision |
| `repositories/cases.py` | Case reads in fixture and PostgreSQL modes | Change how a compact summary is selected |
| `fixtures.py` | Parse project files and resolve snapshot membership | Validate a source reference |
| `rag/context.py` | Prepare the client query and citable candidates from one resolved case | Inspect the evidence available to a future ranker |

Place helper functions beside the behavior they support. For instance, duplicate source validation belongs in the fixture reader. Add a shared utility module when multiple callers need the same operation.

## Follow one request

For `GET /api/cases/whatsapp-after`, FastAPI resolves the repository dependency first. In native fixture mode it uses the prevalidated in-memory collection. In Compose it opens a SQLAlchemy Session, looks up the case by primary key and validates the JSONB payload as a CaseDetail. The route returns the same public schema in both modes. The web app displays the request and four evidence records. Evaluation labels are available only to offline tests and scoring.

## Database lifecycle

Compose passes libpq settings to psycopg. The API creates one engine and session factory per application lifespan. A PostgreSQL case request borrows a session and closes it on exit. Closing an uncommitted session rolls back its transaction and releases its connection. The application disposes the pool on shutdown. The health route is a process check.

The seed runs in its own process with one transaction for the batch. A successful batch commits once. A validation error or conflicting historical snapshot aborts the import. For an identical replay, the importer compares the stored payload with the input. Keep transaction ownership at the operation boundary when adding writes. Avoid commits inside repository read methods.

The SQLAlchemy model maps the existing fixture_snapshots table. The initial SQL under infra/postgres initializes fresh volumes. Existing volumes need no schema change for this refactor. For the first schema change, baseline the deployed layout in Alembic, review the migration and test upgrading an existing volume before adding fields that depend on it. The current seed never creates or migrates tables.

## Try retrieval preparation offline

From the repository root, with API dependencies installed:

```sh
PYTHONPATH=src uv --directory apps/api run --locked python - <<'PY'
from scopesignal.fixtures import load_cases
from scopesignal.rag.context import build_context

cases = load_cases()
for case_id in ("whatsapp-before", "whatsapp-after"):
    context = build_context(cases[case_id])
    print(context.snapshot_id, [source.source_id for source in context.candidates])
PY
```

The first line lists kl-p-email, kl-p-channels and kl-notes. The second adds kl-addendum. Each candidate retains its document ID, version, signing status, applicability, reference and exact text. The client's message becomes the query. Each authored excerpt is already a citation-sized unit. Passing a resolved snapshot into this function keeps unavailable sources outside the candidate set. An empty evidence list produces an empty candidate set.

## Build retrieval in this order

1. **Persist searchable excerpts and snapshot membership.** Use project-scoped keys. Backfill from validated fixtures. Keep the source IDs stable so existing citations resolve.
2. **Add the lexical baseline.** Filter by authorized project and snapshot, then rank eligible excerpts with PostgreSQL full-text search. Test that an explicitly excluded channel clause is reachable in the top three, the future amendment is absent, and the other project's similar language never appears.
3. **Evaluate vector retrieval.** Once there is a chosen embedding model, record its identifier, revision and dimension alongside embeddings. Compare pgvector results against the lexical baseline using the same eligible sources and held-out projects. The installed extension alone does not generate vectors.
4. **Add generation after retrieval is measurable.** Supply the request and retrieved excerpts with citation IDs, validate returned citations against that snapshot, and send the recommendation for human review. Measure retrieval and decision quality separately.

## Verification

Run `make api-check` for offline route, isolation, context and session tests. To exercise the changed repository and seed against PostgreSQL in a later session, use the [Docker guide](local-development.md), run `make docker-check` on the running stack, then stop it with `docker compose down`. The [architecture](architecture.md) explains the downstream review and task lifecycle.
