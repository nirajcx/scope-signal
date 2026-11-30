from typing import Any

from sqlalchemy import CheckConstraint, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class FixtureSnapshot(Base):
    __tablename__ = "fixture_snapshots"
    __table_args__ = (
        UniqueConstraint("project_id", "snapshot_id"),
        CheckConstraint("payload ?& ARRAY['case_id', 'project_id', 'snapshot_id']"),
        CheckConstraint(
            "case_id = payload->>'case_id' AND project_id = payload->>'project_id' "
            "AND snapshot_id = payload->>'snapshot_id'"
        ),
    )

    case_id: Mapped[str] = mapped_column(Text, primary_key=True)
    project_id: Mapped[str] = mapped_column(Text)
    snapshot_id: Mapped[str] = mapped_column(Text)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
