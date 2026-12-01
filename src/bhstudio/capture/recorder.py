"""Grabador de pantalla con mss + ffmpeg."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

import imageio_ffmpeg
import mss


def record_screen(
    output: Path,
    duration: float = 2.0,
    fps: int = 30,
    monitor_index: int = 1,
) -> Path:
    """Graba el monitor indicado durante `duration` segundos a MP4."""
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with mss.mss() as sct:
        monitor = sct.monitors[monitor_index]
        width = monitor["width"]
        height = monitor["height"]
        # capturar frames a un pipe rawvideo
        cmd = [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgra",
            "-s",
            f"{width}x{height}",
            "-r",
            str(fps),
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(output),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
        frame_time = 1.0 / fps
        end = time.time() + duration
        while time.time() < end:
            img = sct.grab(monitor)
            assert proc.stdin is not None
            proc.stdin.write(img.raw)
            time.sleep(frame_time)
        assert proc.stdin is not None
        proc.stdin.close()
        proc.wait(timeout=60)
    return output

