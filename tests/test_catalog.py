"""Pruebas del catálogo."""

from __future__ import annotations

from bhstudio.core import catalog


def test_fallbacks() -> None:
    # IDs inexistentes usan fallback visible
    assert "Leyenda #" in catalog.legend_name(999999)
    assert "Escenario #" in catalog.stage_name(999999)
    assert "Modo #" in catalog.playlist_name(999999)


def test_real_ids_resolve() -> None:
    # stages y playlists del usuario deben resolverse sin fallback genérico
    import json
    from pathlib import Path

    stages = json.loads((Path("src/bhstudio/data/stages.json")).read_text(encoding="utf-8"))
    playlists = json.loads((Path("src/bhstudio/data/playlists.json")).read_text(encoding="utf-8"))
    for sid in stages:
        assert not catalog.stage_name(int(sid)).startswith("Escenario #")
    for pid in playlists:
        assert not catalog.playlist_name(int(pid)).startswith("Modo #")


def test_update_without_key_keeps_data() -> None:
    before = catalog.catalog_summary()
    catalog.update_legends(None)
    after = catalog.catalog_summary()
    assert after["stages"] == before["stages"]

