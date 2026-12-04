"""Seeded spatial and mathematical puzzles with rule-based validators."""
from collections import defaultdict
from fractions import Fraction
from functools import lru_cache
from itertools import combinations
import random

from .difficulty import CLASSIC_LEVELS
from .puzzle import LogicalProofMissing, Puzzle
from .solver import Model
from .wager_decisions import DECISION_REVISIONS, NEW_DECISIONS, WAGER_DECISIONS, WagerDecision
from .wager_scenarios import WAGER_SCENARIOS


LEGACY_WAGER_POOLS = dict(zip(CLASSIC_LEVELS, (standard + decisions
                                       for standard, decisions in zip(WAGER_SCENARIOS, WAGER_DECISIONS, strict=True))))

WAGER_POOLS = {
    level: tuple(DECISION_REVISIONS.get(entry.key, entry) for entry in LEGACY_WAGER_POOLS[level]) + new
    for level, new in zip(CLASSIC_LEVELS, NEW_DECISIONS, strict=True)
}

TITLES = {
    "musterwiedererkennung": "Musterwiedererkennung",
    "rekonstruktion": "Rekonstruktion",
    "farbenkarte": "Farbenkarte",
    "zahlenfolge": "Zahlenfolge",
    "zahlenlabyrinth": "Zahlenlabyrinth",
    "wettlogik": "Entscheidungslogik",
}

RULES = {
    "musterwiedererkennung": "Finde alle Vorkommen des farbigen Musters. Drehe die Vorlage in Vierteldrehungen, ohne sie zu spiegeln. Klicke im Raster auf das Feld, das zum markierten Feld der Vorlage passt.",
    "rekonstruktion": "Wähle die Teile, die zusammen die ganze Silhouette füllen. Teile dürfen gedreht werden. Es darf keine Lücken oder Überlappungen geben. Spiegeln ist nicht erlaubt.",
    "farbenkarte": "Färbe die Rechtecke mit möglichst wenigen Farben. Zwei Rechtecke mit einer gemeinsamen Kante brauchen verschiedene Farben. An einer einzelnen Ecke dürfen sich gleiche Farben berühren.",
    "zahlenfolge": "Setze die fehlende Zahl ein oder wähle die Zahl aus, die nicht zur Folge passt. Dieselbe Regel soll für die gesamte Folge gelten.",
    "zahlenlabyrinth": "Beginne in der obersten Zeile und erreiche die unterste. Wiederhole die angezeigte Teilbarkeitsfolge. Gehe waagerecht oder senkrecht auf ein freies Nachbarfeld. Mit einem Klick auf ein Feld im Pfad kannst du bis dorthin zurückgehen.",
    "wettlogik": "Vergleiche die Möglichkeiten anhand des Ziels der Aufgabe. Nimm eine fiktive Punktewette nur bei positivem Erwartungswert an.",
}


def stage(difficulty):
    return CLASSIC_LEVELS.index(difficulty)


def make_puzzle(mode, seed, difficulty, view, solution, *, unique=False):
    return DiscoveryPuzzle(mode, TITLES[mode], RULES[mode], Model({}, []), solution, {},
                           dict(view, kind="activity", mode=mode), seed, difficulty,
                           analysis={"unique": unique, "mathematically_unique": unique,
                                     "didactic_logical": False, "rules_verified": True})


