"""Parser del formato .replay de Brawlhalla.

Portado (con atribución MIT) de kikouwuwu/brawlhalla-replay-analyzer, que se
basa en BrawlhallaReplayLibrary (MIT, AllHailCheese). Verificamos el checksum
de GAME_DATA siguiendo la implementación de la biblioteca original.

El replay NO guarda posiciones, daño ni golpes: guarda la configuración de la
partida, los jugadores, los cambios de input de cada jugador con su timestamp
y los momentos en que cada jugador perdió un stock. El juego reconstruye la
partida re-simulando esos inputs.
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass, field
from enum import IntEnum, IntFlag
from pathlib import Path

from .bitreader import BitReader


class ObjectType(IntEnum):
    INPUTS = 1
    END = 2
    HEADER = 3
    GAME_DATA = 4
    KNOCKOUT_FACES = 5
    RESULTS = 6
    FACES = 7
    INVALID = 8


class InputFlags(IntFlag):
    NONE = 0
    AIM_UP = 1 << 0
    DOWN = 1 << 1
    LEFT = 1 << 2
    RIGHT = 1 << 3
    JUMP = 1 << 4
    PRIORITISE_NEUTRAL = 1 << 5
    HEAVY = 1 << 6
    LIGHT = 1 << 7
    DODGE = 1 << 8
    PICKUP_THROW = 1 << 9
    TAUNT_UP = 1 << 10
    TAUNT_RIGHT = 1 << 11
    TAUNT_DOWN = 1 << 12
    TAUNT_LEFT = 1 << 13


class InvalidReplayError(ValueError):
    """Error legible para replays corruptos o no soportados."""


class ReplayChecksumError(InvalidReplayError):
    """El checksum de GAME_DATA no coincide."""


@dataclass(frozen=True)
class Header:
    random_seed: int
    playlist_id: int
    playlist_name: str | None
    online: bool


@dataclass(frozen=True)
class GameSettings:
    flags: int
    max_players: int
    duration: int
    round_duration: int
    starting_lives: int
    scoring_type_id: int
    score_to_win: int
    game_speed: int
    damage_multiplier: int
    level_set_id: int
    item_spawn_rule_set_id: int
    weapon_spawn_rate_id: int
    gadget_spawn_rate_id: int
    custom_gadget_selection: int
    variation: int


@dataclass(frozen=True)
class Hero:
    hero_id: int
    costume_id: int
    stance_index: int
    weapon_skin_1: int
    weapon_skin_2: int


@dataclass(frozen=True)
class Player:
    entity_id: int
    player_id: int
    name: str
    team: int
    is_bot: bool
    heroes: tuple[Hero, ...]


@dataclass(frozen=True)
class Input:
    timestamp: int
    flags: InputFlags


@dataclass(frozen=True)
class Face:
    entity_id: int
    timestamp: int


@dataclass(frozen=True)
class Result:
    length: int
    scores: dict[int, int]


@dataclass(frozen=True)
class Replay:
    version: int
    header: Header
    settings: GameSettings
    level_id: int
    players: tuple[Player, ...]
    results: tuple[Result, ...] = field(default_factory=tuple)
    deaths: tuple[Face, ...] = field(default_factory=tuple)
    inputs: dict[int, tuple[Input, ...]] = field(default_factory=dict)

    @property
    def length_ms(self) -> int:
        if self.results:
            return max(r.length for r in self.results)
        last = [i.timestamp for inputs in self.inputs.values() for i in inputs]
        return max(last, default=0)

    def player(self, entity_id: int) -> Player | None:
        return next((p for p in self.players if p.entity_id == entity_id), None)

    def to_summary(self) -> ReplaySummary:
        return ReplaySummary(
            version=self.version,
            playlist_id=self.header.playlist_id,
            playlist_name=self.header.playlist_name,
            level_id=self.level_id,
            length_ms=self.length_ms,
            players_count=len(self.players),
            deaths_count=len(self.deaths),
            inputs_total=sum(len(v) for v in self.inputs.values()),
        )


@dataclass(frozen=True)
class ReplaySummary:
    version: int
    playlist_id: int
    playlist_name: str | None
    level_id: int
    length_ms: int
    players_count: int
    deaths_count: int
    inputs_total: int


def _read_header(bits: BitReader) -> Header:
    seed = bits.read_u32()
    playlist_id = bits.read_u32()
    playlist_name = bits.read_string() if playlist_id != 0 else None
    return Header(seed, playlist_id, playlist_name, bits.read_bool())


def _read_settings(bits: BitReader) -> GameSettings:
    values = [bits.read_u32() for _ in range(15)]
    return GameSettings(*values)


def _read_hero(bits: BitReader, index: int) -> tuple[Hero, int]:
    hero_id = bits.read_u32()
    costume_id = bits.read_u32()
    stance_index = bits.read_u32()
    bits.read_bool()  # el juego lo ignora
    weapon_skin_2 = bits.read_bits(15)
    morph_weapon_2 = bits.read_bool()
    weapon_skin_1 = bits.read_bits(15)
    packed = (weapon_skin_2 << 16) | weapon_skin_1 | (1 << 15 if morph_weapon_2 else 0)
    contribution = (
        hero_id * (17 + index)
        + costume_id * (7 + index)
        + stance_index * (3 + index)
        + packed * (2 + index)
    )
    return Hero(hero_id, costume_id, stance_index, weapon_skin_1, weapon_skin_2), contribution


def _read_player(bits: BitReader, hero_count: int) -> tuple[Player, int]:
    entity_id = bits.read_i32()
    player_id = bits.read_i32()
    name = bits.read_string()

    color = bits.read_u32()
    spawn_bot = bits.read_u32()
    bits.read_u32()  # companion
    emitter = bits.read_u32()
    bits.read_u32()  # trail
    theme = bits.read_u32()

    taunts = [bits.read_u32() for _ in range(8)]
    win_taunt = bits.read_u16()
    lose_taunt = bits.read_u16()

    # owned taunts como bitfields
    owned_bitfields: list[int] = []
    while bits.read_bool():
        owned_bitfields.append(bits.read_u32())

    bits.read_u16()
    team = bits.read_i32()
    bits.read_i32()  # connection time

    heroes: list[Hero] = []
    hero_checksum = 0
    for i in range(hero_count):
        hero, contribution = _read_hero(bits, i)
        heroes.append(hero)
        hero_checksum += contribution

    is_bot = bits.read_bool()
    handicaps_enabled = bits.read_bool()
    handicap_stock = None
    handicap_done = None
    handicap_taken = None
    if handicaps_enabled:
        handicap_stock = bits.read_u32()
        handicap_done = bits.read_u32()
        handicap_taken = bits.read_u32()

    # checksum del jugador (portado de ReplayPlayerData.CalculateChecksum)
    contribution = 0
    contribution += color * 5
    contribution += spawn_bot * 93
    contribution += emitter * 97
    contribution += theme * 53
    for i in range(8):
        contribution += taunts[i] * (13 + i)
    contribution += win_taunt * 37
    contribution += lose_taunt * 41
    for i, bf in enumerate(owned_bitfields):
        contribution += bin(bf).count("1") * (11 + i)
    contribution += team * 43
    contribution += hero_checksum
    if not handicaps_enabled:
        contribution += 29
    else:
        assert handicap_stock is not None
        assert handicap_done is not None
        assert handicap_taken is not None
        contribution += handicap_stock * 31
        contribution += int(round(handicap_done / 10.0)) * 3
        contribution += int(round(handicap_taken / 10.0)) * 23

    return (
        Player(entity_id, player_id, name, team, is_bot, tuple(heroes)),
        contribution,
    )


def _read_game_data(bits: BitReader) -> tuple[GameSettings, int, tuple[Player, ...]]:
    settings = _read_settings(bits)
    level_id = bits.read_u32()
    hero_count = bits.read_u16()
    if not 1 <= hero_count <= 5:
        raise InvalidReplayError(f"Cantidad de leyendas inválida: {hero_count}")
    players: list[Player] = []
    player_checksum = 0
    while bits.read_bool():
        player, contribution = _read_player(bits, hero_count)
        players.append(player)
        player_checksum += contribution
    if not players:
        raise InvalidReplayError("El replay no tiene jugadores")
    stored_checksum = bits.read_u32()
    calculated = (player_checksum + level_id * 47) % (1 << 32) % 173
    if calculated != stored_checksum:
        raise ReplayChecksumError(
            f"Checksum de GAME_DATA inválido: esperado {stored_checksum}, calculado {calculated}"
        )

    return settings, level_id, tuple(players)


def _read_result(bits: BitReader) -> Result:
    length = bits.read_u32()
    scores: dict[int, int] = {}
    if bits.read_bool():
        while bits.read_bool():
            entity_id = bits.read_bits(5)
            scores[entity_id] = bits.read_i16()
    bits.read_u32()  # fanfare de fin de partida
    return Result(length, scores)


def _read_faces(bits: BitReader) -> tuple[Face, ...]:
    faces: list[Face] = []
    while bits.read_bool():
        entity_id = bits.read_bits(5)
        faces.append(Face(entity_id, bits.read_i32()))
    return tuple(sorted(faces, key=lambda f: f.timestamp))


def _read_inputs(bits: BitReader) -> dict[int, tuple[Input, ...]]:
    inputs: dict[int, list[Input]] = {}
    while bits.read_bool():
        entity_id = bits.read_bits(5)
        count = bits.read_i32()
        entity_inputs = inputs.setdefault(entity_id, [])
        for _ in range(count):
            timestamp = bits.read_i32()
            flags = bits.read_bits(14) if bits.read_bool() else 0
            entity_inputs.append(Input(timestamp, InputFlags(flags)))
    return {k: tuple(v) for k, v in inputs.items()}


def parse_bytes(raw: bytes) -> Replay:
    try:
        data = zlib.decompress(raw)
    except zlib.error as exc:
        raise InvalidReplayError("El archivo no es un replay válido (zlib)") from exc

    bits = BitReader(data)
    try:
        version = bits.read_u32()
        header: Header | None = None
        game_data = None
        results: list[Result] = []
        deaths: tuple[Face, ...] = ()
        inputs: dict[int, tuple[Input, ...]] = {}

        while True:
            obj_type = bits.read_bits(4)
            if obj_type == ObjectType.HEADER:
                header = _read_header(bits)
            elif obj_type == ObjectType.GAME_DATA:
                game_data = _read_game_data(bits)
            elif obj_type == ObjectType.RESULTS:
                results.append(_read_result(bits))
            elif obj_type == ObjectType.KNOCKOUT_FACES:
                deaths = _read_faces(bits)
            elif obj_type == ObjectType.FACES:
                _read_faces(bits)  # caras de victoria, no se usan
            elif obj_type == ObjectType.INPUTS:
                inputs = _read_inputs(bits)
            elif obj_type == ObjectType.END:
                break
            else:
                raise InvalidReplayError(f"Tipo de objeto desconocido: {obj_type}")

        if header is None or game_data is None:
            raise InvalidReplayError("Faltan el header o los datos de la partida")

        settings, level_id, players = game_data
        return Replay(
            version=version,
            header=header,
            settings=settings,
            level_id=level_id,
            players=players,
            results=tuple(results),
            deaths=deaths,
            inputs=inputs,
        )
    except (EOFError, ValueError, UnicodeDecodeError) as exc:
        if isinstance(exc, InvalidReplayError):
            raise
        raise InvalidReplayError(f"Replay corrupto o no soportado: {exc}") from exc


def parse_file(path: str | Path) -> Replay:
    try:
        raw = Path(path).read_bytes()
    except OSError as exc:
        raise InvalidReplayError(f"No se pudo leer el archivo: {exc}") from exc
    return parse_bytes(raw)
