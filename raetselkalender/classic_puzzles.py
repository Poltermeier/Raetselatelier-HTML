"""Seeded models for five classic activities."""
from functools import lru_cache
from itertools import combinations, product
import random

from .generators import cell, finish, grid_domains, lines, reduce_givens
from .puzzle import LogicalProofMissing, Puzzle
from .solver import AllDifferent, Model, Sum

TITLES = {
    "magisches-quadrat": "Magisches Quadrat",
    "handwerklich-begabt": "Handwerklich begabt",
    "labyrinth": "Labyrinth",
    "teilbarkeit": "Teilbarkeit",
    "rechenchaos": "Rechenchaos",
}
ACTIVITIES = frozenset(TITLES) - {"magisches-quadrat"}
VERSIONED_GRIDS = frozenset({"handwerklich-begabt", "labyrinth"})

PROFESSIONS = (
    ("🧑‍🍳", "Bäcker", "Baker"), ("🧑‍🎨", "Malerin", "Painter"),
    ("🧑‍🌾", "Gärtner", "Gardener"), ("👩‍⚕️", "Ärztin", "Doctor"),
    ("🧑‍🔧", "Mechanikerin", "Mechanic"), ("🧑‍🚒", "Feuerwehrmann", "Firefighter"),
    ("🧑‍🏫", "Lehrerin", "Teacher"), ("🧑‍🚀", "Astronaut", "Astronaut"),
    ("🧑‍🔬", "Forscherin", "Scientist"), ("🧑‍✈️", "Pilot", "Pilot"),
)
DIRECTIONS = ((0, 1), (0, -1), (1, 0), (-1, 0))
# Distinct silhouettes with enough contrast on all four region backgrounds.
SYMBOLS = (("◉", "#1c63a1"), ("▲", "#a44908"), ("◇", "#91236e"),
           ("▦", "#127346"), ("✚", "#ab302d"), ("★", "#785704"))
OPERATORS = "+−×÷"
OPERATION_NAMES = (("Addition", "Addition"), ("Subtraktion", "Subtraction"),
                   ("Multiplikation", "Multiplication"), ("Division", "Division"))


def neighbors(index, size):
    row, col = divmod(index, size)
    return tuple((row+dr)*size + col+dc for dr, dc in DIRECTIONS
                 if 0 <= row+dr < size and 0 <= col+dc < size)


def magic_square(seed, level):
    rng = random.Random(seed)
    size = 5
    coefficients = [(a, b, c, d) for a, b, c, d in product(range(1, size), repeat=4)
                    if a != b and a+b != size and c != d and c+d != size and (a*d-b*c) % size]
    a, b, c, d = rng.choice(coefficients)
    low, high = (rng.sample(range(size), size) for _ in range(2))
    solution = {cell(r, s): 1 + size*high[(a*r+b*s) % size] + low[(c*r+d*s) % size]
                for r in range(size) for s in range(size)}
    groups = lines(size) + [tuple(cell(i, i) for i in range(size)),
                           tuple(cell(i, size-1-i) for i in range(size))]
    model = Model(grid_domains(size, range(1, 26)), [AllDifferent(tuple(solution))]
                  + [Sum(group, 65) for group in groups])
    givens = reduce_givens(model, solution, rng, 17 if level == "mittel" else 13)
    return finish("magisches-quadrat", TITLES["magisches-quadrat"],
                  "Verwende jede Zahl von 1 bis 25 genau einmal. In jeder Zeile, jeder Spalte "
                  "und auf beiden Hauptdiagonalen ergibt die Summe 65.",
                  model, solution, givens, dict(kind="grid", size=size, highlight_diagonals=True),
                  seed, level)


def jobs_in_direction(board, rows, cols, row, col, direction, reach):
    dr, dc = DIRECTIONS[direction]
    for distance in range(1, reach+1):
        r, c = row+dr*distance, col+dc*distance
        if not (0 <= r < rows and 0 <= c < cols):
            break
        yield board[r*cols+c]


