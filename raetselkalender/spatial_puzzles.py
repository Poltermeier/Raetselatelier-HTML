"""Generate and certify Galaxies, Aquarium and solitaire Battleships."""
from collections import deque
from itertools import product
from random import Random

from .generators import cell, finish, grid_domains, lines, reduce_givens
from .puzzle import LogicalProofMissing
from .solver import Model, Sum, Table, restrict

SPATIAL_TITLES = {
    "spiral-galaxien": "Spiral Galaxien",
    "aquarium": "Aquarium",
    "battleships": "Battleships",
}


def orthogonal(r, c):
    return ((r-1, c), (r+1, c), (r, c-1), (r, c+1))


def grid_points(size):
    return list(product(range(size), repeat=2))


def seed_regions(size, rng, *, symmetric):
    points = grid_points(size)
    free = set(points)
    regions = []
    centers = []
    while free:
        r, c = rng.choice(sorted(free))
        block = [(1, 1), (1, 2), (2, 1), (2, 2)]
        if symmetric:
            rng.shuffle(block)
        else:
            block = [(1, 1)]
        for height, width in block:
            group = {(r+y, c+x) for y in range(height) for x in range(width)}
            if group <= free:
                break
        free.difference_update(group)
        center = (2*r+height-1, 2*c+width-1)
        limit = rng.randint(2, 8)
        while len(group) < limit:
            boundary = {p for position in group for p in orthogonal(*position)} & free
            if symmetric:
                boundary = {p for p in boundary if (center[0]-p[0], center[1]-p[1]) in free}
            if not boundary:
                break
            point = rng.choice(sorted(boundary))
            added = {point}
            if symmetric:
                added.add((center[0]-point[0], center[1]-point[1]))
            group.update(added)
            free.difference_update(added)
        regions.append(tuple(sorted(group)))
        centers.append(center)
    return regions, centers


