from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Id = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9-]*$")]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Source(Record):
    source_id: Id
    document_id: Id
    title: Text
    source_type: Literal["proposal", "meeting_notes", "addendum", "delivery_ticket"]
    version: Text
    status: Literal["signed", "unsigned", "recorded", "verified"]
    reference: Text
    applicability: Text
    excerpt: Text


class CaseIdentity(Record):
    case_id: Id
    request_id: Id
    snapshot_id: Id
    title: Text


class Snapshot(CaseIdentity):
    request: Text
    evidence_ids: list[Id]


class Project(Record):
    project_id: Id
    project_name: Text
    sources: list[Source]
    cases: list[Snapshot]


class CaseSummary(CaseIdentity):
    project_id: Id
    project_name: Text


class CaseDetail(CaseSummary):
    request: Text
    evidence: list[Source]


class Health(Record):
    status: Literal["ok"] = "ok"
    services: dict[str, str] = Field(default_factory=dict)


class TriageResult(Record):
    case_id: Id
    model: Text
    decision: Literal["included", "bug", "needs_estimate", "clarify"]
    cited_source_ids: list[Id]
    rationale: Text
