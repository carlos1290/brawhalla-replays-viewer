"""Modelos QML para la biblioteca de replays."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Property, QAbstractListModel, QModelIndex, Qt, Signal, Slot

from bhstudio.core import analysis as A2
from bhstudio.core import analysis as analysis_mod
from bhstudio.core import catalog, library, paths
from bhstudio.core.replay import InvalidReplayError, parse_file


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
        self._selected: dict[str, Any] = {}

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

    def roleNames(self) -> dict[int, Any]:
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

    @Property(dict, notify=selectedChanged)
    def selected(self) -> dict[str, Any]:
        return self._selected

    @Slot(str)
    def selectReplay(self, path: str) -> None:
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
        stats_list = []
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
            try:
                ps = analysis_mod.analyze_player(replay, p.entity_id)
                stats_list.append(
                    {
                        "name": p.name,
                        "apm": round(ps.actions_per_minute, 1),
                        "attacks": ps.total_attacks,
                        "dodges": ps.total_dodges,
                        "jumps": ps.jumps,
                        "deaths": len(ps.deaths),
                    }
                )
            except Exception:  # noqa: BLE001
                pass
        self._selected = {
            "path": path,
            "stage": catalog.stage_name(replay.level_id),
            "playlist": catalog.playlist_name(replay.header.playlist_id),
            "rules": rules,
            "players": players,
            "stats": stats_list,
            "length_ms": replay.length_ms,
            "result": ", ".join(
                f"{eid}:{score}"
                for eid, score in (
                    replay.results[-1].scores.items() if replay.results else []
                )
            ),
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




class ReplayTimelineModel(QAbstractListModel):
    """Eventos de timeline para el visor de replay."""

    TimestampRole = Qt.ItemDataRole.UserRole + 1
    PlayerRole = Qt.ItemDataRole.UserRole + 2
    ActionRole = Qt.ItemDataRole.UserRole + 3

    def __init__(self, parent: Any = None) -> None:
        super().__init__(parent)
        self._events: list[dict[str, Any]] = []
        self._length_ms = 0

    def rowCount(self, parent: QModelIndex | None = None) -> int:  # type: ignore[override]
        if parent is None:
            parent = QModelIndex()
        if parent.isValid():
            return 0
        return len(self._events)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:  # type: ignore[override]
        if not index.isValid() or index.row() >= len(self._events):
            return None
        ev = self._events[index.row()]
        if role == self.TimestampRole:
            return ev["timestamp"]
        if role == self.PlayerRole:
            return ev["player"]
        if role == self.ActionRole:
            return ev["action"]
        if role == Qt.ItemDataRole.DisplayRole:
            return f"{ev['timestamp']}ms {ev['player']}: {ev['action']}"
        return None

    def roleNames(self) -> dict[int, Any]:
        return {
            self.TimestampRole: b"timestamp",
            self.PlayerRole: b"player",
            self.ActionRole: b"action",
        }

    @Property(int)
    def lengthMs(self) -> int:
        return self._length_ms

    @Slot(str)
    def load(self, path: str) -> None:
        self.beginResetModel()
        self._events = []
        self._length_ms = 0
        try:
            replay = parse_file(path)
        except InvalidReplayError:
            self.endResetModel()
            return
        self._length_ms = replay.length_ms
        for entity_id, inputs in replay.inputs.items():
            player = replay.player(entity_id)
            name = player.name if player else str(entity_id)
            try:
                actions = A2.extract_actions(list(inputs))
            except Exception:
                actions = []
            if actions:
                for a in actions:
                    self._events.append(
                        {"timestamp": a.timestamp, "player": name, "action": a.name}
                    )
            else:
                for inp in inputs:
                    self._events.append(
                        {"timestamp": inp.timestamp, "player": name, "action": str(inp.flags)}
                    )
        self._events.sort(key=lambda e: e["timestamp"])
        self.endResetModel()