class DiscoveryPuzzle(Puzzle):
    def check(self, entries):
        if any(type(key) is not str or type(value) is not int for key, value in entries.items()):
            return "invalid", []
        view = self.view
        mode = view["mode"]
        if mode == "musterwiedererkennung":
            if len(entries) < len(self.solution):
                return "incomplete", []
            correct = entries == self.solution
        elif mode == "rekonstruktion":
            if not entries.keys() <= view["options"].keys() or any(value != 1 for value in entries.values()):
                return "invalid", []
            if len(entries) < view["required"]:
                return "incomplete", []
            if len(entries) > view["required"]:
                return "invalid", []
            correct = bool(reconstruct(view["target"], tuple(view["options"][i] for i in sorted(entries))))
        elif mode == "farbenkarte":
            if not entries.keys() <= self.solution.keys() or any(c not in range(4) for c in entries.values()):
                return "invalid", []
            if len(entries) < len(view["regions"]):
                return "incomplete", []
            correct = (len(set(entries.values())) == view["minimum"]
                       and all(entries[a] != entries[b] for a, b in view["edges"]))
        elif mode == "zahlenlabyrinth":
            if set(entries) != {str(i) for i in range(len(entries))}:
                return "invalid", []
            path = [entries[str(i)] for i in range(len(entries))]
            if any(not valid_maze_step(view, path[:i], cell) for i, cell in enumerate(path)):
                return "wrong", []
            if not path or path[-1] // view["cols"] != view["rows"] - 1:
                return "incomplete", []
            correct = True
        else:
            if "answer" not in entries:
                return "incomplete", []
            correct = entries == self.solution
        return ("correct" if correct else "wrong"), []


def normalize(points):
    low_r = min(point[0] for point in points)
    low_c = min(point[1] for point in points)
    return tuple(sorted((r-low_r, c-low_c, *attributes) for r, c, *attributes in points))


def quarter_turn(points):
    return normalize([(c, -r, *attributes) for r, c, *attributes in points])


def variants(points):
    shapes = []
    for _ in range(4):
        if points not in shapes:
            shapes.append(points)
        points = quarter_turn(points)
    return shapes


def dimensions(points):
    return 1 + max(p[0] for p in points), 1 + max(p[1] for p in points)


def adjacent(r, c):
    return ((r-1, c), (r+1, c), (r, c-1), (r, c+1))


def random_shape(rng, size):
    cells = {(0, 0)}
    while len(cells) < size:
        frontier = {p for r, c in cells for p in adjacent(r, c)} - cells
        cells.add(rng.choice(sorted(frontier)))
    return normalize(cells)


def pattern_at(board, size, pattern, index):
    anchor_r, anchor_c = next((r, c) for r, c, _, anchor in pattern if anchor)
    top, left = divmod(index, size)
    top, left = top-anchor_r, left-anchor_c
    return (0 <= index < len(board)
            and all(0 <= top+r < size and 0 <= left+c < size
                    and board[(top+r)*size+left+c] == color for r, c, color, _ in pattern))


def pattern_recognition(seed, difficulty):
    level = stage(difficulty)
    rng = random.Random(seed)
    size, count, colors, pieces = [(6, 1, 5, 4), (8, 2, 5, 5), (9, 3, 5, 6), (11, 4, 4, 7)][level]
    shape = random_shape(rng, pieces)
    anchor = rng.randrange(pieces)
    pattern = tuple((r, c, rng.randrange(colors), i == anchor) for i, (r, c) in enumerate(shape))
    rotations = variants(pattern)
    placements = []
    for rotation in rotations:
        height, width = dimensions(rotation)
        for top in range(size-height+1):
            for left in range(size-width+1):
                placements.append(tuple(((top+r)*size+left+c, color) for r, c, color, _ in rotation))
    for _ in range(250):
        rng.shuffle(placements)
        planted = {}
        for placement in placements:
            if not any(i in planted for i, _ in placement):
                planted.update(placement)
                if len(planted) == count*pieces:
                    break
        if len(planted) != count*pieces:
            continue
        board = [planted.get(i, rng.randrange(colors)) for i in range(size*size)]
        matches = {str(i): turn for i in range(len(board)) for turn, rotation in enumerate(rotations)
                   if pattern_at(board, size, rotation, i)}
        # Keep the requested number of anchors and a single orientation per anchor.
        if len(matches) == count and sum(pattern_at(board, size, rotation, i)
                                        for i in map(int, matches) for rotation in rotations) == count:
            return make_puzzle("musterwiedererkennung", seed, difficulty,
                               dict(board=board, size=size, pattern=pattern, rotations=rotations, count=count),
                               matches, unique=True)
    raise LogicalProofMissing("Die Vorlage kommt nicht in der gewünschten Anzahl vor.")


