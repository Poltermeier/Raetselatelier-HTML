"""Laserlabor: place mirrors so that every beam runs from its sender to the matching receiver.

Cells are bits of a mask while counting ways. A way holds the cells that a beam crosses straight,
and the cells where it meets a mirror ╱ or ╲.
"""
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
import random

from .generators import cell
from .puzzle import LogicalProofMissing, Puzzle
from .solver import Contradiction, Model, restrict

TITLE = "Laserlabor"
MIRRORS = {1: "╱", 2: "╲"}
# Size, number of mirrors, how many beams the hardest step compares and how many beams stay on the board.
# None leaves out every beam that the solution does without. Easy keeps a few more to choose from.
SETTINGS = {"leicht": (4, 3, 2, 6), "mittel": (4, 4, 2, None), "schwer": (5, 5, 3, None)}
STEPS = (-1, 0), (0, 1), (1, 0), (0, -1)
TURNS = {1: (1, 0, 3, 2), 2: (3, 2, 1, 0)}


def entry(size, end):
    """First cell and direction of a beam from a place on the border."""
    side, i = end
    return {"left": (i, 0, 1), "right": (i, size-1, 3), "top": (0, i, 2), "bottom": (size-1, i, 0)}[side]


def exit_end(row, col, direction):
    """Border place where a beam leaves the lab after the given cell."""
    return (("top", col), ("right", row), ("bottom", col), ("left", row))[direction]


def border(size):
    return [(side, i) for side in ("top", "right", "bottom", "left") for i in range(size)]


def follow(size, mirrors, end):
    """Cells of a beam and the place where it leaves the lab. `mirrors` maps cells to 1 or 2."""
    row, col, direction = entry(size, end)
    path = []
    while 0 <= row < size and 0 <= col < size:
        path.append(cell(row, col))
        turn = TURNS.get(mirrors.get(path[-1]))
        if turn:
            direction = turn[direction]
        last = row, col
        row, col = row+STEPS[direction][0], col+STEPS[direction][1]
    return path, exit_end(*last, direction)


@lru_cache(maxsize=256)
def ways(size, start, goal, count):
    """Every way from one border place to another with at most `count` mirrors."""
    found = set()

    def go(row, col, direction, free, rising, falling, left):
        while 0 <= row < size and 0 <= col < size:
            bit = 1 << row*size+col
            if rising & bit:
                direction = TURNS[1][direction]
            elif falling & bit:
                direction = TURNS[2][direction]
            elif not free & bit:
                if left:
                    for mirror, turn in TURNS.items():
                        ahead = turn[direction]
                        go(row+STEPS[ahead][0], col+STEPS[ahead][1], ahead, free,
                           rising | bit*(mirror == 1), falling | bit*(mirror == 2), left-1)
                free |= bit
            row, col = row+STEPS[direction][0], col+STEPS[direction][1]
        if exit_end(row-STEPS[direction][0], col-STEPS[direction][1], direction) == goal:
            found.add((free, rising, falling))

    go(*entry(size, start), 0, 0, 0, count)
    return tuple(sorted(found))


class Beam:
    """The cells must allow at least one way from the sender to the receiver."""
    def __init__(self, size, start, goal, count):
        self.keys = tuple(cell(r, c) for r in range(size) for c in range(size))
        self.ways = ways(size, start, goal, count)

    def reduce(self, domains):
        no_free, no_rising, no_falling = (
            sum(1 << i for i, key in enumerate(self.keys) if value not in domains[key]) for value in range(3))
        crossed, free, rising, falling = -1, 0, 0, 0
        for way in self.ways:
            if way[0] & no_free or way[1] & no_rising or way[2] & no_falling:
                continue
            crossed &= way[0] | way[1] | way[2]
            free, rising, falling = free | way[0], rising | way[1], falling | way[2]
        if crossed < 0:
            raise Contradiction
        for i, key in enumerate(self.keys):
            if crossed >> i & 1:
                restrict(domains, key, {value for value, mask in enumerate((free, rising, falling)) if mask >> i & 1})


class MirrorCount:
    def __init__(self, keys, count):
        self.keys, self.count = tuple(keys), count

    def reduce(self, domains):
        placed = [key for key in self.keys if 0 not in domains[key]]
        open_cells = [key for key in self.keys if domains[key] - {0}]
        if len(placed) > self.count or len(open_cells) < self.count:
            raise Contradiction
        for key in self.keys:
            if len(placed) == self.count and key not in placed:
                restrict(domains, key, {0})
            elif len(open_cells) == self.count and key in open_cells:
                restrict(domains, key, {1, 2})


def laser_model(size, count, beams):
    """`beams` holds the two border places of every beam."""
    keys = [cell(r, c) for r in range(size) for c in range(size)]
    return Model({key: {0, 1, 2} for key in keys},
                 [MirrorCount(keys, count)] + [Beam(size, start, goal, count) for start, goal in beams])


def packed(size, free, rising, falling):
    """One number for all three masks, one for everything they rule out, and the mirrors alone."""
    cells = size*size
    return (free | rising << cells | falling << 2*cells,
            (rising | falling) | (free | falling) << cells | (free | rising) << 2*cells, rising | falling)


@lru_cache(maxsize=256)
def packed_ways(size, start, goal, count):
    return tuple(packed(size, *way) for way in ways(size, start, goal, count))


