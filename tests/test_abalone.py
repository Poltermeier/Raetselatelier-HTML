from itertools import combinations
from random import Random
import unittest

from raetselkalender.abalone import (
    CELLS, ENGINE, INDEX, LEVELS, MATERIAL, PLAYER, AbaloneGame, Search, board_hash, captures, choose_move,
    evaluate, group_line, group_move, legal_moves, starting_board,
)

RIGHT, DOWN_RIGHT, UP_RIGHT = 0, 1, 5


def row(text):
    """A board with only the middle row filled: o player, x engine, . empty."""
    board = [0]*CELLS
    for q, char in enumerate(text, -4):
        board[INDEX[q, 0]] = {"o": PLAYER, "x": ENGINE, ".": 0}[char]
    return tuple(board)


def cells(*qs):
    return [INDEX[q, 0] for q in qs]


def after(board, move):
    result = list(board)
    for cell, value in move.changes:
        result[cell] = value
    return tuple(result)


def same(move):
    return frozenset(move.changes), move.pushed, move.captured


class AbaloneTests(unittest.TestCase):
    def test_opening_has_fourteen_marbles_and_equal_choices(self):
        board = starting_board()
        self.assertEqual((CELLS, board.count(PLAYER), board.count(ENGINE)), (61, 14, 14))
        self.assertEqual(len(legal_moves(board, PLAYER)), len(legal_moves(board, ENGINE)))

    def test_pushing_needs_more_marbles_and_room_behind(self):
        for text, group, result in (
            ("..oox....", (-2, -1), "...oox..."),
            (".oooxx...", (-3, -2, -1), "..oooxx.."),
            ("..ooxx...", (-2, -1), None),
            (".oooxxx..", (-3, -2, -1), None),
            ("...ox....", (-1,), None),
            ("..ooxo...", (-2, -1), None),
            (".oooxxo..", (-3, -2, -1), None),
        ):
            with self.subTest(text=text):
                board = row(text)
                move = group_move(board, PLAYER, cells(*group), RIGHT)
                if result is None:
                    self.assertIsNone(move)
                else:
                    self.assertTrue(move.pushed and not move.captured)
                    self.assertEqual(after(board, move), row(result))

    def test_a_marble_leaves_only_over_the_edge(self):
        board = row("......oox")
        move = group_move(board, PLAYER, cells(2, 3), RIGHT)
        self.assertTrue(move.captured)
        self.assertEqual(after(board, move), row(".......oo"))
        self.assertIsNone(group_move(row(".......oo"), PLAYER, cells(3, 4), RIGHT))

    def test_a_group_moves_sideways_only_into_empty_cells(self):
        board = list(row("...oo...."))
        self.assertIsNotNone(group_move(board, PLAYER, cells(-1, 0), DOWN_RIGHT))
        board[INDEX[0, 1]] = ENGINE
        self.assertIsNone(group_move(board, PLAYER, cells(-1, 0), DOWN_RIGHT))
        self.assertIsNotNone(group_move(board, PLAYER, cells(-1, 0), UP_RIGHT))
        self.assertIsNone(group_line(cells(-1, 1)))
        self.assertIsNone(group_line(cells(-3, -2, -1, 0)))

    def test_search_moves_match_the_rule_for_selected_groups(self):
        rng = Random(8)
        dropped = 0
        for _ in range(4):
            board, side = starting_board(), PLAYER
            for ply in range(100):
                moves = legal_moves(board, side)
                if ply % 5 == 0:
                    own = [cell for cell in range(CELLS) if board[cell] == side]
                    groups = [group for n in (1, 2, 3) for group in combinations(own, n) if group_line(group)]
                    expected = {same(move) for group in groups for d in range(6)
                                if (move := group_move(board, side, group, d))}
                    self.assertEqual({same(move) for move in moves}, expected)
                    self.assertEqual({same(m) for m in captures([*board, 2], side)}, {same(m) for m in moves if m.captured})
                    search = Search(board, {PLAYER: 0, ENGINE: 0}, 9)
                    for move in moves:
                        following = after(board, move)
                        undo = search.play(move, side)
                        self.assertEqual(search.value, evaluate(following)+side*MATERIAL*move.captured)
                        self.assertEqual(search.hash, board_hash(following))
                        search.undo(move, side, undo)
                    self.assertEqual(search.b, [*board, 2])
                pushes = [move for move in moves if move.pushed]
                move = rng.choice(pushes if pushes and rng.random() < .6 else moves)
                dropped += move.captured
                board, side = after(board, move), -side
        self.assertGreater(dropped, 5)

    def test_strong_levels_take_the_winning_marble(self):
        board = row("......oox")
        for level in ("schwer", "experte"):
            move, _ = choose_move(board, {PLAYER: 5, ENGINE: 0}, PLAYER, LEVELS[level], Random(1))
            self.assertTrue(move.captured)

    def test_the_sixth_marble_ends_the_game(self):
        game = AbaloneGame(1, "leicht")
        self.assertFalse(game.play(None))
        game.board, game.scores[PLAYER] = row("x.....oox"), 5
        self.assertTrue(game.play(group_move(game.board, PLAYER, cells(2, 3), RIGHT)))
        self.assertEqual(game.result, PLAYER)
        self.assertFalse(game.play(legal_moves(game.board, ENGINE)[0]))


if __name__ == "__main__":
    unittest.main()
