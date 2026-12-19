"""Rotate Rings: open rings held in each other's sockets, freed one after another.

Rings lie apart on the board along a winding chain. Two neighbouring rings are
joined by a small socket that sits on the *owner* ring; the rim of the other
ring, the *runner*, runs through it. The runner slides through the socket when
it turns and comes out once its gap sits in the socket. As long as a runner
hangs in a ring's socket, that ring is blocked and cannot turn. A ring that
hangs in no socket and holds no ring in its own sockets slides off the board.

A rod lies across two rings and rests on both rims. Its ends are stops: no gap
can turn onto or past them, so a ring under a rod has to go the other way
round and cannot open there. The rod falls away once one of its rings is gone.

Ring kinds:

``normal``  one gap, turns in steps of 45 degrees.
``double``  two opposite gaps.
``disc``    a closed candy disc: it never turns and only owns sockets.
``ratchet`` turns only in the direction of its arrows (``spin`` +1 clockwise).

Removing a ring never blocks another one: it only takes away sockets and rods
and unblocks their owners. Every turn moves a single ring, so the turnable rings
can be set independently while blocked rings keep their place. Rods never lie
on ratchets, so no turn leads into a dead end.
A ring that can be freed now therefore stays freeable, so a greedy search
decides solvability exactly.
"""
from math import atan2, cos, degrees, hypot, radians, sin
from random import Random

from .puzzle import LogicalProofMissing, Puzzle
from .solver import Model

SLOTS = 8
STEP = 360 / SLOTS
RADIUS = 30
DISTANCE = 98
WIDTH = 412
MARGIN = 24
NAMES = "ABCDEFGHIJKLMNOP"
COLORS = 8
SETTINGS = {
    # rings, rods, kinds besides normal, height in steps, minimum waves, minimum turns
    "mittel": (8, 1, {"double": 1, "disc": 1}, 3.2, 3, 9),
    "schwer": (12, 2, {"double": 2, "disc": 2, "ratchet": 2}, 4.6, 4, 16),
}


def unit(slot):
    """Screen direction of a slot: slot 0 points right, slots count counter-clockwise."""
    angle = radians(slot * STEP)
    return cos(angle), -sin(angle)


def angle_at(center, point):
    return degrees(atan2(center[1] - point[1], point[0] - center[0])) % 360


def slot_towards(center, point):
    return round(angle_at(center, point) / STEP) % SLOTS


