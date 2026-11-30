"""Descarga, caché y placeholders de assets para BH Replay Studio."""

from __future__ import annotations

import contextlib
import hashlib
import json
import time
from pathlib import Path
from typing import Any

import httpx
from PIL import Image, ImageDraw, ImageFont

from .paths import cache_dir

MANIFEST_NAME = "assets.json"
MAX_RETRIES = 3


def _manifest_path() -> Path:
    return Path(__file__).parent.parent / "data" / MANIFEST_NAME


def load_manifest() -> list[dict[str, Any]]:
    path = _manifest_path()
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict)]
        if isinstance(data, dict) and isinstance(data.get("assets"), list):
            return [x for x in data["assets"] if isinstance(x, dict)]
    except (OSError, json.JSONDecodeError):
        pass
    return []


def _save_manifest(manifest: list[dict[str, Any]]) -> None:
    path = _manifest_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")


def assets_cache_dir() -> Path:
    p = cache_dir() / "assets"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def _asset_entry(asset_id: str) -> dict[str, Any] | None:
    for entry in load_manifest():
        if str(entry.get("id")) == str(asset_id):
            return entry
    return None


def _extension(entry: dict[str, Any]) -> str:
    url = str(entry.get("url", ""))
    if "." in url.split("?")[0]:
        return url.split("?")[0].rsplit(".", 1)[-1].lower()
    return str(entry.get("type", "bin")).lower()


def cached_path(asset_id: str) -> Path:
    entry = _asset_entry(asset_id)
    ext = _extension(entry) if entry else "bin"
    return assets_cache_dir() / f"{asset_id}.{ext}"


def _download(url: str, dest: Path) -> None:
    last_error: Exception | None = None
    for attempt in range(MAX_RETRIES):
        try:
            with httpx.stream("GET", url, timeout=30.0, follow_redirects=True) as response:
                response.raise_for_status()
                dest.parent.mkdir(parents=True, exist_ok=True)
                with dest.open("wb") as fh:
                    for chunk in response.iter_bytes():
                        fh.write(chunk)
            return
        except (httpx.HTTPError, OSError) as exc:
            last_error = exc
            time.sleep(0.5 * (attempt + 1))
    raise RuntimeError(f"No se pudo descargar {url}: {last_error}")


def ensure_asset(asset_id: str) -> Path:
    """Devuelve la ruta cacheada del asset, descargando si hace falta."""
    entry = _asset_entry(asset_id)
    if entry is None:
        return generate_placeholder(asset_id)

    dest = cached_path(asset_id)
    expected_hash = str(entry.get("sha256", "")).lower()

    # Si existe y el hash coincide, reutilizar.
    if dest.exists() and (not expected_hash or _sha256_file(dest) == expected_hash):
        return dest

    # Hash inválido o archivo faltante: re-descargar.
    if dest.exists() and expected_hash and _sha256_file(dest) != expected_hash:
        with contextlib.suppress(OSError):
            dest.unlink()

    url = str(entry.get("url", ""))
    if url:
        try:
            _download(url, dest)
        except RuntimeError:
            # Offline: si hay archivo previo, usarlo; si no, placeholder.
            if dest.exists():
                return dest
            return generate_placeholder(asset_id)
        # Verificar hash tras descarga.
        if expected_hash and dest.exists() and _sha256_file(dest) != expected_hash:
            with contextlib.suppress(OSError):
                dest.unlink()
            return generate_placeholder(asset_id)
        if dest.exists():
            return dest

    if dest.exists():
        return dest
    return generate_placeholder(asset_id)


def generate_placeholder(key: str, size: tuple[int, int] = (128, 128)) -> Path:
    """Genera un placeholder propio con la inicial y color determinista."""
    dest = assets_cache_dir() / f"placeholder_{_safe(key)}.png"
    if dest.exists():
        return dest
    # color determinista por hash de la key
    h = hashlib.sha256(key.encode("utf-8")).hexdigest()
    color = (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    img = Image.new("RGB", size, color)
    draw = ImageDraw.Draw(img)
    initial = (key[:1] or "?").upper()
    try:
        font: ImageFont.FreeTypeFont | ImageFont.ImageFont = ImageFont.truetype(
            "DejaVuSans-Bold.ttf", size[0] // 2
        )
    except OSError:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), initial, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((size[0] - tw) / 2, (size[1] - th) / 2), initial, fill=(255, 255, 255), font=font)
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest)
    return dest


def _safe(key: str) -> str:
    return "".join(c if c.isalnum() else "_" for c in key)


def sync_assets() -> dict[str, int]:
    """Descarga todos los assets del manifiesto que falten. Devuelve contadores."""
    downloaded = 0
    skipped = 0
    failed = 0
    for entry in load_manifest():
        aid = str(entry.get("id", ""))
        if not aid:
            continue
        dest = cached_path(aid)
        expected = str(entry.get("sha256", "")).lower()
        if dest.exists() and (not expected or _sha256_file(dest) == expected):
            skipped += 1
            continue
        try:
            ensure_asset(aid)
            downloaded += 1
        except Exception:  # noqa: BLE001
            failed += 1
    return {"downloaded": downloaded, "skipped": skipped, "failed": failed}

