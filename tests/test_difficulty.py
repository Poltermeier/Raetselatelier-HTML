import time
import unittest

from raetselkalender.catalog import generate
from raetselkalender.difficulty import CLASSIC_LEVELS, grade
from raetselkalender.solver import Propagation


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
