import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .api.routes import router
from .db.session import create_database_engine, session_factory
from .fixtures import load_cases
from .repositories.cases import FixtureCases


def create_app() -> FastAPI:
    mode = os.getenv("SCOPESIGNAL_STORAGE", "fixtures")
    if mode not in {"fixtures", "postgres"}:
        raise ValueError("SCOPESIGNAL_STORAGE must be fixtures or postgres")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_database_engine() if mode == "postgres" else None
        app.state.session_factory = session_factory(engine) if engine else None
        try:
            yield
        finally:
            if engine:
                engine.dispose()

    app = FastAPI(title="ScopeSignal fixture API", lifespan=lifespan)
    app.state.session_factory = None
    if mode == "fixtures":
        app.state.fixture_cases = FixtureCases(load_cases())
    app.include_router(router)
    return app