def profession_matches(board, cols, clues):
    rows = len(board)//cols
    for index in range(len(board)):
        row, col = divmod(index, cols)
        if all(job in jobs_in_direction(board, rows, cols, row, col, direction, reach)
               for direction, job, reach in clues):
            yield index


def plant_profession_candidates(board, rows, cols, rng):
    """Lay out five separate crosses for the solution and the four alternatives."""
    centers = [(r, c) for r in range(1, rows-1) for c in range(1, cols-1)]
    rng.shuffle(centers)
    chosen = []
    for row, col in centers:
        if all(abs(row-r) + abs(col-c) >= 3 for r, c in chosen):
            chosen.append((row, col))
        if len(chosen) == 5:
            break
    if len(chosen) != 5:
        return None
    jobs = rng.sample(range(len(PROFESSIONS)), len(DIRECTIONS))
    for omitted, (row, col) in enumerate(chosen):
        for direction, (dr, dc) in enumerate(DIRECTIONS):
            job = jobs[direction]
            if omitted == direction+1:
                job = (job + rng.randrange(1, len(PROFESSIONS))) % len(PROFESSIONS)
            board[(row+dr)*cols + col+dc] = job
    row, col = chosen[0]
    return row*cols+col, tuple((direction, job, 1) for direction, job in enumerate(jobs))


def professions(seed, level, *, classic_grid_version=3):
    rng = random.Random(seed)
    hard = level == "schwer"
    if classic_grid_version == 1:
        rows = cols = 5 if hard else 4
    else:
        rows, cols = (10, 12) if hard else (7, 9)
    for _ in range(200):
        board = rng.choices(range(len(PROFESSIONS)), k=rows*cols)
        if classic_grid_version >= 3 and not hard:
            layout = plant_profession_candidates(board, rows, cols, rng)
            if layout is None:
                continue
            answer, clues = layout
        else:
            row, col = rng.randrange(1, rows-1), rng.randrange(1, cols-1)
            answer = row*cols+col
            clues = []
            for direction in range(len(DIRECTIONS)):
                reach = (cols if direction < 2 else rows)-1 if hard else 1
                options = tuple(jobs_in_direction(board, rows, cols, row, col, direction, reach))
                clues.append((direction, rng.choice(options), reach))
        if tuple(profession_matches(board, cols, clues)) != (answer,):
            continue
        if hard and not any(len(tuple(profession_matches(board, cols, [clue]))) >= rows
                            for clue in clues):
            continue
        if classic_grid_version >= 3 and not all(
                any(index != answer for index in profession_matches(board, cols, subset))
                for subset in combinations(clues, 3)):
            continue
        puzzle = activity("handwerklich-begabt", seed, level, {"answer": answer}, rows=rows, cols=cols,
                          board=tuple(board), clues=tuple(clues), classic_grid_version=classic_grid_version)
        if classic_grid_version == 1:
            puzzle.view["size"] = cols   # Keep the statistics key of the former square grid.
        return puzzle
    raise LogicalProofMissing("Kein eindeutig bestimmbarer Beruf gefunden.")


def maze_route(links, start, goal, excluded=()):
    previous = {start: None}
    queue = [start]
    for index in queue:
        if index == goal:
            path = []
            while index is not None:
                path.append(index)
                index = previous[index]
            return tuple(reversed(path))
        for following in links[index]:
            if following not in previous and following not in excluded:
                previous[following] = index
                queue.append(following)
    return ()


def open_passages(links, edges, min_path):
    for a, b in edges:
        links[a].append(b)
        links[b].append(a)
    if len(maze_route(links, 0, len(links)-1)) >= min_path:
        return True
    for a, b in reversed(edges):
        links[a].pop()
        links[b].pop()
    return False


