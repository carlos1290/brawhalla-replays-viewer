"""Indexador de replays en SQLite para BH Replay Studio."""

from __future__ import annotations

import json
import os
import sqlite3
import time
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from .paths import data_dir
from .replay import InvalidReplayError, parse_file

SCHEMA_VERSION = 1

CREATE_REPLAYS = """
CREATE TABLE IF NOT EXISTS replays (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    path TEXT NOT NULL UNIQUE,
    mtime REAL NOT NULL,
    size INTEGER NOT NULL,
    version INTEGER,
    playlist_id INTEGER,
    playlist_name TEXT,
    level_id INTEGER,
    length_ms INTEGER,
    player_count INTEGER,
    deaths_count INTEGER,
    inputs_total INTEGER,
    players_json TEXT,
    error TEXT,
    parsed_at REAL NOT NULL
);
"""

CREATE_FTS = """
CREATE VIRTUAL TABLE IF NOT EXISTS replays_fts USING fts5(
    path, players, playlist, content='replays', content_rowid='id'
);
"""

CREATE_META = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


@dataclass
class ReplayRow:
    path: Path
    mtime: float
    size: int
    version: int | None
    playlist_id: int | None
    playlist_name: str | None
    level_id: int | None
    length_ms: int | None
    player_count: int | None
    deaths_count: int | None
    inputs_total: int | None
    players: list[dict[str, object]]
    error: str | None


def db_path() -> Path:
    return data_dir() / "library.db"


def connect(path: Path | None = None) -> sqlite3.Connection:
    p = path or db_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(p))
    conn.row_factory = sqlite3.Row
    return conn


def migrate(conn: sqlite3.Connection) -> None:
    conn.executescript(CREATE_REPLAYS + CREATE_META)
    import contextlib

    with contextlib.suppress(sqlite3.OperationalError):
        conn.execute(CREATE_FTS)
    conn.execute(
        "INSERT OR IGNORE INTO meta(key, value) VALUES ('schema_version', ?)",
        (str(SCHEMA_VERSION),),
    )
    conn.commit()


def upsert(conn: sqlite3.Connection, row: ReplayRow) -> None:
    players_json = json.dumps(row.players, ensure_ascii=False)
    conn.execute(
        """INSERT INTO replays(path, mtime, size, version, playlist_id, playlist_name,
           level_id, length_ms, player_count, deaths_count,
           inputs_total, players_json, error, parsed_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
           ON CONFLICT(path) DO UPDATE SET
             mtime=excluded.mtime, size=excluded.size, version=excluded.version,
             playlist_id=excluded.playlist_id, playlist_name=excluded.playlist_name,
             level_id=excluded.level_id, length_ms=excluded.length_ms,
             player_count=excluded.player_count, deaths_count=excluded.deaths_count,
             inputs_total=excluded.inputs_total, players_json=excluded.players_json,
             error=excluded.error, parsed_at=excluded.parsed_at""",
        (
            str(row.path),
            row.mtime,
            row.size,
            row.version,
            row.playlist_id,
            row.playlist_name,
            row.level_id,
            row.length_ms,
            row.player_count,
            row.deaths_count,
            row.inputs_total,
            players_json,
            row.error,
            time.time(),
        ),
    )
    # FTS best-effort
    try:
        rowid = conn.execute("SELECT id FROM replays WHERE path=?", (str(row.path),)).fetchone()[0]
        conn.execute("DELETE FROM replays_fts WHERE rowid=?", (rowid,))
        player_names = " ".join(str(p.get("name", "")) for p in row.players)
        conn.execute(
            "INSERT INTO replays_fts(rowid, path, players, playlist) VALUES (?,?,?,?)",
            (rowid, str(row.path), player_names, row.playlist_name or ""),
        )
    except sqlite3.OperationalError:
        pass
    # commit se hace al final del escaneo


def remove_missing(conn: sqlite3.Connection, present_paths: set[str]) -> None:
    rows = conn.execute("SELECT path FROM replays").fetchall()
    for (path,) in rows:
        if path not in present_paths:
            try:
                rowid = conn.execute("SELECT id FROM replays WHERE path=?", (path,)).fetchone()[0]
                conn.execute("DELETE FROM replays_fts WHERE rowid=?", (rowid,))
            except sqlite3.OperationalError:
                pass
            conn.execute("DELETE FROM replays WHERE path=?", (path,))
    # commit se hace al final del escaneo


def _parse_one(path_str: str) -> dict[str, object]:
    """Worker paralelo: parsea un replay y devuelve un dict serializable."""
    from pathlib import Path


    path = Path(path_str)
    try:
        stat = path.stat()
    except OSError as exc:
        return {"ok": False, "path": path_str, "error": str(exc), "mtime": 0.0, "size": 0}
    try:
        replay = parse_file(path)
    except InvalidReplayError as exc:
        return {
            "ok": False,
            "path": path_str,
            "error": str(exc),
            "mtime": stat.st_mtime,
            "size": stat.st_size,
        }
    players = [
        {
            "entity_id": pl.entity_id,
            "name": pl.name,
            "team": pl.team,
            "is_bot": pl.is_bot,
            "heroes": [h.hero_id for h in pl.heroes],
        }
        for pl in replay.players
    ]
    return {
        "ok": True,
        "path": path_str,
        "mtime": stat.st_mtime,
        "size": stat.st_size,
        "version": replay.version,
        "playlist_id": replay.header.playlist_id,
        "playlist_name": replay.header.playlist_name,
        "level_id": replay.level_id,
        "length_ms": replay.length_ms,
        "player_count": len(replay.players),
        "deaths_count": len(replay.deaths),
        "inputs_total": sum(len(v) for v in replay.inputs.values()),
        "players": players,
    }


