"""Rotate Rings: interlocked rings that slide off the board one after another.

Rings sit on a square grid. Orthogonal neighbours overlap and are interlocked
at two crossing points. A link opens when one of the two rings has a gap on
one of their crossings, a rod lets go of a ring only through that ring's own
gap. A ring whose links and rods are all open slides off the board at once.

Ring kinds:

``normal``  one gap, turns in steps of 30 degrees.
``double``  two opposite gaps.
``rigid``   cannot be turned.
``gear``    turning it turns its turnable neighbours one step the other way.
``locked``  cannot be turned until the ring holding its key has left the board.
``key``     an ordinary ring that holds the key of a locked ring.

Removing a ring never blocks another one: it only takes away links and opens
locks, and the turnable rings can be set independently because gears are
never linked to each other. A ring that can be freed now therefore stays
freeable, so a greedy search decides solvability exactly.
"""
from math import acos, atan2, cos, degrees, hypot, radians, sin
from random import Random

from .puzzle import LogicalProofMissing, Puzzle
from .solver import Model

SLOTS = 12
STEP = 360 / SLOTS
GAP_HALF = 18
RADIUS = 38
SPACING = 60
TOP = 64
WIDTH = 412
NAMES = "ABCDEFGHIJKLMNOP"
SETTINGS = {
    # grid, rings, rods, kinds besides normal, minimum waves, minimum turns
    "mittel": (4, 8, 1, {"double": 1, "rigid": 1, "lock": 1}, 3, 10),
    "schwer": (5, 12, 2, {"double": 2, "rigid": 2, "gear": 2, "lock": 2}, 4, 20),
}


def slot_angle(slot):
    return slot * STEP


def slots_near(angle):
    return tuple(k for k in range(SLOTS) if abs((k*STEP - angle + 180) % 360 - 180) <= GAP_HALF)


def angle_at(center, point):
    return degrees(atan2(center[1] - point[1], point[0] - center[0])) % 360


def crossings(a, b, radius=RADIUS):
    (ax, ay), (bx, by) = a, b
    distance = hypot(bx - ax, by - ay)
    base = atan2(by - ay, bx - ax)
    spread = acos(distance / (2*radius))
    return tuple((ax + radius*cos(base + s*spread), ay + radius*sin(base + s*spread)) for s in (-1, 1))