def add_maze_branches(links, size, min_path, rng, hard):
    room_size = 4 if hard else 3
    room_count = 3 if hard else 2
    origins = [(r, c) for r in range(1, size-room_size) for c in range(1, size-room_size)]
    rng.shuffle(origins)
    occupied = set()
    for row, col in origins:
        room = {r*size+c for r in range(row, row+room_size) for c in range(col, col+room_size)}
        if room & occupied:
            continue
        exits = {cell for cell in room if any(other not in room for other in links[cell])}
        if len(exits) < 3:
            continue
        edges = [(cell, other) for cell in sorted(room) for other in neighbors(cell, size)
                 if cell < other and other in room and other not in links[cell]]
        if open_passages(links, edges, min_path):
            occupied.update(room)
            if len(occupied) == room_count * room_size**2:
                break
    else:
        return False

    # Prefer links between corridors over extending existing four-way crossings.
    candidates = [(cell, other) for cell in range(len(links)) for other in neighbors(cell, size)
                  if cell < other and other not in links[cell]]
    rng.shuffle(candidates)
    candidates.sort(key=lambda edge: sum(len(links[cell]) for cell in edge))
    remaining = 36 if hard else 18
    for edge in candidates:
        if open_passages(links, [edge], min_path):
            remaining -= 1
            if not remaining:
                break
    path = maze_route(links, 0, len(links)-1)
    return (not remaining and sum(len(links[cell]) >= 3 for cell in path) >= len(path)//4
            and any(maze_route(links, path[0], path[-1], {cell}) for cell in path[1:-1]
                    if len(links[cell]) >= 3))


def maze(seed, level, *, classic_grid_version=3):
    rng = random.Random(seed)
    hard = level == "schwer"
    if classic_grid_version == 1:
        size, min_path = (11, 40) if hard else (8, 22)
    elif classic_grid_version == 2:
        size, min_path = (21, 100) if hard else (15, 54)
    else:
        size, min_path = (21, 67) if hard else (15, 43)
    for _ in range(40):
        links = [[] for _ in range(size*size)]
        stack = [0]
        seen = {0}
        while stack:
            index = stack[-1]
            options = [other for other in neighbors(index, size) if other not in seen]
            if not options:
                stack.pop()
                continue
            following = rng.choice(options)
            links[index].append(following)
            links[following].append(index)
            stack.append(following)
            seen.add(following)
        path = maze_route(links, 0, size*size-1)
        if len(path) >= min_path:
            if classic_grid_version >= 3:
                if not add_maze_branches(links, size, min_path, rng, hard):
                    continue
                path = maze_route(links, 0, size*size-1)
            return activity("labyrinth", seed, level, {"path": path}, size=size,
                            links=tuple(map(tuple, links)), classic_grid_version=classic_grid_version)
    raise LogicalProofMissing("Kein ausreichend langer Labyrinthweg gefunden.")


REGION_CELLS = tuple(index for index in range(25) if index != 12)
REGION_MASK = sum(1 << index for index in REGION_CELLS)


@lru_cache(maxsize=1)
def connected_sixes():
    partial = {1 << index for index in REGION_CELLS}
    for _ in range(5):
        partial = {mask | (1 << other) for mask in partial for index in REGION_CELLS if mask >> index & 1
                   for other in neighbors(index, 5) if other != 12 and not mask >> other & 1}
    return tuple(sorted(partial))


def region_covers(masks, remaining=REGION_MASK):
    if not remaining:
        yield ()
        return
    anchor = remaining & -remaining
    for mask in masks:
        if mask & anchor and mask & remaining == mask:
            for tail in region_covers(masks, remaining ^ mask):
                yield (mask, *tail)


def unique_symbol_regions(board):
    return tuple(mask for mask in connected_sixes()
                 if len({board[index] for index in REGION_CELLS if mask >> index & 1}) == 6)


def divisions(seed, level):
    rng = random.Random(seed)
    shapes = list(connected_sixes())
    for _ in range(100):
        rng.shuffle(shapes)
        regions = next(region_covers(shapes))
        board = [-1]*25
        for mask in regions:
            indexes = [index for index in REGION_CELLS if mask >> index & 1]
            for index, symbol in zip(indexes, rng.sample(range(6), 6), strict=True):
                board[index] = symbol
        masks = unique_symbol_regions(board)
        partitions = region_covers(masks)
        next(partitions)
        if next(partitions, None) is not None:
            continue
        locked = {} if level == "schwer" else {
            rng.choice([str(i) for i in REGION_CELLS if mask >> i & 1]): region
            for region, mask in enumerate(regions)
        }
        solution = {str(i): region for region, mask in enumerate(regions) for i in REGION_CELLS if mask >> i & 1}
        return activity("teilbarkeit", seed, level, solution, size=5, board=tuple(board), locked=locked)
    raise LogicalProofMissing("Keine eindeutige Aufteilung in Symbolregionen gefunden.")


