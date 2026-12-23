"""Hochhäuser: a Latin square of heights with the number of visible houses on its border."""
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import permutations
import random
import time

from .puzzle import LogicalProofMissing, Puzzle
from .solver import AllDifferent, Contradiction, Model, Propagation, Table, solve

TITLE = "Hochhäuser"
SIDES = "left", "right", "top", "bottom"
# Size and the number of border numbers that stay. None removes every number the solution does without.
SETTINGS = {"leicht": (4, 8), "mittel": (5, 10), "schwer": (6, None)}


def visible(heights):
    """Houses seen from the first one. A house hides every lower house behind it."""
    count = tallest = 0
    for height in heights:
        if height > tallest:
            tallest, count = height, count+1
    return count


@lru_cache(maxsize=None)
def orders(size, count):
    return tuple(order for order in permutations(range(1, size+1)) if visible(order) == count)


def street(size, side, index):
    """Cells of a row or column as they appear from one side of the border."""
    keys = tuple(f"{index},{i}" if side in ("left", "right") else f"{i},{index}" for i in range(size))
    return keys[::-1] if side in ("right", "bottom") else keys


def skyline_model(size, clues):
    """`clues` maps a side and an index to the number of visible houses."""
    lines = [street(size, side, i) for side in ("left", "top") for i in range(size)]
    domains = {key: set(range(1, size+1)) for line in lines[:size] for key in line}
    return Model(domains, [AllDifferent(line) for line in lines]
                 + [Table(street(size, side, i), orders(size, count)) for (side, i), count in clues.items()])


def solvable(size, clues, *, only_place):
    """Whether exclusions alone finish the grid. `only_place` also allows the last free cell for a height."""
    model = skyline_model(size, clues)
    domains = {key: set(values) for key, values in model.domains.items()}
    Propagation(model).run(domains, time.monotonic()+4, techniques=(only_place, False))
    return all(len(values) == 1 for values in domains.values())


def skyscrapers(seed, difficulty):
    rng = random.Random(seed)
    size, kept = SETTINGS[difficulty]
    hard = difficulty == "schwer"
    empty = skyline_model(size, {})
    for _ in range(400):
        solution = solve(empty, limit=1, rng=rng).solutions[0]
        clues = {(side, i): visible([solution[key] for key in street(size, side, i)])
                 for side in SIDES for i in range(size)}
        # Hard needs a height that fits in only one cell of a row or column.
        if not solvable(size, clues, only_place=hard):
            continue
        order = list(clues)
        rng.shuffle(order)
        for clue in order:
            if len(clues) == kept:
                break
            fewer = {other: count for other, count in clues.items() if other != clue}
            if solvable(size, fewer, only_place=hard):
                clues = fewer
        if kept is not None and len(clues) != kept or hard and solvable(size, clues, only_place=False):
            continue
        puzzle = Puzzle(
            "hochhaeuser", TITLE,
            f"Setze in jedes Feld ein Haus mit 1 bis {size} Stockwerken. In jeder Zeile und Spalte kommt jede Höhe "
            "genau einmal vor. Eine Zahl am Rand nennt, wie viele Häuser du von dort aus siehst. Höhere Häuser "
            "verdecken alle niedrigeren dahinter.",
            skyline_model(size, clues), solution, {},
            dict(kind="skyline", size=size,
                 skyline={side: [clues.get((side, i), 0) for i in range(size)] for side in SIDES}),
            seed, difficulty)
        puzzle.certify()
        return puzzle
    raise LogicalProofMissing("Keine Hochhäuser mit vollständigem Lösungsweg gefunden")


@dataclass(frozen=True)
class Reason:
    """Why some heights are impossible in a cell, or why one height has to be there."""
    kind: str  # "used", "limit", "sight" or "place"
    line: tuple[str, int]
    heights: tuple[int, ...] = ()
    count: int = 0


@dataclass(frozen=True)
class Step:
    key: str
    height: int
    reasons: tuple[Reason, ...]
    # True when the reasons already use heights that are excluded in other cells.
    indirect: bool = field(default=False)


def next_step(puzzle, known):
    """The next cell that follows from the entries, with a reason for every excluded height."""
    size, view = puzzle.view["size"], puzzle.view["skyline"]
    domains = {key: {known[key]} if key in known else set(values) for key, values in puzzle.model.domains.items()}
    clues = [(side, i, count) for side in SIDES for i, count in enumerate(view[side]) if count]
    lines = [(side, i) for side in ("left", "top") for i in range(size)]
    why = {key: {} for key in domains}
    for wave in range(size**3):
        removed = {key: {} for key in domains}
        for line in lines:
            keys = street(size, *line)
            fixed = {next(iter(domains[key])): key for key in keys if len(domains[key]) == 1}
            for key in keys:
                for height in domains[key] & fixed.keys():
                    if fixed[height] != key:
                        removed[key].setdefault(height, ("used", line, 0))
        for side, i, count in clues:
            keys = street(size, side, i)
            trial = {key: set(domains[key]) for key in keys}
            Table(keys, orders(size, count)).reduce(trial)
            for position, key in enumerate(keys):
                for height in domains[key]-trial[key]:
                    kind = "limit" if height > size-count+1+position else "sight"
                    if height not in removed[key] or kind == "limit" and removed[key][height][0] == "sight":
                        removed[key][height] = kind, (side, i), count
        found = []
        for key, values in domains.items():
            left = values-removed[key].keys()
            if key in known or not left:
                continue
            if len(left) == 1:
                groups = {}
                for height, cause in sorted((why[key] | removed[key]).items()):
                    groups.setdefault(cause, []).append(height)
                found.append(Step(key, *left, tuple(Reason(kind, line, tuple(heights), count)
                                                    for (kind, line, count), heights in groups.items()), wave > 0))
        for line in lines:
            keys = street(size, *line)
            for height in range(1, size+1):
                places = [key for key in keys if height in domains[key]]
                if len(places) == 1 and places[0] not in known:
                    found.append(Step(places[0], height, (Reason("place", line, (height,)),), wave > 0))
        if found:
            # Prefer one clear reason. A clue on the border is easier to follow than a scan of the line.
            return min(found, key=lambda step: (len(step.reasons), step.reasons[0].kind == "place"))
        if not any(removed.values()):
            return None
        for key, heights in removed.items():
            domains[key] -= heights.keys()
            why[key].update(heights)
            if not domains[key]:
                raise Contradiction
    return None
