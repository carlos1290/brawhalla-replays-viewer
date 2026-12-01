"""Controlador de acciones de la aplicación (export, lanzar juego, video)."""

from __future__ import annotations

import webbrowser
from pathlib import Path

from PySide6.QtCore import Property, QObject, Signal, Slot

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

    @Slot()
    def openBrawlhalla(self) -> None:
        webbrowser.open("steam://rungameid/291550")

