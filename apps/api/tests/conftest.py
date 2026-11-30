from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def local_settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SCOPESIGNAL_LOCAL_DB", str(tmp_path / "workspace.db"))
    monkeypatch.setenv("SCOPESIGNAL_ENV", "local")