def gaps(ring, orientation):
    if ring["kind"] == "disc":
        return set()
    if ring["kind"] == "double":
        return {orientation % SLOTS, (orientation + SLOTS//2) % SLOTS}
    return {orientation % SLOTS}


def holds(view, present, index):
    """Rings that still hang in the sockets of a ring."""
    return [link["runner"] for link in view["links"] if link["owner"] == index and present[link["runner"]]]


def turnable(view, present, index):
    return bool(present[index]) and view["rings"][index]["kind"] != "disc" and not holds(view, present, index)


def stops(view, present, index):
    """Slots on a ring where a rod still rests: no gap may turn onto them."""
    return {rod["slots"][rod["rings"].index(index)] for rod in view["rods"]
            if index in rod["rings"] and all(present[i] for i in rod["rings"])}


def allowed(view, present, index, orientation):
    return not gaps(view["rings"][index], orientation) & stops(view, present, index)


def link_open(view, orient, link):
    runner = link["runner"]
    return link["cover"] in gaps(view["rings"][runner], orient[runner])


def blockers(view, orient, present, index):
    """Sockets that still keep a ring on the board."""
    holding = []
    for link in view["links"]:
        if index in link["rings"]:
            other = link["rings"][link["rings"][0] == index]
            if present[other] and not link_open(view, orient, link):
                holding.append(("link", other))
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
    ring = view["rings"][index]
    if not turnable(view, present, index) or ring["kind"] == "ratchet" and direction != ring["spin"]:
        return None
    if not allowed(view, present, index, orient[index] - direction):
        return None
    orient = list(orient)
    orient[index] = (orient[index] - direction) % SLOTS
    present, _ = settle(view, orient, present)
    return orient, present


def circular(a, b):
    return min((a - b) % SLOTS, (b - a) % SLOTS)


def signed_steps(view, present, index, current, target):
    """Fewest single turns to a target orientation, positive clockwise; None when rods bar every way."""
    ring = view["rings"][index]
    options = []
    for direction in ((ring["spin"],) if ring["kind"] == "ratchet" else (1, -1)):
        orientation = current
        for count in range(SLOTS):
            if orientation % SLOTS == target % SLOTS:
                options.append(direction*count)
                break
            orientation -= direction
            if not allowed(view, present, index, orientation):
                break
    return min(options, key=abs) if options else None


def release_plan(view, orient, present, index):
    """Cheapest target orientations that free one ring now, or None."""
    rings = view["rings"]
    def reach(ring, target):
        if not turnable(view, present, ring):
            return 0 if target == orient[ring] else None
        steps = signed_steps(view, present, ring, orient[ring], target)
        return None if steps is None else abs(steps)

    own = list(range(SLOTS)) if turnable(view, present, index) else [orient[index]]
    needs = [link["cover"] for link in view["links"] if link["runner"] == index and present[link["owner"]]]
    best = None
    for choice in own:
        if any(cover not in gaps(rings[index], choice) for cover in needs) or reach(index, choice) is None:
            continue
        plan, total = {index: choice}, reach(index, choice)
        for link in view["links"]:
            runner = link["runner"]
            if link["owner"] != index or not present[runner]:
                continue
            options = [(reach(runner, o), o) for o in range(SLOTS) if link["cover"] in gaps(rings[runner], o)]
            options = [option for option in options if option[0] is not None]
            if not options:
                break
            steps, target = min(options)
            plan[runner] = target
            total += steps
        else:
            if best is None or total < best[1]:
                best = plan, total
    return best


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
        for ring in sorted(plan):
            while present[index] and present[ring] and orient[ring] != plan[ring]:
                direction = 1 if signed_steps(view, present, ring, orient[ring], plan[ring]) > 0 else -1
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


def segment_distance(point, start, end):
    (px, py), (ax, ay), (bx, by) = point, start, end
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px-ax)*dx + (py-ay)*dy) / (dx*dx + dy*dy)))
    return hypot(px - ax - t*dx, py - ay - t*dy)


def grow_chain(rng, count, height):
    """Ring centres along a winding chain; neighbours sit exactly one step apart."""
    span = WIDTH - 2*(RADIUS + MARGIN)
    points, heading, degree = [(0.0, 0.0)], [None], [0]
    for _ in range(600):
        if len(points) == count:
            return points
        leaves = [i for i in range(len(points)) if degree[i] <= 1]
        base = rng.choice(leaves if leaves and rng.random() < .8 else
                          [i for i in range(len(points)) if degree[i] < 3])
        previous = heading[base]
        # Prefer bends, so the chain turns corners instead of filling a square.
        options = list(range(SLOTS)) if previous is None else [(previous + d) % SLOTS for d in (-2, -1, -1, 1, 1, 2, 0)]
        slot = rng.choice(options)
        dx, dy = unit(slot)
        point = points[base][0] + DISTANCE*dx, points[base][1] + DISTANCE*dy
        near = [hypot(point[0]-x, point[1]-y) for x, y in points]
        if any(d < DISTANCE - .5 or DISTANCE + .5 < d < DISTANCE + 18 for d in near):
            continue
        xs, ys = [x for x, _ in points] + [point[0]], [y for _, y in points] + [point[1]]
        if max(xs) - min(xs) > span or max(ys) - min(ys) > height*DISTANCE:
            continue
        for i, d in enumerate(near):
            if d <= DISTANCE + .5:
                degree[i] += 1
        points.append(point)
        heading.append(slot)
        degree.append(sum(d <= DISTANCE + .5 for d in near))
    return points if len(points) == count else None


