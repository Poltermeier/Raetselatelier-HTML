"""Seeded models for five classic activities."""
from functools import lru_cache
from itertools import product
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

PROFESSIONS = (
    ("🧑‍🍳", "Bäcker", "Baker"), ("🧑‍🎨", "Malerin", "Painter"),
    ("🧑‍🌾", "Gärtner", "Gardener"), ("👩‍⚕️", "Ärztin", "Doctor"),
    ("🧑‍🔧", "Mechanikerin", "Mechanic"), ("🧑‍🚒", "Feuerwehrmann", "Firefighter"),
    ("🧑‍🏫", "Lehrerin", "Teacher"), ("🧑‍🚀", "Astronaut", "Astronaut"),
    ("🧑‍🔬", "Forscherin", "Scientist"), ("🧑‍✈️", "Pilot", "Pilot"),
)
DIRECTIONS = ((0, 1), (0, -1), (1, 0), (-1, 0))
SYMBOLS = "●▲◆■✚★"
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


def profession_matches(board, size, clues, candidates=None):
    if candidates is None:
        candidates = range(len(board))
    for index in candidates:
        row, col = divmod(index, size)
        if all(any(board[(row+dr*d)*size + col+dc*d] == job for d in range(1, reach+1)
                   if 0 <= row+dr*d < size and 0 <= col+dc*d < size)
               for direction, job, reach in clues for dr, dc in (DIRECTIONS[direction],)):
            yield index


def professions(seed, level):
    rng = random.Random(seed)
    hard = level == "schwer"
    size = 5 if hard else 4
    for _ in range(200):
        board = tuple(rng.choices(range(len(PROFESSIONS)), k=size*size))
        row, col = (rng.randrange(1, size-1) for _ in range(2))
        answer = row*size+col
        clues = []
        for direction, (dr, dc) in enumerate(DIRECTIONS):
            options = [board[(row+dr*d)*size + col+dc*d] for d in range(1, size if hard else 2)
                       if 0 <= row+dr*d < size and 0 <= col+dc*d < size]
            clues.append((direction, rng.choice(options), size-1 if hard else 1))
        if tuple(profession_matches(board, size, clues)) != (answer,):
            continue
        if hard and not any(len(tuple(profession_matches(board, size, [clue]))) >= size
                            for clue in clues):
            continue
        return activity("handwerklich-begabt", seed, level, {"answer": answer}, size=size,
                        board=board, clues=tuple(clues))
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


def maze(seed, level):
    rng = random.Random(seed)
    size = 11 if level == "schwer" else 8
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
        if len(path) >= (40 if size == 11 else 22):
            return activity("labyrinth", seed, level, {"path": path}, size=size,
                            links=tuple(map(tuple, links)))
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
