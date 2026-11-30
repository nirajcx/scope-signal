from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker


def create_database_engine() -> Engine:
    """Let psycopg resolve PGHOST, PGPORT, PGDATABASE, PGUSER and PGPASSWORD."""
    return create_engine("postgresql+psycopg://", pool_pre_ping=True)


def session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(engine, expire_on_commit=False)


def local_sessions() -> sessionmaker[Session]:
    """Use SQLite for native workspace records and JSON for the public demo cases."""
    import os
    from pathlib import Path

    from sqlalchemy import event

    from .models import Base, FixtureSnapshot

    path = Path(os.getenv("SCOPESIGNAL_LOCAL_DB", ".local/scopesignal.sqlite3"))
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine("sqlite:///" + str(path.resolve()))

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _) -> None:
        connection.execute("PRAGMA foreign_keys=ON")

    tables = [
        t for t in Base.metadata.sorted_tables if t is not FixtureSnapshot.__table__
    ]
    Base.metadata.create_all(engine, tables=tables)
    return session_factory(engine)
