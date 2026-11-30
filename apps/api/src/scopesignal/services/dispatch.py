"""Recoverable project-source archives and post-approval webhook delivery."""

import json
import logging
import os
import urllib.request

import boto3
from botocore.exceptions import ClientError
from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from ..db.models import DocumentRow, ReviewRow, TaskRow

log = logging.getLogger(__name__)


def archive_sources(sessions: sessionmaker[Session]) -> int:
    endpoint = os.environ["S3_ENDPOINT_URL"]
    bucket = os.environ["S3_BUCKET"]
    client = boto3.client("s3", endpoint_url=endpoint, region_name="us-east-1")
    try:
        client.head_bucket(Bucket=bucket)
    except ClientError as exc:
        if exc.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
            raise
        try:
            client.create_bucket(Bucket=bucket)
        except ClientError as creation:
            if creation.response["Error"]["Code"] != "BucketAlreadyOwnedByYou":
                raise
    with sessions() as db:
        pending = list(
            db.scalars(
                select(DocumentRow.id).where(DocumentRow.archived.is_(False)).limit(50)
            )
        )
    for source_id in pending:
        with sessions.begin() as db:
            row = db.get_one(DocumentRow, source_id)
            client.put_object(
                Bucket=bucket,
                Key=f"{row.project_id}/{row.id}.json",
                Body=json.dumps(row.source, sort_keys=True).encode(),
                ContentType="application/json",
            )
            row.archived = True
    return len(pending)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def dispatch_tasks(sessions: sessionmaker[Session], url: str) -> int:
    """Claim before sending. Ambiguous deliveries require explicit reconciliation."""
    with sessions() as db:
        ids = list(
            db.scalars(
                select(TaskRow.review_id).where(TaskRow.delivery == "pending").limit(50)
            )
        )
    sent = 0
    for review_id in ids:
        with sessions.begin() as db:
            claim = db.execute(
                update(TaskRow)
                .where(TaskRow.review_id == review_id, TaskRow.delivery == "pending")
                .values(delivery="sending")
            )
            if not claim.rowcount:
                continue
            task = db.get_one(TaskRow, review_id)
            review = db.get_one(ReviewRow, review_id)
            key = f"{review_id}:{task.revision}"
            body = {
                "event_id": key,
                "project_id": review.project_id,
                "review_id": review_id,
                "revision": task.revision,
                "title": review.title,
                "task_type": task.kind,
            }
        headers = {"Content-Type": "application/json", "Idempotency-Key": key}
        if secret := os.getenv("N8N_WEBHOOK_TOKEN"):
            headers["Authorization"] = f"Bearer {secret}"
        try:
            req = urllib.request.Request(
                url, data=json.dumps(body).encode(), headers=headers
            )
            with urllib.request.build_opener(NoRedirect()).open(
                req, timeout=10
            ) as response:
                if not 200 <= response.status < 300:
                    raise OSError("Unacknowledged delivery")
            status = "sent"
            sent += 1
        except (OSError, ValueError):
            log.warning("Reconcile delivery for event %s before retrying", key)
            status = "uncertain"
        with sessions.begin() as db:
            db.execute(
                update(TaskRow)
                .where(TaskRow.review_id == review_id, TaskRow.delivery == "sending")
                .values(delivery=status)
            )
    return sent
