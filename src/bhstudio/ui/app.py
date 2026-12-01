"""Bootstrap de la aplicación PySide6 + QML."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine

from bhstudio.ui.controller import AppController
from bhstudio.ui.models import ReplayLibraryModel, ReplayTimelineModel


def main() -> int:
    app = QGuiApplication(sys.argv)
    engine = QQmlApplicationEngine()
    model = ReplayLibraryModel()
    timeline = ReplayTimelineModel()
    engine.rootContext().setContextProperty("libraryModel", model)
    engine.rootContext().setContextProperty("timelineModel", timeline)
    controller = AppController()
    engine.rootContext().setContextProperty("appController", controller)
    qml_file = Path(__file__).parent / "qml" / "main.qml"
    engine.load(QUrl.fromLocalFile(str(qml_file)))
    if not engine.rootObjects():
        model.close()
        return 1
    code = app.exec()
    model.close()
    return code


if __name__ == "__main__":
    raise SystemExit(main())

