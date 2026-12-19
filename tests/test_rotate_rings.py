import itertools
import json
import unittest

from raetselkalender.catalog import generate
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint
from raetselkalender.rotate_rings import acyclic, apply_turns, determinant, inverse_mod, required_turns


class RotateRingsTests(unittest.TestCase):
    def test_every_seed_has_unique_net_turns_and_distinct_levels(self):
        for level, rings, slots in (("mittel", 3, 8), ("schwer", 4, 12)):
            for seed in range(120):
                with self.subTest(level=level, seed=seed):
                    p = generate("rotate-rings", seed, level)
                    view = p.view
                    self.assertEqual((view["rings"], view["slots"]), (rings, slots))
                    self.assertTrue(all(view["initial"]))
                    from math import gcd
                    self.assertEqual(gcd(determinant(view["matrix"]), slots), 1)
                    self.assertEqual(acyclic(rings, view["links"]), level == "mittel")
                    self.assertEqual(p.check(p.solution), ("correct", []))
                    self.assertEqual(view["minimum"], sum(map(abs, p.solution.values())))
                    self.assertGreaterEqual(view["minimum"], 7 if level == "mittel" else 16)

    def test_unique_solution_by_exhaustive_search(self):
        for level in ("mittel", "schwer"):
            p = generate("rotate-rings", 42, level)
            view = p.view
            solutions = [turns for turns in itertools.product(range(view["slots"]), repeat=view["rings"])
                         if not any(apply_turns(view["initial"], view["matrix"], turns, view["slots"]))]
            self.assertEqual(len(solutions), 1)
            self.assertEqual([t % view["slots"] for t in p.solution.values()], list(solutions[0]))

    def test_alternative_orders_and_detours_are_accepted(self):
        p = generate("rotate-rings", 7, "schwer")
        slots = p.view["slots"]
        # A full extra revolution of a ring returns every gap to the same place.
        detour = {key: value + (slots if key == "0" else 0) for key, value in p.solution.items()}
        self.assertEqual(p.check(detour), ("correct", []))
        near_miss = {key: value + (1 if key == "1" else 0) for key, value in p.solution.items()}
        self.assertEqual(p.check(near_miss), ("wrong", []))
        self.assertEqual(p.check({"0": 1}), ("incomplete", []))
        self.assertEqual(p.check({**p.solution, "0": "1"}), ("invalid", []))

    def test_required_turns_follow_the_current_position(self):
        p = generate("rotate-rings", 3, "mittel")
        view = p.view
        board = view["initial"]
        for ring, steps in p.solution.items():
            turns = [0]*view["rings"]
            turns[int(ring)] = steps
            board = apply_turns(board, view["matrix"], turns, view["slots"])
            remaining = required_turns(board, view["inverse"], view["slots"])
            self.assertEqual(remaining[:int(ring)+1], (0,)*(int(ring)+1))
        self.assertFalse(any(board))

    def test_inverse_matrix(self):
        matrix = [[1, 0, 1], [1, 1, 0], [0, -1, 2]]
        inverse = inverse_mod(matrix, 8)
        product = [[sum(a*b for a, b in zip(row, col)) % 8 for col in zip(*inverse)] for row in matrix]
        self.assertEqual(product, [[1, 0, 0], [0, 1, 0], [0, 0, 1]])
        self.assertIsNone(inverse_mod([[1, 1], [1, 1]], 8))

    def test_seed_reproducibility_and_checkpoint(self):
        for level in ("mittel", "schwer"):
            first, second = generate("rotate-rings", 99, level), generate("rotate-rings", 99, level)
            self.assertEqual((first.view, first.solution), (second.view, second.solution))
            state = {"activity": {"board": [1, 2, 3], "moves": [[0, 1]]}}
            key, seed, saved_level, options, progress = unpack_checkpoint(pack_checkpoint(first, state, [], {}))
            self.assertEqual((key, seed, saved_level, options), ("rotate-rings", 99, level, {}))
            self.assertEqual(json.loads(json.dumps(progress[0])), state)


if __name__ == "__main__":
    unittest.main()
