# Working in ScopeSignal

This workspace implements private human review alongside a public synthetic fixture explorer. Keep the AI/ML learning track separate from human authorization. Start with README.md and docs/roadmap.md. Implement the next milestone against the boundaries in docs/architecture.md.

- Run from root with `make setup`, `make api` and `make web`. Before handoff run `make api-check` and `make web-check`, then exercise the changed behavior through its normal entry point.
- Native FastAPI loads one JSON file per project. Compose seeds validated immutable snapshots into PostgreSQL and queries them per request. The Next.js server fetches compact summaries and one selected detail. Keep settings on the server and runtime dependencies local.
- Give each document, source excerpt, project, case, request and snapshot stable IDs. A case ID selects one snapshot. Revisions of the same request share its request ID. Preserve historical snapshots and source text. Add a new source ID for changed text.
- Resolve only explicitly listed evidence IDs within the owning project. A matching clause in another project is irrelevant. Signed applicability and amendments determine precedence. Meeting discussion and client claims alone establish neither approval nor observed delivery.
- Put gold decisions, rationales and required citations exclusively in fixtures/evals. Keep them outside application imports, responses, retrieval and model prompts. Test reference integrity and negative isolation cases.
- A recommendation never authorizes an action. Only a verified PM approval of the current revision may create downstream work. Keep implementation and estimation distinct.
- Open the repository root in Antigravity. Read apps/web/AGENTS.md before frontend changes. Keep route composition under app, explorer views under components/explorer and shadcn primitives under components/ui. See docs/local-development.md for Compose setup. Run make docker-check on the running stack after storage or container changes.
- Use annotated Python, strict TypeScript, explicit contracts, generated uv/npm locks and small changes. A feature is done when its relevant failure paths and isolation guarantees pass locally, docs match the working commands, and the final diff contains only intended source changes.

For FastAPI changes, read the [backend and retrieval guide](docs/backend-foundation.md). It includes database session ownership, the package map and an offline example.
