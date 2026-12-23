"""Gleisbau: one track from the entrance to the exit with a cell count per line."""
from itertools import product
import random

from .generators import cell
from .puzzle import LogicalProofMissing, Puzzle
from .route_generators import grid_edges, incident_edges
from .solver import Contradiction, Model, Sum, Table, deduce, restrict

TITLE = "Gleisbau"
SETTINGS = {"mittel": (6, 15, 22, 5), "schwer": (8, 27, 40, 8)}


class TrackJoin:
    """Track may neither form a loop nor finish while other track is left over."""
    def __init__(self, edges, start, goal):
        self.edges, self.start, self.goal = tuple(edges), start, goal
        self.visits = tuple("visit:" + node for node in incident_edges(edges))
        self.keys = tuple(key for key, _, _ in edges) + self.visits

    def reduce(self, domains):
        owner = {}

        def find(node):
            while owner.setdefault(node, node) != node:
                node = owner[node]
            return node

        for key, a, b in self.edges:
            if domains[key] == {1}:
                a, b = find(a), find(b)
                if a == b:
                    raise Contradiction
                owner[a] = b
        start, goal = find(self.start), find(self.goal)
        used = {key[6:] for key in self.visits if domains[key] == {1}}
        if start == goal:
            if any(find(node) != start for node in used):
                raise Contradiction
            for key, _, _ in self.edges:
                if domains[key] == {0, 1}:
                    restrict(domains, key, {0})
            return
        for key, a, b in self.edges:
            if domains[key] != {0, 1}:
                continue
            ends = {find(a), find(b)}
            if len(ends) == 1 or (ends == {start, goal} and any(find(node) not in ends for node in used)):
                restrict(domains, key, {0})


class TrackReach:
    """The open connections must still lead from the entrance past all track to the exit."""
    def __init__(self, edges, start, goal):
        self.edges, self.start, self.goal = tuple(edges), start, goal
        self.keys = tuple(key for key, _, _ in edges) + tuple("visit:" + node for node in incident_edges(edges))

    def reduce(self, domains):
        links = {}
        for key, a, b in self.edges:
            if 1 in domains[key]:
                links.setdefault(a, []).append((b, key))
                links.setdefault(b, []).append((a, key))
        order, low, needed = {}, {}, []

        def visit(node, incoming=None):
            order[node] = low[node] = len(order)
            holds_goal = node == self.goal
            for other, key in links.get(node, ()):
                if key == incoming:
                    continue
                if other in order:
                    low[node] = min(low[node], order[other])
                    continue
                goal_behind = visit(other, key)
                holds_goal |= goal_behind
                low[node] = min(low[node], low[other])
                if low[other] > order[node]:
                    needed.append((key, int(goal_behind)))
            return holds_goal

        if not visit(self.start):
            raise Contradiction
        for key in self.keys:
            if key.startswith("visit:") and key[6:] not in order:
                restrict(domains, key, {0})
        for key, value in needed:
            restrict(domains, key, {value})


def track_constraints(edges, size, start, goal, rows, cols):
    """Rules in the order in which hints should use them."""
    lines = [Sum(tuple(f"visit:{cell(r, c)}" for c in range(size)), rows[r]) for r in range(size)]
    lines += [Sum(tuple(f"visit:{cell(r, c)}" for r in range(size)), cols[c]) for c in range(size)]
    cells = []
    for node, keys in incident_edges(edges).items():
        used = 1 if node in (start, goal) else 2
        options = [bits + (1,) for bits in product((0, 1), repeat=len(keys)) if sum(bits) == used]
        if used == 2:
            options.append((0,) * len(keys) + (0,))
        cells.append(Table((*keys, "visit:" + node), tuple(options)))
    return lines, cells, [TrackJoin(edges, start, goal)], [TrackReach(edges, start, goal)]


def track_model(edges, size, start, goal, rows, cols, *, reach=True):
    groups = track_constraints(edges, size, start, goal, rows, cols)
    domains = {key: {0, 1} for key, _, _ in edges}
    domains.update({"visit:" + node: {0, 1} for node in incident_edges(edges)})
    return Model(domains, [rule for group in groups[:4 if reach else 3] for rule in group])