def common(groups, count, known):
    """What all ways that fit together have in common, and how many combinations fit."""
    shared, fits, seen = -1, 0, ~known[0]
    groups = sorted(groups, key=len)
    last = len(groups)-1

    def go(i, values, ruled_out, mirrors):
        """Stops as soon as nothing new is left in common."""
        nonlocal shared, fits
        for way in groups[i]:
            if way[0] & ruled_out:
                continue
            together = mirrors | way[2]
            if together.bit_count() > count:
                continue
            if i < last:
                if not go(i+1, values | way[0], ruled_out | way[1], together):
                    return False
            else:
                fits += 1
                shared &= values | way[0]
                if not shared & seen:
                    return False
        return True

    if not go(0, *known):
        return None
    if not fits:
        raise Contradiction
    return shared & seen, fits


@dataclass(frozen=True)
class Step:
    """Mirrors that follow from comparing a few beams.

    `free` are all cells that had to stay free before. `because` names those that matter to these beams,
    each group with the beams that show it.
    """
    beams: tuple[int, ...]
    mirrors: tuple[int, int]
    fits: int
    free: int
    because: tuple[tuple[int, tuple[int, ...]], ...]


def next_step(size, count, beams, known, limit):
    """The next mirrors that follow from as few beams as possible. `known` holds free cells, ╱ and ╲ as masks."""
    groups = [packed_ways(size, start, goal, count) for start, goal in beams]
    every, noted, causes = (1 << size*size)-1, 0, []
    own = [[way for way in group if not way[0] & packed(size, *known)[1]] for group in groups]
    while True:
        now = packed(size, *known)
        groups = [[way for way in group if not way[0] & now[1] and (now[2] | way[2]).bit_count() <= count]
                  for group in groups]
        for amount in range(1, min(limit, len(groups))+1):
            free = 0
            for chosen in combinations(range(len(groups)), amount):
                result = common([groups[i] for i in chosen], count, now)
                if result is None:
                    continue
                new, fits = result
                if new >> size*size:
                    wanted = 0
                    for i in chosen:
                        for way in own[i]:
                            wanted |= way[2]
                    return Step(chosen, (new >> size*size & every, new >> 2*size*size), fits, noted,
                                tuple((mask & wanted, beams) for mask, beams in causes if mask & wanted))
                if new & ~free:
                    causes.append((new & ~free, chosen))
                free |= new
            if free:
                noted |= free
                known = known[0] | free, known[1], known[2]
                break
        else:
            return None


def effort(size, count, beams, limit):
    """How many beams the hardest step compares. None when the lab needs more than `limit`."""
    known, most = (0, 0, 0), 0
    while (known[1] | known[2]).bit_count() < count:
        step = next_step(size, count, beams, known, limit)
        if step is None:
            return None
        most = max(most, len(step.beams), *(len(beams) for _, beams in step.because))
        known = known[0] | step.free, known[1] | step.mirrors[0], known[2] | step.mirrors[1]
    return most


def choose_senders(size, beams, rng):
    """Two senders facing each other would draw their first beams on top of each other."""
    opposite = {"left": "right", "right": "left", "top": "bottom", "bottom": "top"}
    senders, chosen = [], []
    for ends in beams:
        ends = rng.sample(ends, 2)
        if (opposite[ends[0][0]], ends[0][1]) in senders:
            ends.reverse()
        senders.append(ends[0])
        chosen.append(tuple(ends))
    return chosen


def laser_lab(seed, difficulty):
    rng = random.Random(seed)
    size, count, need, kept = SETTINGS[difficulty]
    keys = [cell(r, c) for r in range(size) for c in range(size)]
    for _ in range(3000):
        mirrors = {key: rng.choice((1, 2)) for key in rng.sample(keys, count)}
        beams = []
        for end in border(size):
            if all(end not in ends for ends in beams):
                beams.append((end, follow(size, mirrors, end)[1]))
        if effort(size, count, beams, need) is None:
            continue
        # Leave out beams as long as the comparisons of the level are still enough.
        for ends in rng.sample(beams, len(beams)):
            if len(beams) == kept:
                break
            fewer = [other for other in beams if other != ends]
            if effort(size, count, fewer, need):
                beams = fewer
        if effort(size, count, beams, need) != need or kept and len(beams) != kept:
            continue
        beams = choose_senders(size, beams, rng)
        solution = {key: mirrors.get(key, 0) for key in keys}
        puzzle = Puzzle(
            "laserlabor", TITLE,
            f"Stelle genau {count} Spiegel (╱ oder ╲) in das Labor. Jeder Laserstrahl startet am ausgefüllten Buchstaben "
            "und muss beim gleichen Buchstaben im Ring ankommen. An einem Spiegel knickt er im rechten Winkel ab. "
            "Spiegel wirken auf beiden Seiten, und Strahlen dürfen sich kreuzen.",
            laser_model(size, count, beams), solution, {},
            dict(kind="laser", size=size, count=count, need=need,
                 beams=[(chr(65+i), start, goal) for i, (start, goal) in enumerate(beams)]),
            seed, difficulty)
        puzzle.certify(require_logic=False)
        # Every step was derived above by comparing at most `need` beams.
        puzzle.analysis.update(logical_solvable=True, didactic_logical=True, logical_method="shared_beams",
                               compared_beams=need)
        return puzzle
    raise LogicalProofMissing("Kein Laserlabor mit vollständigem Lösungsweg gefunden")
