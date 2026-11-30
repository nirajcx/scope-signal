from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from .cases import Id, Record, Source

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)
]
Body = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=65536)
]
Decision = Literal["included", "bug", "needs_estimate", "clarify"]


class NewProject(Record):
    name: Name


class AddMember(Record):
    email: Name


class ProjectView(NewProject):
    id: str
    owner_id: str


class NewSource(Record):
    document_id: Id
    title: Name
    version: Name
    reference: Name
    source_type: Literal["proposal", "addendum", "meeting_notes", "delivery_ticket"]
    status: Literal["signed", "unsigned", "recorded", "verified"]
    applicability: Name
    excerpt: Body


class Proposal(Record):
    decision: Decision
    rationale: Body
    evidence_ids: list[Id] = Field(max_length=100)


class NewReview(Proposal):
    title: Name
    request: Body


class EditReview(Proposal):
    revision: int = Field(ge=1)


class Resolve(Record):
    revision: int = Field(ge=1)
    action: Literal["approve", "reject"]


class RevisionView(Proposal):
    revision: int
    author_id: str
    created_at: str
    expires_at: str
    resolved_by: str | None
    resolved_at: str | None
    outcome: str | None


class ReviewView(Record):
    id: str
    title: str
    request: str
    revision: int
    state: str
    history: list[RevisionView]


class TaskView(Record):
    review_id: str
    kind: Literal["implementation", "estimation", "defect", "clarification"]
    delivery: Literal["pending", "sending", "sent", "uncertain"]


class ProjectBoard(Record):
    reviews: list[ReviewView]
    sources: list[Source]
    tasks: list[TaskView]
