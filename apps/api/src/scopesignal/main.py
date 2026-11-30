import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import accounts, audio, chats, evidence_files, project_chat, projects, routes
from .db.session import create_database_engine, local_sessions, session_factory
from .fixtures import load_cases
from .repositories.cases import FixtureCases
from .services.jwt_auth import _secret


def create_app() -> FastAPI:
    mode = os.getenv("SCOPESIGNAL_STORAGE", "fixtures")
    if mode not in {"fixtures", "postgres"}:
        raise ValueError("SCOPESIGNAL_STORAGE must be fixtures or postgres")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_database_engine() if mode == "postgres" else None
        if engine is not None:
            app.state.session_factory = session_factory(engine)
        try:
            yield
        finally:
            app.state.session_factory.kw["bind"].dispose()

    app = FastAPI(title="ScopeSignal API", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    _secret()
    app.state.storage_mode = mode
    app.state.session_factory = local_sessions() if mode == "fixtures" else None
    if mode == "fixtures":
        app.state.fixture_cases = FixtureCases(load_cases())
    for module in (
        routes,
        accounts,
        audio,
        chats,
        projects,
        evidence_files,
        project_chat,
    ):
        app.include_router(module.router)
    return app
