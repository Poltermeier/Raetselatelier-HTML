import json
import random
import unittest

from raetselkalender.catalog import generate
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint
from raetselkalender.sudoku_patterns import has_cyclic_pattern


class SudokuPatternTests(unittest.TestCase):
    def test_detects_cyclic_grids_with_permuted_digits_rows_and_columns(self):
        rng = random.Random(42)
        for size in (8, 9):
            rows, cols, digits = (rng.sample(range(size), size) for _ in range(3))
            board = {f"{r},{c}": digits[(rows[r] + cols[c]) % size] for r in range(size) for c in range(size)}
            self.assertTrue(has_cyclic_pattern(board, size))
        # A two-row trade in the original cyclic square still resembles it.
        board = {f"{r},{c}": (r+c) % 8 for r in range(8) for c in range(8)}
        for c in (0, 4):
            a, b = f"0,{c}", f"4,{c}"
            board[a], board[b] = board[b], board[a]
        self.assertTrue(has_cyclic_pattern(board, 8))

    def test_seeded_rinjin_uses_noncyclic_grids_and_consecutive_regions(self):
        for level in ("mittel", "schwer"):
            for seed in (0, 1, 42, 31415):
                puzzle = generate("rinjin-sudoku", seed, level)
                self.assertFalse(has_cyclic_pattern(puzzle.solution, 8))
                for region in puzzle.view["regions"]:
                    values = sorted(puzzle.solution[key] for key in region)
                    self.assertEqual(values, list(range(values[0], values[0] + len(region))))
                self.assertTrue(puzzle.analysis["logical_solvable"])

    def test_old_rinjin_checkpoint_restores_its_original_grid(self):
        puzzle = generate("rinjin-sudoku", 42, "mittel", sudoku_version=1)
        checkpoint = json.loads(pack_checkpoint(puzzle, {}, [], {}))
        del checkpoint[4]["sudoku_version"]
        key, seed, level, options, _ = unpack_checkpoint(json.dumps(checkpoint))
        restored = generate(key, seed, level, **options)
        self.assertTrue(has_cyclic_pattern(restored.solution, 8))
        self.assertEqual(restored.export(True), puzzle.export(True))
