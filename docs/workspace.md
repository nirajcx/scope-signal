# Use the review workspace

## Run it

Open the repository root in Antigravity. Start Docker Desktop, copy the sample environment once with `cp -n .env.example .env`, then run `docker compose up -d --build`. Visit http://127.0.0.1:3000 and create your own account. The database administrator and S3 credentials are infrastructure settings. Website accounts are created in the UI.

## Work through one request

1. Choose **New project** and enter **Checkout pilot**. Only the owner and members can read private project data. To collaborate, have a second person register, then choose **Add reviewer** and enter their email. The owner can manage membership. Members can author and resolve reviews.
2. In **Evidence**, upload the original agreement (up to 8 MiB). For manual review, choose **Add source** to cite a specific passage. Enter document ID `checkout-scope`, version `1.0`, reference `§ 3.2`, status **signed**, and applicability **Phase one**. Paste “Additional confirmation channels require a separate estimate.” You can also import a UTF-8 plain-text excerpt up to 64 KiB. The immutable record includes the exact text and its metadata.
3. In **Reviews**, choose **New request**. Enter “WhatsApp confirmation” and the client message “Can we send a WhatsApp receipt after payment?” Select **Needs estimate**, cite § 3.2 and explain your reasoning. Saving creates a pending human-authored revision; it queues no task.
4. Add a **signed addendum** as a second source. For example, “Phase one includes one WhatsApp confirmation template.” Use **Edit revision**, change the decision to **Included**, select the new clause and save. Open **Revision history and cited evidence** to compare both decisions.
5. Approve the current revision. **Tasks** now lists one implementation task. Approving **Needs estimate** creates an estimation task, **Bug** a defect task and **Clarify** a clarification follow-up. Rejecting or expiring a revision produces no task. A pending revision expires 30 days after creation. The API checks the deadline on resolution and editing.
6. Return to **Evidence → Project files** to download the originals. Private chats store personal notes separately.

## Your first RAG exercise

The API already resolves an authorized, frozen input for every private review revision. Call the following route as a project member:

```text
GET /api/projects/{project_id}/reviews/{review_id}/revisions/{revision}/context
```

Use the browser's same-origin API while signed in, or pass an API access token as a Bearer header when working directly with FastAPI. The result contains the original query, project ID, request ID, snapshot ID and eligible source records. The captured list includes all project sources available at revision creation. Human-selected supporting citations and review outcomes stay outside this payload. Later uploads appear only in later revisions.

Start with the offline example in [the backend guide](backend-foundation.md). Implement a ranking function on these candidates, return the top three with source IDs, then evaluate on the fixture snapshot pairs. Connect your ranking and generation code at the pending recommendation stage. Reviewer authorization and task dispatch belong to the existing workflow.

## Operations

- **Storage.** Compose uses PostgreSQL, Alembic and a named data volume. Migration 0001 adopts the previous fixture and account tables. Migration 0002 adds session versions, project memberships, immutable sources, revisions and approved tasks. The one-shot seed runs migrations first and preserves existing snapshots. Back up a valuable database before an upgrade. Native development stores private workspace data in SQLite under `apps/api/.local/` when started with `make api`; tests use temporary databases.
- **Sessions.** The Next.js API proxy keeps access and refresh tokens in HttpOnly, SameSite cookies restricted to the API path. Browser calls use the current origin, including with custom Docker ports. After a password change, old session versions are rejected. Local mode can generate an ephemeral signing secret, which requires signing in again after API restart. For persistent sessions set a random `JWT_SECRET_KEY` (at least 32 characters). Set `SCOPESIGNAL_ENV=production` and distinct private credentials for a shared environment. Use HTTPS there.
- **Archiving.** Every 30 seconds the Celery worker picks up committed source rows, writes canonical JSON to `S3_BUCKET/{project_id}/{source_id}.json` and marks each successful write. Replaying the job writes the same immutable content to the same key. PostgreSQL is the authoritative source for review. The local SeaweedFS identity uses `S3_ACCESS_KEY` and `S3_SECRET_KEY`; choose JSON-safe values in the Compose identity template. Operate one integrated beat scheduler for this local stack.
- **Delivery.** Local tasks are available immediately. Setting `N8N_WEBHOOK_URL` enables delivery of pending approved tasks, including earlier approvals. Optionally set `N8N_WEBHOOK_TOKEN` for bearer authentication. The receiver must persist the supplied Idempotency-Key and use it to deduplicate external task creation. Each payload carries the event ID, project, review, revision, title and task type. A success response marks it sent. On an uncertain result, stop automatic retries and check the receiving system. For an event proven delivered or absent, run `docker compose exec api python -m scopesignal.db.reconcile REVIEW_ID REVISION confirmed-delivered` (or `confirmed-absent` to requeue). Reconcile a stranded sending state only after the original sender has stopped.
- **Checks.** Use `make api-check` and `make web-check`. Use `make docker-check` for the read-only snapshot/database check. On a disposable stack, `make integration-check` also creates synthetic accounts and tests concurrency. For browser tests run `cd apps/web`, `npx playwright install chromium`, then `SCOPE_TEST_WEB_URL=http://127.0.0.1:3000 npx playwright test`. Two projects exercise desktop and phone widths. Use `docker compose down` to stop the stack and preserve its volumes.

### Original file storage

In Docker, the archive worker checks every 30 seconds for uploaded originals, including files saved before migration 0004. Each pass moves up to 50 originals to the configured S3 bucket under `projects/{project_id}/originals/{file_id}`. PostgreSQL retains the file metadata and permissions. Downloads use the staged bytes while a transfer is pending and read S3 after it succeeds. A failed transfer keeps its source bytes for retry. Back up both the PostgreSQL and SeaweedFS volumes. Standalone native development keeps files locally when the Docker worker is absent.
