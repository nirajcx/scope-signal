# ScopeSignal

ScopeSignal is an evidence-first copilot for freelancers, agencies and project managers deciding how to handle a client request. A proposal may cover order emails while a later signed addendum covers WhatsApp. The intended product cites the applicable records and lets the PM revise or approve the decision before anyone promises delivery or asks a client to pay.

## Working today

The signed-in workspace supports private projects, reviewer membership, versioned source excerpts, manual recommendations, revision history and approval-driven tasks. A separate fixture explorer demonstrates seven synthetic snapshots. Redis/Celery archives evidence to S3-compatible storage. Optional webhook delivery connects approved tasks to an idempotent receiver. Ranked retrieval, embeddings and model experiments are the learning track.

Start with the [workspace walkthrough and RAG handoff](docs/workspace.md) and [checkpoint tracker](docs/checkpoints.md).

## Start with Docker

Open this repository in Antigravity and start Docker Desktop. From the repository root run:

```sh
cp -n .env.example .env
docker compose up -d --build
```

Open the [fixture explorer](http://127.0.0.1:3000). Compose runs the shadcn/ui web app, FastAPI and PostgreSQL 17 with pgvector. A one-shot seed imports public snapshots into the database. The local database login is `admin` / `admin123` for database `scopesignal`. Run `make docker-check` for the integration check and `docker compose down` to stop the stack while retaining data. See the [local development guide](docs/local-development.md) for all variables, SQL examples and troubleshooting.

## Native fixture development

Use Python 3.12, uv, Node 24, npm and make. Local verification used Python 3.12.15, uv 0.12.23, Node 24.18.1 and npm 12.0.2. First-time installation needs registry access. Native development uses an embedded SQLite workspace and local JSON demo fixtures. No model key is required.

```sh
make setup
make api
```

In a second terminal at the repository root:

```sh
make web
```

Open the [fixture explorer](http://127.0.0.1:3000). The [health endpoint](http://127.0.0.1:8000/health) and [case list](http://127.0.0.1:8000/api/cases) are available directly. To use another API host, set `SCOPESIGNAL_API_URL` in `apps/web/.env.local` and restart the web process. Next.js reads this setting on the server. The Make targets disable Next.js telemetry.

## 90-second walkthrough

1. Create a website account, open **Fixture Explorer** in the workspace menu, and select Kite & Loom’s WhatsApp request at snapshot `kl-r05-v1`. Read proposal § 3.2 and the planning notes. Additional channels need an estimate and WhatsApp was discussed for phase two.
2. Select WhatsApp confirmation at `kl-r05-v2`. The message is identical. A fourth record, the signed messaging addendum, now includes one template in phase one.
3. Select Duplicate confirmation. Compare the client’s report with the separately recorded QA reproduction in KL-118.
4. Open Birch Ferry’s Pilot confirmations. Its similar wording comes from a different signed proposal. Inspect the [before snapshot JSON](http://127.0.0.1:8000/api/cases/whatsapp-before) to see exactly what the UI receives.

## Checks

```sh
make api-check       # Ruff lint, format check, pytest
make web-check       # ESLint, strict TypeScript, production build
```

Individual frontend commands are `npm --prefix apps/web run lint`, `npm --prefix apps/web run typecheck` and `NEXT_TELEMETRY_DISABLED=1 npm --prefix apps/web run build`. Use the Docker workflow above to exercise the production standalone build. Restart the API after editing fixtures.

## Where to look

- `apps/api/src/scopesignal` contains the typed contracts, fixture reader and routes. Regression checks live in `apps/api/tests`.
- `apps/web/app` contains routing and global styles. `components/explorer` contains the case library and evidence view, `components/ui` contains shadcn/ui primitives, and `lib` contains the API reader and shared types.
- `compose.yaml` assembles the local stack. `infra/postgres` initializes fresh volumes and `scripts/check-compose.py` checks the live stack.
- `fixtures/projects` holds public inputs. Only offline scoring and tests read `fixtures/evals`.
- [User Guide](docs/user-guide.md) walks through a day-in-the-life PM story. [Product](docs/product.md) defines the four outcomes. [Architecture](docs/architecture.md) covers isolation, agents and approval transactions.
- [Evaluation](docs/evaluation.md) defines experiments and metrics. [Roadmap](docs/roadmap.md) gives milestone dependencies and acceptance criteria. [Agent guide](AGENTS.md) covers repository conventions.

For FastAPI changes, read the [backend and retrieval guide](docs/backend-foundation.md). It includes database session ownership, the package map and an offline example.