class TrackPuzzle(Puzzle):
    @property
    def editable(self):
        return [key for key in self.model.domains if key.startswith("E") and key not in self.givens]

    def check(self, entries):
        edges = {key for key, _, _ in self.view["edges"]}
        if entries.keys() - self.model.domains.keys():
            return "invalid", []
        values = self.givens | {key: value for key, value in entries.items() if key in edges}
        if any(type(value) is not int or value not in (0, 1) for value in values.values()):
            return "invalid", []
        if edges - values.keys():
            return "incomplete", []
        for node, keys in incident_edges(self.view["edges"]).items():
            values["visit:" + node] = int(any(values[key] for key in keys))
        state, wrong = super().check(values)
        return state, [key for key in wrong if key in edges]


def random_track(size, shortest, longest, rng):
    while True:
        path = [(rng.randrange(size), 0)]
        while len(path) <= longest:
            row, col = path[-1]
            if row == size-1 and len(path) >= shortest and rng.random() < .5:
                return [cell(*node) for node in path]
            options = [(r, c) for r, c in ((row+1, col), (row-1, col), (row, col+1), (row, col-1))
                       if 0 <= r < size and 0 <= c < size and (r, c) not in path]
            if not options:
                break
            path.append(rng.choice(options))


def track(seed, difficulty):
    rng = random.Random(seed)
    size, shortest, longest, most_givens = SETTINGS[difficulty]
    edges = grid_edges(size, size)
    incident = incident_edges(edges)
    lookup = {frozenset((a, b)): key for key, a, b in edges}
    for _ in range(60):
        path = random_track(size, shortest, longest, rng)
        used = {lookup[frozenset(pair)] for pair in zip(path, path[1:])}
        solution = {key: int(key in used) for key, _, _ in edges}
        solution.update({"visit:" + node: int(node in path) for node in incident})
        rows = [sum(solution[f"visit:{cell(r, c)}"] for c in range(size)) for r in range(size)]
        cols = [sum(solution[f"visit:{cell(r, c)}"] for r in range(size)) for c in range(size)]
        if 0 in rows or 0 in cols:
            continue
        layout = edges, size, path[0], path[-1], rows, cols
        # Medium must work without the isolation rule. Hard must need it.
        model = track_model(*layout, reach=difficulty == "schwer")

        def givens_for(pieces):
            return {key: solution[key] for node in pieces for key in incident[node]}

        pieces = []
        result = deduce(model, {}, trace=False)
        while not result.solved and len(pieces) < most_givens + 2:
            open_cells = [node for node in path[1:-1] if node not in pieces
                          and any(len(result.domains[key]) > 1 for key in incident[node])]
            if not open_cells:
                break
            pieces.append(rng.choice(open_cells))
            result = deduce(model, givens_for(pieces), trace=False)
        if not result.solved:
            continue
        for node in pieces.copy():
            fewer = [other for other in pieces if other != node]
            if deduce(model, givens_for(fewer), trace=False).solved:
                pieces = fewer
        if len(pieces) > most_givens:
            continue
        givens = givens_for(pieces)
        if difficulty == "schwer" and deduce(track_model(*layout, reach=False), givens, trace=False).solved:
            continue
        puzzle = TrackPuzzle(
            "gleisbau", TITLE,
            "Verlege ein durchgehendes Gleis von der Einfahrt links bis zur Ausfahrt unten. Es kreuzt und verzweigt "
            "sich nicht. Die Zahlen am Rand nennen, wie viele Felder der Zeile oder Spalte ein Gleis enthalten. "
            "Blaue Gleise sind vorgegeben. Lege das Gleis, indem du von Feld zu Feld ziehst. Zurückziehen "
            "nimmt es wieder weg. Ein Tipp entfernt das Gleis in einem Feld oder markiert ein leeres Feld mit ×.",
            track_model(*layout), solution, givens,
            dict(kind="routes", mode="gleisbau", rows=size, cols=size, edges=edges, labels={}, pieces=sorted(pieces),
                 start=path[0], goal=path[-1], row_hints=rows, col_hints=cols),
            seed, difficulty)
        puzzle.certify()
        return puzzle
    raise LogicalProofMissing("Kein Gleisplan mit vollständigem Lösungsweg gefunden")
