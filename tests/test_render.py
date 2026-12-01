"""Prueba básica de exportación Cine."""

from __future__ import annotations

from pathlib import Path

from bhstudio.render.cine import export_cine


def test_export_cine(tmp_path: Path) -> None:
    out = tmp_path / "clip.mp4"
    result = export_cine(out, duration=1.0)
    assert result.exists()
    assert result.stat().st_size > 0

