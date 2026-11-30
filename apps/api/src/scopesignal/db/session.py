from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker


def create_database_engine() -> Engine:
    """Let psycopg resolve PGHOST, PGPORT, PGDATABASE, PGUSER and PGPASSWORD."""
    return create_engine("postgresql+psycopg://", pool_pre_ping=True)


def session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(engine, expire_on_commit=False)
