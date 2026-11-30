# Using ScopeSignal: A Day in the Life

When a client sends a new message—"Can you add this?" or "This looks broken"—project managers and agency leads face a familiar trap: **promising work before checking what was actually signed.**

ScopeSignal is built to stop that trap. Here is how a PM uses it from the moment a client message arrives to the moment a task is safely created.

---

## Chapter 1: The WhatsApp Request (`kl-r05-v1`)

Meet **Maya**, a project manager at a small digital agency working with **Kite & Loom**.

On Tuesday morning, Kite & Loom's founder sends a WhatsApp-style request:
> *"Can we send order confirmations on WhatsApp too? We need it live before Friday."*

If Maya replies *"Sure, we'll get right on it!"* from memory, she might give away out-of-scope work—or worse, commit to a Friday deadline for something never scoped.

Instead, Maya opens **ScopeSignal** and submits the client's message under the **Kite & Loom** project. ScopeSignal freezes a **snapshot** (`kl-r05-v1`) of everything currently on record for that project:
1. **Proposal § 3.2**: Covers *order confirmation emails*, and explicitly states that *additional channels require an estimate*.
2. **Planning Notes**: Mentions WhatsApp was *discussed for Phase 2*, not Phase 1.
3. **Delivery Records**: Shows email confirmations are live, with no WhatsApp work delivered.

ScopeSignal's investigator agent searches **only** this snapshot—never leaking clauses from other clients like *Birch Ferry*—and returns a recommendation:
- **Decision**: `needs_estimate`
- **Citations**: Proposal § 3.2, Planning Notes
- **Rationale**: Additional channels require an estimate; WhatsApp was only discussed for Phase 2.

Maya sees the exact excerpts side-by-side with the recommendation. She doesn't have to dig through Google Drive or Slack threads. She approves the `needs_estimate` outcome, which queues an **estimation task** rather than engineering work.

---

## Chapter 2: The Signed Addendum Changes Everything (`kl-r05-v2`)

Two days later, Kite & Loom signs a **Messaging Addendum** that adds *one WhatsApp order confirmation template* to Phase 1.

Maya doesn't overwrite history. She attaches the signed addendum to the request, creating a **new revision** (`kl-r05-v2`). The client's original message is identical, and `kl-r05-v1` remains preserved so anyone can see why Tuesday's decision was `needs_estimate`.

On `kl-r05-v2`, ScopeSignal now sees **four** records, including the newly signed addendum. Because a signed addendum takes precedence over earlier planning notes, the recommendation updates to:
- **Decision**: `included`
- **Citations**: Signed Messaging Addendum
- **Rationale**: One WhatsApp template is now covered in Phase 1.

Maya reviews the cited addendum, clicks **Approve**, and only then does ScopeSignal create a single **implementation task** for engineering.

---

## Chapter 3: Bug vs. Duplicate vs. New Scope

Later that week, another message arrives from Kite & Loom reporting an issue. Maya uses ScopeSignal's **Duplicate confirmation** view to compare the client's report against **QA reproduction ticket `KL-118`**.

Because ScopeSignal separates **client claims** from **observed delivery evidence**, Maya can see whether the issue is:
- **`bug`**: Confirmed defect against signed/delivered behavior → routes to **defect triage**.
- **`included`**: Covered by current signed scope → routes to **implementation**.
- **`needs_estimate`**: Outside current signed scope → routes to **estimation**.
- **`clarify`**: Conflicting or missing evidence → routes to a **focused question for the PM** before anyone commits.

---

## Why This Matters

1. **No cross-client leaks**: *Birch Ferry*'s signed proposal can never justify *Kite & Loom*'s work.
2. **No silent scope creep**: Meeting notes and verbal discussions never override signed documents.
3. **No accidental action**: Recommendations never create tasks on their own—only a PM's explicit approval of the current revision triggers downstream work.
