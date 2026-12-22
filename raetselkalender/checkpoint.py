"""Lossless JSON for the values, notes and moves in a puzzle checkpoint."""
import json

from .classic_puzzles import VERSIONED_GRIDS
from .meta_logic import VERSIONED_META_TYPES
from .sudoku_patterns import SUDOKU_PATTERN_TYPES
from .word_games import WORD_VERSIONED_TYPES


def encode(value):
    kind = type(value)
    if kind is dict:
        return {"map": [[encode(key), encode(item)] for key, item in value.items()]}
    if kind is list:
        return [encode(item) for item in value]
    if kind is tuple or kind is set:
        return {kind.__name__: [encode(item) for item in value]}
    if value is None or kind in (str, bool, int):
        return value
    raise TypeError("Unsupported checkpoint state")


def decode(value):
    if isinstance(value, dict):
        if value.keys() == {"map"}:
            return {decode(key): decode(item) for key, item in value["map"]}
        if value.keys() == {"tuple"}:
            return tuple(map(decode, value["tuple"]))
        if value.keys() == {"set"}:
            return set(map(decode, value["set"]))
        raise ValueError("Invalid checkpoint state")
    if isinstance(value, list):
        return list(map(decode, value))
    return value


def generator_options(puzzle):
    """Options that make the generator rebuild exactly this board from its seed."""
    options = {"size": puzzle.view["size"]} if puzzle.type_id in ("katzensuche", "pipes", "lauter-einser-und-zweier") else {}
    if puzzle.type_id in VERSIONED_GRIDS:
        options["classic_grid_version"] = puzzle.view["classic_grid_version"]
    if puzzle.type_id == "wettlogik":
        options["wager_version"] = puzzle.view.get("wager_version", 2 if "scenario_id" in puzzle.view else 1)
        if "requested_scenario" in puzzle.view:
            options["wager_scenario"] = puzzle.view["requested_scenario"]
    if puzzle.type_id == "logikschaltungen":
        options["circuit_version"] = puzzle.view.get("circuit_version", 1)
    if puzzle.type_id == "schlaengelwort":
        options["snake_version"] = puzzle.view.get("snake_version", 1)
    if puzzle.type_id == "woerter-im-wort":
        options["intervals_version"] = puzzle.view["intervals_version"]
    if puzzle.type_id == "bild-nonogramm":
        options["picture_version"] = puzzle.view.get("picture_version", 1)
    if puzzle.type_id in SUDOKU_PATTERN_TYPES:
        options["sudoku_version"] = puzzle.view.get("sudoku_version", 1)
    if puzzle.type_id == "buchstabenwerkstatt":
        options["bee_version"] = puzzle.view.get("bee_version", 2)
    if puzzle.type_id in VERSIONED_META_TYPES:
        options["meta_version"] = puzzle.view.get("meta_version", 1)
    if puzzle.type_id in WORD_VERSIONED_TYPES:
        options["word_version"] = puzzle.view.get("word_version", 1)
    if puzzle.type_id == "gruppen":
        options["gruppen_version"] = puzzle.view["gruppen_version"]
    if puzzle.type_id == "suchsel":
        options["suchsel_version"] = 2
    if puzzle.view.get("requested_family"):
        options["family"] = puzzle.view["requested_family"]
    return options


def pack_checkpoint(puzzle, state, undo, extras):
    return json.dumps([1, puzzle.type_id, puzzle.seed, puzzle.difficulty, generator_options(puzzle),
                       encode((state, undo, extras))],
                      ensure_ascii=False, separators=(",", ":"))


def unpack_checkpoint(payload):
    if len(payload) > 250_000:
        raise ValueError("Checkpoint is too large")
    version, key, seed, level, options, progress = json.loads(payload)
    if version != 1:
        raise ValueError("Unsupported checkpoint version")
    return key, seed, level, complete_options(key, options), decode(progress)


def complete_options(key, options):
    """Fill in the versions that older checkpoints and links did not name yet."""
    # Old boards require diagonals. Never transfer their tile indices onto a new grid.
    if key == "suchsel" and options.pop("suchsel_version", 1) != 2:
        raise ValueError("Incompatible diagonal Suchsel board")
    if key in VERSIONED_GRIDS:
        options.setdefault("classic_grid_version", 1)
    if key == "wettlogik":
        options.setdefault("wager_version", 1)
    if key == "logikschaltungen":
        options.setdefault("circuit_version", 1)
    if key == "schlaengelwort":
        options.setdefault("snake_version", 1)
    if key == "woerter-im-wort":
        options.setdefault("intervals_version", 1)
    if key == "bild-nonogramm":
        options.setdefault("picture_version", 1)
    if key in SUDOKU_PATTERN_TYPES:
        options.setdefault("sudoku_version", 1)
    if key == "buchstabenwerkstatt":
        options.setdefault("bee_version", 2)
    if key in VERSIONED_META_TYPES:
        options.setdefault("meta_version", 1)
    if key in WORD_VERSIONED_TYPES or key in ("wordle",):
        options.setdefault("word_version", 1)
    if key == "gruppen":
        options.setdefault("gruppen_version", 1)
    return options
