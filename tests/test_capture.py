"""Prueba básica del grabador de pantalla."""

from __future__ import annotations

from pathlib import Path

from bhstudio.capture.recorder import record_screen


def test_record_screen(tmp_path: Path) -> None:
    out = tmp_path / "rec.mp4"
    result = record_screen(out, duration=0.5, fps=5)
    assert result.exists()
    assert result.stat().st_size > 0

