import unittest

from raetselkalender.catalog import generate
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint
from raetselkalender.long_word_puzzles import (
    LongWordPuzzle, long_vocabulary, snake_edges, snake_readings, word_fits_intervals,
    words_by_length,
)
from raetselkalender.word_games import make_word_puzzle


class LongWordPuzzleTests(unittest.TestCase):
    def test_seeded_snake_has_one_word_and_valid_saved_route(self):
        for level, minimum, maximum, cols in (("mittel", 13, 16, 4), ("schwer", 17, 20, 5)):
            seen = set()
            for seed in range(24):
                puzzle = generate("schlaengelwort", seed, level)
                view, word = puzzle.view, puzzle.solution["word"]
                self.assertEqual(view["cols"], cols)
                self.assertLessEqual(minimum, len(word))
                self.assertLessEqual(len(word), maximum)
                self.assertEqual({word}, {word for word, _ in snake_readings(view["letters"], view["edges"], len(word))})
                self.assertEqual(puzzle.check(puzzle.solution), ("correct", []))
                seen.add(word)
            self.assertGreaterEqual(len(seen), 12)

    def test_snake_accepts_alternative_routes_and_rejects_reuse(self):
        puzzle = make_word_puzzle("schlaengelwort", "", "", 0, "mittel", ("haus",),
                                  puzzle_type=LongWordPuzzle, length=4, letters=tuple("haufas"),
                                  edges=snake_edges(2, 3, 0))
        for path in ((0, 1, 2, 5), (0, 4, 2, 5)):
            self.assertEqual(puzzle.check({"word": "HAUS", "path": path}), ("correct", []))
        for path in ((0, 1, 0, 5), (0, 2, 1, 5), (0, [], 2, 5)):
            self.assertEqual(puzzle.check({"word": "HAUS", "path": path})[0], "invalid")
        self.assertIn("Weg", puzzle.word_error("hase"))

    def test_overlapping_clues_are_real_words_and_identify_one_answer(self):
        for level, count in (("mittel", 3), ("schwer", 4)):
            seen = set()
            for seed in range(24):
                puzzle = generate("woerter-im-wort", seed, level)
                view, word = puzzle.view, puzzle.solution["word"]
                clues = view["clues"]
                self.assertEqual(len(clues), count)
                self.assertEqual(len({clue for _, _, clue in clues}), count)
                self.assertTrue(all(clue in long_vocabulary() and len(clue) == b-a for a, b, clue in clues))
                self.assertTrue(all(a < c < b < d for (a, b, _), (c, d, _) in zip(clues, clues[1:])))
                self.assertEqual({i for a, b, _ in clues for i in range(a, b)}, set(range(len(word))))
                self.assertGreaterEqual(sum(word[a:b] != clue for a, b, clue in clues), count-1)
                self.assertEqual([word], [candidate for candidate in words_by_length(len(word))
                                          if word_fits_intervals(candidate, clues)])
                self.assertEqual(puzzle.check(puzzle.solution), ("correct", []))
                self.assertEqual(puzzle.check({"word": "a" * len(word)})[0], "wrong")
                seen.add(word)
            self.assertGreaterEqual(len(seen), 12)

    def test_checkpoint_retains_seed_and_progress(self):
        for kind in ("schlaengelwort", "woerter-im-wort"):
            puzzle = generate(kind, 42, "schwer")
            state = {"activity": {"draft": puzzle.solution["word"][:3], "path": puzzle.solution.get("path", ())[:3]}}
            key, seed, level, options, progress = unpack_checkpoint(pack_checkpoint(puzzle, state, [], {}))
            self.assertEqual(progress[0], state)
            self.assertEqual(generate(key, seed, level, **options).export(True), puzzle.export(True))