# Original silhouettes. Their outer shapes and seams vary independently.
SILHOUETTES = (
    ("..#...", ".###..", "#####.", "..#..."),
    ("...#..", "####..", ".#####", "..##.."),
    ("..###.", "..###.", "...#..", "#####."),
    (".###..", "##.##.", "#####.", "#...#."),
    ("..##..", ".####.", "######", "######", ".####.", "..##.."),
    ("##.....", "###....", ".####..", "...####", "....###", ".....##"),
    ("..#...#.", "..##.##.", "..#####.", ".######.", "########", "...##..."),
    ("...##...", "...##...", "..####..", ".######.", ".######.", "########", "..#..#.."),
    ("..####..", ".######.", "###..###", "##....##", "##.#####", "###...##", ".######.", "..####.."),
    ("#......#", "##....##", "###..###", ".######.", "..####..", "..####..", ".######.", "###..###"),
    ("...##...", "...###..", "...####.", "..#####.", ".######.", "#######.", "######..", "##...##."),
    ("..#####.", ".#######", "###...##", "..###...", "...###..", "....###.", "##.####.", ".#####.."),
)


def split_silhouette(target, sizes, rng):
    remaining = set(target)
    pieces = []
    for count in sizes[:-1]:
        candidates = set(remaining)
        while candidates:
            start = rng.choice(sorted(candidates))
            candidates.remove(start)
            piece = {start}
            while len(piece) < count:
                frontier = {p for r, c in piece for p in adjacent(r, c)} & (remaining - piece)
                if not frontier:
                    break
                piece.add(rng.choice(sorted(frontier)))
            rest = remaining - piece
            if len(piece) != count or not connected(rest):
                continue
            pieces.append(normalize(piece))
            remaining = rest
            break
        else:
            return None
    return tuple(pieces + [normalize(remaining)])


def connected(points):
    remaining = set(points)
    todo = [remaining.pop()]
    while todo:
        for point in adjacent(*todo.pop()):
            if point in remaining:
                remaining.remove(point)
                todo.append(point)
    return not remaining


@lru_cache(maxsize=256)
def reconstruct(target, pieces):
    """Return one exact cover for these pieces, or None."""
    if sum(map(len, pieces)) != len(target):
        return None
    height, width = dimensions(target)
    index = {p: i for i, p in enumerate(target)}
    by_cell = [[] for _ in target]
    for i, piece in enumerate(pieces):
        for rotation in variants(piece):
            h, w = dimensions(rotation)
            for dr in range(height-h+1):
                for dc in range(width-w+1):
                    moved = tuple((r+dr, c+dc) for r, c in rotation)
                    if all(p in index for p in moved):
                        mask = sum(1 << index[p] for p in moved)
                        for p in moved:
                            by_cell[index[p]].append((i, mask, moved))

    @lru_cache(maxsize=None)
    def cover(free, used):
        if not free:
            return ()
        options = min(([candidate for candidate in by_cell[i]
                        if not (used & (1 << candidate[0])) and candidate[1] & free == candidate[1]]
                       for i in range(len(target)) if free & (1 << i)), key=len)
        for i, mask, moved in options:
            rest = cover(free ^ mask, used | (1 << i))
            if rest is not None:
                return ((i, moved), *rest)
        return None

    return cover((1 << len(target))-1, 0)


