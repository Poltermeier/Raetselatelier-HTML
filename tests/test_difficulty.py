import time
import unittest

from raetselkalender.catalog import generate
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint
from raetselkalender.difficulty import CLASSIC_LEVELS, KROPKI_GIVENS, grade, measure_difficulty
from raetselkalender.puzzle import Puzzle
from raetselkalender.solver import AllDifferent, Model, Propagation, Table


class DifficultyTests(unittest.TestCase):
    def test_four_levels_use_proven_rule_requirements_at_the_same_size(self):
        for level in CLASSIC_LEVELS:
            with self.subTest(level=level):
                puzzle = generate("formen-sudoku", 729, level)
                detected, waves, technique = grade(
                    Propagation(puzzle.model), puzzle.model.domains,
                    puzzle.givens, time.monotonic() + 2,
                )
                self.assertEqual(puzzle.view["size"], 9)
                self.assertEqual(detected, level)
                self.assertEqual(puzzle.analysis["difficulty_rule_waves"], waves)
                self.assertEqual(puzzle.analysis["difficulty_technique"], technique)
                self.assertTrue(puzzle.analysis["unique"])
                self.assertTrue(puzzle.analysis["logical_solvable"])

    def test_classic_sudoku_levels_and_boxes(self):
        for level in CLASSIC_LEVELS:
            with self.subTest(level=level):
                puzzle = generate("sudoku", 42, level)
                self.assertEqual(puzzle.view["size"], 9)
                self.assertTrue(puzzle.view["blocks"])
                self.assertTrue(puzzle.analysis["unique"])
                self.assertTrue(puzzle.analysis["logical_solvable"])
                self.assertEqual(grade(Propagation(puzzle.model), puzzle.model.domains,
                                       puzzle.givens, time.monotonic() + 2)[0], level)
                for row in range(0, 9, 3):
                    for col in range(0, 9, 3):
                        box = {puzzle.solution[f"{row+i},{col+j}"] for i in range(3) for j in range(3)}
                        self.assertEqual(box, set(range(1, 10)))

    def test_kropki_digits_decrease_evenly_and_keep_the_level(self):
        for level, (low, high) in KROPKI_GIVENS.items():
            for seed in (0, 42, 101):
                with self.subTest(level=level, seed=seed):
                    puzzle = generate("kropki-sudoku", seed, level)
                    self.assertTrue(low <= len(puzzle.givens) <= high, len(puzzle.givens))
                    detected, waves, _ = grade(Propagation(puzzle.model), puzzle.model.domains,
                                               puzzle.givens, time.monotonic() + 5)
                    self.assertEqual((detected, waves), (level, puzzle.analysis["difficulty_rule_waves"]))
                    self.assertTrue(puzzle.analysis["unique"])
                    self.assertTrue(all(puzzle.solution[key] == value for key, value in puzzle.givens.items()))
        steps = [low for low, _ in KROPKI_GIVENS.values()]
        self.assertEqual([a-b for a, b in zip(steps, steps[1:])], [7, 8, 7])

    def test_saved_kropki_puzzles_keep_their_digits(self):
        legacy = generate("kropki-sudoku", 42, "mittel", sudoku_version=2)
        kind, seed, level, options, _ = unpack_checkpoint(pack_checkpoint(legacy, {}, [], {}))
        restored = generate(kind, seed, level, **options)
        self.assertEqual(restored.givens, legacy.givens)
        self.assertLess(len(restored.givens), 10)
        current = generate(kind, seed, level)
        kind, seed, level, options, _ = unpack_checkpoint(pack_checkpoint(current, {}, [], {}))
        self.assertEqual(generate(kind, seed, level, **options).givens, current.givens)

    def test_metrics_use_local_steps_for_grids_and_circuits(self):
        for kind, seed in (("formen-sudoku", 729), ("logikschaltungen", 42)):
            with self.subTest(kind=kind):
                puzzle = generate(kind, seed, "mittel")
                metrics = puzzle.analysis["difficulty_metrics"]
                available = metrics["forced_moves_available"]
                self.assertTrue(metrics["complete"])
                self.assertTrue(all(count > 0 for count in available))
                self.assertLessEqual(metrics["deduction_depth"], len(available))
                self.assertLessEqual(metrics["proof_length"], sum(available))
                self.assertGreaterEqual(metrics["proof_length"], metrics["deduction_depth"])
                self.assertGreater(metrics["information_density"], 0)

    def test_circuit_versions_preserve_old_checkpoints_and_reduce_depth(self):
        for level, old_depth, new_depth in (("mittel", 3, 2), ("schwer", 4, 3)):
            with self.subTest(level=level):
                legacy = generate("logikschaltungen", 42, level, circuit_version=1)
                payload = pack_checkpoint(legacy, {}, [], {}).replace('{"circuit_version": 1}', '{}')
                kind, seed, restored_level, options, _ = unpack_checkpoint(payload)
                restored = generate(kind, seed, restored_level, **options)
                self.assertEqual(restored.view, legacy.view)
                self.assertEqual(restored.view["layers"], old_depth)
                current = generate(kind, seed, level)
                self.assertEqual(current.view["layers"], new_depth)
                self.assertTrue(current.analysis["didactic_logical"])
                self.assertEqual(current.check({key: current.solution[key] for key in current.editable})[0], "correct")

    def test_available_moves_count_distinct_fields_before_applying_a_round(self):
        inequality = AllDifferent(("a", "b"))
        copy_value = Table(("b", "c"), ((0, 0), (1, 1)))
        model = Model({key: {0, 1} for key in "abcd"},
                      [inequality, copy_value, inequality, AllDifferent(("a", "d"))])
        puzzle = Puzzle("example", "Example", "", model,
                        {"a": 0, "b": 1, "c": 1, "d": 1}, {"a": 0}, {}, 0, "mittel")
        metrics = measure_difficulty(puzzle, deadline=time.monotonic() + 2)
        self.assertEqual(metrics["forced_moves_available"], [2, 1])
        self.assertEqual(metrics["deduction_depth"], 2)
        self.assertEqual(metrics["bottleneck_count"], 1)
        self.assertEqual(metrics["proof_length"], 3)
        self.assertEqual(metrics["hardest_technique"], "local_constraint")
