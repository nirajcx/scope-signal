from contextlib import closing
from datetime import UTC, datetime
from pathlib import PurePath
from urllib.parse import quote
from uuid import uuid4

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy import select

from ..db.models import EvidenceFile
from ..rag.indexing import index_evidence_file
from ..services.dispatch import object_store
from .dependencies import CurrentUser, Database
from .projects import project_for

router = APIRouter(prefix="/api/projects/{project_id}/files", tags=["evidence files"])
LIMIT = 8 * 1024 * 1024
EXTENSIONS = {
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".gif",
    ".tif",
    ".tiff",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
    ".csv",
    ".txt",
}


class FileInfo(BaseModel):
    id: str
    filename: str
    size: int
    uploaded_at: str
    embedding_status: str = "pending"
    embedding_progress: int = 0
    chunk_count: int = 0
    embedding_error: str | None = None


@router.get("", response_model=list[FileInfo])
def files(project_id: str, user: CurrentUser, db: Database):
    project_for(project_id, user, db)
    return db.scalars(
        select(EvidenceFile)
        .where(EvidenceFile.project_id == project_id)
        .order_by(EvidenceFile.uploaded_at.desc())
    ).all()


@router.post("", response_model=FileInfo, status_code=201)
async def upload(
    project_id: str,
    filename: str,
    request: Request,
    background_tasks: BackgroundTasks,
    user: CurrentUser,
    db: Database,
):
    project_for(project_id, user, db)
    if not 1 <= len(filename) <= 240 or any(
        c in "/\\" or ord(c) < 32 for c in filename
    ):
        raise HTTPException(422, "Invalid filename")
    if PurePath(filename).suffix.lower() not in EXTENSIONS:
        raise HTTPException(415, "Choose a PDF, image, Word, Excel, CSV or text file.")
    content = bytearray()
    async for chunk in request.stream():
        if len(content) + len(chunk) > LIMIT:
            raise HTTPException(413, "Choose a file up to 8 MiB.")
        content.extend(chunk)
    if not content:
        raise HTTPException(422, "The file is empty.")
    row = EvidenceFile(
        id=uuid4().hex,
        project_id=project_id,
        filename=filename,
        size=len(content),
        uploaded_at=datetime.now(UTC).isoformat(),
        content=bytes(content),
        embedding_status="pending",
        embedding_progress=0,
        chunk_count=0,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    background_tasks.add_task(
        index_evidence_file, request.app.state.session_factory, row.id
    )
    return row


@router.post("/{file_id}/reembed", response_model=FileInfo)
def reembed(
    project_id: str,
    file_id: str,
    request: Request,
    background_tasks: BackgroundTasks,
    user: CurrentUser,
    db: Database,
):
    project_for(project_id, user, db)
    row = db.scalar(
        select(EvidenceFile).where(
            EvidenceFile.project_id == project_id, EvidenceFile.id == file_id
        )
    )
    if row is None:
        raise HTTPException(404, "File not found")
    row.embedding_status = "pending"
    row.embedding_progress = 0
    row.embedding_error = None
    db.commit()
    db.refresh(row)
    background_tasks.add_task(
        index_evidence_file, request.app.state.session_factory, row.id
    )
    return row


@router.get("/{file_id}")
def download(project_id: str, file_id: str, user: CurrentUser, db: Database):
    project_for(project_id, user, db)
    row = db.scalar(
        select(EvidenceFile).where(
            EvidenceFile.project_id == project_id, EvidenceFile.id == file_id
        )
    )
    if row is None:
        raise HTTPException(404, "File not found")
    content = row.content
    if content is None:
        try:
            client, bucket = object_store()
            obj = client.get_object(Bucket=bucket, Key=row.object_key)
            with closing(obj["Body"]) as stream:
                content = stream.read()
        except (BotoCoreError, ClientError, OSError) as exc:
            raise HTTPException(503, "File storage unavailable. Please retry.") from exc
    return Response(
        content,
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": "attachment; filename*=UTF-8''"
            + quote(row.filename, safe=""),
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
