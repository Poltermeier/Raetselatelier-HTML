from fractions import Fraction
import unittest

from raetselkalender.catalog import generate, puzzle_levels
from raetselkalender.difficulty import CLASSIC_LEVELS
from raetselkalender.discovery_puzzles import TITLES, make_puzzle, normalize, pattern_at, reconstruct, variants


class DiscoveryPuzzleTests(unittest.TestCase):
    def test_seeded_examples_validate_on_every_level(self):
        for kind in TITLES:
            self.assertEqual(puzzle_levels(kind), CLASSIC_LEVELS)
            for level in CLASSIC_LEVELS:
                for seed in range(8):
                    with self.subTest(kind=kind, level=level, seed=seed):
                        puzzle = generate(kind, seed, level)
                        self.assertEqual(puzzle.check(puzzle.solution), ("correct", []))
                        self.assertEqual(puzzle.check({})[0], "incomplete")

    def test_pattern_uses_rotations_and_rejects_reflections(self):
        pattern = ((0, 0, 1, True), (1, 0, 2, False), (1, 1, 3, False))
        rotated = variants(pattern)[1]
        mirrored = normalize([(r, -c, color, anchor) for r, c, color, anchor in pattern])
        for shape, expected in ((rotated, True), (mirrored, False)):
            board = [0]*16
            for r, c, color, anchor in shape:
                board[(r+1)*4+c+1] = color
                if anchor:
                    index = (r+1)*4+c+1
            self.assertEqual(any(pattern_at(board, 4, turn, index) for turn in variants(pattern)), expected)

    def test_reconstruction_accepts_a_different_subset_that_fits(self):
        target = ((0, 0), (0, 1), (0, 2), (0, 3))
        options = {
            "0": ((0, 0),), "1": ((0, 0), (0, 1), (0, 2)),
            "2": ((0, 0), (1, 0)), "3": ((0, 0), (0, 1)),
            "4": ((0, 0), (1, 0), (1, 1)),
        }
        puzzle = make_puzzle("rekonstruktion", 1, "leicht", dict(target=target, options=options, required=2),
                             {"0": 1, "1": 1})
        self.assertEqual(puzzle.check({"2": 1, "3": 1}), ("correct", []))
        self.assertEqual(puzzle.check({"0": 1, "4": 1}), ("wrong", []))
        self.assertIsNone(reconstruct(((0, 0), (1, 0), (1, 1), (2, 1)),
                                      (((0, 1), (1, 0), (1, 1), (2, 0)),)))

    def test_map_rejects_too_many_colors_but_accepts_valid_color_permutations(self):
        puzzle = generate("farbenkarte", 42, "mittel")
        alternate = {key: (color+1) % 4 for key, color in puzzle.solution.items()}
        self.assertNotEqual(alternate, puzzle.solution)
        self.assertEqual(puzzle.check(alternate), ("correct", []))

        puzzle = make_puzzle("farbenkarte", 1, "leicht", dict(regions=[None]*3,
                             edges=[("0", "1"), ("1", "2")], minimum=2), {"0": 0, "1": 1, "2": 0})
        self.assertEqual(puzzle.check({"0": 1, "1": 2, "2": 3}), ("wrong", []))
        self.assertEqual(puzzle.check({"0": 1, "1": 1, "2": 0}), ("wrong", []))

    def test_maze_accepts_another_route_but_checks_adjacency_and_divisibility(self):
        view = dict(rows=3, cols=2, board=[4, 8, 6, 9, 20, 10], cycle=[2, 3, 5])
        puzzle = make_puzzle("zahlenlabyrinth", 1, "leicht", view, {"0": 0, "1": 2, "2": 4})
        self.assertEqual(puzzle.check({"0": 1, "1": 3, "2": 5}), ("correct", []))
        self.assertEqual(puzzle.check({"0": 1, "1": 2, "2": 4}), ("wrong", []))
        self.assertEqual(puzzle.check({"0": 3, "1": 1, "2": 5}), ("wrong", []))
        self.assertEqual(puzzle.check({"0": 0, "1": 1, "2": 3}), ("wrong", []))

    def test_each_sequence_level_has_both_task_formats(self):
        for level in CLASSIC_LEVELS:
            tasks = [generate("zahlenfolge", seed, level) for seed in range(16)]
            self.assertEqual({p.view["intruder"] for p in tasks}, {False, True})
            for puzzle in tasks:
                view = puzzle.view
                if view["intruder"]:
                    self.assertEqual(view["index"], puzzle.solution["answer"])
                    self.assertEqual(view["terms"].count(view["terms"][view["index"]]), 1)
                else:
                    self.assertIsNone(view["terms"][view["index"]])
                    self.assertEqual(view["correct"], puzzle.solution["answer"])

    def test_expert_sequences_include_complex_numbers(self):
        samples = [generate("zahlenfolge", seed, "experte") for seed in range(16)]
        complex_puzzles = [p for p in samples if p.view["complex_terms"]]
        self.assertTrue(complex_puzzles)
        for puzzle in complex_puzzles:
            self.assertTrue(puzzle.view["intruder"])
            self.assertTrue(all(term.endswith("i") for term in puzzle.view["terms"]))
            self.assertEqual(puzzle.check(puzzle.solution)[0], "correct")

    def test_bets_have_positive_or_negative_exact_expected_value(self):
        for level in CLASSIC_LEVELS:
            decisions = set()
            for seed in range(24):
                puzzle = generate("wettlogik", seed, level)
                view = puzzle.view
                chance = Fraction(view["wins"], view["total"])
                expected_value = chance*view["profit"]-(1-chance)*view["stake"]
                self.assertNotEqual(expected_value, 0)
                self.assertEqual(Fraction(*view["expectation"]), expected_value)
                decision = puzzle.solution["answer"]
                decisions.add(decision)
                self.assertEqual(decision, int(expected_value > 0))
                self.assertEqual(puzzle.check({"answer": 1-decision}), ("wrong", []))
            self.assertEqual(decisions, {0, 1})


if __name__ == "__main__":
    unittest.main()
