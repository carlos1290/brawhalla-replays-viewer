"""Pruebas del parser y modelo de dominio."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bhstudio.core.replay import (
    InvalidReplayError,
    ReplayChecksumError,
    parse_bytes,
    parse_file,
)

FIXTURES = Path(__file__).parent / "fixtures"
REPLAY_DIR = Path(
    "/media/admincarlos/externo/SteamLibrary/steamapps/compatdata/291550/pfx/drive_c/users/steamuser/BrawlhallaReplays"
)


@pytest.mark.parametrize(
    "name",
    ["fixture_1v1_ranked", "fixture_2v2_ranked", "fixture_botw"],
)
def test_fixture_matches_golden(name: str) -> None:
    replay = parse_file(FIXTURES / f"{name}.replay")
    golden = json.loads((FIXTURES / f"{name}_golden.json").read_text(encoding="utf-8"))
    assert replay.version == golden["version"]
    assert replay.header.playlist_id == golden["playlist_id"]
    assert replay.level_id == golden["level_id"]
    assert len(replay.players) == len(golden["players"])
    assert replay.length_ms == golden["length_ms"]
    assert len(replay.deaths) == golden["deaths_count"]
    summary = replay.to_summary()
    assert summary.players_count == len(replay.players)


def test_corrupt_replay_raises() -> None:
    raw = (FIXTURES / "fixture_1v1_ranked.replay").read_bytes()
    corrupted = bytearray(raw)
    corrupted[len(corrupted) // 2] ^= 0xFF
    with pytest.raises(InvalidReplayError):
        parse_bytes(bytes(corrupted))


def test_checksum_error_type() -> None:
    assert issubclass(ReplayChecksumError, InvalidReplayError)


@pytest.mark.skipif(not REPLAY_DIR.exists(), reason="replays reales no disponibles")
def test_all_real_replays() -> None:
    files = sorted(REPLAY_DIR.glob("*.replay"))
    assert len(files) >= 1000
    parsed = 0
    failures: list[str] = []
    for path in files:
        try:
            replay = parse_file(path)
            assert replay.players
            parsed += 1
        except InvalidReplayError as exc:
            failures.append(f"{path.name}: {exc}")
    assert parsed >= 1064, f"parseados={parsed}, fallos={len(failures)}"
    for failure in failures:
        assert "Checksum" in failure or "corrupto" in failure or "inválido" in failure
