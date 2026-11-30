from collections.abc import Iterable
from pathlib import Path

from pydantic import ValidationError

from .schemas.cases import CaseDetail, Project

PROJECTS = Path(__file__).resolve().parents[4] / "fixtures" / "projects"


def unique(ids: Iterable[str], context: str) -> None:
    seen: set[str] = set()
    for key in ids:
        if key in seen:
            raise ValueError(f"{context}: duplicate ID {key}")
        seen.add(key)


def load_cases(directory: Path = PROJECTS) -> dict[str, CaseDetail]:
    if not directory.is_dir():
        raise ValueError(f"Missing project fixture directory: {directory}")
    cases: dict[str, CaseDetail] = {}
    project_ids: set[str] = set()
    for path in sorted(directory.glob("*.json")):
        try:
            project = Project.model_validate_json(path.read_bytes())
        except (ValidationError, OSError) as exc:
            raise ValueError(f"{path}: {exc}") from exc
        if project.project_id in project_ids:
            raise ValueError(f"{path}: duplicate project {project.project_id}")
        project_ids.add(project.project_id)
        unique((s.source_id for s in project.sources), str(path))
        unique((c.snapshot_id for c in project.cases), str(path))
        sources = {s.source_id: s for s in project.sources}
        for case in project.cases:
            context = f"{path}: {case.case_id}"
            if case.case_id in cases:
                raise ValueError(f"{context}: duplicate case ID")
            unique(case.evidence_ids, context)
            missing = set(case.evidence_ids) - sources.keys()
            if missing:
                raise ValueError(
                    f"{context}: missing project sources {sorted(missing)}"
                )
            cases[case.case_id] = CaseDetail(
                **case.model_dump(exclude={"evidence_ids"}),
                project_id=project.project_id,
                project_name=project.project_name,
                evidence=[sources[key] for key in case.evidence_ids],
            )
    return cases
