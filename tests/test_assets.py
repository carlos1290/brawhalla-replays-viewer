"""Pruebas de assets, caché y placeholders."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from bhstudio.core import assets


def test_placeholder_generation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(assets, "assets_cache_dir", lambda: tmp_path)
    p = assets.generate_placeholder("Bödvar")
    assert p.exists()
    assert p.suffix == ".png"
    # determinista
    p2 = assets.generate_placeholder("Bödvar")
    assert p2 == p


def test_hash_mismatch_redownloads(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cache = tmp_path / "cache"
    cache.mkdir()
    monkeypatch.setattr(assets, "assets_cache_dir", lambda: cache)

    # manifiesto con un asset
    content = b"hello-asset"
    good_hash = hashlib.sha256(content).hexdigest()
    bad_hash = "0" * 64
    manifest = [{"id": "a1", "url": "http://example.com/a.png", "sha256": bad_hash, "type": "png"}]
    monkeypatch.setattr(assets, "load_manifest", lambda: manifest)

    # archivo cacheado con hash incorrecto
    dest = cache / "a1.png"
    dest.write_bytes(b"wrong")
    assert assets._sha256_file(dest) != good_hash

    # simular descarga que escribe el contenido correcto
    def fake_download(url: str, dest_path: Path) -> None:
        dest_path.write_bytes(content)

    monkeypatch.setattr(assets, "_download", fake_download)

    # actualizar manifiesto a hash correcto para que tras descarga valide
    manifest[0]["sha256"] = good_hash
    result = assets.ensure_asset("a1")
    assert result.exists()
    assert result.read_bytes() == content
    assert assets._sha256_file(result) == good_hash

