"""Controlador de acciones de la aplicación (export, lanzar juego, video)."""

from __future__ import annotations

import shutil
import time
import webbrowser
from pathlib import Path

from PySide6.QtCore import Property, QObject, Signal, Slot

from bhstudio.capture.recorder import record_screen
from bhstudio.core import paths
from bhstudio.render.exporter import export_cine_qml


class AppController(QObject):
    videoPathChanged = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._video_path = ""

    @Property(str, notify=videoPathChanged)
    def videoPath(self) -> str:
        return self._video_path

    @Slot(str, result=str)
    def exportCine(self, output_path: str) -> str:
        try:
            out = export_cine_qml(Path(output_path), duration=5.0)
            self._video_path = str(out)
            self.videoPathChanged.emit()
            return str(out)
        except Exception as exc:  # noqa: BLE001
            return f"ERROR: {exc}"

    @Slot(str)
    def setVideoPath(self, path: str) -> None:
        self._video_path = path
        self.videoPathChanged.emit()

    @Slot(str)
    def playInBrawlhalla(self, replay_path: str) -> None:
        """Copia el replay a la carpeta de Brawlhalla y lanza el juego."""
        target_dir = paths.detect_replay_dir()
        if target_dir is None:
            target_dir = Path.home() / "BrawlhallaReplays"
            target_dir.mkdir(parents=True, exist_ok=True)
        src = Path(replay_path)
        if src.exists():
            shutil.copy2(src, target_dir / src.name)
        webbrowser.open("steam://rungameid/291550")

    @Slot(int, result=str)
    def recordGameplay(self, seconds: int) -> str:
        try:
            out = Path.home() / "BrawlhallaReplays" / "gameplay.mp4"
            out.parent.mkdir(parents=True, exist_ok=True)
            record_screen(out, duration=float(seconds), fps=30)
            self._video_path = str(out)
            self.videoPathChanged.emit()
            return str(out)
        except Exception as exc:  # noqa: BLE001
            return f"ERROR: {exc}"

    @Slot(str, int, result=str)
    def playAndRecord(self, replay_path: str, seconds: int) -> str:
        """Copia el replay, lanza Brawlhalla y graba la pantalla automáticamente."""
        try:
            target_dir = paths.detect_replay_dir()
            if target_dir is None:
                target_dir = Path.home() / "BrawlhallaReplays"
                target_dir.mkdir(parents=True, exist_ok=True)
            src = Path(replay_path)
            if src.exists():
                shutil.copy2(src, target_dir / src.name)
            webbrowser.open("steam://rungameid/291550")
            time.sleep(8)
            out = Path.home() / "BrawlhallaReplays" / "gameplay.mp4"
            out.parent.mkdir(parents=True, exist_ok=True)
            record_screen(out, duration=float(seconds), fps=30)
            self._video_path = str(out)
            self.videoPathChanged.emit()
            return str(out)
        except Exception as exc:  # noqa: BLE001
            return "ERROR: " + str(exc)

    @Slot()
    def openBrawlhalla(self) -> None:
        webbrowser.open("steam://rungameid/291550")

