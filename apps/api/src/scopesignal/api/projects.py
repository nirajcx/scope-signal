"""Private project evidence and human authorization. Public demo cases live separately."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from ..db.models import (
    DocumentRow,
    Membership,
    ProjectRow,
    ReviewRow,
    RevisionRow,
    TaskRow,
    UserRow,
)
from ..rag.context import EvidenceContext
from ..schemas.cases import Source
from ..schemas.workspace import (
    AddMember,
    EditReview,
    NewProject,
    NewReview,
    NewSource,
    ProjectBoard,
    ProjectView,
    Proposal,
    Resolve,
)
from .dependencies import CurrentUser, Database

router = APIRouter(prefix="/api/projects", tags=["projects"])
TASK_KIND = {
    "included": "implementation",
    "bug": "defect",
    "needs_estimate": "estimation",
    "clarify": "clarification",
}


def project_for(project_id: str, user: CurrentUser, db: Database) -> ProjectRow:
    if not db.get(Membership, (project_id, user.user_id)):
        raise HTTPException(404, "Project not found")
    return db.get_one(ProjectRow, project_id)


@router.get("", response_model=list[ProjectView])
def projects(user: CurrentUser, db: Database):
    return db.scalars(
        select(ProjectRow)
        .join(Membership)
        .where(Membership.user_id == user.user_id)
        .order_by(ProjectRow.name)
    ).all()


@router.post("", response_model=ProjectView, status_code=201)
def create_project(payload: NewProject, user: CurrentUser, db: Database):
    project = ProjectRow(id=uuid4().hex, name=payload.name, owner_id=user.user_id)
    db.add(project)
    db.flush()
    db.add(Membership(project_id=project.id, user_id=user.user_id))
    db.commit()
    return project


@router.post("/{project_id}/members")
def grant_membership(
    project_id: str, payload: AddMember, user: CurrentUser, db: Database
):
    project = project_for(project_id, user, db)
    if project.owner_id != user.user_id:
        raise HTTPException(403, "Only the project owner can add reviewers")
    person = db.scalar(select(UserRow).where(UserRow.email == payload.email.lower()))
    if person is None:
        raise HTTPException(404, "Ask the reviewer to create an account first")
    if not db.get(Membership, (project_id, person.user_id)):
        db.add(Membership(project_id=project_id, user_id=person.user_id))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            if not db.get(Membership, (project_id, person.user_id)):
                raise
    return {"ok": True}


@router.post("/{project_id}/sources", response_model=Source)
def add_source(project_id: str, payload: NewSource, user: CurrentUser, db: Database):
    project_for(project_id, user, db)
    source = Source(source_id=uuid4().hex, **payload.model_dump())
    key = dict(
        project_id=project_id,
        document_id=source.document_id,
        version=source.version,
        reference=source.reference,
    )
    db.add(DocumentRow(id=source.source_id, source=source.model_dump(), **key))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(select(DocumentRow).filter_by(**key))
        if existing and existing.source == {
            **source.model_dump(),
            "source_id": existing.id,
        }:
            return existing.source
        raise HTTPException(
            409,
            "This document version and reference already exist. Create a new version.",
        ) from None
    return source


def add_revision(
    db: Database, user: CurrentUser, review: ReviewRow, payload: Proposal
) -> None:
    ids = list(dict.fromkeys(payload.evidence_ids))
    available = list(
        db.scalars(
            select(DocumentRow.id)
            .where(DocumentRow.project_id == review.project_id)
            .order_by(DocumentRow.id)
        )
    )
    if not set(ids).issubset(available):
        raise HTTPException(422, "Select evidence belonging to this project")
    if not ids and payload.decision != "clarify":
        raise HTTPException(422, "A substantive decision requires a supporting source")
    now = datetime.now(UTC)
    db.add(
        RevisionRow(
            review_id=review.id,
            revision=review.revision,
            available_ids=available,
            evidence_ids=ids,
            decision=payload.decision,
            rationale=payload.rationale,
            author_id=user.user_id,
            created_at=now.isoformat(),
            expires_at=(now + timedelta(days=30)).isoformat(),
        )
    )


@router.post("/{project_id}/reviews", status_code=201)
def create_review(project_id: str, payload: NewReview, user: CurrentUser, db: Database):
    project_for(project_id, user, db)
    review = ReviewRow(
        id=uuid4().hex,
        project_id=project_id,
        title=payload.title,
        request=payload.request,
        revision=1,
        state="pending",
    )
    db.add(review)
    db.flush()
    add_revision(db, user, review, payload)
    db.commit()
    return {"id": review.id, "revision": 1}


def current_review(
    db: Database, project_id: str, review_id: str, user: CurrentUser, version: int
) -> ReviewRow:
    project_for(project_id, user, db)
    review = db.scalar(
        select(ReviewRow)
        .where(ReviewRow.project_id == project_id, ReviewRow.id == review_id)
        .with_for_update()
    )
    if review is None:
        raise HTTPException(404, "Review not found")
    if review.revision != version:
        raise HTTPException(409, "A newer revision exists. Reload the review.")
    return review


def transition(db: Database, review: ReviewRow, **changes) -> None:
    result = db.execute(
        update(ReviewRow)
        .where(
            ReviewRow.id == review.id,
            ReviewRow.revision == review.revision,
            ReviewRow.state == "pending",
        )
        .values(**changes)
    )
    if result.rowcount != 1:
        raise HTTPException(409, "Review changed. Reload before continuing.")


def pending_revision(db: Database, review: ReviewRow) -> RevisionRow:
    if review.state != "pending":
        raise HTTPException(409, "Review is closed")
    item = db.get_one(RevisionRow, (review.id, review.revision))
    if item.expires_at <= datetime.now(UTC).isoformat():
        transition(db, review, state="expired")
        item.outcome = "expired"
        db.commit()
        raise HTTPException(409, "Review expired")
    return item


@router.put("/{project_id}/reviews/{review_id}")
def revise(
    project_id: str,
    review_id: str,
    payload: EditReview,
    user: CurrentUser,
    db: Database,
):
    review = current_review(db, project_id, review_id, user, payload.revision)
    prior = pending_revision(db, review)
    transition(db, review, revision=payload.revision + 1)
    prior.outcome = "superseded"
    add_revision(db, user, review, payload)
    db.commit()
    return {"id": review.id, "revision": review.revision}


@router.post("/{project_id}/reviews/{review_id}/resolve")
def resolve(
    project_id: str, review_id: str, payload: Resolve, user: CurrentUser, db: Database
):
    review = current_review(db, project_id, review_id, user, payload.revision)
    target = "approved" if payload.action == "approve" else "rejected"
    if review.state == target:
        return {"state": target}
    revision = pending_revision(db, review)
    transition(db, review, state=target)
    revision.resolved_by = user.user_id
    revision.resolved_at = datetime.now(UTC).isoformat()
    revision.outcome = target
    if target == "approved":
        db.add(
            TaskRow(
                review_id=review_id,
                revision=payload.revision,
                kind=TASK_KIND[revision.decision],
            )
        )
    db.commit()
    return {"state": target}


@router.get("/{project_id}", response_model=ProjectBoard)
def dashboard(project_id: str, user: CurrentUser, db: Database):
    project_for(project_id, user, db)
    reviews = db.scalars(
        select(ReviewRow)
        .where(ReviewRow.project_id == project_id)
        .order_by(ReviewRow.title, ReviewRow.id)
    ).all()
    revisions = db.scalars(
        select(RevisionRow)
        .join(ReviewRow)
        .where(ReviewRow.project_id == project_id)
        .order_by(RevisionRow.revision)
    ).all()
    histories: dict[str, list] = {}
    for r in revisions:
        histories.setdefault(r.review_id, []).append(
            {
                k: getattr(r, k)
                for k in (
                    "revision",
                    "decision",
                    "rationale",
                    "evidence_ids",
                    "author_id",
                    "created_at",
                    "expires_at",
                    "outcome",
                    "resolved_by",
                    "resolved_at",
                )
            }
        )
    tasks = db.scalars(
        select(TaskRow).join(ReviewRow).where(ReviewRow.project_id == project_id)
    ).all()
    return {
        "sources": list(
            db.scalars(
                select(DocumentRow.source)
                .where(DocumentRow.project_id == project_id)
                .order_by(DocumentRow.document_id, DocumentRow.version)
            )
        ),
        "reviews": [
            {
                "id": r.id,
                "title": r.title,
                "request": r.request,
                "revision": r.revision,
                "state": r.state,
                "history": histories[r.id],
            }
            for r in reviews
        ],
        "tasks": [
            {"review_id": t.review_id, "kind": t.kind, "delivery": t.delivery}
            for t in tasks
        ],
    }


@router.get(
    "/{project_id}/reviews/{review_id}/revisions/{version}/context",
    response_model=EvidenceContext,
)
def evidence_context(
    project_id: str, review_id: str, version: int, user: CurrentUser, db: Database
) -> EvidenceContext:
    project_for(project_id, user, db)
    review = db.get(ReviewRow, review_id)
    revision = db.get(RevisionRow, (review_id, version))
    if not review or review.project_id != project_id or not revision:
        raise HTTPException(404, "Revision not found")
    records = db.scalars(
        select(DocumentRow.source)
        .where(
            DocumentRow.project_id == project_id,
            DocumentRow.id.in_(revision.available_ids),
        )
        .order_by(DocumentRow.id)
    )
    return EvidenceContext(
        project_id=project_id,
        snapshot_id=f"{review_id}-v{version}",
        request_id=review_id,
        query=review.request,
        candidates=[Source.model_validate(s) for s in records],
    )
