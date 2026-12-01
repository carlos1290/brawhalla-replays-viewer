"""Prueba del modelo de biblioteca QML."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from bhstudio.core import paths
from bhstudio.ui.models import ReplayLibraryModel


def test_model_scan(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    src = Path("tests/fixtures")
    replay_dir = tmp_path / "replays"
    replay_dir.mkdir()
    for p in src.glob("*.replay"):
        shutil.copy2(p, replay_dir / p.name)

    # usar DB temporal
    db = tmp_path / "ui.db"
    import bhstudio.core.library as libmod

    original_connect = libmod.connect

    def fake_connect(*a, **k):
        return original_connect(db)

    monkeypatch.setattr("bhstudio.ui.models.library.connect", fake_connect)
    monkeypatch.setattr(paths, "detect_replay_dir", lambda: replay_dir)
    monkeypatch.setattr(paths, "validate_replay_dir", lambda p: True)

    model = ReplayLibraryModel()
    count = model.scanDefault()
    assert count == 3
    assert model.rowCount() == 3
    model.close()

