"""Exact validators for rule changes, equation repairs and invalid deductions."""
from collections import defaultdict, deque
from functools import lru_cache
from itertools import combinations, product
import json
from pathlib import Path
import random

from .puzzle import LogicalProofMissing, Puzzle
from .solver import Model

TITLES = {
    "regelmutation": "Regelmutation",
    "widerspruchsmechanik": "Widerspruchsmechanik",
    "unzuverlaessiger-solver": "Der unzuverlässige Solver",
}
RULES = {
    "regelmutation": "Erreiche den Stern und aktiviere unterwegs alle Regelfelder. Die Pfeile geben Befehle. Die aktuelle Regel kann den tatsächlichen Zug ändern. Ein Regelfeld wirkt beim ersten Betreten ab dem nächsten Zug. Start, Stern und Regelfelder bleiben immer begehbar.",
    "widerspruchsmechanik": "Ändere möglichst wenige rechte Seiten. Jede Variable ist eine ganze Zahl von 1 bis 6. Nach der Reparatur muss das System genau eine Belegung erlauben. Jede minimale Reparatur zählt.",
    "unzuverlaessiger-solver": "Markiere die erste Folgerung, die nicht zwingend aus den bisherigen Aussagen folgt. Auf Schwer baust du zusätzlich ein Gegenbeispiel. Die Objekte müssen alle Aussagen vor dem markierten Schritt erfüllen und die markierte Aussage widerlegen.",
}
DIRECTIONS = ((-1, 0), (0, 1), (1, 0), (0, -1), (-1, -1), (-1, 1), (1, -1), (1, 1))
VERSIONED_META_TYPES = frozenset({"regelmutation", "unzuverlaessiger-solver"})
MUTATION_RULES = ("Erreiche den Stern. Die Symbolfelder ändern dauerhaft, welche Züge möglich sind. "
                  "Der Diagonalpfeil erlaubt diagonale Züge. Der Sprungbogen lässt dich eine Wand überspringen. "
                  "Der Wandschalter vertauscht Wand und Weg. "
                  "Schalter, Start und Stern bleiben begehbar.")
CONTRARY = {"all": "some_not", "some_not": "all", "none": "some", "some": "none"}


def mutation_start(view):
    return view.get("start", 0), *view["initial"], 0


def mutation_goal(view):
    return view.get("goal", view["rows"] * view["cols"] - 1)


def mutation_won(view, state):
    return state[0] == mutation_goal(view) and (view.get("meta_version", 1) >= 2 or state[-1] == 7)


def actual_direction(state, command):
    _, swapped, rotation, _, _ = state
    return ((3 - command if swapped else command) + rotation) % 4


def mutate(view, state, command, *, disabled_switch=None):
    if view.get("meta_version", 1) >= 2:
        return mutate_reachability(view, state, command, disabled_switch)
    if not 0 <= command < 4:
        return None
    cell, swapped, rotation, inverted, used = state
    dr, dc = DIRECTIONS[actual_direction(state, command)]
    row, col = divmod(cell, view["cols"])
    row, col = row + dr, col + dc
    if not (0 <= row < view["rows"] and 0 <= col < view["cols"]):
        return None
    target = row * view["cols"] + col
    if mutation_wall(view, target, inverted):
        return None
    if target in view["switches"]:
        index = view["switches"].index(target)
        if not used & (1 << index):
            used |= 1 << index
            if index == 0:
                swapped ^= 1
            elif index == 1:
                rotation = (rotation + (-1 if view["interaction"] and swapped else 1)) % 4
            else:
                inverted ^= 1
    return target, swapped, rotation, inverted, used


def mutation_wall(view, cell, inverted):
    special = cell in view["switches"] or cell in (view.get("start", 0), mutation_goal(view))
    return not special and ((cell in view["walls"]) != bool(inverted))


