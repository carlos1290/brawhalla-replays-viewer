"""Controlador de acciones de la aplicación (export, lanzar juego)."""

from __future__ import annotations

import webbrowser
from pathlib import Path

from PySide6.QtCore import QObject, Slot

from bhstudio.render.exporter import export_cine_qml


class AppController(QObject):
    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)

    @Slot(str, result=str)
    def exportCine(self, output_path: str) -> str:
        try:
            out = export_cine_qml(Path(output_path), duration=5.0)
            return str(out)
        except Exception as exc:  # noqa: BLE001
            return f"ERROR: {exc}"

    @Slot()
    def openBrawlhalla(self) -> None:
        webbrowser.open("steam://rungameid/291550")

