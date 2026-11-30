from sqlalchemy.dialects.postgresql import insert

from ..fixtures import load_cases
from .models import FixtureSnapshot
from .session import create_database_engine, session_factory


def seed() -> None:
    cases = load_cases()
    engine = create_database_engine()
    try:
        with session_factory(engine).begin() as session:
            for case in cases.values():
                payload = case.model_dump()
                statement = insert(FixtureSnapshot).values(
                    case_id=case.case_id,
                    project_id=case.project_id,
                    snapshot_id=case.snapshot_id,
                    payload=payload,
                )
                session.execute(
                    statement.on_conflict_do_nothing(index_elements=["case_id"])
                )
                stored = session.get(FixtureSnapshot, case.case_id)
                if stored is None or stored.payload != payload:
                    raise ValueError(
                        f"{case.case_id}: changed fixture needs a new snapshot and case ID"
                    )
    finally:
        engine.dispose()


if __name__ == "__main__":
    seed()
