import os

from celery import Celery

from .db.session import create_database_engine, session_factory
from .rag.indexing import index_evidence_file
from .services.dispatch import archive_sources, dispatch_tasks

celery_app = Celery(
    "scopesignal",
    broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"),
    backend=os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0"),
)
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    beat_schedule={
        "archive-evidence": {"task": "scopesignal.archive", "schedule": 30.0},
        "deliver-approved": {"task": "scopesignal.deliver", "schedule": 30.0},
    },
)


@celery_app.task(name="scopesignal.ping")
def ping() -> str:
    return "pong"


@celery_app.task(name="scopesignal.archive")
def archive() -> int:
    engine = create_database_engine()
    try:
        return archive_sources(session_factory(engine))
    finally:
        engine.dispose()


@celery_app.task(name="scopesignal.deliver")
def deliver() -> int:
    url = os.getenv("N8N_WEBHOOK_URL")
    if not url:
        return 0
    engine = create_database_engine()
    try:
        return dispatch_tasks(session_factory(engine), url)
    finally:
        engine.dispose()


@celery_app.task(name="scopesignal.embed_file")
def embed_file(file_id: str) -> int:
    engine = create_database_engine()
    try:
        return index_evidence_file(session_factory(engine), file_id)
    finally:
        engine.dispose()
