import unittest
from itertools import product

from raetselkalender.catalog import generate
from raetselkalender.logic_lab import FUNCTIONS, GENERATORS, cross, fold_net
from raetselkalender.solver import deduce
from raetselkalender.strategy_games import (
    BLOCK, EMPTY, SIZES, TITLES, QuoridorState, StrategyGame, engine_move, hex_won,
    legal_wall, pawn_moves,
)


class StrategyGameTests(unittest.TestCase):
    def test_quoridor_blocks_crossing_overlapping_and_the_last_route(self):
        walls = frozenset({(0,7,4),(1,7,3)})
        state = QuoridorState((76,4),walls,(9,9))
        self.assertFalse(legal_wall(state,0,(1,7,4)))
        self.assertFalse(legal_wall(state,0,(0,7,5)))
        self.assertFalse(legal_wall(state,0,(1,7,5)))
        self.assertTrue(legal_wall(state,0,(1,0,0)))

    def test_quoridor_uses_diagonal_jumps_only_when_the_straight_jump_is_blocked(self):
        state = QuoridorState((40,31),frozenset(),(10,10))
        self.assertIn(22,pawn_moves(state,0))
        self.assertNotIn(30,pawn_moves(state,0))
        blocked = state._replace(walls=frozenset({(0,2,4)}))
        moves = set(pawn_moves(blocked,0))
        self.assertNotIn(22,moves)
        self.assertTrue({30,32} <= moves)

    def test_amazon_arrow_may_land_on_old_position_and_blocks_future_movement(self):
        game = StrategyGame("amazons",42,"mittel")
        self.assertFalse(game.play((93,83,95)))
        self.assertTrue(game.play((93,83,93)))
        self.assertEqual(game.board[83],0)
        self.assertEqual(game.board[93],BLOCK)
        self.assertEqual(game.turn,1)

    def test_reversi_gives_the_turn_back_if_the_opponent_must_pass(self):
        game = StrategyGame("reversi",42,"mittel")
        board = [0]*64
        board[0],board[1],board[56],board[57] = EMPTY,1,EMPTY,1
        game.board = tuple(board)
        self.assertTrue(game.play(0))
        self.assertEqual(game.board[1],0)
        self.assertEqual(game.turn,0)
        self.assertEqual(game.passes,1)
        self.assertTrue(game.play(56))
        self.assertEqual(game.result,0)

    def test_hex_accepts_connections_on_the_correct_edges(self):
        n = SIZES["hex"]
        board = [EMPTY]*(n*n)
        for row in range(n):
            board[row*n+4+(row<4)] = 0
        self.assertTrue(hex_won(board,0))
        self.assertFalse(hex_won(board,1))
        board[4*n+4] = EMPTY
        self.assertFalse(hex_won(board,0))

    def test_each_engine_returns_legal_moves_in_both_difficulties(self):
        for variant, level in product(TITLES,("mittel","schwer")):
            with self.subTest(variant=variant, level=level):
                game = StrategyGame(variant,42,level)
                for _ in range(4):
                    self.assertTrue(game.play(engine_move(game)))


class LogicLabTests(unittest.TestCase):
    def test_catalog_generates_and_accepts_solutions(self):
        for variant, level in product(GENERATORS,("mittel","schwer")):
            with self.subTest(variant=variant, level=level):
                puzzle = generate(variant,42,level)
                solution = {k:puzzle.solution[k] for k in puzzle.editable}
                self.assertEqual(puzzle.check(solution),("correct",[]))
                if puzzle.model.constraints:
                    proof = deduce(puzzle.model,puzzle.givens)
                    self.assertTrue(proof.solved)
                    self.assertEqual({k:next(iter(v)) for k,v in proof.domains.items()},puzzle.solution)

    def test_composite_common_divisor_accepts_smaller_valid_divisors(self):
        puzzle = next(p for seed in range(50) if not (p := generate("gemeinsamer-teiler",seed,"mittel")).analysis["unique"])
        factor = puzzle.solution["Zahl"]
        smaller = next(n for n in range(2,factor) if factor%n==0)
        self.assertEqual(puzzle.check({"Zahl":smaller}),("correct",[]))
        self.assertEqual(puzzle.check({"Zahl":1})[0],"wrong")

    def test_machine_offers_distinguishable_rules_and_consistent_measurements(self):
        puzzle = generate("unbekannte-maschine",42,"schwer")
        view = puzzle.view
        fingerprints = {tuple(FUNCTIONS[i][1](a,b) for a,b in product(range(5),repeat=2))
                        for i in view["options"]}
        self.assertEqual(len(fingerprints),len(view["options"]))
        func = FUNCTIONS[view["options"][puzzle.solution["Regel"]]][1]
        for a,b,result in view["samples"]:
            self.assertEqual(func(a,b),result)

    def test_balance_rows_are_exact_and_only_medium_allows_trials(self):
        for level in ("mittel","schwer"):
            puzzle = generate("balkenwaage",42,level)
            weights = [puzzle.solution[k] for k in puzzle.view["symbols"]]
            for row in puzzle.view["scales"]:
                difference = sum((a-b)*w for a,b,w in zip(row["left"],row["right"],weights))
                self.assertEqual(difference,row["grams_right"]-row["grams_left"])
            self.assertEqual(puzzle.view["experiment"],level=="mittel")

    def test_cube_choices_include_one_rotation_and_reject_reflections(self):
        for seed in range(12):
            puzzle = generate("wuerfelnetz",seed,"schwer")
            net = puzzle.view["net"]
            normals = fold_net({(r,c) for r,c,_ in net})
            faces = {letter:normals[r,c] for r,c,letter in net}
            valid = [i for i,(top,left,right) in enumerate(puzzle.view["options"])
                     if cross(faces[left],faces[right])==faces[top]]
            self.assertEqual(valid,[puzzle.solution["Würfel"]])
