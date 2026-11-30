"""Catálogo de leyendas, escenarios y modos de Brawlhalla."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import httpx

DATA_DIR = Path(__file__).parent.parent / "data"


def _load(name: str) -> dict[str, Any]:
    path = DATA_DIR / name
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _save(name: str, data: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / name).write_text(
        json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def legend_name(legend_id: int) -> str:
    data = _load("legends.json")
    entry = data.get(str(legend_id))
    if isinstance(entry, dict):
        name = entry.get("name")
        if isinstance(name, str) and name:
            return name
    if isinstance(entry, str) and entry:
        return entry
    return f"Leyenda #{legend_id}"


def stage_name(stage_id: int) -> str:
    data = _load("stages.json")
    name = data.get(str(stage_id))
    if isinstance(name, str) and name:
        return name
    return f"Escenario #{stage_id}"


def playlist_name(playlist_id: int) -> str:
    data = _load("playlists.json")
    name = data.get(str(playlist_id))
    if isinstance(name, str) and name:
        return name
    return f"Modo #{playlist_id}"


def legend_weapons(legend_id: int) -> list[str]:
    data = _load("legends.json")
    entry = data.get(str(legend_id))
    if isinstance(entry, dict):
        weapons = entry.get("weapons")
        if isinstance(weapons, list):
            return [str(w) for w in weapons]
    return []


def update_legends(api_key: str | None = None) -> dict[str, Any]:
    """Descarga leyendas desde la API oficial si hay key; si no, mantiene fallback."""
    key = api_key or os.environ.get("BRAWLHALLA_API_KEY")
    if not key:
        return _load("legends.json")
    try:
        response = httpx.get(
            "https://api.brawlhalla.com/brawlhalla/legends/all",
            params={"api_key": key},
            timeout=30.0,
        )
        response.raise_for_status()
        payload = response.json()
    except (httpx.HTTPError, ValueError):
        return _load("legends.json")

    legends: dict[str, Any] = {}
    if isinstance(payload, list):
        for item in payload:
            if not isinstance(item, dict):
                continue
            lid = item.get("legend_id")
            if lid is None:
                continue
            legends[str(lid)] = {
                "name": item.get("legend_name") or f"Leyenda #{lid}",
                "weapons": [item.get("weapon_one"), item.get("weapon_two")],
            }
    if legends:
        _save("legends.json", legends)
    return legends if legends else _load("legends.json")


def bootstrap_stages(replay_dir: str | Path) -> dict[str, Any]:
    """Genera stages.json escaneando replays (nombre de archivo -> level_id)."""
    import re

    from .replay import InvalidReplayError, parse_file

    result: dict[str, Any] = {}
    root = Path(replay_dir)
    if not root.is_dir():
        return result
    for path in root.glob("*.replay"):
        try:
            replay = parse_file(path)
        except InvalidReplayError:
            continue
        match = re.match(r"\[[^\]]+\]\s*(.*?)(?:\s*\(\d+\))?\.replay", path.name)
        name = match.group(1).strip() if match else path.stem
        result.setdefault(str(replay.level_id), name)
    if result:
        _save("stages.json", result)
    return result


def catalog_summary() -> dict[str, int]:
    return {
        "legends": len(_load("legends.json")),
        "stages": len(_load("stages.json")),
        "playlists": len(_load("playlists.json")),
    }

