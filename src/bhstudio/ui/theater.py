"""Teatro interno para reproducir MP4 exportados."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget


def play_video(path: Path) -> int:
    app = QApplication.instance() or QApplication([])
    window = QMainWindow()
    central = QWidget()
    layout = QVBoxLayout(central)
    video = QVideoWidget()
    layout.addWidget(video)
    window.setCentralWidget(central)
    player = QMediaPlayer()
    audio = QAudioOutput()
    player.setAudioOutput(audio)
    player.setVideoOutput(video)
    player.setSource(QUrl.fromLocalFile(str(path)))
    player.play()
    window.show()
    return app.exec() if hasattr(app, "exec") else 0

