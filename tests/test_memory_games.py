import unittest

from raetselkalender.memory_games import GAMES, LEVELS, ChimpTest, MemoryPairs, MissingSymbols


def started(kind, seed, level):
    game = GAMES[kind](seed, kind, level)
    game.show()
    game.hide()
    return game


class MemoryGameTests(unittest.TestCase):
    def test_levels_add_content_and_leave_less_time_for_each_item(self):
        for kind, levels in LEVELS.items():
            counts = [level.count for level in levels.values()]
            seconds = [level.seconds for level in levels.values()]
            with self.subTest(kind=kind):
                self.assertEqual(list(levels), ["leicht", "mittel", "schwer", "experte"])
                self.assertEqual(counts, sorted(set(counts)))
                self.assertEqual(seconds, sorted(set(seconds), reverse=kind == "affentest"))
                each = [level.seconds/level.count for level in levels.values()]
                self.assertEqual(each, sorted(set(each), reverse=True))
        self.assertEqual(LEVELS["memory"]["experte"].count, 24)
        self.assertEqual([level.count for level in LEVELS["was-fehlt"].values()], [7, 11, 14, 18])

    def test_seed_repeats_a_round(self):
        for kind, cls in GAMES.items():
            first, same, other = (vars(cls(seed, kind, "schwer")) for seed in (5, 5, 6))
            self.assertEqual(first, same)
            self.assertNotEqual(first, other)

    def test_chimp_test_accepts_only_the_right_order(self):
        for level in LEVELS["affentest"]:
            for seed in range(30):
                game = started("affentest", seed, level)
                self.assertEqual(len(set(game.cells)), game.level.count)
                empty = next(cell for cell in range(ChimpTest.COLUMNS*ChimpTest.ROWS) if cell not in game.cells)
                self.assertFalse(game.choose(empty))
                for cell in game.cells:
                    self.assertFalse(game.finished)
                    self.assertTrue(game.choose(cell))
                self.assertTrue(game.won)
        game = started("affentest", 1, "leicht")
        game.choose(game.cells[0])
        self.assertFalse(game.choose(game.cells[0]))
        self.assertTrue(game.choose(game.cells[2]))
        self.assertTrue(game.finished and not game.won)

    def test_chimp_test_may_start_early_with_the_first_number_only(self):
        game = ChimpTest(3, "affentest", "mittel")
        self.assertFalse(game.choose(game.cells[0]))
        game.show()
        self.assertFalse(game.choose(game.cells[1]))
        self.assertEqual(game.stage, "show")
        self.assertTrue(game.choose(game.cells[0]))
        self.assertEqual((game.stage, game.found), ("answer", 1))

    def test_memory_covers_different_cards_and_ends_with_the_last_pair(self):
        for level in LEVELS["memory"]:
            game = started("memory", 9, level)
            self.assertEqual(len(game.cards) % game.columns, 0)
            places = {symbol: [i for i, card in enumerate(game.cards) if card == symbol] for symbol in game.cards}
            self.assertTrue(all(len(pair) == 2 for pair in places.values()))
            (a, _), (b, _), *_ = places.values()
            game.choose(a)
            self.assertFalse(game.choose(a))
            game.choose(b)
            self.assertTrue(game.mismatch)
            game.choose(a)  # Another card closes both at once.
            self.assertEqual(game.open, [a])
            game.choose(b)
            game.close()
            self.assertEqual((game.open, game.matched, game.tries), ([], set(), 2))
            for first, second in places.values():
                self.assertFalse(game.finished)
                game.choose(first)
                game.choose(second)
            self.assertTrue(game.won)
        game = MemoryPairs(9, "memory", "leicht")
        self.assertFalse(game.choose(0))

    def test_missing_symbols_follow_the_level(self):
        for level, missing, options in (("leicht", 1, 5), ("mittel", 1, 5), ("schwer", 2, 10), ("experte", 2, 10)):
            for seed in range(60):
                game = started("was-fehlt", seed, level)
                self.assertEqual((len(set(game.missing)), len(set(game.options))), (missing, options))
                self.assertEqual(set(game.options) & set(game.shown), set(game.missing))
                in_order = [symbol for symbol in game.shown if symbol not in game.missing]
                self.assertCountEqual(game.remaining, in_order)
                self.assertEqual(game.remaining == in_order, level == "leicht")
                for symbol in reversed(game.missing):
                    self.assertTrue(game.choose(symbol))
                self.assertEqual(game.finished, level != "experte")
                while not game.finished:
                    self.assertFalse(game.choose(game.options[0]))
                    self.assertTrue(game.place(game.shown.index(game.position_symbol)))
                self.assertTrue(game.won)

    def test_a_wrong_symbol_or_place_ends_the_round(self):
        game = started("was-fehlt", 4, "leicht")
        game.choose(next(symbol for symbol in game.options if symbol not in game.missing))
        self.assertTrue(game.finished and not game.won)
        game = MissingSymbols(4, "was-fehlt", "experte")
        self.assertFalse(game.choose(game.missing[0]))
        game = started("was-fehlt", 4, "experte")
        for symbol in game.missing:
            game.choose(symbol)
        # The place of the other missing symbol is wrong as well.
        self.assertTrue(game.place(game.shown.index(game.missing[1])))
        self.assertTrue(game.finished and not game.won)


if __name__ == "__main__":
    unittest.main()
