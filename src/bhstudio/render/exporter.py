"""Exportador de clip Cine usando QML offscreen + ffmpeg."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow


def render_qml_frame(qml_path: Path, output_image: Path) -> Path:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QGuiApplication([])
    engine = QQmlApplicationEngine()
    engine.load(QUrl.fromLocalFile(str(qml_path)))
    if not engine.rootObjects():
        raise RuntimeError("No se pudo cargar ExportScene.qml")
    window = engine.rootObjects()[0]
    if not isinstance(window, QQuickWindow):
        raise RuntimeError("El root no es QQuickWindow")
    window.show()
    app.processEvents()
    image = window.grabWindow()
    output_image.parent.mkdir(parents=True, exist_ok=True)
    image.save(str(output_image))
    return output_image


def export_cine_qml(
    output: Path,
    qml_path: Path | None = None,
    duration: float = 5.0,
    fps: int = 60,
) -> Path:
    if qml_path is None:
        qml_path = Path(__file__).resolve().parents[1] / "ui" / "qml" / "ExportScene.qml"
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame = output.with_suffix(".png")
    render_qml_frame(qml_path, frame)
    cmd = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-y",
        "-loop",
        "1",
        "-i",
        str(frame),
        "-t",
        str(duration),
        "-r",
        str(fps),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        str(output),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return output

