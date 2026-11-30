"""Rutas y configuración multiplataforma para BH Replay Studio."""

from __future__ import annotations

import json
import platform
import re
from pathlib import Path
from typing import Any

import platformdirs

APP_NAME = "bh-replay-studio"
BRAWLHALLA_APP_ID = "291550"
REPLAY_DIR_NAME = "BrawlhallaReplays"


def config_dir() -> Path:
    return Path(platformdirs.user_config_dir(APP_NAME))


def cache_dir() -> Path:
    return Path(platformdirs.user_cache_dir(APP_NAME))


def data_dir() -> Path:
    return Path(platformdirs.user_data_dir(APP_NAME))


def _config_path() -> Path:
    return config_dir() / "config.json"


def load_config() -> dict[str, Any]:
    path = _config_path()
    if not path.exists():
        return {"version": 1}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {"version": 1}
        data.setdefault("version", 1)
        return data
    except (OSError, json.JSONDecodeError):
        return {"version": 1}


def save_config(config: dict[str, Any]) -> None:
    path = _config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")


def _steam_root_candidates() -> list[Path]:
    system = platform.system()
    home = Path.home()
    candidates: list[Path] = []
    if system == "Windows" or system == "Darwin":
        candidates.append(home / "BrawlhallaReplays")
    else:
        # Linux
        candidates.append(home / ".local" / "share" / "Steam")
        candidates.append(home / ".steam" / "steam")
        candidates.append(home / ".var" / "app" / "com.valvesoftware.Steam" / "data" / "Steam")
    return candidates


def parse_libraryfolders(vdf_path: Path) -> list[Path]:
    """Devuelve las raíces de bibliotecas Steam declaradas en libraryfolders.vdf."""
    if not vdf_path.exists():
        return []
    try:
        text = vdf_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    libraries: list[Path] = []
    # Busca bloques "path" "..."
    for match in re.finditer(r'"path"\s*"([^"]+)"', text):
        libraries.append(Path(match.group(1)))
    return libraries


def steam_library_paths() -> list[Path]:
    roots: list[Path] = []
    for candidate in _steam_root_candidates():
        vdf = candidate / "steamapps" / "libraryfolders.vdf"
        if vdf.exists():
            roots.extend(parse_libraryfolders(vdf))
        if candidate.exists():
            roots.append(candidate)
    # dedup
    seen: set[str] = set()
    unique: list[Path] = []
    for r in roots:
        key = str(r)
        if key not in seen:
            seen.add(key)
            unique.append(r)
    return unique


def brawlhalla_replay_dir_for_library(library_root: Path) -> Path:
    return (
        library_root
        / "steamapps"
        / "compatdata"
        / BRAWLHALLA_APP_ID
        / "pfx"
        / "drive_c"
        / "users"
        / "steamuser"
        / REPLAY_DIR_NAME
    )


def _linux_flatpak_candidates() -> list[Path]:
    home = Path.home()
    bases = [
        home / ".var" / "app" / "com.valvesoftware.Steam",
        home / ".local" / "share" / "Steam",
    ]
    result: list[Path] = []
    for base in bases:
        result.append(
            base
            / "steamapps"
            / "compatdata"
            / BRAWLHALLA_APP_ID
            / "pfx"
            / "drive_c"
            / "users"
            / "steamuser"
            / REPLAY_DIR_NAME
        )
    return result


def detect_replay_candidates() -> list[Path]:
    """Lista carpetas candidatas (existentes o no) donde podrían estar los replays."""
    system = platform.system()
    candidates: list[Path] = []
    home = Path.home()

    if system == "Windows" or system == "Darwin":
        candidates.append(home / REPLAY_DIR_NAME)
    else:
        # Linux: Steam nativo, Flatpak y bibliotecas externas
        candidates.extend(_linux_flatpak_candidates())
        for lib in steam_library_paths():
            candidates.append(brawlhalla_replay_dir_for_library(lib))

    # dedup
    seen: set[str] = set()
    unique: list[Path] = []
    for c in candidates:
        key = str(c)
        if key not in seen:
            seen.add(key)
            unique.append(c)
    return unique


def find_existing_replay_dirs() -> list[Path]:
    return [p for p in detect_replay_candidates() if p.is_dir()]


def detect_replay_dir() -> Path | None:
    """Devuelve la primera carpeta existente con replays, respetando override manual."""
    config = load_config()
    override = config.get("replay_dir")
    if override:
        p = Path(override)
        if p.is_dir():
            return p
    for p in find_existing_replay_dirs():
        if any(p.glob("*.replay")):
            return p
    existing = find_existing_replay_dirs()
    if existing:
        return existing[0]
    return None


def validate_replay_dir(path: str | Path) -> bool:
    p = Path(path)
    if not p.is_dir():
        return False
    return any(p.glob("*.replay")) or p.name == REPLAY_DIR_NAME


def list_replay_files(path: str | Path) -> list[Path]:
    p = Path(path)
    if not p.is_dir():
        return []
    return sorted(p.glob("*.replay"))


def set_replay_dir(path: str | Path) -> None:
    config = load_config()
    config["replay_dir"] = str(Path(path))
    save_config(config)

