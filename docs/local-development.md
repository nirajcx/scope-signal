# Local development with Docker and Antigravity

## First run

1. Start Docker Desktop (or Docker Engine with Compose v2 or newer). Open the **scope-signal repository root** in Antigravity so the API, UI, fixtures and Compose file share one workspace.
2. In the integrated terminal run the commands below. This checkout already has a local `.env`. The copy command creates it on a fresh checkout and preserves existing values.

   ```sh
   cp -n .env.example .env
   docker compose up -d --build
   docker compose ps -a
   ```

3. Open the [explorer](http://127.0.0.1:3000). Create a website account, open **Fixture Explorer**, and in the case library, search for “WhatsApp” and select Kite & Loom snapshot `kl-r05-v1`. Read proposal § 3.2. Select `kl-r05-v2` and read the additional Messaging addendum. Both snapshots show the same client message.
4. Run `make docker-check` to compare the live API responses with the validated public fixtures and execute a real pgvector distance query. This check runs inside the API container. It requires no host Python installation.
5. At the end of the session run `docker compose down`. This releases the local ports and retains the database volume. Start again with the same up command.

Compose pulls PostgreSQL with pgvector, builds the Python and Node images, initializes the database on its first boot, and runs a one-shot seed before serving requests. First-time builds need internet access. An exited seed container with status 0 means the import completed. For a source change, rerun the build command. For hot reload while editing the web app, use the native workflow in the README with the stack stopped.

## Settings

Edit the root `.env` for Compose. All published ports bind to 127.0.0.1. The defaults below are for local development.

| Variable | Default | Purpose |
| --- | --- | --- |
| POSTGRES_DB | scopesignal | Database created on first initialization |
| POSTGRES_USER | admin | Local PostgreSQL administrator |
| POSTGRES_PASSWORD | admin123 | Local administrator password |
| POSTGRES_PORT | 5432 | Port for a host SQL client |
| API_PORT | 8000 | Port for direct API calls from the host |
| WEB_PORT | 3000 | Port to open in your browser |
| SCOPESIGNAL_API_URL | http://127.0.0.1:8000 | Native Next.js server override. Compose sets http://api:8000 independently. |

Sign in to the web workspace and use the navigation to open the fixture explorer. The username and password apply to PostgreSQL. To connect from a desktop SQL client use host `127.0.0.1`, the published database port, and the database name above. A shared or deployed environment needs its own credentials and access controls.

## Inspect the running software

```sh
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:8000/api/cases/whatsapp-after
docker compose exec db psql -U admin -d scopesignal
```

Inside psql, try:

```sql
SELECT project_id, snapshot_id, jsonb_array_length(payload->'evidence') AS sources
FROM fixture_snapshots
ORDER BY project_id, snapshot_id;

SELECT extversion FROM pg_extension WHERE extname = 'vector';
SELECT '[1,0]'::vector <-> '[0,1]'::vector AS distance;
```

Exit psql with `\q`. The distance example uses two synthetic vectors. Model-generated embeddings and semantic retrieval are planned work.

## Common fixes

- **Port already in use.** Change the corresponding published port in the root environment file, rerun Compose and use the new port in host URLs. Service-to-service addresses remain stable.
- **Database login fails after editing credentials.** PostgreSQL applies initialization settings to a fresh volume. For an existing volume, connect using the existing administrator and run `\password` in psql to rotate its password, then update the environment and recreate services. Preserve volumes containing data you need.
- **The UI reports that the API is unavailable.** Inspect `docker compose ps -a` and `docker compose logs --tail=80 seed api web`. Check the health endpoint. A failed seed prevents API startup.
- **A historical fixture changed.** Add a new immutable snapshot and case ID. Rerun the build command. Reimporting identical snapshots is safe. A changed payload under an existing ID rolls back the seed transaction.
- **Docker cannot connect.** Start the engine and confirm `docker info` succeeds before retrying.

## Working in Antigravity

Open the repository root as one project. The root AGENTS.md contains shared workspace instructions, including fixture isolation and verification commands. When changing the web app, also read apps/web/AGENTS.md for the installed Next.js conventions. Run Docker and make commands from the integrated terminal at the root. A first exercise is to add one fictional project snapshot and a separate expected label, run the checks, rebuild and locate the case by its snapshot ID. [Antigravity workspace rules](https://antigravity.google/docs/rules)

For FastAPI changes, read the [backend and retrieval guide](backend-foundation.md). It includes database session ownership, the package map and an offline example.

## Background jobs and service status

The Compose worker runs Celery with one beat scheduler; Redis supplies its queue and SeaweedFS stores immutable evidence archives. Use GET /health for process liveness and GET /ready for database availability and dependency diagnostics. Open the [workspace operating guide](workspace.md) for environment settings, approved-task delivery and reconciliation.

### Run the API with all local services

Stop the native Uvicorn server if it owns port 8000. From the repository root run the following commands.

```sh
docker compose up -d --build --wait api celery_worker
curl -fsS http://127.0.0.1:8000/ready
```

Expect `database` to report `postgres` and both `redis` and `s3` to report `ok`. The API and worker resolve the Compose service names on the internal network. The native development URLs in `.env` use host ports. To override endpoints inside containers, use `COMPOSE_REDIS_URL`, `COMPOSE_CELERY_BROKER_URL`, `COMPOSE_CELERY_RESULT_BACKEND`, or `COMPOSE_S3_ENDPOINT_URL`. Switching modes selects a different database. Existing SQLite records stay in the native development database.