def reconstruction(seed, difficulty):
    rng = random.Random(seed)
    level = stage(difficulty)
    required, distractors = [(2, 3), (3, 4), (4, 5), (5, 6)][level]
    shapes = (SILHOUETTES[:4], SILHOUETTES[4:8], SILHOUETTES[6:], SILHOUETTES[8:])[level]
    for _ in range(80):
        shape = rng.choice(shapes)
        target = normalize([(r, c) for r, line in enumerate(shape) for c, char in enumerate(line) if char == "#"])
        target = rng.choice(variants(target))
        base, remainder = divmod(len(target), required)
        sizes = [base+(i < remainder) for i in range(required)]
        rng.shuffle(sizes)
        pieces = split_silhouette(target, sizes, rng)
        if pieces:
            break
    else:
        raise LogicalProofMissing("Die Silhouette konnte nicht in zusammenhängende Teile zerlegt werden.")
    choices = [(piece, True) for piece in pieces]
    known = {min(variants(piece)) for piece in pieces}
    for _ in range(250):
        if len(choices) == required+distractors:
            break
        candidate = random_shape(rng, rng.choice(sizes))
        key = min(variants(candidate))
        if key not in known:
            known.add(key)
            choices.append((candidate, False))
    else:
        raise LogicalProofMissing("Zu wenige verschiedene Teile für die Silhouette.")
    rng.shuffle(choices)
    options = {str(i): rng.choice(variants(piece)) for i, (piece, _) in enumerate(choices)}
    selected = {str(i): 1 for i, (_, wanted) in enumerate(choices) if wanted}
    return make_puzzle("rekonstruktion", seed, difficulty,
                       dict(target=target, options=options, required=required), selected)


def region_edges(regions):
    edges = []
    for (i, (x, y, w, h)), (j, (xx, yy, ww, hh)) in combinations(enumerate(regions), 2):
        vertical = (x+w == xx or xx+ww == x) and max(y, yy) < min(y+h, yy+hh)
        horizontal = (y+h == yy or yy+hh == y) and max(x, xx) < min(x+w, xx+ww)
        if vertical or horizontal:
            edges.append((str(i), str(j)))
    return edges


def minimum_coloring(count, edges):
    neighbors = [set() for _ in range(count)]
    for left, right in edges:
        a, b = int(left), int(right)
        neighbors[a].add(b)
        neighbors[b].add(a)
    for limit in range(2, 5):
        colors = [-1]*count

        def paint(remaining):
            if not remaining:
                return True
            used = {i: {colors[n] for n in neighbors[i]} - {-1} for i in remaining}
            node = max(sorted(remaining), key=lambda i: (len(used[i]), len(neighbors[i])))
            available = set(range(min(limit, max(colors)+2))) - used[node]
            for color in sorted(available):
                colors[node] = color
                if paint(remaining - {node}):
                    return True
            colors[node] = -1
            return False

        if paint(set(range(count))):
            return len(set(colors)), colors
    raise ValueError("Die Karte benötigt mehr als vier Farben")


