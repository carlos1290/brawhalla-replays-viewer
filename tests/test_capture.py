"""Prueba básica del grabador de pantalla."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from bhstudio.capture.recorder import record_screen


@pytest.mark.skipif(
    not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"),
    reason="sin display",
)
def test_record_screen(tmp_path: Path) -> None:
    out = tmp_path / "rec.mp4"
    result = record_screen(out, duration=0.5, fps=5)
    assert result.exists()
    assert result.stat().st_size > 0

