"""Pruebas de fundación: fixtures y entorno."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from bhanalyzer import parse_file

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.mark.parametrize(
    "name",
    ["fixture_1v1_ranked", "fixture_2v2_ranked", "fixture_botw"],
)
def test_fixture_parses(name: str) -> None:
    replay_path = FIXTURES / f"{name}.replay"
    golden_path = FIXTURES / f"{name}_golden.json"
    assert replay_path.exists()
    assert golden_path.exists()
    replay = parse_file(replay_path)
    assert replay.version > 0
    assert replay.players
    golden = json.loads(golden_path.read_text(encoding="utf-8"))
    assert replay.version == golden["version"]
    assert replay.header.playlist_id == golden["playlist_id"]
    assert replay.level_id == golden["level_id"]
    assert len(replay.players) == len(golden["players"])
    assert len(replay.deaths) == golden["deaths_count"]


def test_python_version() -> None:
    import sys

    assert sys.version_info >= (3, 11)
