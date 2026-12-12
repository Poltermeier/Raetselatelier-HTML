from itertools import product
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from raetselkalender.catalog import BY_ID, generate
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint
from raetselkalender.generators import runs
from raetselkalender.nonogram_images import MOTIFS, square_motif
from raetselkalender.nonogram_images_15 import MOTIFS_15
from raetselkalender.nonogram_images_extra import EXTRA_MOTIFS_15
from raetselkalender.nonogram_images_more import MORE_MOTIFS_15
from raetselkalender.nonogram_ui import NonogramUI
from raetselkalender.picture_nonogram import line_patterns, puzzle_for_motif


class PictureNonogramTests(unittest.TestCase):
    def test_line_patterns_match_binary_runs(self):
        for length in range(1, 8):
            by_hint = {}
            for bits in product((0, 1), repeat=length):
                by_hint.setdefault(tuple(runs(bits)), set()).add(bits)
            for hints, expected in by_hint.items():
                self.assertEqual(set(line_patterns(length, hints)), expected)

    def test_each_original_motif_and_mirror_is_unique_without_givens(self):
        self.assertEqual(len({name for name, _, _ in MOTIFS}), len(MOTIFS))
        for name, level, image in MOTIFS:
            for mirrored in (False, True):
                with self.subTest(name=name, mirrored=mirrored):
                    bitmap = tuple(line[::-1] for line in image) if mirrored else image
                    puzzle = puzzle_for_motif(name, bitmap, 42, level)
                    width, height = len(bitmap[0]), len(bitmap)
                    self.assertIn((width, height), {(11, 18), (12, 20), (13, 22), (14, 24)})
                    self.assertEqual((puzzle.view["cols"], puzzle.view["rows"]), (width, height))
                    self.assertTrue(all(len(line) == width and set(line) <= {"#", "."} for line in bitmap))
                    self.assertEqual(puzzle.result, name)
                    self.assertTrue(puzzle.analysis["unique"])
                    self.assertTrue(puzzle.analysis["logical_solvable"])
                    self.assertFalse(puzzle.givens)
                    self.assertNotIn("result", puzzle.export())

    def test_square_motifs_are_logically_solvable_with_their_clues(self):
        for name, level, image in MOTIFS:
            square = square_motif(name, image)
            for artwork in (square, tuple(row[::-1] for row in square)):
                p = puzzle_for_motif(name, artwork, 42, level)
                self.assertEqual(p.view["rows"], p.view["cols"])
                self.assertTrue(p.analysis["logical_solvable"])

    def test_renamed_digit_puzzle_and_new_picture_puzzle_are_available(self):
        old = generate("nonogramm", 30, "mittel")
        self.assertEqual(BY_ID["nonogramm"].title, "Zahlen Nonogramm")
        self.assertEqual(old.title, "Zahlen Nonogramm")
        self.assertEqual((old.view["cols"], old.view["rows"]), (10, 5))
        self.assertEqual(BY_ID["bild-nonogramm"].title, "Nonogramm - Motiv")
        for level in ("mittel", "schwer"):
            puzzles = [generate("bild-nonogramm", seed, level) for seed in range(16)]
            self.assertTrue(all(puzzle.title == "Nonogramm - Motiv" for puzzle in puzzles))
            self.assertEqual({(puzzle.view["cols"], puzzle.view["rows"]) for puzzle in puzzles}, {(15, 15)})
            self.assertEqual(puzzles[0].solution, generate("bild-nonogramm", 0, level).solution)
            previous = generate("bild-nonogramm", 0, level, picture_version=1)
            self.assertNotEqual(previous.view["rows"], previous.view["cols"])
            square = generate("bild-nonogramm", 0, level, picture_version=2)
            self.assertEqual(square.view["rows"], square.view["cols"])
            self.assertLess(square.view["rows"], 15)

    def test_new_motifs_are_unique_and_hard_motifs_have_no_symmetries(self):
        motifs = MOTIFS_15 + EXTRA_MOTIFS_15 + MORE_MOTIFS_15
        self.assertEqual(len({name for name, _, _ in motifs}), 72)
        for level in ("mittel", "schwer"):
            self.assertEqual(sum(difficulty == level for _, difficulty, _ in motifs), 36)
        for name, level, image in motifs:
            with self.subTest(name=name):
                self.assertEqual(len(image), 15)
                self.assertTrue(all(len(row) == 15 and set(row) <= {"#", "."} for row in image))
                mirror = tuple(row[::-1] for row in image)
                for bitmap in (image, mirror):
                    puzzle = puzzle_for_motif(name, bitmap, 42, level)
                    self.assertTrue(puzzle.analysis["logical_solvable"])
                    self.assertTrue(puzzle.analysis["mathematically_unique"])
                if level == "schwer":
                    rotations = [image]
                    for _ in range(3):
                        rotations.append(tuple("".join(col[::-1]) for col in zip(*rotations[-1])))
                    reflected = [tuple(row[::-1] for row in bitmap) for bitmap in rotations]
                    self.assertEqual(len(set(rotations + reflected)), 8)

    def test_expanded_catalog_preserves_saved_24_motif_layouts(self):
        first = generate("bild-nonogramm", 42, "mittel", picture_version=3)
        self.assertEqual(first.result, "Drachen")
        kind, seed, level, options, _ = unpack_checkpoint(pack_checkpoint(first, {}, [], {}))
        self.assertEqual(generate(kind, seed, level, **options).solution, first.solution)
        first = generate("bild-nonogramm", 19, "mittel", picture_version=4)
        kind, seed, level, options, _ = unpack_checkpoint(pack_checkpoint(first, {}, [], {}))
        self.assertEqual(generate(kind, seed, level, **options).solution, first.solution)
        self.assertIn(generate("bild-nonogramm", 0, "mittel").result,
                      {name for name, level, _ in MORE_MOTIFS_15 if level == "mittel"})

    def test_wrong_fill_and_cross_each_cost_one_heart_and_lock_at_zero(self):
        ui = NonogramUI()
        ui.puzzle = SimpleNamespace(solution={"blank": 0, "filled": 1})
        ui.vars = {key: Mock() for key in ui.puzzle.solution}
        ui.note_vars = {key: Mock() for key in ui.puzzle.solution}
        ui.showing_solution = ui.busy = ui.nonogram_won = ui.note_mode = False
        ui.nonogram_lives = 3
        ui.on_change = Mock()
        ui.close_assistance = Mock()
        for key, value, remaining in (("blank", "1", 2), ("filled", "0", 1)):
            ui.mark_nonogram(key, value)
            self.assertEqual(ui.nonogram_lives, remaining)
            self.assertEqual(ui.nonogram_mistake, (key, value))
            ui.vars[key].set.assert_not_called()

        ui.mark_nonogram("blank", "0")
        ui.vars["blank"].set.assert_called_once_with("0")
        self.assertEqual(ui.nonogram_lives, 1)
        ui.mark_nonogram("blank", "1")
        self.assertEqual(ui.nonogram_lives, 0)
        ui.close_assistance.assert_called_once()
        ui.mark_nonogram("filled", "1")
        ui.vars["filled"].set.assert_not_called()
        self.assertEqual(ui.on_change.call_count, 4)
