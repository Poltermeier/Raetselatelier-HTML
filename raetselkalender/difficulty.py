"""Grade levels by the least powerful rule set that proves the puzzle."""
import random
import time

from .puzzle import LogicalProofMissing
from .solver import AllDifferent, Propagation, SearchLimit

CLASSIC_LEVELS = ("leicht", "mittel", "schwer", "experte")
STANDARD_LEVELS = CLASSIC_LEVELS[1:3]
THREE_LEVELS = CLASSIC_LEVELS[:3]
LEVEL_DESCRIPTIONS = dict(zip(CLASSIC_LEVELS, (
    "Regeln kennenlernen und direkte Schlüsse ziehen",
    "Mehrere Hinweise kombinieren",
    "Über mehrere Schritte hinweg Schlüsse ziehen",
    "Besondere Techniken oder lange Schlussketten nutzen",
)))
# These boards can display extra fixed digits without changing the underlying rules.
GRADED_TYPES = frozenset({
    "bienensudoku", "binaersystem", "fensterkreuz-sudoku", "sudoku", "formen-sudoku",
    "hidato", "killer-sudoku", "kropki-sudoku", "perlenschnursudoku", "rinjin-sudoku",
    "ripple-effect", "strassen", "suguru", "tatami", "tuer-an-tuer-sudoku",
})


# Fewest and most digits per level. Dots and cage sums reveal so much that the length of the
# proof alone leaves almost no digits from Mittel on. Schwer still needs at least six rounds.
GIVENS_PER_LEVEL = {
    "kropki-sudoku": {"leicht": (22, 28), "mittel": (15, 18), "schwer": (7, 9), "experte": (0, 3)},
    "killer-sudoku": {"leicht": (18, 24), "mittel": (12, 14), "schwer": (6, 8), "experte": (0, 3)},
}


def grade(prop, domains, givens, deadline):
    def waves(hidden, pairs):
        candidates = {key: {givens[key]} if key in givens else values.copy()
                      for key, values in domains.items()}
        count = prop.run(candidates, deadline, techniques=(hidden, pairs))
        return count if all(len(values) == 1 for values in candidates.values()) else None

    simple = waves(False, False)
    if simple is not None and simple <= 2:
        return "leicht", simple, "direct"
    standard = waves(True, False)
    if standard is None:
        advanced = waves(True, True)
        return ("experte", advanced, "hall_pairs") if advanced is not None else (None, None, None)
    if standard <= 5:
        return "mittel", standard, "combination"
    if standard <= 8:
        return "schwer", standard, "chain"
    return "experte", standard, "long_chain"


def fixed_givens(puzzle):
    if puzzle.type_id == "bienensudoku":
        return set(puzzle.view["outer"])
    if puzzle.type_id == "strassen":
        return set(puzzle.view["black_cells"])
    if puzzle.type_id == "hidato":
        return {key for key, value in puzzle.givens.items() if value in (1, len(puzzle.solution))}
    return set()


def fit_givens(puzzle, prop, givens, target, bounds, deadline):
    """Add or remove digits until their number fits, while the proof keeps the target level."""
    low, high = bounds
    adding = len(givens) < low
    keys = [key for key in puzzle.solution if (key in givens) != adding]
    random.Random(f"givens:{puzzle.seed}:{target}").shuffle(keys)
    for key in keys:
        if low <= len(givens) <= high:
            break
        trial = givens.copy()
        if adding:
            trial[key] = puzzle.solution[key]
        else:
            trial.pop(key)
        if grade(prop, puzzle.model.domains, trial, deadline)[0] == target:
            givens = trial
    if not low <= len(givens) <= high:
        raise LogicalProofMissing("Die gewünschte Zahl der Vorgaben wurde nicht erreicht.")
    return givens


