import unittest

from raetselkalender.catalog import generate, puzzle_levels
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint
from raetselkalender.klondike import (DRAW, DRAWS, Klondike, candidates, deal, finishing_moves, klondike_move, movable,
                                      search, turn_stock, winning_line, won)
from raetselkalender.playing_cards import DECK

C, D, S, H = 0, 13, 26, 39  # First card of each suit


def table(columns, *, hidden=(), stock=(), waste=(), foundations=(0, 0, 0, 0)):
    columns = tuple(map(tuple, columns)) + ((),) * (7-len(columns))
    hidden = tuple(map(tuple, hidden)) + ((),) * (7-len(hidden))
    return Klondike(hidden, columns, tuple(stock), tuple(waste), foundations)


class Rules(unittest.TestCase):
    def test_deal(self):
        state = deal(DECK)
        self.assertEqual([len(cards) for cards in state.hidden], list(range(7)))
        self.assertEqual([len(cards) for cards in state.columns], [1] * 7)
        self.assertEqual(len(state.stock), 24)
        self.assertEqual(sorted(sum((*state.hidden, *state.columns), ()) + state.stock), list(DECK))

    def test_columns_alternate_and_only_kings_fill_a_gap(self):
        state = table([[S+7], [D+6, C+5], [H+6], [C+6], [], [H+12, S+11]], hidden=[[], [H+1]])
        moved = klondike_move(state, (1, 0, 2), 1)
        self.assertEqual(moved.columns[:2], ((S+7, D+6, C+5), (H+1,)))
        self.assertEqual(moved.hidden[1], ())
        self.assertIsNotNone(klondike_move(state, (1, 2, 1), 1))
        self.assertIsNone(klondike_move(state, (1, 3, 1), 1))
        self.assertIsNone(klondike_move(state, (3, 0, 1), 1))
        self.assertIsNone(klondike_move(state, (1, 4, 2), 1))
        self.assertIsNone(klondike_move(state, (5, 4, 1), 1))
        self.assertEqual(klondike_move(state, (5, 4, 2), 1).columns[4], (H+12, S+11))
        self.assertIsNone(movable(table([[S+7, S+6]]), 0, 2))

    def test_foundations_go_up_by_suit_and_give_cards_back(self):
        state = table([[C+1], [D+2, C]], waste=[D], foundations=(0, 0, 0, 0))
        self.assertIsNone(klondike_move(state, (0, 8, 1), 1))
        state = klondike_move(state, (1, 8, 1), 1)
        self.assertIsNone(klondike_move(state, (0, 9, 1), 1))
        state = klondike_move(state, (0, 8, 1), 1)
        self.assertEqual(state.foundations, (2, 0, 0, 0))
        self.assertEqual(klondike_move(state, (8, 1, 1), 1).columns[1], (D+2, C+1))
        self.assertEqual(klondike_move(state, (7, 9, 1), 1).foundations, (2, 1, 0, 0))

    def test_stock_turns_one_or_three_cards_and_starts_over(self):
        state = table([], stock=[1, 2, 3, 4, 5])
        self.assertEqual(turn_stock(state, 1).waste, (5,))
        three = turn_stock(state, 3)
        self.assertEqual((three.stock, three.waste), ((1, 2), (5, 4, 3)))
        end = turn_stock(three, 3)
        self.assertEqual((end.stock, end.waste), ((), (5, 4, 3, 2, 1)))
        self.assertEqual(turn_stock(end, 3), state)
        self.assertIsNone(turn_stock(table([]), 1))
        self.assertIsNone(klondike_move(state, (12, 7, 2), 1))
        self.assertIsNone(klondike_move(state, (12, 3, 1), 1))

    def test_remaining_cards(self):
        columns = [[H+12, S+11], [S+12, H+11], [D+12], [C+12]]
        state = table(columns, stock=[C+11], waste=[D+11], foundations=(11, 11, 11, 11))
        for draw in (1, 3):
            now = state
            for move in finishing_moves(state, draw):
                now = klondike_move(now, move, draw)
            self.assertTrue(won(now))
        self.assertIsNone(finishing_moves(state._replace(hidden=((3,),) + ((),) * 6), 1))
        self.assertIsNone(finishing_moves(table([[C, C+1]]), 1))


class Games(unittest.TestCase):
    def test_seeds_repeat_and_can_be_won(self):
        self.assertEqual(puzzle_levels("klondike"), tuple(DRAWS))
        for level, draw in DRAWS.items():
            for seed in range(8):
                with self.subTest(level=level, seed=seed):
                    puzzle = generate("klondike", seed, level)
                    again = generate("klondike", seed, level)
                    self.assertEqual((puzzle.view, puzzle.solution), (again.view, again.solution))
                    self.assertEqual(sorted(puzzle.view["deck"]), list(DECK))
                    state = deal(puzzle.view["deck"])
                    for move in puzzle.solution.values():
                        state = klondike_move(state, move, draw)
                        self.assertIsNotNone(state)
                    self.assertTrue(won(state))

    def test_suggestions_are_legal_and_a_line_exists_after_turning_the_stock(self):
        for level, draw in DRAWS.items():
            puzzle = generate("klondike", 4, level)
            planned, state = [], deal(puzzle.view["deck"])
            for move in puzzle.solution.values():
                planned.append((state, move))
                for moves in candidates(state, draw):
                    following = state
                    for step in moves:
                        following = klondike_move(following, step, draw)
                        self.assertIsNotNone(following)
                state = klondike_move(state, move, draw)
            state = planned[20][0]
            for _ in range(5):
                state = klondike_move(state, DRAW, draw)
            for move in winning_line(state, draw, planned):
                state = klondike_move(state, move, draw)
            self.assertTrue(won(state))

    def test_search_reports_a_dead_end(self):
        # The ace of clubs lies below its own two, and no red three is left to take that two.
        state = table([[C+1]], hidden=[[C]])
        self.assertIsNone(search(state, 1, 100))

    def test_checkpoint_keeps_the_moves(self):
        puzzle = generate("klondike", 7, "schwer")
        state = {"moves": list(puzzle.solution.values())[:9]}
        key, seed, level, options, progress = unpack_checkpoint(pack_checkpoint(puzzle, state, [], {}))
        self.assertEqual(list(map(tuple, progress[0]["moves"])), state["moves"])
        self.assertEqual(generate(key, seed, level, **options).view, puzzle.view)


if __name__ == "__main__":
    unittest.main()
