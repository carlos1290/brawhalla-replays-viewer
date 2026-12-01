"""Pruebas de rutas y configuración multiplataforma."""

from __future__ import annotations

from pathlib import Path

import pytest

from bhstudio.core import paths


def test_parse_libraryfolders(tmp_path: Path) -> None:
    vdf = tmp_path / "libraryfolders.vdf"
    vdf.write_text(
        '"libraryfolders"\n{\n'
        '\t"0"\n\t{\n\t\t"path"\t\t"/tmp/lib0"\n\t}\n'
        '\t"1"\n\t{\n\t\t"path"\t\t"/tmp/lib1"\n\t}\n}\n',
        encoding="utf-8",
    )
    libs = paths.parse_libraryfolders(vdf)
    assert libs == [Path("/tmp/lib0"), Path("/tmp/lib1")]


def test_brawlhalla_replay_dir_for_library() -> None:
    p = paths.brawlhalla_replay_dir_for_library(Path("/media/lib"))
    assert p == Path(
        "/media/lib/steamapps/compatdata/291550/pfx/drive_c/users/steamuser/BrawlhallaReplays"
    )


def test_validate_replay_dir(tmp_path: Path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    assert not paths.validate_replay_dir(empty)
    replay_dir = tmp_path / "BrawlhallaReplays"
    replay_dir.mkdir()
    (replay_dir / "a.replay").write_text("x", encoding="utf-8")
    assert paths.validate_replay_dir(replay_dir)


@pytest.mark.skipif(
    not __import__('pathlib').Path(
        '/media/admincarlos/externo/SteamLibrary/steamapps/compatdata/291550/'
        'pfx/drive_c/users/steamuser/BrawlhallaReplays'
    ).exists(),
    reason='replays reales no disponibles',
)
def test_detect_existing_on_this_machine() -> None:
    # En este entorno debe detectar la biblioteca externa.
    dirs = paths.find_existing_replay_dirs()
    assert any("BrawlhallaReplays" in str(d) for d in dirs)


def test_config_roundtrip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(paths, "config_dir", lambda: tmp_path)
    cfg = paths.load_config()
    assert cfg["version"] == 1
    paths.set_replay_dir(tmp_path / "replays")
    cfg2 = paths.load_config()
    assert cfg2["replay_dir"] == str(tmp_path / "replays")