def mutate_reachability(view, state, command, disabled_switch):
    cell, _, _, inverted, enabled = state
    if not 0 <= command < (8 if enabled & 1 else 4):
        return None
    cols, rows = view["cols"], view["rows"]
    dr, dc = DIRECTIONS[command]
    row, col = divmod(cell, cols)
    row, col = row + dr, col + dc
    if not (0 <= row < rows and 0 <= col < cols):
        return None
    target = row * cols + col
    if mutation_wall(view, target, inverted):
        if not (enabled & 2 and (command < 4 or view["interaction"])):
            return None
        row, col = row + dr, col + dc
        if not (0 <= row < rows and 0 <= col < cols):
            return None
        target = row * cols + col
        if mutation_wall(view, target, inverted):
            return None
    if target in view["switches"]:
        index = view["switches"].index(target)
        if index != disabled_switch:
            enabled |= 1 << index
            if index == 2:
                inverted = 1 - inverted if view["meta_version"] == 3 else 1
    return target, 0, 0, inverted, enabled


def mutation_path(view, start, *, disabled_switch=None):
    queue = deque([(start, ())])
    visited = {start}
    while queue:
        state, path = queue.popleft()
        if mutation_won(view, state):
            return path
        for command, following in mutation_moves(view, state, disabled_switch=disabled_switch):
            if following not in visited:
                visited.add(following)
                queue.append((following, path + (command,)))
    return None


def mutation_moves(view, state, *, disabled_switch=None):
    count = 8 if view.get("meta_version", 1) >= 2 and state[-1] & 1 else 4
    for command in range(count):
        following = mutate(view, state, command, disabled_switch=disabled_switch)
        if following is not None:
            yield command, following


def mutation_route_profile(view, path):
    """Measure useful alternatives and area on routes up to four moves longer."""
    start = mutation_start(view)
    depths = {start: 0}
    predecessors = defaultdict(list)
    remaining = {}
    queue = deque([start])
    goals = deque()
    budget = len(path) + 4
    while queue:
        state = queue.popleft()
        if mutation_won(view, state):
            remaining[state] = 0
            goals.append(state)
            continue
        if depths[state] == budget:
            continue
        for _, following in mutation_moves(view, state):
            predecessors[following].append(state)
            if following not in depths:
                depths[following] = depths[state] + 1
                queue.append(following)
    while goals:
        state = goals.popleft()
        for previous in predecessors[state]:
            if previous not in remaining:
                remaining[previous] = remaining[state] + 1
                goals.append(previous)
    route_zone = {state[0] for state, left in remaining.items() if depths[state] + left <= budget}
    state = start
    route_cells = {state[0]}
    branches = set()
    for step, command in enumerate(path):
        planned = mutate(view, state, command)
        for option, alternative in mutation_moves(view, state):
            if option == command or alternative[0] in route_cells:
                continue
            # The deviation must have a continuation other than turning back
            # or immediately rejoining the reference route.
            if any(following[0] not in route_cells and following[0] != planned[0]
                   and step + 2 + remaining.get(following, budget) <= budget
                   for _, following in mutation_moves(view, alternative)):
                branches.add(state[0])
                break
        state = planned
        route_cells.add(state[0])
    return len(route_cells), len(branches), len(route_zone)


def replay_mutation(view, commands):
    state = mutation_start(view)
    for command in commands:
        if type(command) is not int or command not in range(len(DIRECTIONS)):
            return None
        state = mutate(view, state, command)
        if state is None:
            return None
    return state


@lru_cache(maxsize=32)
def equation_signatures(coefficients):
    signatures = defaultdict(list)
    for values in product(range(1, 7), repeat=max(map(max, coefficients)) + 1):
        right = tuple(sum(values[index] for index in terms) for terms in coefficients)
        signatures[right].append(values)
    return signatures


def distance(left, right):
    return sum(a != b for a, b in zip(left, right, strict=True))


def repair_options(coefficients, right):
    return ((distance(right, candidate), candidate) for candidate, models in equation_signatures(coefficients).items()
            if len(models) == 1)