def tune_difficulty(puzzle, target, *, deadline, bounds=None, bounds_deadline=None):
    """Adjust fixed digits on one rule set and keep only a matching certified result."""
    prop = Propagation(puzzle.model)
    domains = puzzle.model.domains
    original = puzzle.givens
    maximum = len(domains)-max(3, len(domains)//6)
    target_index = CLASSIC_LEVELS.index(target)
    try:
        current, rounds, method = grade(prop, domains, original, deadline)
        if current == target:
            tuned = original
        else:
            adding = CLASSIC_LEVELS.index(current) > target_index
            protected = fixed_givens(puzzle)
            keys = puzzle.editable if adding else [key for key in original if key not in protected]
            randomizer = random.Random(f"proof difficulty:{puzzle.seed}:{target}")
            for _ in range(3):
                tuned = original.copy()
                randomizer.shuffle(keys)
                for key in keys:
                    if adding and len(tuned) >= maximum:
                        break
                    trial = tuned.copy()
                    if adding:
                        trial[key] = puzzle.solution[key]
                    else:
                        trial.pop(key)
                    current, rounds, method = grade(prop, domains, trial, deadline)
                    if current is None or adding and CLASSIC_LEVELS.index(current) < target_index:
                        continue
                    tuned = trial
                    if current == target:
                        break
                if current == target:
                    break
            else:
                raise LogicalProofMissing("Die gewünschte Schwierigkeit wurde nicht nachgewiesen.")
        if bounds is not None:
            limit = bounds_deadline or deadline
            tuned = fit_givens(puzzle, prop, tuned, target, bounds, limit)
            _, rounds, method = grade(prop, domains, tuned, limit)
    except SearchLimit as exc:
        raise LogicalProofMissing("Zeitlimit bei der Schwierigkeitseinstufung erreicht.") from exc

    if tuned != original:
        puzzle.givens = tuned
        puzzle.certify()
    puzzle.difficulty = target
    puzzle.analysis.update(difficulty_note="Einstufung anhand der Regelanwendungen im nachgewiesenen Lösungsweg.",
                           difficulty_technique=method, difficulty_rule_waves=rounds)
    return puzzle


def measure_difficulty(puzzle, *, deadline):
    """Measure a batched deduction path with each round evaluated from one snapshot."""
    model = puzzle.model
    domains = {key: {puzzle.givens[key]} if key in puzzle.givens else values.copy()
               for key, values in model.domains.items()}
    techniques = ("peer_elimination", "hidden_single", "hall_pairs")
    difficulty_order = {name: index for index, name in enumerate(
        (*techniques[:2], "local_constraint", techniques[2]))}
    hardest = None
    depths = dict.fromkeys(domains, 0)
    length = bottlenecks = 0
    availability = []
    while any(len(values) > 1 for values in domains.values()):
        moves = {}
        for rule in model.constraints:
            if time.monotonic() > deadline:
                raise SearchLimit("Zeitlimit bei der Erfassung der Schwierigkeitsmetriken")
            rule_depth = 1 + max((depths[key] for key in rule.keys), default=0)
            if isinstance(rule, AllDifferent):
                passes = zip(techniques, ((False, False), (True, False), (True, True)))
            else:
                passes = [("local_constraint", None)]
            for technique, flags in passes:
                trial = {key: domains[key].copy() for key in rule.keys}
                if flags is None:
                    rule.reduce(trial)
                else:
                    hidden, pairs = flags
                    rule.reduce_with_techniques(trial, hidden=hidden, pairs=pairs)
                rank = difficulty_order[technique]
                for key in trial:
                    for value in domains[key] - trial[key]:
                        removed = moves.setdefault(key, {})
                        candidate = (rank, rule_depth)
                        removed[value] = min(removed.get(value, candidate), candidate)
        availability.append(len(moves))
        if not moves:
            break
        # Exhaust the current weakest technique before accepting a stronger one.
        rank = min(strength for removed in moves.values() for strength, _ in removed.values())
        hardest = rank if hardest is None else max(hardest, rank)
        bottlenecks += int(len(moves) == 1 and rank > 0)
        for key, removed in moves.items():
            applicable = {value: depth for value, (strength, depth) in removed.items() if strength == rank}
            if applicable:
                domains[key].difference_update(applicable)
                depths[key] = max(depths[key], max(applicable.values()))
                length += 1

    # Circuit givens are measurements on gates rather than prefilled inputs.
    editable = sum(key not in puzzle.givens and len(values) > 1 for key, values in model.domains.items())
    return {
        "hardest_technique": None if hardest is None else tuple(difficulty_order)[hardest],
        "deduction_depth": max(depths.values(), default=0),
        "forced_moves_available": availability,
        "bottleneck_count": bottlenecks,
        "proof_length": length,
        "information_density": len(puzzle.givens) / editable if editable else None,
        "complete": all(len(values) == 1 for values in domains.values()),
    }
