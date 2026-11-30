"""Pruebas del indexador SQLite."""

from __future__ import annotations

import shutil
import time
from pathlib import Path

import pytest

from bhstudio.core import library


def test_scan_and_query(tmp_path: Path) -> None:
    src = Path(__file__).parent / "fixtures"
    replay_dir = tmp_path / "replays"
    replay_dir.mkdir()
    for p in src.glob("*.replay"):
        shutil.copy2(p, replay_dir / p.name)

    db = tmp_path / "lib.db"
    conn = library.connect(db)
    library.migrate(conn)
    stats = library.scan_library(replay_dir, conn=conn)
    assert stats["parsed"] == 3
    assert stats["skipped"] == 0
    assert library.count_replays(conn) == 3

    # incremental
    stats2 = library.scan_library(replay_dir, conn=conn)
    assert stats2["skipped"] == 3
    assert stats2["parsed"] == 0

    rows = library.query_replays(conn, text="zzzx4xd")
    assert len(rows) >= 1
    conn.close()


def test_remove_missing(tmp_path: Path) -> None:
    src = Path(__file__).parent / "fixtures"
    replay_dir = tmp_path / "replays"
    replay_dir.mkdir()
    for p in src.glob("*.replay"):
        shutil.copy2(p, replay_dir / p.name)
    db = tmp_path / "lib.db"
    conn = library.connect(db)
    library.migrate(conn)
    library.scan_library(replay_dir, conn=conn)
    # borrar un archivo
    list(replay_dir.glob("*.replay"))[0].unlink()
    library.scan_library(replay_dir, conn=conn)
    assert library.count_replays(conn) == 2
    conn.close()


@pytest.mark.skipif(
    not Path(
        "/media/admincarlos/externo/SteamLibrary/steamapps/compatdata/291550/"
        "pfx/drive_c/users/steamuser/BrawlhallaReplays"
    ).exists(),
    reason="replays reales no disponibles",
)
def test_real_library_performance(tmp_path: Path) -> None:
    real_dir = Path(
        "/media/admincarlos/externo/SteamLibrary/steamapps/compatdata/291550/"
        "pfx/drive_c/users/steamuser/BrawlhallaReplays"
    )
    db = tmp_path / "real.db"
    conn = library.connect(db)
    library.migrate(conn)
    t0 = time.time()
    stats = library.scan_library(real_dir, conn=conn)
    dt = time.time() - t0
    print(f"first scan: {dt:.2f}s stats={stats}")
    assert dt < 60
    assert stats["parsed"] + stats["skipped"] + stats["errors"] == stats["total"]
    # incremental
    t1 = time.time()
    stats2 = library.scan_library(real_dir, conn=conn)
    dt2 = time.time() - t1
    print(f"incremental: {dt2:.2f}s stats={stats2}")
    assert dt2 < 2
    conn.close()
