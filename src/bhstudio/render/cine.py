"""Exportación de clip «Cine» (motion graphics) vía ffmpeg embebido."""

from __future__ import annotations

import subprocess
from pathlib import Path

import imageio_ffmpeg


def ffmpeg_path() -> str:
    return str(imageio_ffmpeg.get_ffmpeg_exe())


def export_cine(
    output: Path,
    width: int = 1920,
    height: int = 1080,
    fps: int = 60,
    duration: float = 5.0,
    title: str = "BH Replay Studio",
) -> Path:
    """Genera un MP4 H.264 básico como placeholder del clip Cine."""
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg_path(),
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"color=c=0x0b0f1a:s={width}x{height}:r={fps}",
        "-t",
        str(duration),
        "-vf",
        f"drawtext=text='{title}':fontcolor=white:fontsize=48:x=(w-text_w)/2:y=(h-text_h)/2",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        str(output),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return output

