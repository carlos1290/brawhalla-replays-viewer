"""Prueba de humo de la capa QML."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine


def test_qml_loads() -> None:
    QGuiApplication.instance() or QGuiApplication([])
    engine = QQmlApplicationEngine()
    from pathlib import Path

    qml = Path("src/bhstudio/ui/qml/main.qml")
    engine.load(str(qml))
    assert engine.rootObjects(), "main.qml no cargó"

