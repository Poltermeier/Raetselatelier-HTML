import unittest
from types import SimpleNamespace

from raetselkalender.assistance import (HINT_ORIENTATION, MODEL_HINTS, SPECIAL_HINTS, assistance_available,
                                      jump_distances, model_hint, sum_product_step, wrong_answers)
from raetselkalender.catalog import CATALOG, generate
from raetselkalender.classic_puzzles import ACTIVITIES as CLASSIC_MODES
from raetselkalender.planning import TITLES as PLAN_MODES
from raetselkalender.puzzle import Puzzle
from raetselkalender.solver import AllDifferent, Model


class AssistanceTests(unittest.TestCase):
    def test_review_only_counts_entered_editable_answers(self):
        puzzle = generate("mini-sudoku", 42, "mittel")
        wrong, correct = puzzle.editable[:2]
        given = next(iter(puzzle.givens))
        answers = {wrong: 0, correct: puzzle.solution[correct], given: 0}

        self.assertEqual(wrong_answers(puzzle, answers), {wrong: 0})

    def test_hint_targets_an_unanswered_field_without_changing_inputs(self):
        puzzle = generate("mini-sudoku", 42, "mittel")
        filled = puzzle.editable[0]
        answers = {filled: puzzle.solution[filled]}
        snapshot = answers.copy()

        step = model_hint(puzzle, answers)

        self.assertIn(step.key, puzzle.editable[1:])
        self.assertIn(step.key, step.scope)
        self.assertNotEqual(step.orientation, step.reasoning)
        self.assertNotIn("bleibt damit nur", step.reasoning)
        self.assertEqual(answers, snapshot)

    def test_catalog_only_offers_contextual_assistance(self):
        unaided = {"hearts", "kryptogramm", "schatzkisten-logik", "streichholzraetsel", "wortspur"}
        self.assertEqual({entry.id for entry in CATALOG} - MODEL_HINTS - SPECIAL_HINTS.keys(), unaided)
        self.assertEqual(SPECIAL_HINTS.keys() - HINT_ORIENTATION.keys(),
                         CLASSIC_MODES | PLAN_MODES.keys() | {"suchsel", "ermittlungsakte", "stromnetz", "netzwerktopologie", "aquarium",
                                          "battleships", "spiral-galaxien", "rotate-rings", "gleisbau", "hochhaeuser", "laserlabor", "klondike", "wortgeflecht"})
        for type_id, actions in {
                "windrose": (True, True), "bild-nonogramm": (True, False),
                "twiddle": (True, False), "spiegellabyrinth": (True, False), "rotate-rings": (True, False),
                "wortspur": (False, False), "symbol-duel": (False, False),
                "vier-gewinnt": (False, False), "schach": (False, False),
        }.items():
            with self.subTest(type_id=type_id):
                puzzle = SimpleNamespace(type_id=type_id, analysis={"logical_solvable": True, "unique": True})
                self.assertEqual(assistance_available(puzzle), actions)
        puzzle = SimpleNamespace(type_id="mini-sudoku", analysis={})
        self.assertEqual(assistance_available(puzzle), (False, False))

    def test_windrose_hint_names_the_equation_that_reduces_the_target(self):
        for seed in (0, 8, 42, 77):
            with self.subTest(seed=seed):
                puzzle = generate("windrose", seed, "mittel")
                step = model_hint(puzzle, {})
                key, text = step.key, step.reasoning
                equation = text.split("„")[1].split("“")[0]
                self.assertIn(equation, puzzle.view["equations"])
                i = puzzle.view["constraint_equations"].index(equation) + 1
                rule = puzzle.model.constraints[i]
                used = set(puzzle.givens.values())
                domains = {k: {puzzle.givens[k]} if k in puzzle.givens else puzzle.model.domains[k] - used
                           for k in rule.keys}
                before = domains[key].copy()
                self.assertIn(key, domains)
                rule.reduce(domains)
                self.assertLess(domains[key], before)
                self.assertIn(puzzle.solution[key], domains[key])
                if seed == 8:
                    self.assertIn("Welche Zahl kommt in beiden Listen vor?", text)

    def test_multiple_solutions_use_rules_without_marking_different_answers(self):
        keys = ("0,0", "0,1")
        puzzle = Puzzle("mini-sudoku", "", "", Model({key: {1, 2} for key in keys}, [AllDifferent(keys)]),
                        dict(zip(keys, (1, 2))), {}, {"kind": "grid"}, 0, "mittel")
        alternative = dict(zip(keys, (2, 1)))
        self.assertEqual(puzzle.check(alternative), ("correct", []))
        self.assertEqual(puzzle.check(dict.fromkeys(keys, 1)), ("wrong", []))
        self.assertEqual(puzzle.check({keys[0]: 2}), ("incomplete", []))
        self.assertFalse(assistance_available(puzzle)[1])
        self.assertEqual(wrong_answers(puzzle, alternative), {})

    def test_sum_product_works_before_a_row_or_column_is_complete(self):
        puzzle = generate("summe-produkt", 42, "mittel")
        key, text = sum_product_step(puzzle, {})
        r, c = map(int, key.split(","))
        self.assertIn(key, puzzle.editable)
        self.assertIn(f"P ÷ {puzzle.givens[f'{1-r},{c}']}", text)

    def test_jump_distance_can_identify_a_legal_but_longer_route(self):
        puzzle = generate("jump-puzzle", 42, "mittel")
        view = puzzle.view
        distances = jump_distances(puzzle)
        first = puzzle.solution[puzzle.editable[0]]
        other = next(target for target in puzzle.targets(view["start"]) if target != first)

        self.assertEqual(distances[view["goal"]], 0)
        self.assertEqual(distances[view["start"]], view["par"])
        self.assertEqual(1 + distances[first], view["par"])
        self.assertGreater(1 + distances.get(other, float("inf")), view["par"])