class GalaxyRegions:
    def __init__(self, size, centers):
        positions = grid_points(size)
        self.keys = tuple(cell(*p) for p in positions)
        self.neighbors = {cell(*p): tuple(cell(r, c) for r, c in orthogonal(*p)
                                          if 0 <= r < size and 0 <= c < size) for p in positions}
        self.mirrors = {}
        self.anchors = {}
        for index, (y, x) in enumerate(centers):
            self.anchors[index] = tuple(cell(r, c) for r in range(y//2, (y+1)//2+1)
                                       for c in range(x//2, (x+1)//2+1))
            self.mirrors[index] = {cell(r, c): cell(y-r, x-c) for r, c in positions
                                   if 0 <= y-r < size and 0 <= x-c < size}

    def reduce(self, domains):
        for index, mirrors in self.mirrors.items():
            anchors = self.anchors[index]
            for key in anchors:
                restrict(domains, key, {index})
            for key, mate in mirrors.items():
                if domains[key] == {index}:
                    restrict(domains, mate, {index})
            available = {key for key, mate in mirrors.items() if index in domains[key] and index in domains[mate]}
            reachable = set(anchors)
            queue = deque(anchors)
            while queue:
                for neighbor in self.neighbors[queue.popleft()]:
                    if neighbor in available and neighbor not in reachable:
                        reachable.add(neighbor)
                        queue.append(neighbor)
            for key in mirrors:
                if key not in reachable and index in domains[key]:
                    restrict(domains, key, domains[key] - {index})


def galaxies(seed, difficulty):
    size = 6 if difficulty == "mittel" else 8
    groups, centers = seed_regions(size, Random(seed), symmetric=True)
    rule = GalaxyRegions(size, centers)
    domains = {key: set() for key in rule.keys}
    for index, mirrors in rule.mirrors.items():
        for key in mirrors:
            domains[key].add(index)
    givens = {key: index for index, anchors in rule.anchors.items() for key in anchors}
    solution = {cell(*point): index for index, group in enumerate(groups) for point in group}
    return finish("spiral-galaxien", SPATIAL_TITLES["spiral-galaxien"],
                  "Teile das Raster in Galaxien. Jede enthält genau einen Mittelpunkt, ist waagerecht oder senkrecht zusammenhängend "
                  "und sieht nach einer Drehung um 180° um ihren Mittelpunkt gleich aus. Wähle einen Mittelpunkt und färbe die Zellen "
                  "seiner Galaxie ein. Die gespiegelte Zelle wird mit eingefärbt. Die Zellen direkt am Mittelpunkt sind vorgegeben.",
                  Model(domains, [rule]), solution, givens,
                  dict(kind="activity", mode="spiral-galaxien", size=size, centers=centers),
                  seed, difficulty)


def margin_totals(solution, size):
    groups = lines(size, size)
    totals = [sum(solution[key] for key in group) for group in groups]
    return [Sum(group, total) for group, total in zip(groups, totals)], totals[:size], totals[size:]


def aquarium(seed, difficulty):
    rng = Random(seed)
    for attempt in range(12):
        try:
            return aquarium_candidate(seed, difficulty, rng)
        except LogicalProofMissing:
            if attempt == 11:
                raise


def aquarium_candidate(seed, difficulty, rng):
    size = 6 if difficulty == "mittel" else 8
    groups, _ = seed_regions(size, rng, symmetric=False)
    solution = {}
    constraints = []
    tanks = {}
    for index, group in enumerate(groups):
        keys = tuple(cell(*point) for point in group)
        levels = sorted({r for r, _ in group})
        fills = tuple(tuple(int(r >= height) for r, _ in group) for height in (*levels, size))
        solution.update(zip(keys, rng.choice(fills)))
        tanks.update(dict.fromkeys(keys, index))
        constraints.append(Table(keys, fills))
    margins, row_totals, col_totals = margin_totals(solution, size)
    return finish("aquarium", SPATIAL_TITLES["aquarium"],
                  "Fülle die umrandeten Becken. In jedem Becken gilt ein gemeinsamer waagerechter Wasserstand. "
                  "Die Felder auf Höhe des Wasserspiegels und alle tieferen Felder desselben Beckens sind gefüllt. "
                  "Randzahlen zählen die Wasserfelder. Klicke ein Feld an, um den Wasserstand seines Beckens zu setzen. "
                  "Im Notizmodus markiert × ein vermutlich trockenes Feld und • ein vermutlich gefülltes Feld.",
                  Model(grid_domains(size, (0, 1)), margins+constraints), solution, {},
                  dict(kind="activity", mode="aquarium", size=size, tanks=tanks, row_totals=row_totals, col_totals=col_totals),
                  seed, difficulty)


def random_fleet(size, fleet, rng):
    points = grid_points(size)
    blocked = set()
    occupied = set()
    for length in fleet:
        placements = []
        for r, c in points:
            for dr, dc in ((1, 0), (0, 1)) if length > 1 else ((1, 0),):
                group = tuple((r+i*dr, c+i*dc) for i in range(length))
                if group[-1][0] < size and group[-1][1] < size and not blocked.intersection(group):
                    placements.append(group)
        if not placements:
            raise LogicalProofMissing("Die Flotte passt nicht auf das Raster.")
        ship = rng.choice(placements)
        occupied.update(ship)
        blocked.update((r+y, c+x) for r, c in ship for y, x in product((-1, 0, 1), repeat=2))
    return {cell(r, c): int((r, c) in occupied) for r, c in points}


def battleships(seed, difficulty):
    size = 7 if difficulty == "mittel" else 9
    fleet = (3, 2, 2, 1, 1, 1) if size == 7 else (4, 3, 3, 2, 2, 2, 1, 1, 1, 1)
    rng = Random(seed)
    solution = random_fleet(size, fleet, rng)
    rules, row_totals, col_totals = margin_totals(solution, size)
    diagonal = ((0, 0), (0, 1), (1, 0))
    for r, c in grid_points(size):
        for offset in (-1, 1):
            if r+1 < size and 0 <= c+offset < size:
                rules.append(Table((cell(r, c), cell(r+1, c+offset)), diagonal))
    longest = max(fleet)+1
    short_runs = tuple(bits for bits in product((0, 1), repeat=longest) if not all(bits))
    for line in lines(size, size):
        rules.extend(Table(line[start:start+longest], short_runs) for start in range(size-longest+1))
    model = Model(grid_domains(size, (0, 1)), rules)
    givens = reduce_givens(model, solution, rng, 7 if size == 7 else 5, budget=3)
    return finish("battleships", SPATIAL_TITLES["battleships"],
                  "Trage die angegebene Flotte ein. Jedes Schiff liegt gerade und ohne Lücke. Verschiedene Schiffe berühren sich "
                  "auch diagonal nicht. Die Randzahlen zählen die Schiffsfelder. Markiere freie Felder mit Wasser. "
                  "Vorgegebene Felder sind mit einem Punkt gekennzeichnet.",
                  model, solution, givens,
                  dict(kind="activity", mode="battleships", size=size, fleet=fleet, row_totals=row_totals, col_totals=col_totals),
                  seed, difficulty)