def arithmetic_result(a, b, operation):
    return (a+b, a-b, a*b, a//b)[operation]


def arithmetic_chaos(seed, level):
    rng = random.Random(seed)
    while True:
        mapping = rng.sample(range(4), 4)
        if all(i != operation for i, operation in enumerate(mapping)):
            break
    limit = 12 if level == "schwer" else 8
    symbols = [0, 1, 2, 3] * 2 + ([0, 1, 2, 3] if level == "schwer" else [])
    rng.shuffle(symbols)
    tasks = []
    for symbol in symbols:
        operation = mapping[symbol]
        a, b = rng.randint(2, limit), rng.randint(2, limit)
        if operation == 3:
            a = b*rng.randint(2, limit//2)
        elif operation == 1 and a < b:
            a, b = b, a
        tasks.append((a, symbol, b))
    return activity("rechenchaos", seed, level,
                    {str(i): arithmetic_result(a, b, mapping[s]) for i, (a, s, b) in enumerate(tasks)},
                    tasks=tuple(tasks), mapping=tuple(mapping))


RULES = {
    "handwerklich-begabt": "Gesucht ist eine Figur. Vergleiche die vier Positionshinweise und wähle die Person, die alle erfüllt. Links und rechts beziehen sich auf dieselbe Reihe. Oben und unten beziehen sich auf dieselbe Spalte.",
    "labyrinth": "Verbinde Start und Ziel durch die offenen Gänge. Ziehe vom Ende deines Weges oder tippe ein benachbartes Feld an. Tippe auf ein Feld im bisherigen Weg, um bis dorthin zurückzugehen.",
    "teilbarkeit": "Teile die 24 Felder in vier zusammenhängende Gebiete. Jedes Gebiet enthält die sechs Symbole genau einmal. Felder sind über gemeinsame Seiten verbunden. Das schwarze Mittelfeld zählt nicht.",
    "rechenchaos": "Die Rechenzeichen sind vertauscht. Lies in der Legende nach, wofür das Zeichen in jeder Aufgabe steht, und gib das Ergebnis ein.",
}


class ClassicPuzzle(Puzzle):
    def check(self, entries):
        mode = self.type_id
        if mode == "labyrinth":
            path = entries.get("path", ())
            links = self.view["links"]
            if not isinstance(path, (tuple, list)):
                return "wrong", []
            if not path:
                return "incomplete", []
            if (path[0] != 0 or any(type(i) is not int or not 0 <= i < len(links) for i in path)
                    or len(set(path)) != len(path) or any(b not in links[a] for a, b in zip(path, path[1:]))):
                return "wrong", []
            return ("correct" if path[-1] == len(links)-1 else "incomplete"), []
        if mode == "teilbarkeit":
            if entries.keys() != self.solution.keys():
                return "incomplete", []
            if (any(type(value) is not int or not 0 <= value < 4 for value in entries.values())
                    or any(entries[key] != value for key, value in self.view["locked"].items())):
                return "wrong", []
            masks = [sum(1 << int(key) for key, value in entries.items() if value == i) for i in range(4)]
            return ("correct" if set(masks) <= set(unique_symbol_regions(self.view["board"])) else "wrong"), []
        if entries.keys() != self.solution.keys():
            return "incomplete", []
        return ("correct" if all(type(value) is int for value in entries.values())
                and entries == self.solution else "wrong"), []


def activity(kind, seed, level, solution, **view):
    return ClassicPuzzle(kind, TITLES[kind], RULES[kind], Model({}, []), solution, {},
                         dict(kind="activity", mode=kind, **view), seed, level,
                         analysis=dict(unique=kind != "teilbarkeit" or bool(view.get("locked")),
                                       rules_verified=True))
