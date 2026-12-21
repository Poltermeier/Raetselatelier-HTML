import json
import random
import unittest

from raetselkalender.catalog import generate
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint
from raetselkalender.gruppen import theme_bank
from raetselkalender.suchsel import choose_words, leftovers, neighbors, read, solve_board, vocabulary


class SuchselTests(unittest.TestCase):
    def test_existing_and_new_themes_support_both_levels(self):
        themes = vocabulary()
        self.assertIn("Obst", themes)
        self.assertIn("birne", themes["Obst"][1])
        self.assertGreaterEqual(len(themes.keys() & theme_bank("mittel").keys()), 30)
        for theme, (english, words) in themes.items():
            self.assertTrue(english)
            for n in (5, 7):
                with self.subTest(theme=theme, size=n):
                    chosen = choose_words(random.Random(0), words, n)
                    self.assertEqual(len(set(w[0] for w in chosen)), n)
                    self.assertEqual(sum(map(len, chosen)), n*n)

    def test_winding_disjoint_paths_and_unique_final_word(self):
        for level, n in (("mittel", 5), ("schwer", 7)):
            for seed in range(60):
                with self.subTest(level=level, seed=seed):
                    p = generate("suchsel", seed, level)
                    self.assertEqual(p.check(p.solution)[0], "correct")
                    letters = p.view["letters"]
                    self.assertNotIn("clues", p.view)
                    self.assertEqual(p.view["word_count"], n-1)
                    words = vocabulary()[p.view["theme"]][1]
                    paths, rest = p.solution["found"], p.solution["path"]
                    self.assertEqual(sorted(sum(paths, []) + rest), list(range(n*n)))
                    self.assertEqual(rest, sorted(rest))
                    self.assertLess(len(rest), n*n/2)
                    self.assertEqual(len(paths), n-1)
                    for path in paths:
                        word = read(letters, path)
                        self.assertIn(word, words)
                        self.assertTrue(all(b in neighbors(n)[a] for a, b in zip(path, path[1:])))
                        moves = [b-a for a, b in zip(path, path[1:])]
                        self.assertGreaterEqual(sum(a != b for a, b in zip(moves, moves[1:])), 1 if n == 5 else 2)
                        self.assertTrue(all(abs(m) in (1, n) for m in moves))
                    for route in p.routes:
                        for path in route:
                            for a, b in zip(path, path[1:]):
                                self.assertEqual(abs(a//n-b//n) + abs(a%n-b%n), 1)
                    final = read(letters, rest)
                    self.assertIn(final, words)
                    self.assertEqual({read(letters, leftovers(n, route)) for route in solve_board(p.view)}, {final})

    def test_accept_alternative_and_reject_overlap_or_wrong_reading_order(self):
        p = generate("suchsel", 0, "mittel")
        reference = {tuple(path) for path in p.solution["found"]}
        other = next(route for route in p.routes if set(route) != reference)
        paths = [list(path) for path in reversed(other)]
        final = leftovers(5, paths)
        self.assertEqual(p.check(dict(found=paths, path=final))[0], "correct")
        self.assertEqual(p.check(dict(found=paths, path=final[:-1]))[0], "incomplete")
        self.assertEqual(p.check(dict(found=paths, path=final[::-1]))[0], "wrong")
        self.assertEqual(p.check(dict(found=paths[:1]*2, path=[]))[0], "wrong")
        self.assertEqual(p.check(dict(found=paths, path=paths[0]))[0], "wrong")
        self.assertEqual(p.check(dict(found=[], path=[0, 24]))[0], "wrong")
        self.assertEqual(p.check(dict(found=[[25]], path=[]))[0], "invalid")

    def test_no_diagonal_or_wrapped_step(self):
        for level, n in (("mittel", 5), ("schwer", 7)):
            puzzle = generate("suchsel", 42, level)
            self.assertEqual(set(neighbors(n)[0]), {1, n})
            for path in ([0, n+1], [1, n], [n-1, n], [n+1, 0]):
                self.assertEqual(puzzle.check(dict(found=[], path=path))[0], "wrong")
            self.assertEqual(puzzle.check(dict(found=[], path=[0, 1, n+1]))[0], "incomplete")

    def test_legacy_diagonal_board_requires_restart(self):
        p = generate("suchsel", 42, "mittel")
        payload = json.loads(pack_checkpoint(p, {}, [], {}))
        payload[4].pop("suchsel_version")
        with self.assertRaises(ValueError):
            unpack_checkpoint(json.dumps(payload))

    def test_resume_reproduces_board_and_paths(self):
        p = generate("suchsel", 42, "schwer")
        paths = p.solution["found"]
        progress = dict(found=paths[:2], path=paths[2][:3])
        payload = pack_checkpoint(p, progress, [], {})
        kind, seed, level, options, (restored, _, _) = unpack_checkpoint(payload)
        resumed = generate(kind, seed, level, **options)
        self.assertEqual(p.view, resumed.view)
        self.assertEqual(p.routes, resumed.routes)
        self.assertEqual(progress, restored)
        self.assertEqual(resumed.check(restored)[0], "incomplete")