def color_map(seed, difficulty):
    rng = random.Random(seed)
    level = stage(difficulty)
    count = (6, 10, 15, 21)[level]
    regions = [(0, 0, 12, 12)]
    while len(regions) < count:
        i = rng.choices(range(len(regions)), weights=[w*h if max(w, h) >= 4 else 0 for _, _, w, h in regions])[0]
        x, y, w, h = regions.pop(i)
        if w >= 4 and (h < 4 or rng.random() < w/(w+h)):
            split = rng.choice([n for n in range(2, w-1) if n//2 + (w-n)//2 == w//2])
            regions.extend(((x, y, split, h), (x+split, y, w-split, h)))
        else:
            split = rng.choice([n for n in range(2, h-1) if n//2 + (h-n)//2 == h//2])
            regions.extend(((x, y, w, split), (x, y+split, w, h-split)))
    edges = region_edges(regions)
    minimum, colors = minimum_coloring(count, edges)
    return make_puzzle("farbenkarte", seed, difficulty, dict(regions=regions, edges=edges, minimum=minimum),
                       {str(i): color for i, color in enumerate(colors)})


def complex_label(number):
    real, imaginary = number
    sign = "+" if imaginary >= 0 else "−"
    return f"{real}{sign}{abs(imaginary)}i"


def number_sequence(seed, difficulty):
    rng = random.Random(seed)
    level = stage(difficulty)
    a, b, d = rng.randint(2, 9), rng.randint(2, 6), rng.choice((-3, -2, 2, 3, 4))
    alternative = rng.randrange(3 if level == 3 else 2)
    complex_terms = level == 3 and alternative == 2
    if level == 0:
        b = 2+b%2
        terms = [a+d*i for i in range(6)] if alternative else [a*b**i for i in range(6)]
        explanation = (f"Addiere jedes Mal {d}.", f"Add {d} each time.") if alternative else (
            f"Multipliziere jedes Mal mit {b}.", f"Multiply by {b} each time.")
    elif level == 1:
        terms = [a+d*i+b*i*(i-1)//2 for i in range(7)] if alternative else [b*(a+i)**2+d for i in range(7)]
        explanation = (f"Die Differenzen beginnen bei {d} und steigen jeweils um {b}.",
                       f"The differences start at {d} and increase by {b} each time.") if alternative else (
                       f"Quadriere die Zahlen ab {a}, multipliziere mit {b} und addiere {d}.",
                       f"Square consecutive numbers starting at {a}, multiply by {b}, then add {d}.")
    elif level == 2:
        if alternative:
            terms = [a, b]
            for _ in range(6):
                terms.append(terms[-1]+terms[-2]+d)
            explanation = (f"Addiere ab der dritten Stelle die beiden vorherigen Zahlen und dann {d}.",
                           f"From the third term, add the previous two numbers and then add {d}.")
        else:
            terms = [a+b*(i//2) if i%2 == 0 else d-b*(i//2)**2 for i in range(8)]
            explanation = (f"Ungerade Stellen starten bei {a} und steigen um {b}. Gerade Stellen sind {d} minus {b} mal 0², 1², 2² und so weiter.",
                           f"Odd positions start at {a} and increase by {b}. Even positions are {d} minus {b} times 0², 1², 2², and so on.")
    elif complex_terms:
        pair = (a, b)
        terms = [complex_label(pair)]
        for _ in range(7):
            real, imaginary = pair
            pair = real-imaginary+d, real+imaginary
            terms.append(complex_label(pair))
        explanation = (f"Multipliziere jeweils mit 1 + i und addiere {d}. Dabei gilt i² = −1.",
                       f"Multiply by 1 + i and then add {d} each time. Use i² = −1.")
    elif alternative:
        terms = [a, b]
        for _ in range(6):
            terms.append(terms[-1]*d + terms[-2]*b)
        explanation = (f"Ab der dritten Stelle gilt: {d} mal die letzte Zahl plus {b} mal die vorletzte.",
                       f"From the third term: {d} times the last number plus {b} times the one before it.")
    else:
        terms = [b*(a+i)**3+d*(a+i) for i in range(8)]
        explanation = (f"Setze n = {a}, {a+1}, … in {b}·n³ + ({d})·n ein.",
                       f"Substitute n = {a}, {a+1}, … into {b}·n³ + ({d})·n.")
    index = rng.randint(2 if level >= 2 else 1, len(terms)-2)
    intruder = complex_terms or rng.choice((False, True))
    answer = index if intruder else terms[index]
    correct = terms[index]
    if complex_terms:
        real, imaginary = a, b
        for _ in range(index):
            real, imaginary = real-imaginary+d, real+imaginary
        offset = 1
        while complex_label((real, imaginary+offset)) in terms:
            offset += 1
        terms[index] = complex_label((real, imaginary+offset))
    elif intruder:
        fake = correct + rng.choice((-7, -3, -1, 1, 3, 7))
        while fake in terms:
            fake += 1
        terms[index] = fake
    else:
        terms[index] = None
    return make_puzzle("zahlenfolge", seed, difficulty,
                       dict(terms=terms, intruder=intruder, complex_terms=complex_terms, index=index,
                            correct=correct, explanation=explanation),
                       {"answer": answer})


def valid_maze_step(view, path, index):
    rows, cols, board, cycle = (view[k] for k in ("rows", "cols", "board", "cycle"))
    if type(index) is not int or not 0 <= index < len(board) or index in path:
        return False
    r, c = divmod(index, cols)
    if path:
        previous = divmod(path[-1], cols)
        if previous[0] == rows-1 or (r, c) not in adjacent(*previous):
            return False
    elif r != 0:
        return False
    return board[index] % cycle[len(path) % len(cycle)] == 0


def number_maze(seed, difficulty):
    rng = random.Random(seed)
    level = stage(difficulty)
    rows, cols = [(6, 5), (8, 7), (9, 8), (11, 9)][level]
    pools = [(2, 3, 5), (5, 6, 7), (4, 6, 7, 9), (6, 8, 9, 11, 13)]
    cycle = list(pools[level])
    if level != 1:
        rng.shuffle(cycle)
    c = rng.randrange(cols)
    path = []
    for r in range(rows):
        path.append(r*cols+c)
        if r == rows-1:
            break
        if rng.random() < (0.50, 0.72, 0.85, 0.95)[level]:
            jump = rng.choice([n for n in range(cols) if 0 < abs(n-c) <= 2+level//2])
            step = 1 if jump > c else -1
            path.extend(r*cols+n for n in range(c+step, jump+step, step))
            c = jump
    floor, ceiling = (9, 14, 38, 149)[level], (60, 99, 175, 450)[level]
    board = [rng.randint(floor, ceiling) for _ in range(rows*cols)]
    for step, i in enumerate(path):
        divisor = cycle[step % len(cycle)]
        board[i] = divisor*rng.randint((floor+divisor-1)//divisor, ceiling//divisor)
    return make_puzzle("zahlenlabyrinth", seed, difficulty,
                       dict(board=board, rows=rows, cols=cols, cycle=cycle),
                       {str(i): cell for i, cell in enumerate(path)})


# Independently authored scenarios based on standard probability examples.
# Return the exact event probability, its sample space, and the counting argument.
def legacy_wager_event(rng, level):
    if level == 0:
        face = rng.randint(2, 5)
        return ((f"Du wirfst einen fairen Würfel. Du gewinnst bei {face} oder höher.",
                 f"You roll a fair die. You win on {face} or higher."), 7-face, 6,
                (f"Die Gewinnzahlen reichen von {face} bis 6.", f"The winning faces run from {face} to 6."))
    if level == 1 and rng.randrange(2):
        return (("Zwei faire Münzen werden geworfen. Du gewinnst, wenn beide dieselbe Seite zeigen.",
                 "Two fair coins are tossed. You win if they both show the same side."), 2, 4,
                ("Zweimal Kopf und zweimal Zahl gewinnen. Die beiden gemischten Paare verlieren.",
                 "Two heads and two tails win. Both mixed pairs lose."))
    if level == 1:
        red, blue = rng.randint(2, 8), rng.randint(2, 8)
        return ((f"Im Beutel liegen {red} rote und {blue} blaue Kugeln. Du gewinnst, wenn du blind eine rote Kugel ziehst.",
                 f"A bag holds {red} red and {blue} blue balls. You win by drawing a red ball at random."), red, red+blue,
                (f"Jede der {red+blue} Kugeln ist gleich wahrscheinlich. Nur die roten Kugeln zählen.",
                 f"All {red+blue} balls are equally likely. Only the red ones count."))
    if level == 2 and rng.randrange(2):
        target = rng.randint(4, 9)
        return ((f"Du wirfst zwei faire Würfel. Du gewinnst bei der Augensumme {target}.",
                 f"You roll two fair dice. You win if they sum to {target}."), 6-abs(7-target), 36,
                (f"Unter 36 geordneten Würfelpaaren haben {6-abs(7-target)} die Summe {target}.",
                 f"Out of 36 ordered rolls, {6-abs(7-target)} add to {target}."))
    if level == 2:
        red, blue = rng.randint(2, 6), rng.randint(2, 6)
        total = red+blue
        return ((f"Ein Beutel enthält {red} rote und {blue} blaue Kugeln. Du ziehst zwei ohne Zurücklegen. Du gewinnst, wenn beide dieselbe Farbe haben.",
                 f"A bag contains {red} red and {blue} blue balls. Draw two without replacement. You win if both are the same color."),
                red*(red-1)+blue*(blue-1), total*(total-1),
                (f"Es gibt {red} × {red-1} rote Paare und {blue} × {blue-1} blaue Paare. Die Reihenfolge zählt.",
                 f"There are {red} × {red-1} red pairs and {blue} × {blue-1} blue pairs. Order matters."))
    if rng.randrange(2):
        rolls = rng.randint(3, 6)
        return ((f"Du wirfst einen fairen Würfel {rolls}-mal. Du gewinnst, wenn mindestens eine Sechs fällt.",
                 f"You roll a fair die {rolls} times. You win if at least one six appears."), 6**rolls-5**rolls, 6**rolls,
                (f"Bei allen {rolls} Würfen eine Sechs zu verfehlen hat die Chance (5/6)^{rolls}. Ziehe sie von 1 ab.",
                 f"The chance of missing a six in all {rolls} rolls is (5/6)^{rolls}. Subtract it from 1."))
    return (("Beim Drei-Türen-Spiel ist der Preis gleich wahrscheinlich hinter jeder Tür. Nach deiner Wahl öffnet der Gastgeber immer eine andere Tür ohne Preis. Die Wette gewinnt, wenn du zur anderen geschlossenen Tür wechselst und dort der Preis liegt.",
             "In the three-door game the prize is equally likely behind each door. After you pick, the host always opens another door without the prize. The bet wins if you switch to the other unopened door and find the prize."),
            2, 3, ("Mit Chance 2/3 lagst du zuerst falsch. Dann führt der Wechsel immer zum Preis.",
                   "Your first choice is wrong with probability 2/3. In those cases, switching always wins."))


def betting_logic(seed, difficulty, *, wager_version=4, wager_scenario=None):
    rng = random.Random(seed)
    level = stage(difficulty)
    details = {}
    if wager_version in (3, 4):
        pools = LEGACY_WAGER_POOLS if wager_version == 3 else WAGER_POOLS
        pool = pools[difficulty]
        selected = rng.choice(pool)
        if wager_scenario is not None:
            selected = next((entry for entry in pool if entry.key == wager_scenario), None)
            if selected is None:
                raise ValueError("Dieses Szenario ist auf der gewählten Stufe nicht verfügbar.")
            details["requested_scenario"] = wager_scenario
        details["wager_version"] = wager_version
        if isinstance(selected, WagerDecision):
            flip = rng.randrange(2)
            choices = selected.choices[::-1] if flip else selected.choices
            puzzle = make_puzzle("wettlogik", seed, difficulty,
                               dict(scenario=selected.prompt, argument=selected.explanation, choices=choices,
                                    hint=selected.hint, scenario_id=selected.key, scenario_title=selected.title,
                                    **details),
                               {"answer": selected.answer ^ flip}, unique=True)
            if wager_version == 4:
                puzzle.analysis["mathematically_unique"] = False
            return puzzle
    elif wager_version == 2:
        selected = rng.choice(WAGER_SCENARIOS[level])
    if wager_version == 1:
        scenario, wins, total, argument = legacy_wager_event(rng, level)
    else:
        scenario, argument = selected.prompt, selected.explanation
        wins, total = selected.chances
        details.update(scenario_id=selected.key, scenario_title=selected.title)
    probability = Fraction(wins, total)
    profit = rng.randint(2, (9, 14, 20, 32)[level])
    threshold = probability*profit/(1-probability)
    # Choose stakes on either side of the break-even point, including close calls.
    if rng.randrange(2):
        stake = threshold.numerator//threshold.denominator+1+rng.randrange(1+level)
    else:
        if threshold <= 1:
            profit *= total
            threshold = probability*profit/(1-probability)
        stake = rng.randint(max(1, int(threshold)-2), max(1, (threshold.numerator-1)//threshold.denominator))
    expectation = probability*profit - (1-probability)*stake
    return make_puzzle("wettlogik", seed, difficulty,
                       dict(scenario=scenario, argument=argument, wins=wins, total=total, profit=profit, stake=stake,
                            expectation=(expectation.numerator, expectation.denominator), **details),
                       {"answer": int(expectation > 0)}, unique=True)


GENERATORS = dict(zip(TITLES, (pattern_recognition, reconstruction, color_map, number_sequence, number_maze, betting_logic)))
