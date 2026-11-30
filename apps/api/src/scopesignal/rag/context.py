"""Prepare citation-bearing retrieval candidates from one resolved snapshot."""

from ..schemas.cases import CaseDetail, Id, Record, Source, Text


class EvidenceContext(Record):
    project_id: Id
    snapshot_id: Id
    request_id: Id
    query: Text
    candidates: list[Source]


def build_context(case: CaseDetail) -> EvidenceContext:
    return EvidenceContext(
        project_id=case.project_id,
        snapshot_id=case.snapshot_id,
        request_id=case.request_id,
        query=case.request,
        candidates=case.evidence,
    )
