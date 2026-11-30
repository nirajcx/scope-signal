"""Record a verified downstream result after an ambiguous delivery."""

import argparse

from sqlalchemy import update

from .models import TaskRow
from .session import create_database_engine, session_factory


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review_id")
    parser.add_argument("revision", type=int)
    parser.add_argument("result", choices=["confirmed-delivered", "confirmed-absent"])
    args = parser.parse_args()
    state = "sent" if args.result == "confirmed-delivered" else "pending"
    engine = create_database_engine()
    try:
        with session_factory(engine).begin() as db:
            res = db.execute(
                update(TaskRow)
                .where(
                    TaskRow.review_id == args.review_id,
                    TaskRow.revision == args.revision,
                    TaskRow.delivery.in_(["sending", "uncertain"]),
                )
                .values(delivery=state)
            )
            if res.rowcount != 1:
                parser.error("No ambiguous delivery matches this event")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
