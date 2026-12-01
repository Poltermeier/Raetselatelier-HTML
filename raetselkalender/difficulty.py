"""Grade levels by the least powerful rule set that proves the puzzle."""
import random
import time

from .puzzle import LogicalProofMissing
from .solver import Propagation, SearchLimit

CLASSIC_LEVELS = ("leicht", "mittel", "schwer", "experte")
STANDARD_LEVELS = CLASSIC_LEVELS[1:3]
LEVEL_DESCRIPTIONS = dict(zip(CLASSIC_LEVELS, (
    "Regeln kennenlernen und direkte Schlüsse ziehen",
    "Mehrere Hinweise kombinieren",
    "Über mehrere Schritte hinweg Schlüsse ziehen",
    "Besondere Techniken oder lange Schlussketten nutzen",
)))
# These boards can display extra fixed digits without changing the underlying rules.
GRADED_TYPES = frozenset({
    "bienensudoku", "binaersystem", "fensterkreuz-sudoku", "formen-sudoku",
    "hidato", "killer-sudoku", "kropki-sudoku", "perlenschnursudoku", "rinjin-sudoku",
    "ripple-effect", "strassen", "suguru", "tatami", "tuer-an-tuer-sudoku",
})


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


def tune_difficulty(puzzle, target, *, deadline):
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
    except SearchLimit as exc:
        raise LogicalProofMissing("Zeitlimit bei der Schwierigkeitseinstufung erreicht.") from exc

    if tuned != original:
        puzzle.givens = tuned
        puzzle.certify()
    puzzle.difficulty = target
    puzzle.analysis.update(difficulty_note="Einstufung anhand der Regelanwendungen im nachgewiesenen Lösungsweg.",
                           difficulty_technique=method, difficulty_rule_waves=rounds)
    return puzzle
