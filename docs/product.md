# Product

A freelancer needs to explain why an item belongs in an estimate. An agency PM needs a consistent decision across clients and revisions. A delivery lead needs to know whether a reported issue is a regression. Each starts with the same question: given what we agreed to deliver and what shipped, how should we handle this request?

## Review workflow

The intended MVP captures the client’s words, identifies the authorized project, freezes applicable source versions and produces a cited recommendation. The PM can edit the decision or rationale, attach evidence for a new revision, approve the current revision, or reject it. Preserve the original recommendation and each reviewer change. Approval determines downstream work.

| Decision | Evidence threshold | Approved follow-up |
| --- | --- | --- |
| included | A current signed commitment covers the requested behavior | Implementation task |
| bug | An observed delivery or acceptance record supports a defect in agreed or previously delivered behavior | Defect task |
| needs_estimate | The agreement supports classifying the request as additional work | Estimation task |
| clarify | Missing facts, ambiguous wording or conflicting applicable evidence could change the decision | Record a specific question for PM follow-up |

## Two review examples

**WhatsApp confirmation.** In Kite & Loom’s first snapshot, proposal § 3.2 requires a separate estimate for additional channels. Planning notes discuss WhatsApp for phase two. The supported decision is needs_estimate. The second snapshot includes the signed addendum amending § 3.2 for one phase-one template. The same request now supports included. Preserve both snapshots, citations and revision histories.

**“Could you fix the confirmation? It looks wrong.”** The proposal establishes email content, but the message gives no channel, example order or actual discrepancy. Choose clarify and ask “Which order and confirmation channel did you check, what appeared, and what did you expect?” A reproducible duplicate receipt in an acceptance ticket would provide different evidence.

Today a reviewer can submit, revise, approve or reject a cited manual recommendation in a private project. Ranked retrieval and model-generated recommendations for private requests are the next learning milestones. Autonomous client commitments, cross-client clause reuse and unsupervised billing are outside scope.
