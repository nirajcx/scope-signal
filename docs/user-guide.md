# ScopeSignal walkthrough

ScopeSignal helps an agency decide what to do when a client requests work. A project member can compare the request with signed clauses, meeting notes and delivery records, record a decision, and approve a specific follow-up. The private review workflow works today with a human reviewer.

## Open the workspace

1. From the repository root, run `docker compose up -d --build` to start the whole application. Visit `http://127.0.0.1:3000`. When a native web development server already owns port 3000, keep it running and start the Docker backend with `docker compose up -d --build --wait api celery_worker`.
2. Open `http://127.0.0.1:8000/ready`. In the integrated setup the database reports `postgres`, Redis reports `ok`, and S3 reports `ok`.
3. Create a website account and sign in. Use your own email and password. The local database administrator credentials belong to the infrastructure.
4. Choose **Fixture Explorer** to inspect seven sample snapshots across two synthetic projects. Compare the WhatsApp request before and after the signed amendment. Open the source cards and compare the reference, version, status and exact excerpt. Switch to **Project reviews** to work with your own records.

## Review a real request

| Step | What to do | What happens |
| --- | --- | --- |
| 1. Create the project | Open **Project reviews → New project** and enter *Checkout pilot*. An owner can use **Add reviewer** with a registered teammate’s email. | Members gain access to this project's evidence, reviews and tasks. |
| 2. Record the agreement | Under **Evidence**, add a signed proposal excerpt with document ID `checkout-scope`, version `1.0`, reference `§ 3.2` and text “Additional confirmation channels require a separate estimate.” | PostgreSQL stores the versioned source. The worker archives a copy to S3. |
| 3. Capture the request | Under **Reviews → New request**, enter “Can we send a WhatsApp receipt after payment?” Choose **Needs estimate**, cite § 3.2 and explain why the extra channel needs pricing. | Saving creates a pending revision and freezes the evidence available at that moment. |
| 4. Handle a scope change | Before approving, add a signed addendum covering one WhatsApp receipt template. Use **Edit revision**, choose **Included**, cite the addendum and save. | Revision history preserves the earlier estimate proposal and shows the new reasoning. |
| 5. Resolve the review | Inspect the current revision and choose **Approve** or **Reject**. | Approval creates one local task for that revision. Rejection creates no task. A stale or expired revision cannot be approved. |
| 6. Inspect the outcome | Open **Tasks**. In this example you should see an implementation task. Reload the workspace to see the stored outcome. | The other approvals create estimation, defect or clarification tasks according to the selected decision. |

Use **New Chat** for private working notes and **Settings** to update your profile or password. Decisions, supporting evidence and approval history belong in **Project reviews**.

## Menu reference

| Screen or control | When to use it | Example |
| --- | --- | --- |
| Sign in / Create account | Register a website account once, then return with your email and password. | Maya creates her account before the first client call. |
| Project reviews / Project selector | Open the review desk and select the client project. | Maya selects Checkout pilot before recording its agreement. |
| New project / Add reviewer | Create a private project. The owner can add a registered teammate by email. | Maya adds Ravi so he can inspect the evidence and resolve a review. |
| Evidence / Add source | Enter a proposal, addendum, meeting note or delivery ticket. Paste or import plain text and record its document ID, version, status, reference and applicability. | A signed addendum covers one WhatsApp template for phase one. |
| Reviews / New request / Save revision | Record the client message, proposed outcome, supporting references and reason. | Maya proposes an estimate based on the additional-channel clause. |
| Edit revision / Revision history and cited evidence | Revise a pending proposal and inspect the original excerpts behind earlier decisions. | Ravi compares the earlier proposal with the new addendum. |
| Approve revision / Reject | Resolve the current pending revision. Approval creates a typed follow-up. Rejection closes the proposal without creating work. | Ravi approves the single template covered by the addendum. |
| Tasks / Approved follow-ups | Inspect the task type and delivery label. | “Available locally” means the task is visible in the workspace. “Integration delivered” records a successful integration delivery. |
| Fixture Explorer / Case library | Search sample cases by title, project or snapshot ID. Select a case to see its client message and source excerpts. | Compare Kite & Loom's WhatsApp snapshots before and after the amendment. |
| New Chat / Send / Recent Chats | Save personal notes, reopen a thread, rename it with the pencil or remove it with the trash icon. | Maya records “Ask the client which template language they need.” |
| Back to Chat | Return from the example explorer to the notes view. | Maya returns to her call notes after comparing cases. |
| Admin Settings | Edit your profile or change your password. Project owners manage reviewers inside the project desk. | Ravi uses his current password to set a new one. |
| Workspace menu / Toggle theme / Log out | On a phone, open the workspace menu for navigation. Switch the display theme or end the website session. | Maya opens the menu on her phone to switch from notes to project reviews. |

## How the services cooperate

The Next.js UI sends signed-in requests through its same-origin API proxy. FastAPI checks the session and project membership and reads or writes PostgreSQL. Approval and local task creation share one transaction. Redis brokers scheduled Celery work, including archiving committed evidence to the S3-compatible SeaweedFS service. If an n8n receiver is configured, the worker can also deliver approved tasks. Validate the receiver's duplicate protection before enabling it for a pilot.

## Where the AI work begins

The revision context API already supplies the query and frozen candidate sources to an authorized member. Begin with checkpoint **12** by ranking these candidates and returning three source IDs. Use the same WhatsApp example to check which clause ranks first before and after the amendment. Then generate a cited draft for human review (**10**), measure decisions and citations on held-out cases (**13**), compare bounded agents (**14**), and run a PM pilot (**17**). The optional demo Groq adapter and pgvector installation provide starting points. Private AI recommendations, ranked retrieval and measured model quality are open milestones.

For the context endpoint, local commands and archival behavior, see the [workspace guide](workspace.md). For the rationale and acceptance criteria of every remaining milestone, see the [checkpoint tracker](checkpoints.md).