def gaps(ring, orientation):
    if ring["kind"] == "double":
        return {orientation % SLOTS, (orientation + SLOTS//2) % SLOTS}
    return {orientation % SLOTS}


def turnable(view, present, index):
    ring = view["rings"][index]
    if not present[index] or ring["kind"] == "rigid":
        return False
    return ring["kind"] != "locked" or not present[ring["key"]]


def link_open(view, orient, link):
    i, j = link["rings"]
    rings = view["rings"]
    return bool(gaps(rings[i], orient[i]) & set(link["cover"][0])
                or gaps(rings[j], orient[j]) & set(link["cover"][1]))


def blockers(view, orient, present, index):
    """Links and rods that still hold a ring on the board."""
    holding = []
    for link in view["links"]:
        if index in link["rings"]:
            other = link["rings"][link["rings"][0] == index]
            if present[other] and not link_open(view, orient, link):
                holding.append(("link", other))
    for number, rod in enumerate(view["rods"]):
        cover = rod["rings"].get(index)
        if cover is not None and not gaps(view["rings"][index], orient[index]) & set(cover):
            holding.append(("rod", number))
    return holding


def settle(view, orient, present):
    """Let every free ring slide off, including rings freed by a removal."""
    present = list(present)
    removed = []
    changed = True
    while changed:
        changed = False
        for index in range(len(present)):
            if present[index] and not blockers(view, orient, present, index):
                present[index] = False
                removed.append(index)
                changed = True
    return present, removed


def turn(view, orient, present, index, direction):
    """Turn a ring one step (+1 clockwise); returns the new orientations and present rings."""
    if not turnable(view, present, index):
        return None
    orient = list(orient)
    orient[index] = (orient[index] - direction) % SLOTS
    if view["rings"][index]["kind"] == "gear":
        for other in view["neighbours"][index]:
            if turnable(view, present, other):
                orient[other] = (orient[other] + direction) % SLOTS
    present, _ = settle(view, orient, present)
    return orient, present


def circular(a, b):
    return min((a - b) % SLOTS, (b - a) % SLOTS)


def orientations_covering(ring, cover):
    return [o for o in range(SLOTS) if gaps(ring, o) & set(cover)]


def release_plan(view, orient, present, index):
    """Cheapest target orientations that free one ring now, or None."""
    rings = view["rings"]
    own = list(range(SLOTS)) if turnable(view, present, index) else [orient[index]]
    rods = [rod["rings"][index] for rod in view["rods"] if index in rod["rings"]]
    best = None
    for choice in own:
        mine = gaps(rings[index], choice)
        if any(not mine & set(cover) for cover in rods):
            continue
        plan, cost = {index: choice}, circular(choice, orient[index])
        for link in view["links"]:
            if index not in link["rings"]:
                continue
            side = link["rings"].index(index)
            other = link["rings"][1 - side]
            if not present[other] or mine & set(link["cover"][side]):
                continue
            options = orientations_covering(rings[other], link["cover"][1 - side])
            if not turnable(view, present, other):
                options = [orient[other]] if orient[other] in options else []
            if not options:
                break
            target = min(options, key=lambda o: (circular(o, orient[other]), o))
            plan[other] = target
            cost += circular(target, orient[other])
        else:
            if best is None or cost < best[1]:
                best = plan, cost
    return best


def plan_moves(view, orient, plan):
    """Single turns that reach a plan: gears first, as they move their neighbours."""
    order = sorted(plan, key=lambda i: view["rings"][i]["kind"] != "gear")
    return order


def next_release(view, orient, present):
    """The ring that is cheapest to free next, with its plan."""
    options = []
    for index in range(len(present)):
        if present[index]:
            found = release_plan(view, orient, present, index)
            if found:
                options.append((found[1], index, found[0]))
    return min(options, key=lambda option: option[:2]) if options else None


def solve(view, orient, present, limit=400):
    """Turns that clear the board, found greedily; None if the board is stuck."""
    orient, present = list(orient), list(present)
    moves = []
    for _ in range(4*len(present)):
        if not any(present):
            return moves
        found = next_release(view, orient, present)
        if found is None:
            return None
        _, index, plan = found
        for ring in plan_moves(view, orient, plan):
            while present[index] and present[ring] and orient[ring] != plan[ring]:
                ahead = (orient[ring] - plan[ring]) % SLOTS
                direction = 1 if ahead <= SLOTS//2 else -1
                step = turn(view, orient, present, ring, direction)
                if step is None:
                    return None
                orient, present = step
                moves.append((ring, direction))
                if len(moves) > limit:
                    return None
    return None


def waves(view, orient):
    """How many rounds of simultaneous releases the board needs."""
    present = [True] * len(view["rings"])
    rounds = 0
    while any(present):
        free = [i for i in range(len(present)) if present[i] and release_plan(view, orient, present, i)]
        if not free:
            return None
        for index in free:
            present[index] = False
        rounds += 1
    return rounds


class RotateRingsPuzzle(Puzzle):
    def replay(self, moves):
        view = self.view
        orient, present = list(view["initial"]), [True] * len(view["rings"])
        for ring, direction in moves:
            step = turn(view, orient, present, ring, direction)
            if step is None:
                return None
            orient, present = step
        return orient, present

    def check(self, entries):
        try:
            moves = [(int(ring), int(direction)) for ring, direction in entries.values()]
        except (TypeError, ValueError):
            return "invalid", []
        if any(direction not in (1, -1) or not 0 <= ring < len(self.view["rings"]) for ring, direction in moves):
            return "invalid", []
        result = self.replay(moves)
        if result is None:
            return "invalid", []
        return ("correct" if not any(result[1]) else "incomplete"), []


def grow_cluster(rng, size, count):
    cells = [(rng.randrange(size), rng.randrange(size))]
    while len(cells) < count:
        r, c = rng.choice(cells)
        dr, dc = rng.choice(((0, 1), (1, 0), (0, -1), (-1, 0)))
        cell = r+dr, c+dc
        if 0 <= cell[0] < size and 0 <= cell[1] < size and cell not in cells:
            cells.append(cell)
    return sorted(cells)


def build_board(rng, size, count, rods, kinds):
    cells = grow_cluster(rng, size, count)
    top, first = min(r for r, _ in cells), min(c for _, c in cells)
    cells = [(r - top, c - first) for r, c in cells]
    rows, cols = max(r for r, _ in cells) + 1, max(c for _, c in cells) + 1
    left = (WIDTH - (cols-1)*SPACING) / 2
    centers = [(left + c*SPACING, TOP + r*SPACING) for r, c in cells]
    rings = [{"x": x, "y": y, "kind": "normal", "name": NAMES[i]} for i, (x, y) in enumerate(centers)]
    neighbours = [[] for _ in cells]
    links = []
    for i, (r, c) in enumerate(cells):
        for j, other in enumerate(cells):
            if i < j and abs(other[0]-r) + abs(other[1]-c) == 1:
                points = crossings(centers[i], centers[j])
                cover = tuple(tuple(sorted({k for p in points for k in slots_near(angle_at(centers[side], p))}))
                              for side in (i, j))
                links.append({"rings": (i, j), "cover": cover, "points": points})
                neighbours[i].append(j)
                neighbours[j].append(i)
    lines = [("row", r) for r in sorted({r for r, _ in cells})] + [("col", c) for c in sorted({c for _, c in cells})]
    lines = [line for line in lines if sum(cell[line[0] == "col"] == line[1] for cell in cells) >= 2]
    rod_list = []
    for kind, number in rng.sample(lines, min(rods, len(lines))):
        members = {i: ((0, 6) if kind == "row" else (3, 9)) for i, cell in enumerate(cells)
                   if cell[kind == "col"] == number}
        if kind == "row":
            y = TOP + number*SPACING
            line = (left - RADIUS - 22, y, left + (cols-1)*SPACING + RADIUS + 22, y)
        else:
            x = left + number*SPACING
            line = (x, TOP - RADIUS - 22, x, TOP + (rows-1)*SPACING + RADIUS + 22)
        rod_list.append({"line": line, "rings": members})
    free = list(range(count))
    rng.shuffle(free)
    for kind, amount in kinds.items():
        for _ in range(amount):
            if kind == "lock":
                locked, key = free.pop(), free.pop()
                rings[locked].update(kind="locked", key=key)
                rings[key].update(kind="key", lock=locked)
            elif kind == "gear":
                choice = next((i for i in free if all(rings[n]["kind"] != "gear" for n in neighbours[i])), None)
                if choice is None:
                    return None
                free.remove(choice)
                rings[choice]["kind"] = "gear"
            else:
                rings[free.pop()]["kind"] = kind
    return dict(rings=rings, links=links, rods=rod_list, neighbours=neighbours, rows=rows)


def rotate_rings(seed, difficulty):
    size, count, rods, kinds, minimum_waves, minimum_turns = SETTINGS["schwer" if difficulty == "schwer" else "mittel"]
    rng = Random(seed)
    for attempt in range(1, 2001):
        board = build_board(rng, size, count, rods, kinds)
        if board is None:
            continue
        view = dict(kind="activity", mode="rotate-rings", slots=SLOTS, radius=RADIUS, **board)
        initial = [rng.randrange(SLOTS) for _ in range(count)]
        present = [True] * count
        if settle(view, initial, present)[1]:
            continue  # every ring starts held on the board
        rounds = waves(view, initial)
        if rounds is None or rounds < minimum_waves:
            continue
        moves = solve(view, initial, present)
        if moves is None or len(moves) < minimum_turns:
            continue
        break
    else:
        raise LogicalProofMissing("Kein lösbares Ringbrett gefunden.")
    view["initial"] = initial
    solution = {str(i): move for i, move in enumerate(moves)}
    instructions = ("Löse alle Ringe vom Brett. Tippe einen Ring an, um ihn einen Schritt zu drehen. "
                    "Zwei verhakte Ringe trennen sich, sobald eine ihrer Lücken auf einer gemeinsamen Kreuzung liegt. "
                    "Von einer Stange kommt ein Ring nur mit seiner eigenen Lücke los. Ist ein Ring überall offen, "
                    "gleitet er heraus. Graue Ringe sind starr, Doppelringe haben zwei Lücken, und Schlossringe drehen "
                    "sich erst, wenn ihr Schlüssel frei ist.")
    if difficulty == "schwer":
        instructions += " Zahnringe drehen ihre Nachbarn gegenläufig mit."
    analysis = dict(solution_verified=True, unique=False, mathematically_unique=False, didactic_logical=False,
                    solution_method="greedy_release_order", release_waves=rounds, sample_turns=len(moves),
                    generation_attempts=attempt)
    return RotateRingsPuzzle("rotate-rings", "Rotate Rings", instructions, Model({}, []), solution, {}, view,
                             seed, difficulty, analysis=analysis)
