"""Unique placements for Harakiri and Schachaufstellung."""
from functools import lru_cache
import random

from .puzzle import LogicalProofMissing, Puzzle
from .solver import AllDifferent, Model, deduce

PIECES = ("D", "T", "L", "S", "K")
PIECE_NAMES = {"K": "König", "D": "Dame", "T": "Turm", "L": "Läufer", "S": "Springer"}
ORTHOGONAL = ((-1, 0), (1, 0), (0, -1), (0, 1))
DIAGONAL = ((-1, -1), (-1, 1), (1, -1), (1, 1))


def harakiri(seed, difficulty):
    rng = random.Random(seed)
    rings = [tuple(f"{r},{a}" for a in range(8)) for r in range(4)]
    axes = [tuple(row[a+side] for row in rings for side in (0, 4)) for a in range(4)]
    model = Model({k: set(range(1, 9)) for row in rings for k in row}, [AllDifferent(g) for g in rings + axes])
    digits = rng.sample(range(1, 9), 8)
    pairs = rng.sample(range(4), 4)
    solution = {}
    for row, shift in zip(rings, rng.sample(range(4), 4)):
        for axis, offset in enumerate(pairs):
            start = 2*((shift+offset) % 4)
            a, b = rng.sample(digits[start:start+2], 2)
            solution[row[axis]], solution[row[axis+4]] = a, b
    givens = solution.copy()
    order = rng.sample(list(solution), 32)
    target = 20 if difficulty == "mittel" else 12
    for key in order:
        old = givens.pop(key)
        if not deduce(model, givens, trace=False).solved:
            givens[key] = old
        if len(givens) <= target:
            break
    rules = ("Trage Zahlen von 1 bis 8 ein. Jede Zahl kommt in jedem der vier Ringe und auf jedem "
             "der vier Durchmesser genau einmal vor. Ein Durchmesser verbindet gegenüberliegende Felder durch die Mitte.")
    puzzle = Puzzle("harakiri", "Harakiri", rules, model, solution, givens, {"kind": "harakiri"}, seed, difficulty)
    puzzle.certify()
    return puzzle


@lru_cache(maxsize=4)
def chess_attacks(size):
    result = {}
    for piece, directions, reach in (
            ("D", ORTHOGONAL+DIAGONAL, size), ("T", ORTHOGONAL, size), ("L", DIAGONAL, size),
            ("K", ORTHOGONAL+DIAGONAL, 2),
            ("S", tuple((a*x, b*y) for x, y in ((1, 2), (2, 1)) for a in (-1, 1) for b in (-1, 1)), 2)):
        masks = []
        for cell in range(size*size):
            r, c = divmod(cell, size)
            masks.append(sum(1 << ((r+dr*i)*size+c+dc*i)
                             for dr, dc in directions for i in range(1, reach)
                             if 0 <= r+dr*i < size and 0 <= c+dc*i < size))
        result[piece] = tuple(masks)
    return result


def valid_chess_placement(size, clues, placed):
    cells = set(placed.values())
    if (placed.keys() != PIECE_NAMES.keys() or len(cells) != len(PIECE_NAMES)
            or cells.intersection(clues) or any(not 0 <= cell < size*size for cell in cells)):
        return False
    attacks = chess_attacks(size)
    masks = [attacks[piece][cell] for piece, cell in placed.items()]
    occupied = sum(1 << cell for cell in cells)
    return all(not mask & occupied for mask in masks) and all(
        sum(bool(mask & (1 << cell)) for mask in masks) == count for cell, count in clues.items())


def placement_solutions(size, clues, limit=2):
    attack = chess_attacks(size)
    free = [cell for cell in range(size*size) if cell not in clues]
    labels = tuple((1 << cell, val) for cell, val in clues.items())
    zeros = sum(bit for bit, val in labels if val == 0)
    available = [[(where, 1 << where, attack[piece][where]) for where in free
                  if not attack[piece][where] & zeros] for piece in PIECES]
    found = []

    def visit(placed, blocked, positions, choices, needed):
        if not choices:
            if not any(needed):
                found.append(dict(zip(PIECES, positions)))
            return
        if not all(choices):
            return
        for remaining, (bit, _) in zip(needed, labels):
            if sum(all(mask & bit for _, _, mask in opts) for opts in choices) > remaining:
                return
            if sum(any(mask & bit for _, _, mask in opts) for opts in choices) < remaining:
                return
        for where, occupied, mask in choices[0]:
            update = tuple(n - bool(mask & bit) for n, (bit, _) in zip(needed, labels))
            if min(update, default=0) < 0:
                continue
            taken, forbidden = placed | occupied, blocked | mask
            following = [[(a, b, c) for a, b, c in group if not (b & (taken | forbidden) or c & taken)]
                         for group in choices[1:]]
            visit(taken, forbidden, (*positions, where), following, update)
            if len(found) >= limit:
                return

    visit(0, 0, (), available, tuple(val for _, val in labels))
    return found


def chess_placement(seed, difficulty):
    rng = random.Random(seed)
    size, target = (5, 12) if difficulty == "mittel" else (6, 13)
    attack = chess_attacks(size)
    for _ in range(80):
        solution, used, forbidden = {}, 0, 0
        for piece in PIECES:
            options = [c for c in range(size*size) if not (used | forbidden) & (1 << c) and not attack[piece][c] & used]
            if not options:
                break
            cell = rng.choice(options)
            solution[piece] = cell
            used |= 1 << cell
            forbidden |= attack[piece][cell]
        if len(solution) != len(PIECES):
            continue
        clues = {c: sum(bool(attack[p][q] & (1 << c)) for p, q in solution.items())
                 for c in range(size*size) if not used & (1 << c)}
        if len(placement_solutions(size, clues)) == 1:
            break
    else:
        raise LogicalProofMissing("Keine eindeutige Schachaufstellung gefunden.")
    for cell in rng.sample(list(clues), len(clues)):
        old = clues.pop(cell)
        if len(placement_solutions(size, clues)) != 1:
            clues[cell] = old
        if len(clues) <= target:
            break
    rules = ("Platziere König, Dame, Turm, Läufer und Springer. Keine Figur darf eine andere angreifen. "
             "Eine Zahl gibt an, wie viele Figuren dieses Feld angreifen. Zahlenfelder bleiben frei. "
             "Wähle eine Figur und tippe auf ein freies Feld. Ein zweiter Tipp auf dieselbe Figur hebt ihre Platzierung auf.")
    return Puzzle("schachaufstellung", "Schachaufstellung", rules, Model({}, []), solution, {},
                  dict(kind="activity", mode="schachaufstellung", size=size, clues=clues), seed, difficulty,
                  analysis=dict(unique=True, solution_method="exhaustive_non_attacking_placement"))