def condition(statement, mask):
    kind, a, b = statement
    in_a, in_b = bool(mask & (1 << a)), bool(mask & (1 << b))
    return in_a and (in_b if kind in ("some", "none") else not in_b)


def counterexample(statements, conclusion, *, compact=False):
    kind, a, b = conclusion
    constraints = [*statements, (CONTRARY[kind], a, b)]
    group_count = max(4, 1 + max(max(x, y) for _, x, y in constraints))
    universe = [mask for mask in range(1 << group_count)
                if all(not condition(rule, mask) for rule in constraints if rule[0] in ("all", "none"))]
    existential = [rule for rule in constraints if rule[0] in ("some", "some_not")]
    witnesses = []
    for rule in existential:
        witness = next((mask for mask in universe if condition(rule, mask)), None)
        if witness is None:
            return None
        if witness not in witnesses:
            witnesses.append(witness)
    if not witnesses:
        return (universe[0],) if universe else None
    if compact:
        return smallest_witness_set(universe, existential)
    return tuple(witnesses)


def smallest_witness_set(universe, existential):
    options = {}
    for mask in universe:
        coverage = sum(1 << i for i, rule in enumerate(existential) if condition(rule, mask))
        options.setdefault(coverage, mask)
    goal = (1 << len(existential)) - 1
    queue = deque([(0, ())])
    visited = {0}
    while queue:
        covered, witnesses = queue.popleft()
        if covered == goal:
            return witnesses
        for coverage, mask in options.items():
            following = covered | coverage
            if following not in visited:
                visited.add(following)
                queue.append((following, witnesses + (mask,)))
    raise AssertionError("Each existential statement has a compatible witness")


def first_invalid(chain, premises):
    for index in range(premises, len(chain)):
        model = counterexample(chain[:index], chain[index])
        if model is not None:
            return index, model
    raise ValueError("No invalid deduction")


def holds(statement, objects):
    matches = (condition(statement, mask) for mask in objects)
    return any(matches) != (statement[0] in ("all", "none"))


class MetaLogicPuzzle(Puzzle):
    def check(self, entries):
        view = self.view
        if self.type_id == "regelmutation":
            commands = entries.get("commands")
            if not isinstance(commands, (list, tuple)):
                return "incomplete", []
            state = replay_mutation(view, commands)
            if state is None:
                return "invalid", []
            return ("correct" if mutation_won(view, state) else "incomplete"), []
        if self.type_id == "widerspruchsmechanik":
            right = entries.get("right")
            if not isinstance(right, (list, tuple)) or len(right) != len(view["right"]):
                return "incomplete", []
            if any(type(value) is not int or not 1 <= value <= 6 * len(terms)
                   for terms, value in zip(view["coefficients"], right, strict=True)):
                return "invalid", []
            models = equation_signatures(view["coefficients"]).get(tuple(right), ())
            correct = len(models) == 1 and distance(right, view["right"]) == view["minimum"]
            return ("correct" if correct else "wrong"), []
        index = entries.get("index")
        if type(index) is not int or not view["premises"] <= index < len(view["chain"]):
            return "incomplete", []
        chain = view["chain"]
        expected, _ = first_invalid(chain, view["premises"])
        if index != expected:
            return "wrong", []
        if view["construct"]:
            objects = entries.get("objects")
            if not isinstance(objects, (tuple, list)) or len(objects) != view["slots"]:
                return "incomplete", []
            if any(type(mask) is not int or not 0 <= mask < (1 << view.get("groups", 4)) for mask in objects):
                return "invalid", []
            if not all(holds(rule, objects) for rule in chain[:index]) or holds(chain[index], objects):
                return "wrong", []
        return "correct", []


def meta_puzzle(kind, seed, level, view, solution, **analysis):
    return MetaLogicPuzzle(kind, TITLES[kind], RULES[kind], Model({}, []), solution, {},
                           dict(view, kind="activity", mode=kind), seed, level,
                           analysis={"rules_verified": True, **analysis})


