from itertools import permutations
import unittest

from raetselkalender.catalog import generate, puzzle_levels
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint
from raetselkalender.skyscrapers import SETTINGS, SIDES, next_step, solvable, street, visible


def clues(puzzle):
    return {(side, i): count for side in SIDES for i, count in enumerate(puzzle.view["skyline"][side]) if count}


def fits(puzzle, grid):
    """The published rules, without the solver."""
    size = puzzle.view["size"]
    lines = [[grid[r][c] for c in range(size)] for r in range(size)] + [[grid[r][c] for r in range(size)] for c in range(size)]
    if any(sorted(line) != list(range(1, size+1)) for line in lines):
        return False
    for (side, i), count in clues(puzzle).items():
        line = lines[i] if side in ("left", "right") else lines[size+i]
        if visible(line[::-1] if side in ("right", "bottom") else line) != count:
            return False
    return True


class SkyscraperTests(unittest.TestCase):
    def test_visible_houses(self):
        self.assertEqual([visible(line) for line in ((1, 2, 3), (3, 1, 2), (2, 1, 4, 3), (1, 3, 2, 4))], [3, 1, 2, 3])
        self.assertEqual(street(4, "right", 1), ("1,3", "1,2", "1,1", "1,0"))
        self.assertEqual(street(4, "bottom", 2), ("3,2", "2,2", "1,2", "0,2"))

    def test_seeds_repeat_and_follow_the_rules(self):
        self.assertEqual(puzzle_levels("hochhaeuser"), tuple(SETTINGS))
        for level, (size, kept) in SETTINGS.items():
            for seed in range(4):
                with self.subTest(level=level, seed=seed):
                    puzzle = generate("hochhaeuser", seed, level)
                    again = generate("hochhaeuser", seed, level)
                    self.assertEqual((puzzle.view, puzzle.solution), (again.view, again.solution))
                    self.assertTrue(puzzle.analysis["unique"] and puzzle.analysis["logical_solvable"])
                    self.assertFalse(puzzle.givens)
                    grid = [[puzzle.solution[f"{r},{c}"] for c in range(size)] for r in range(size)]
                    self.assertTrue(fits(puzzle, grid))
                    if kept:
                        self.assertEqual(len(clues(puzzle)), kept)

    def test_small_grids_have_one_solution(self):
        rows = list(permutations(range(1, 5)))
        squares = [grid for grid in ((a, b, c, d) for a in rows for b in rows if all(x != y for x, y in zip(a, b))
                                     for c in rows if all(len({x, y, z}) == 3 for x, y, z in zip(a, b, c))
                                     for d in [tuple(10-x-y-z for x, y, z in zip(a, b, c))])]
        self.assertEqual(len(squares), 576)
        for seed in range(12):
            puzzle = generate("hochhaeuser", seed, "leicht")
            self.assertEqual(sum(fits(puzzle, grid) for grid in squares), 1)

    def test_levels_need_different_conclusions(self):
        for seed in range(4):
            for level in ("leicht", "mittel"):
                puzzle = generate("hochhaeuser", seed, level)
                self.assertTrue(solvable(puzzle.view["size"], clues(puzzle), only_place=False))
            puzzle = generate("hochhaeuser", seed, "schwer")
            numbers = clues(puzzle)
            self.assertFalse(solvable(6, numbers, only_place=False))
            self.assertTrue(solvable(6, numbers, only_place=True))
            for clue in numbers:
                fewer = {other: count for other, count in numbers.items() if other != clue}
                self.assertFalse(solvable(6, fewer, only_place=True))

    def test_hints_reach_the_solution_from_any_entries(self):
        for level in SETTINGS:
            for seed in range(3):
                puzzle = generate("hochhaeuser", seed, level)
                known = dict(list(puzzle.solution.items())[seed::7])
                while len(known) < len(puzzle.solution):
                    step = next_step(puzzle, known)
                    self.assertNotIn(step.key, known)
                    self.assertEqual(puzzle.solution[step.key], step.height)
                    self.assertTrue(step.reasons)
                    known[step.key] = step.height

    def test_check_and_checkpoint(self):
        puzzle = generate("hochhaeuser", 3, "mittel")
        self.assertEqual(puzzle.check(puzzle.solution)[0], "correct")
        self.assertEqual(puzzle.check({**puzzle.solution, "0,0": 6})[0], "invalid")
        # Swapping two rows keeps the Latin square, but not the view from the border.
        swapped = dict(puzzle.solution)
        for c in range(5):
            swapped[f"0,{c}"], swapped[f"1,{c}"] = swapped[f"1,{c}"], swapped[f"0,{c}"]
        self.assertEqual(puzzle.check(swapped)[0], "wrong")
        self.assertEqual(puzzle.check({key: 1 for key in list(puzzle.solution)[:3]})[0], "incomplete")


if __name__ == "__main__":
    unittest.main()