def color_rings(rng, points):
    """Distinct colours for neighbours, and as far as possible for every ring close by."""
    colors = [None] * len(points)
    order = list(range(len(points)))
    rng.shuffle(order)
    for i in order:
        for reach in (2*DISTANCE, 1.6*DISTANCE, DISTANCE + 1):
            taken = {colors[j] for j in range(len(points)) if colors[j] is not None
                     and hypot(points[i][0]-points[j][0], points[i][1]-points[j][1]) < reach}
            free = [c for c in range(COLORS) if c not in taken]
            if free:
                break
        colors[i] = rng.choice(free)
    return colors


def build_board(rng, count, rods, kinds, height):
    points = grow_chain(rng, count, height)
    if points is None:
        return None
    left = (WIDTH - (max(x for x, _ in points) - min(x for x, _ in points))) / 2 - min(x for x, _ in points)
    top = RADIUS + MARGIN + 6 - min(y for _, y in points)
    centers = [(round(x + left, 2), round(y + top, 2)) for x, y in points]
    colors = color_rings(rng, centers)
    rings = [{"x": x, "y": y, "kind": "normal", "name": NAMES[i], "color": colors[i]}
             for i, (x, y) in enumerate(centers)]
    neighbours = [[] for _ in centers]
    pairs = [(i, j) for i in range(count) for j in range(i+1, count)
             if hypot(centers[i][0]-centers[j][0], centers[i][1]-centers[j][1]) <= DISTANCE + 1]
    for i, j in pairs:
        neighbours[i].append(j)
        neighbours[j].append(i)
    free = list(range(count))
    rng.shuffle(free)
    for kind, amount in kinds.items():
        for _ in range(amount):
            if kind == "disc":
                choice = next((i for i in free if all(rings[n]["kind"] != kind for n in neighbours[i])), None)
            else:
                choice = free[-1] if free else None
            if choice is None:
                return None
            free.remove(choice)
            rings[choice]["kind"] = kind
            if kind == "ratchet":
                rings[choice]["spin"] = rng.choice((1, -1))
    links = []
    for i, j in pairs:
        if rings[i]["kind"] == "disc":
            owner, runner = i, j
        elif rings[j]["kind"] == "disc":
            owner, runner = j, i
        else:
            owner, runner = (i, j) if rng.random() < .5 else (j, i)
        (ox, oy), (rx, ry) = centers[owner], centers[runner]
        towards = slot_towards(centers[runner], centers[owner])
        dx, dy = unit(towards)
        links.append({"rings": (owner, runner), "owner": owner, "runner": runner, "cover": towards,
                      "clip": (round(rx + RADIUS*dx, 2), round(ry + RADIUS*dy, 2)),
                      "base": (round(ox - RADIUS*dx, 2), round(oy - RADIUS*dy, 2))})
    rod_list = []
    candidates = []
    for i in range(count):
        for j in range(i+1, count):
            gap = hypot(centers[i][0]-centers[j][0], centers[i][1]-centers[j][1])
            angle = angle_at(centers[i], centers[j])
            slot = round(angle / STEP) % SLOTS
            if (j in neighbours[i] or not DISTANCE + 10 < gap < 2.4*DISTANCE
                    or abs((angle - slot*STEP + 180) % 360 - 180) > 16
                    or {rings[i]["kind"], rings[j]["kind"]} & {"disc", "ratchet"}):
                continue
            # The rod runs between the centres or parallel beside them.
            for shift in (0, 1, -1):
                candidates.append((i, j, ((slot + shift) % SLOTS, (slot + SLOTS//2 - shift) % SLOTS)))
    rng.shuffle(candidates)
    for i, j, slots in candidates:
        if len(rod_list) == rods:
            break
        if any({i, j} == set(rod["rings"]) for rod in rod_list):
            continue
        ends = [(centers[k][0] + RADIUS*unit(s)[0], centers[k][1] + RADIUS*unit(s)[1]) for k, s in zip((i, j), slots)]
        if any(segment_distance(centers[k], *ends) < RADIUS + 18 for k in range(count) if k not in (i, j)):
            continue
        if any(segment_distance(link[part], *ends) < 24 for link in links for part in ("clip", "base")):
            continue
        middle = ((ends[0][0] + ends[1][0]) / 2, (ends[0][1] + ends[1][1]) / 2)
        if any(segment_distance(point, *rod["ends"]) < 24 for rod in rod_list for point in (*ends, middle)):
            continue
        rod_list.append({"rings": (i, j), "slots": slots,
                         "ends": tuple((round(x, 2), round(y, 2)) for x, y in ends)})
    if len(rod_list) < rods:
        return None
    height = max(y + RADIUS for _, y in centers) + MARGIN
    return dict(rings=rings, links=links, rods=rod_list, neighbours=neighbours, height=round(height, 2))


def rod_matters(view, initial, rod, rounds, turns):
    """A rod has to change the release order or force a longer way round."""
    without = dict(view, rods=[other for other in view["rods"] if other is not rod])
    present = [True] * len(view["rings"])
    moves = solve(without, initial, present)
    return waves(without, initial) != rounds or moves is None or len(moves) != turns


def starting_position(rng, view, minimum_waves, minimum_turns, tries=8):
    """Random start orientations that hold every ring and give a long enough, rod-bound solution."""
    count = len(view["rings"])
    present = [True] * count
    for _ in range(tries):
        initial = [rng.choice([o for o in range(SLOTS) if allowed(view, present, i, o)]) for i in range(count)]
        if settle(view, initial, present)[1]:
            continue  # every ring starts held on the board
        rounds = waves(view, initial)
        if rounds is None or rounds < minimum_waves:
            continue
        moves = solve(view, initial, present)
        if moves is None or len(moves) < minimum_turns:
            continue
        if all(rod_matters(view, initial, rod, rounds, len(moves)) for rod in view["rods"]):
            return initial, rounds, moves
    return None


def rotate_rings(seed, difficulty):
    count, rods, kinds, height, minimum_waves, minimum_turns = SETTINGS["schwer" if difficulty == "schwer" else "mittel"]
    rng = Random(seed)
    for attempt in range(1, 3001):
        board = build_board(rng, count, rods, kinds, height)
        if board is None:
            continue
        view = dict(kind="activity", mode="rotate-rings", slots=SLOTS, radius=RADIUS, **board)
        found = starting_position(rng, view, minimum_waves, minimum_turns)
        if found:
            initial, rounds, moves = found
            break
    else:
        raise LogicalProofMissing("Kein lösbares Ringbrett gefunden.")
    view["initial"] = initial
    solution = {str(i): move for i, move in enumerate(moves)}
    instructions = ("Löse alle Ringe vom Brett. Ziehe einen Ring im Kreis, um ihn zu drehen, oder tippe ihn an "
                    "für einen Schritt. Benachbarte Ringe sind über kleine Mulden verbunden: Ein Ring, der durch "
                    "eine Mulde läuft, kommt nur mit seiner Lücke heraus. Solange ein Ring in einer Mulde hängt, "
                    "ist der Ring mit dieser Mulde blockiert. Eine Stange liegt über zwei Ringen: Keine Lücke kommt an "
                    "ihren Enden vorbei, bis einer der beiden Ringe weg ist. Hängt ein Ring "
                    "nirgends mehr und hält er keinen anderen, gleitet er vom Brett. Doppelringe haben zwei Lücken, "
                    "Bonbons drehen sich nie.")
    if difficulty == "schwer":
        instructions += " Pfeilringe drehen sich nur in Pfeilrichtung."
    analysis = dict(solution_verified=True, unique=False, mathematically_unique=False, didactic_logical=False,
                    solution_method="greedy_release_order", release_waves=rounds, sample_turns=len(moves),
                    generation_attempts=attempt)
    return RotateRingsPuzzle("rotate-rings", "Rotate Rings", instructions, Model({}, []), solution, {}, view,
                             seed, difficulty, analysis=analysis)
