"""Rotate Rings: coupled concentric rings whose gaps must line up at the exit.

Every ring has ``slots`` positions and one gap. Turning a ring by one step also
turns the rings linked to it, in the same or the opposite direction. The turns
commute, so a position is determined by how often each ring was turned in
total. The generator only publishes coupling matrices whose determinant is a
unit modulo ``slots``: then the net turns that open the exit are unique modulo
``slots``, the minimum number of single turns is known exactly, and any order
of turns that reaches the aligned position is a valid solution.
"""
from random import Random

from .puzzle import Puzzle
from .solver import Model
from .puzzle import LogicalProofMissing

RING_NAMES = "ABCD"
SETTINGS = {
    # rings, slots, links, minimum single turns of the shortest solution
    "mittel": (3, 8, (2, 3), 7),
    "schwer": (4, 12, (5, 6), 16),
}


def move_matrix(rings, links):
    """``matrix[j][i]``: steps ring ``j`` moves when ring ``i`` turns one step clockwise."""
    matrix = [[int(i == j) for i in range(rings)] for j in range(rings)]
    for source, target, sign in links:
        matrix[target][source] += sign
    return matrix


def determinant(matrix):
    if len(matrix) == 1:
        return matrix[0][0]
    return sum((-1) ** col * matrix[0][col] * determinant([row[:col] + row[col+1:] for row in matrix[1:]])
               for col in range(len(matrix)) if matrix[0][col])


def inverse_mod(matrix, modulus):
    """The inverse of an integer matrix modulo ``modulus``, or None if it has none."""
    size = len(matrix)
    det = determinant(matrix) % modulus
    try:
        factor = pow(det, -1, modulus)
    except ValueError:
        return None
    if size == 1:
        return [[factor]]

    def minor(r, c):
        return [row[:c] + row[c+1:] for i, row in enumerate(matrix) if i != r]
    return [[(-1) ** (r+c) * determinant(minor(c, r)) * factor % modulus for c in range(size)] for r in range(size)]


def apply_turns(positions, matrix, turns, slots):
    """Positions after the rings were turned ``turns[i]`` steps clockwise (negative: counter-clockwise)."""
    return tuple((p + sum(row[i]*turns[i] for i in range(len(turns)))) % slots
                 for p, row in zip(positions, matrix))


def required_turns(positions, inverse, slots):
    """Net clockwise turns per ring that bring every gap to the exit, as signed shortest values."""
    target = [-p % slots for p in positions]
    turns = [sum(row[i]*target[i] for i in range(len(target))) % slots for row in inverse]
    return tuple(t - slots if t > slots // 2 else t for t in turns)


def acyclic(rings, links):
    """True if the links point outward only, so the rings can be solved from the inside out."""
    return all(source < target for source, target, _ in links)


class RotateRingsPuzzle(Puzzle):
    def check(self, entries):
        view = self.view
        if any(key not in self.model.domains or type(value) is not int for key, value in entries.items()):
            return "invalid", []
        if entries.keys() != self.model.domains.keys():
            return "incomplete", []
        turns = [entries[str(i)] for i in range(view["rings"])]
        board = apply_turns(view["initial"], view["matrix"], turns, view["slots"])
        return ("correct" if not any(board) else "wrong"), []


def random_links(rng, rings, count, outward):
    pairs = [(i, j) for i in range(rings) for j in range(rings) if i != j and (i < j or not outward)]
    return sorted((i, j, rng.choice((1, -1))) for i, j in rng.sample(pairs, count))


def rotate_rings(seed, difficulty):
    rings, slots, link_counts, minimum = SETTINGS["schwer" if difficulty == "schwer" else "mittel"]
    outward = difficulty != "schwer"
    rng = Random(seed)
    for attempt in range(1, 1001):
        links = random_links(rng, rings, rng.choice(link_counts), outward)
        if outward and not all(any(j == i for _, j, _ in links) for i in range(1, rings)):
            continue  # every outer ring is carried along by some inner ring
        if not outward and (acyclic(rings, links)
                            or not all(any(i in pair[:2] for pair in links) for i in range(rings))):
            continue  # the hard level needs a cycle and links on every ring
        matrix = move_matrix(rings, links)
        inverse = inverse_mod(matrix, slots)
        if inverse is None:
            continue
        turns = [rng.choice([t for t in range(-(slots//2)+1, slots//2+1) if t]) for _ in range(rings)]
        initial = apply_turns((0,)*rings, matrix, [-t for t in turns], slots)
        if not all(initial) or sum(map(abs, turns)) < minimum:
            continue
        break
    else:
        raise LogicalProofMissing("Keine gültige Ringstellung gefunden.")
    solution = dict(zip(map(str, range(rings)), required_turns(initial, inverse, slots)))
    assert list(solution.values()) == turns
    instructions = (f"Drehe die {rings} Ringe, bis alle Lücken oben am Ausgang stehen und der Kern frei ist. "
                    "Jede Drehung bewegt den Ring um einen Schritt und nimmt die verbundenen Ringe mit – "
                    "↻ in dieselbe Richtung, ↺ in die Gegenrichtung.")
    if not outward:
        instructions += " Manche Ringe bewegen sich gegenseitig."
    analysis = dict(solution_verified=True, unique=True, mathematically_unique=True, didactic_logical=False,
                    solution_method="linear_algebra_mod_n", minimum_turns=sum(map(abs, turns)),
                    generation_attempts=attempt)
    view = dict(kind="activity", mode="rotate-rings", rings=rings, slots=slots, links=links,
                matrix=matrix, inverse=inverse, initial=initial, minimum=sum(map(abs, turns)))
    return RotateRingsPuzzle("rotate-rings", "Rotate Rings", instructions,
                             Model(dict.fromkeys(solution, set(range(-slots, slots+1))), []),
                             solution, {}, view, seed, difficulty, analysis=analysis)
