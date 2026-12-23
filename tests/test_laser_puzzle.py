from itertools import combinations, product
import unittest

from raetselkalender.catalog import generate, puzzle_levels
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint
from raetselkalender.laser_puzzle import SETTINGS, border, cell, effort, follow, next_step, ways


def beams_of(puzzle):
    return [(start, goal) for _, start, goal in puzzle.view["beams"]]


class BeamTests(unittest.TestCase):
    def test_mirrors_turn_a_beam(self):
        self.assertEqual(follow(3, {}, ("left", 1))[1], ("right", 1))
        self.assertEqual(follow(3, {"1,1": 1}, ("left", 1)), (["1,0", "1,1", "0,1"], ("top", 1)))
        self.assertEqual(follow(3, {"1,1": 2}, ("left", 1)), (["1,0", "1,1", "2,1"], ("bottom", 1)))
        # The same mirror also works from behind.
        self.assertEqual(follow(3, {"1,1": 1}, ("right", 1))[1], ("bottom", 1))

    def test_beams_pair_up_the_border(self):
        mirrors = {"0,1": 1, "2,2": 2, "3,0": 1, "1,3": 2}
        for end in border(4):
            goal = follow(4, mirrors, end)[1]
            self.assertNotEqual(goal, end)
            self.assertEqual(follow(4, mirrors, goal)[1], end)

    def test_ways_match_every_small_lab(self):
        keys = [cell(r, c) for r in range(3) for c in range(3)]
        found = {end: set() for end in border(3)}
        for values in product(range(3), repeat=9):
            if sum(map(bool, values)) > 2:
                continue
            mirrors = {key: value for key, value in zip(keys, values) if value}
            for end in found:
                path, goal = follow(3, mirrors, end)
                masks = [0, 0, 0]
                for key in path:
                    masks[mirrors.get(key, 0)] |= 1 << keys.index(key)
                found[end].add((goal, tuple(masks)))
        for end, reached in found.items():
            self.assertEqual({(goal, way) for goal in border(3) for way in ways(3, end, goal, 2)}, reached)


class LaserLabTests(unittest.TestCase):
    def test_seeds_repeat_and_follow_the_rules(self):
        self.assertEqual(puzzle_levels("laserlabor"), tuple(SETTINGS))
        for level, (size, count, need, _) in SETTINGS.items():
            for seed in range(4):
                with self.subTest(level=level, seed=seed):
                    puzzle = generate("laserlabor", seed, level)
                    again = generate("laserlabor", seed, level)
                    self.assertEqual((puzzle.view, puzzle.solution), (again.view, again.solution))
                    mirrors = {key: value for key, value in puzzle.solution.items() if value}
                    self.assertEqual((len(puzzle.solution), len(mirrors)), (size*size, count))
                    self.assertTrue(all(follow(size, mirrors, start)[1] == goal for start, goal in beams_of(puzzle)))
                    self.assertTrue(puzzle.analysis["unique"])
                    self.assertEqual(puzzle.check(puzzle.solution)[0], "correct")

    def test_small_labs_have_one_solution(self):
        for level, seeds in (("leicht", 6), ("mittel", 2)):
            for seed in range(seeds):
                puzzle = generate("laserlabor", seed, level)
                size, count = puzzle.view["size"], puzzle.view["count"]
                fits = [mirrors for keys in combinations(puzzle.solution, count) for values in product((1, 2), repeat=count)
                        for mirrors in [dict(zip(keys, values))]
                        if all(follow(size, mirrors, start)[1] == goal for start, goal in beams_of(puzzle))]
                self.assertEqual(fits, [{key: value for key, value in puzzle.solution.items() if value}])

    def test_levels_compare_more_beams(self):
        for level, (size, count, need, kept) in SETTINGS.items():
            for seed in range(4):
                beams = beams_of(generate("laserlabor", seed, level))
                self.assertEqual(effort(size, count, beams, need), need)
                self.assertIsNone(effort(size, count, beams, need-1))
                if kept:
                    self.assertEqual(len(beams), kept)
                else:
                    self.assertTrue(all(effort(size, count, [other for other in beams if other != ends], need) is None
                                        for ends in beams))

    def test_steps_only_name_mirrors_of_the_solution(self):
        for level, (size, count, need, _) in SETTINGS.items():
            for seed in range(4):
                puzzle = generate("laserlabor", seed, level)
                target = [sum(1 << i for i, value in enumerate(puzzle.solution.values()) if value == mirror) for mirror in range(3)]
                known = [0, 0, 0]
                while known[1:] != target[1:]:
                    step = next_step(size, count, beams_of(puzzle), known, need)
                    self.assertFalse(step.mirrors[0] & ~target[1] or step.mirrors[1] & ~target[2] or step.free & ~target[0])
                    known[1] |= step.mirrors[0]
                    known[2] |= step.mirrors[1]

    def test_checkpoint(self):
        puzzle = generate("laserlabor", 7, "schwer")
        state = {"0,0": 1}
        key, seed, level, options, progress = unpack_checkpoint(pack_checkpoint(puzzle, state, [], {"1,1": "x"}))
        self.assertEqual(progress[0], state)
        self.assertEqual(generate(key, seed, level, **options).view, puzzle.view)


if __name__ == "__main__":
    unittest.main()
