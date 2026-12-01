"""Controlador de acciones de la aplicación (export, lanzar juego, video)."""

from __future__ import annotations

import shutil
import threading
import time
import webbrowser
from pathlib import Path

from PySide6.QtCore import Property, QObject, Signal, Slot

from bhstudio.capture.recorder import record_screen
from bhstudio.core import paths
from bhstudio.render.exporter import export_cine_qml


class AppController(QObject):
    videoPathChanged = Signal()
    progressMessage = Signal(str)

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

    @Slot(int, int)
    def recordLastN(self, n: int, seconds: int) -> None:
        """Graba las últimas N replays automáticamente en segundo plano."""
        thread = threading.Thread(target=self._record_last_n, args=(n, seconds), daemon=True)
        thread.start()

    def _record_last_n(self, n: int, seconds: int) -> None:
        from bhstudio.core import paths

        rdir = paths.detect_replay_dir()
        if rdir is None:
            self.progressMessage.emit("No se encontró carpeta de replays")
            return
        files = sorted(rdir.glob("*.replay"), key=lambda p: p.stat().st_mtime, reverse=True)[:n]
        if not files:
            self.progressMessage.emit("Sin replays")
            return
        out_dir = Path.home() / "BrawlhallaReplays"
        out_dir.mkdir(parents=True, exist_ok=True)
        for idx, src in enumerate(files, start=1):
            self.progressMessage.emit(f"Procesando {idx}/{len(files)}: {src.name}")
            try:
                target_dir = paths.detect_replay_dir() or (Path.home() / "BrawlhallaReplays")
                target_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, target_dir / src.name)
                webbrowser.open("steam://rungameid/291550")
                time.sleep(8)
                out = out_dir / f"gameplay_{idx}.mp4"
                record_screen(out, duration=float(seconds), fps=30)
                self._video_path = str(out)
                self.videoPathChanged.emit()
                self.progressMessage.emit(f"Guardado: {out}")
            except Exception as exc:  # noqa: BLE001
                self.progressMessage.emit(f"Error en {src.name}: {exc}")
        self.progressMessage.emit("Completado")

    @Slot()
    def openBrawlhalla(self) -> None:
        webbrowser.open("steam://rungameid/291550")

