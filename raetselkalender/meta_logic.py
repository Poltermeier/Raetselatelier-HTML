"""Exact validators for rule changes, equation repairs and invalid deductions."""
from collections import defaultdict, deque
from functools import lru_cache
from itertools import combinations, product
import random

from .puzzle import Puzzle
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
DIRECTIONS = ((-1, 0), (0, 1), (1, 0), (0, -1))
CONTRARY = {"all": "some_not", "some_not": "all", "none": "some", "some": "none"}


def mutation_start(view):
    return 0, *view["initial"], 0


def mutation_won(view, state):
    return state[0] == view["rows"] * view["cols"] - 1 and state[-1] == 7


def actual_direction(state, command):
    _, swapped, rotation, _, _ = state
    return ((3 - command if swapped else command) + rotation) % 4


def mutate(view, state, command):
    cell, swapped, rotation, inverted, used = state
    dr, dc = DIRECTIONS[actual_direction(state, command)]
    row, col = divmod(cell, view["cols"])
    row, col = row + dr, col + dc
    if not (0 <= row < view["rows"] and 0 <= col < view["cols"]):
        return None
    target = row * view["cols"] + col
    special = target in view["switches"] or target in (0, view["rows"] * view["cols"] - 1)
    if not special and ((target in view["walls"]) != bool(inverted)):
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


def mutation_path(view, start):
    queue = deque([(start, ())])
    visited = {start}
    while queue:
        state, path = queue.popleft()
        if mutation_won(view, state):
            return path
        for command in range(4):
            following = mutate(view, state, command)
            if following is not None and following not in visited:
                visited.add(following)
                queue.append((following, path + (command,)))
    return None


def replay_mutation(view, commands):
    state = mutation_start(view)
    for command in commands:
        if type(command) is not int or command not in range(4):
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


def counterexample(statements, conclusion):
    kind, a, b = conclusion
    constraints = [*statements, (CONTRARY[kind], a, b)]
    universe = [mask for mask in range(16)
                if all(not condition(rule, mask) for rule in constraints if rule[0] in ("all", "none"))]
    witnesses = []
    for rule in constraints:
        if rule[0] in ("some", "some_not"):
            witness = next((mask for mask in universe if condition(rule, mask)), None)
            if witness is None:
                return None
            if witness not in witnesses:
                witnesses.append(witness)
    return tuple(witnesses) or ((universe[0],) if universe else None)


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
            if any(type(mask) is not int or not 0 <= mask < 16 for mask in objects):
                return "invalid", []
            if not all(holds(rule, objects) for rule in chain[:index]) or holds(chain[index], objects):
                return "wrong", []
        return "correct", []


def meta_puzzle(kind, seed, level, view, solution, **analysis):
    return MetaLogicPuzzle(kind, TITLES[kind], RULES[kind], Model({}, []), solution, {},
                           dict(view, kind="activity", mode=kind), seed, level,
                           analysis={"rules_verified": True, **analysis})


def rule_mutation(seed, level):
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


def unreliable_solver(seed, level):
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


GENERATORS = dict(zip(TITLES, (rule_mutation, contradiction_repair, unreliable_solver), strict=True))
