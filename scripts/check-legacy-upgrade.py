"""Exercise adoption of an unversioned legacy database on the disposable CI cluster."""

import importlib.util
import os
import subprocess
from pathlib import Path
from uuid import uuid4

import psycopg
from alembic.migration import MigrationContext
from alembic.operations import Operations
from psycopg import sql
from sqlalchemy import create_engine


def main() -> None:
    name = "scope_upgrade_" + uuid4().hex
    with psycopg.connect(autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            engine = create_engine(
                "postgresql+psycopg://", connect_args={"dbname": name}
            )
            path = Path("alembic/versions/0001_legacy.py")
            spec = importlib.util.spec_from_file_location("baseline", path)
            assert spec and spec.loader
            baseline = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(baseline)
            try:
                with engine.begin() as conn:
                    baseline.op = Operations(MigrationContext.configure(conn))
                    baseline.upgrade()
                    conn.exec_driver_sql(
                        "INSERT INTO users (user_id,tenant_id,email,password_hash,first_name,last_name,gender,age,created_at) "
                        "VALUES ('legacy','tenant','legacy@example.test','historical','Legacy','PM','prefer_not_to_say',30,'2026-01-01')"
                    )
                    conn.exec_driver_sql(
                        "INSERT INTO chats VALUES ('prior-chat','legacy','tenant','Keep this chat','2026-01-01')"
                    )
                env = {**os.environ, "PGDATABASE": name}
                for _ in range(2):
                    subprocess.run(["alembic", "upgrade", "head"], check=True, env=env)
                    subprocess.run(
                        ["python", "-m", "scopesignal.db.seed"], check=True, env=env
                    )
                with engine.connect() as conn:
                    assert (
                        conn.exec_driver_sql(
                            "SELECT session_version FROM users WHERE user_id='legacy'"
                        ).scalar_one()
                        == 0
                    )
                    assert (
                        conn.exec_driver_sql(
                            "SELECT title FROM chats WHERE chat_id='prior-chat'"
                        ).scalar_one()
                        == "Keep this chat"
                    )
                    assert (
                        conn.exec_driver_sql(
                            "SELECT count(*) FROM fixture_snapshots"
                        ).scalar_one()
                        >= 7
                    )
                print(
                    "Verified legacy adoption, preservation of user and chat, and replay of migration and seed."
                )
            finally:
                engine.dispose()
        finally:
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


if __name__ == "__main__":
    main()