def legacy_rule_mutation(seed, level):
    rng = random.Random(seed)
    hard = level == "schwer"
    rows, cols = (6, 7) if hard else (5, 6)
    interior = range(1, rows * cols - 1)
    for _ in range(500):
        switches = tuple(rng.sample(interior, 3))
        available = [cell for cell in interior if cell not in switches]
        walls = tuple(sorted(rng.sample(available, len(available) // 2)))
        initial = (0, rng.randrange(4), 0) if hard else (0, 0, 0)
        view = dict(rows=rows, cols=cols, switches=switches, walls=walls, initial=initial, interaction=hard)
        path = mutation_path(view, mutation_start(view))
        if path is not None and (15 if hard else 9) <= len(path) <= 35:
            # Hard boards require interacting effects on the reference path.
            if hard:
                state = mutation_start(view)
                for command in path:
                    following = mutate(view, state, command)
                    if state[1] and (following[-1] ^ state[-1]) == 2:
                        break
                    state = following
                else:
                    continue
            return meta_puzzle("regelmutation", seed, level, view, {"commands": path}, shortest_path=len(path))
    raise ValueError("Kein erreichbares Mutationsfeld gefunden")


def rule_mutation(seed, level, *, meta_version=3):
    if meta_version == 1:
        return legacy_rule_mutation(seed, level)
    if meta_version == 3:
        return branched_rule_mutation(seed, level)
    rng = random.Random(seed)
    hard = level == "schwer"
    rows, cols = (6, 7) if hard else (5, 6)
    interior = range(1, rows * cols - 1)
    for _ in range(2000):
        switches = tuple(rng.sample(interior, 3))
        available = [cell for cell in interior if cell not in switches]
        walls = tuple(sorted(rng.sample(available, len(available) // 2)))
        view = dict(rows=rows, cols=cols, switches=switches, walls=walls,
                    initial=(0, 0, 0), interaction=hard, meta_version=2)
        start = mutation_start(view)
        path = mutation_path(view, start)
        if path is None or len(path) < (12 if hard else 8):
            continue
        if any(mutation_path(view, start, disabled_switch=index) is not None for index in range(3)):
            continue
        return make_mutation(seed, level, view, path)
    raise LogicalProofMissing("Kein erreichbares Feld mit drei notwendigen Mutationen gefunden")


def make_mutation(seed, level, view, path, **analysis):
    puzzle = meta_puzzle("regelmutation", seed, level, view, {"commands": path},
                         shortest_path=len(path), **analysis)
    jump_rule = (" Mit beiden Fähigkeiten darfst du auch diagonal springen." if view["interaction"] else
                 " Sprünge sind nur waagerecht oder senkrecht möglich.")
    puzzle.rules = MUTATION_RULES + jump_rule
    if view["meta_version"] == 3:
        puzzle.rules = (
            "Erreiche den Stern. Der Diagonalpfeil schaltet Diagonalzüge frei. Mit dem Sprungbogen kannst du über eine Wand springen. "
            "Beide Fähigkeiten bleiben aktiv. Der Wandschalter vertauscht Wand und Weg bei jedem Betreten. "
            "Schalter, Start und Stern bleiben begehbar." + jump_rule
        )
    return puzzle


@lru_cache(maxsize=1)
def mutation_layouts():
    return json.loads(Path(__file__).with_name("data").joinpath("regelmutation.json").read_text(encoding="utf-8"))


def mutation_layout(level, pattern, rng):
    hard = level == "schwer"
    rows, cols = (7, 8) if hard else (6, 7)
    mirror_rows, mirror_cols, transpose = (rng.randrange(2) for _ in range(3))

    def orient(index):
        row, col = divmod(index, cols)
        row = rows - 1 - row if mirror_rows else row
        col = cols - 1 - col if mirror_cols else col
        return col * rows + row if transpose else row * cols + col

    return dict(rows=cols if transpose else rows, cols=rows if transpose else cols,
                start=orient(0), goal=orient(len(pattern) - 1), interaction=hard, initial=(0, 0, 0),
                switches=tuple(orient(pattern.index(marker)) for marker in "DSW"),
                walls=tuple(sorted(orient(index) for index, tile in enumerate(pattern) if tile == "#")),
                meta_version=3)


def assess_mutation(view, require_repeat):
    start = mutation_start(view)
    path = mutation_path(view, start)
    hard = view["interaction"]
    if path is None or len(path) < (21 if hard else 17):
        return None
    if any(mutation_path(view, start, disabled_switch=index) is not None for index in range(3)):
        return None
    # The irreversible switch permits every route with zero or one swap.
    repeat = mutation_path({**view, "meta_version": 2}, start) is None
    if require_repeat and not repeat:
        return None
    cells, branches, area = mutation_route_profile(view, path)
    if cells < (21 if hard else 17) or branches < (3 if hard else 2) or area < (34 if hard else 26):
        return None
    return path, dict(route_cells=cells, route_branches=branches, route_zone_cells=area,
                      repeated_swap_required=repeat)


def branched_rule_mutation(seed, level):
    rng = random.Random(seed)
    layouts = mutation_layouts()[level]
    order = rng.sample(layouts, len(layouts))
    for pattern, require_repeat in order:
        base = mutation_layout(level, pattern, rng)
        fixed = {base["start"], base["goal"], *base["switches"]}
        editable = [index for index in range(base["rows"] * base["cols"]) if index not in fixed]
        walls = set(base["walls"])
        # Revalidate every variation with the same solver, including the base
        # layout if a local change removes a necessary branch.
        variants = [tuple(sorted(walls ^ set(rng.sample(editable, rng.randint(1, 3)))))
                    for _ in range(12)]
        for variant in (*variants, base["walls"]):
            view = dict(base, walls=variant)
            result = assess_mutation(view, require_repeat)
            if result is not None:
                path, analysis = result
                return make_mutation(seed, level, view, path, **analysis)
    raise LogicalProofMissing("Kein verzweigtes Feld mit drei notwendigen Mutationen gefunden")


def contradiction_repair(seed, level):
    rng = random.Random(seed)
    hard = level == "schwer"
    size = 4 if hard else 3
    minimum = size - 2
    if hard:
        order = rng.sample(range(size), size)
        pairs = [tuple(sorted((a, b))) for a, b in zip(order, order[1:] + order[:1], strict=True)]
    else:
        pairs = list(combinations(range(size), 2))
    rng.shuffle(pairs)
    coefficients = (*pairs, tuple(range(size)))
    signatures = equation_signatures(coefficients)
    for _ in range(160):
        values = tuple(rng.randint(1, 6) for _ in range(size))
        original = tuple(sum(values[index] for index in terms) for terms in coefficients)
        if len(signatures[original]) != 1:
            continue
        right = list(original)
        for index in rng.sample(range(len(right)), minimum):
            right[index] = rng.choice([n for n in range(2, 6 * len(coefficients[index]) + 1) if n != right[index]])
        right = tuple(right)
        if right in signatures or min(cost for cost, _ in repair_options(coefficients, right)) != minimum:
            continue
        if hard and not any(len(models) > 1 and distance(right, candidate) <= minimum
                            for candidate, models in signatures.items()):
            continue
        return meta_puzzle("widerspruchsmechanik", seed, level,
                           dict(coefficients=coefficients, right=right, minimum=minimum),
                           {"right": original}, minimum_repairs=minimum)
    raise ValueError("Kein minimales Reparaturrätsel gefunden")


def legacy_unreliable_solver(seed, level):
    rng = random.Random(seed)
    construct = level == "schwer"
    # Generate a consistent set of premises from a small example world. The
    # injected false inference must be refutable, even if it happens to be true in that world.
    statements = [(kind, a, b) for kind in CONTRARY for a, b in product(range(4), repeat=2) if a != b]
    for _ in range(150):
        world = rng.sample(range(1, 16), 3)
        premise_count = 3 if construct else 2
        premises = rng.sample([rule for rule in statements if holds(rule, world)], premise_count)
        if not any(rule[0] in ("some", "some_not") for rule in premises):
            continue
        chain = premises.copy()
        for _ in range(rng.randint(1, 3) if construct else rng.randint(0, 2)):
            options = [rule for rule in statements if rule not in chain and counterexample(chain, rule) is None]
            if not options:
                break
            chain.append(rng.choice(options))
        if construct and len(chain) == premise_count:
            continue
        options = [rule for rule in statements if rule not in chain and counterexample(chain, rule) is not None
                   and all(rule[1:] != prior[1:] or rule[0] != CONTRARY[prior[0]] for prior in chain)]
        if not options:
            continue
        chain.append(rng.choice(options))
        index, model = first_invalid(chain, premise_count)
        if construct and len(model) < 2:
            continue
        later = [rule for rule in statements if rule not in chain and counterexample(chain[:index], rule) is None]
        if later:
            chain.append(rng.choice(later))
        slots = max(3, len(model))
        return meta_puzzle("unzuverlaessiger-solver", seed, level,
                           dict(chain=tuple(chain), premises=premise_count, construct=construct, slots=slots),
                           {"index": index, "objects": model + (0,) * (slots - len(model))},
                           mathematically_unique=not construct)
    raise ValueError("Keine prüfbare Schlusskette gefunden")


def unreliable_solver(seed, level, *, meta_version=2):
    if meta_version == 1:
        return legacy_unreliable_solver(seed, level)
    rng = random.Random(seed)
    hard = level == "schwer"
    premise_count, choice_count = (5, 8) if hard else (4, 6)
    group_count = 5
    statements = [(kind, a, b) for kind in CONTRARY
                  for a, b in product(range(group_count), repeat=2)
                  if a != b and (kind in ("all", "some_not") or a < b)]
    for _ in range(300):
        world = rng.sample(range(1, 1 << group_count), 3)
        true_statements = [rule for rule in statements if holds(rule, world)]
        givens = rng.sample(true_statements, premise_count)
        if not any(rule[0] in ("some", "some_not") for rule in givens):
            continue
        if any(counterexample(givens[:i] + givens[i+1:], rule) is None for i, rule in enumerate(givens)):
            continue
        sound = [rule for rule in true_statements if rule not in givens and counterexample(givens, rule) is None]
        if len(sound) < choice_count - 1:
            continue
        used_groups = {group for _, a, b in givens for group in (a, b)}
        if len(used_groups) < group_count:
            continue
        rng.shuffle(sound)
        deductions = sound[:choice_count - 1]
        insert_at = rng.randrange(1, choice_count - 1)
        prefix = givens + deductions[:insert_at]
        candidates = [rule for rule in statements if rule not in prefix]
        rng.shuffle(candidates)
        for rule in candidates:
            model = counterexample(prefix, rule, compact=True)
            if model is None or hard and len(model) < 2:
                continue
            kind, a, b = rule
            if counterexample(prefix, (CONTRARY[kind], a, b)) is None:
                continue  # Avoid a statement the givens directly rule out.
            draws = deductions[:insert_at] + [rule] + deductions[insert_at:]
            chain = (*givens, *draws)
            slots = max(3, len(model))
            return meta_puzzle("unzuverlaessiger-solver", seed, level,
                               dict(chain=chain, premises=premise_count, construct=hard,
                                    slots=slots, groups=group_count, meta_version=2),
                               {"index": premise_count + insert_at, "objects": model + (0,) * (slots - len(model))},
                               mathematically_unique=not hard)
    raise LogicalProofMissing("Keine ausreichend lange Schlusskette mit plausiblem Fehlschluss gefunden")


GENERATORS = dict(zip(TITLES, (rule_mutation, contradiction_repair, unreliable_solver), strict=True))