def scan_library(
    replay_dir: str | Path,
    conn: sqlite3.Connection | None = None,
    progress: Callable[[int, int], None] | None = None,
) -> dict[str, int]:
    """Escanea incrementalmente. Devuelve contadores."""
    own_conn = conn is None
    if conn is None:
        conn = connect()
    migrate(conn)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=OFF")
    replay_dir = Path(replay_dir)
    files = sorted(replay_dir.glob("*.replay")) if replay_dir.is_dir() else []
    present: set[str] = set(str(p) for p in files)
    parsed = 0
    skipped = 0
    errors = 0
    total = len(files)

    # determinar cuáles necesitan parseo
    to_parse: list[tuple[Path, os.stat_result]] = []
    for path in files:
        try:
            stat = path.stat()
        except OSError:
            errors += 1
            continue
        existing = conn.execute(
            "SELECT mtime, size FROM replays WHERE path=?", (str(path),)
        ).fetchone()
        if existing and existing["mtime"] == stat.st_mtime and existing["size"] == stat.st_size:
            skipped += 1
        else:
            to_parse.append((path, stat))

    # parseo paralelo con worker que devuelve dict serializable
    if to_parse:
        workers = min(4, os.cpu_count() or 1)
        path_strings = [str(path) for path, _ in to_parse]
        try:
            with ProcessPoolExecutor(max_workers=workers) as executor:
                parsed_results: list[dict[str, object]] = list(
                    executor.map(_parse_one, path_strings)
                )
        except Exception:  # noqa: BLE001
            parsed_results = [_parse_one(ps) for ps in path_strings]

        stat_by_path = {str(path): stat for path, stat in to_parse}
        for result in parsed_results:
            path = Path(cast(str, result["path"]))
            stat = stat_by_path[str(path)]
            if result.get("ok"):
                row = ReplayRow(
                    path=path,
                    mtime=cast(float, result["mtime"]),
                    size=cast(int, result["size"]),
                    version=cast(int, result["version"]) if result["version"] is not None else None,
                    playlist_id=cast(int, result["playlist_id"])
                    if result["playlist_id"] is not None else None,
                    playlist_name=cast(str, result["playlist_name"])
                    if result["playlist_name"] is not None else None,
                    level_id=cast(int, result["level_id"])
                    if result["level_id"] is not None else None,
                    length_ms=cast(int, result["length_ms"])
                    if result["length_ms"] is not None else None,
                    player_count=cast(int, result["player_count"])
                    if result["player_count"] is not None else None,
                    deaths_count=cast(int, result["deaths_count"])
                    if result["deaths_count"] is not None else None,
                    inputs_total=cast(int, result["inputs_total"])
                    if result["inputs_total"] is not None else None,
                    players=cast(list[dict[str, object]], result["players"]),
                    error=None,
                )
            else:
                row = ReplayRow(
                    path=path,
                    mtime=cast(float, result["mtime"]),
                    size=cast(int, result["size"]),
                    version=None,
                    playlist_id=None,
                    playlist_name=None,
                    level_id=None,
                    length_ms=None,
                    player_count=None,
                    deaths_count=None,
                    inputs_total=None,
                    players=[],
                    error=cast(str, result.get("error"))
                    if result.get("error") is not None else None,
                )
                errors += 1
            upsert(conn, row)
            if result.get("ok"):
                parsed += 1
            if progress:
                progress(parsed + skipped, total)

    remove_missing(conn, present)
    conn.commit()
    if own_conn:
        conn.close()
    return {"total": total, "parsed": parsed, "skipped": skipped, "errors": errors}


def query_replays(
    conn: sqlite3.Connection,
    text: str = "",
    playlist_id: int | None = None,
    limit: int = 1000,
) -> list[sqlite3.Row]:
    migrate(conn)
    sql = "SELECT * FROM replays WHERE 1=1"
    params: list[object] = []
    if playlist_id is not None:
        sql += " AND playlist_id=?"
        params.append(playlist_id)
    if text:
        # búsqueda simple por nombre de jugador o playlist
        sql += " AND (playlist_name LIKE ? OR players_json LIKE ?)"
        like = f"%{text}%"
        params.extend([like, like])
    sql += " ORDER BY parsed_at DESC LIMIT ?"
    params.append(limit)
    return list(conn.execute(sql, params).fetchall())


def search_fts(conn: sqlite3.Connection, text: str, limit: int = 100) -> list[sqlite3.Row]:
    migrate(conn)
    try:
        rows = conn.execute(
            "SELECT r.* FROM replays r JOIN replays_fts f "
            "ON r.id=f.rowid WHERE replays_fts MATCH ? LIMIT ?",
            (text, limit),
        ).fetchall()
        return list(rows)
    except sqlite3.OperationalError:
        return []


def count_replays(conn: sqlite3.Connection) -> int:
    migrate(conn)
    result = conn.execute("SELECT COUNT(*) FROM replays").fetchone()[0]
    return int(result)

