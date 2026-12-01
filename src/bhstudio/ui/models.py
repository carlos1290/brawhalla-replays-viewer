"""Modelos QML para la biblioteca de replays."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QAbstractListModel, QModelIndex, Qt, Slot, Signal, Property

from bhstudio.core import catalog, library, paths


class ReplayLibraryModel(QAbstractListModel):
    """Modelo liviano de la biblioteca para QML."""

    selectedChanged = Signal()

    PathRole = Qt.ItemDataRole.UserRole + 1
    PlaylistIdRole = Qt.ItemDataRole.UserRole + 2
    PlaylistNameRole = Qt.ItemDataRole.UserRole + 3
    LevelIdRole = Qt.ItemDataRole.UserRole + 4
    StageNameRole = Qt.ItemDataRole.UserRole + 5
    PlayersRole = Qt.ItemDataRole.UserRole + 6
    LengthMsRole = Qt.ItemDataRole.UserRole + 7
    DeathsRole = Qt.ItemDataRole.UserRole + 8
    InputsRole = Qt.ItemDataRole.UserRole + 9
    ErrorRole = Qt.ItemDataRole.UserRole + 10

    def __init__(self, parent: Any = None) -> None:
        super().__init__(parent)
        self._rows: list[dict[str, Any]] = []
        self._conn = library.connect()
        library.migrate(self._conn)
        self._text_filter = ""
        self._playlist_filter: int | None = None
        self._selected: dict = {}

    def rowCount(self, parent: QModelIndex | None = None) -> int:  # type: ignore[override]
        if parent is None:
            parent = QModelIndex()
        if parent.isValid():
            return 0
        return len(self._rows)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:  # type: ignore[override]
        if not index.isValid() or index.row() >= len(self._rows):
            return None
        row = self._rows[index.row()]
        if role == self.PathRole:
            return row["path"]
        if role == self.PlaylistIdRole:
            return row["playlist_id"]
        if role == self.PlaylistNameRole:
            return row["playlist_name"]
        if role == self.LevelIdRole:
            return row["level_id"]
        if role == self.StageNameRole:
            return row["stage_name"]
        if role == self.PlayersRole:
            return row["players"]
        if role == self.LengthMsRole:
            return row["length_ms"]
        if role == self.DeathsRole:
            return row["deaths_count"]
        if role == self.InputsRole:
            return row["inputs_total"]
        if role == self.ErrorRole:
            return row["error"]
        if role == Qt.ItemDataRole.DisplayRole:
            return row["players"]
        return None

    def roleNames(self) -> dict[int, bytes]:  # type: ignore[override]
        return {
            self.PathRole: b"path",
            self.PlaylistIdRole: b"playlistId",
            self.PlaylistNameRole: b"playlistName",
            self.LevelIdRole: b"levelId",
            self.StageNameRole: b"stageName",
            self.PlayersRole: b"players",
            self.LengthMsRole: b"lengthMs",
            self.DeathsRole: b"deaths",
            self.InputsRole: b"inputs",
            self.ErrorRole: b"error",
        }

    @Slot(str)
    def setTextFilter(self, text: str) -> None:
        self._text_filter = text
        self.refresh()

    @Slot(int)
    def setPlaylistFilter(self, playlist_id: int) -> None:
        self._playlist_filter = None if playlist_id < 0 else playlist_id
        self.refresh()

    @Property("QVariantMap", notify=selectedChanged)
    def selected(self) -> dict:
        return self._selected

    @Slot(str)
    def selectReplay(self, path: str) -> None:
        from bhstudio.core.replay import parse_file, InvalidReplayError
        from bhstudio.core import catalog

        try:
            replay = parse_file(path)
        except InvalidReplayError:
            self._selected = {"error": "No se pudo leer el replay"}
            self.selectedChanged.emit()
            return
        settings = replay.settings
        rules = (
            f"{settings.duration}s · {settings.starting_lives} stocks · "
            f"daño {settings.damage_multiplier}% · vel {settings.game_speed}%"
        )
        players = []
        for p in replay.players:
            legends = ", ".join(catalog.legend_name(h.hero_id) for h in p.heroes)
            players.append(
                {
                    "name": p.name,
                    "team": p.team,
                    "is_bot": p.is_bot,
                    "legends": legends,
                }
            )
        self._selected = {
            "path": path,
            "stage": catalog.stage_name(replay.level_id),
            "playlist": catalog.playlist_name(replay.header.playlist_id),
            "rules": rules,
            "players": players,
            "length_ms": replay.length_ms,
            "result": ", ".join(f"{eid}:{score}" for eid, score in (replay.results[-1].scores.items() if replay.results else [])),
        }
        self.selectedChanged.emit()

    def refresh(self) -> None:
        self.beginResetModel()
        rows = library.query_replays(
            self._conn, text=self._text_filter, playlist_id=self._playlist_filter
        )
        self._rows = []
        for r in rows:
            players = []
            try:
                import json

                players = json.loads(r["players_json"] or "[]")
            except (ValueError, TypeError):
                players = []
            names = ", ".join(p.get("name", "") for p in players)
            level_id = r["level_id"]
            stage = catalog.stage_name(level_id) if level_id is not None else ""
            playlist_id = r["playlist_id"]
            playlist = (
                catalog.playlist_name(playlist_id)
                if playlist_id is not None
                else (r["playlist_name"] or "")
            )
            self._rows.append(
                {
                    "path": r["path"],
                    "playlist_id": playlist_id,
                    "playlist_name": playlist,
                    "level_id": level_id,
                    "stage_name": stage,
                    "players": names,
                    "length_ms": r["length_ms"] or 0,
                    "deaths_count": r["deaths_count"] or 0,
                    "inputs_total": r["inputs_total"] or 0,
                    "error": r["error"],
                }
            )
        self.endResetModel()

    @Slot(str, result=bool)
    def setReplayDir(self, path: str) -> bool:
        if not paths.validate_replay_dir(path):
            return False
        paths.set_replay_dir(path)
        library.scan_library(path, conn=self._conn)
        self.refresh()
        return True

    @Slot(result=int)
    def scanDefault(self) -> int:
        rdir = paths.detect_replay_dir()
        if rdir is None:
            self.refresh()
            return 0
        library.scan_library(rdir, conn=self._conn)
        self.refresh()
        return library.count_replays(self._conn)

    def close(self) -> None:
        import contextlib

        with contextlib.suppress(Exception):
            self._conn.close()

