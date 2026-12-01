import unittest
from itertools import combinations, product
from math import gcd

from raetselkalender.catalog import generate, puzzle_levels
from raetselkalender.chess_annotations import chess_arrow_polygon
from raetselkalender.einstein_grid import EinsteinRelations
from raetselkalender.logic_lab import FUNCTIONS, GENERATORS, cross, divisor_divisions, fold_net
from raetselkalender.solver import deduce
from raetselkalender.strategy_games import (
    BLOCK, EMPTY, SIZES, TITLES, QuoridorState, StrategyGame, engine_move, hex_won,
    legal_wall, pawn_moves,
)


class StrategyGameTests(unittest.TestCase):
    def test_chess_annotation_has_one_broad_arrowhead_and_a_thick_shaft(self):
        arrow = chess_arrow_polygon((10,70),(10,10),60)
        points = list(zip(arrow[::2],arrow[1::2]))
        self.assertEqual(points[3],(10,10))
        shaft_width = abs(points[0][0]-points[-1][0])
        head_width = abs(points[2][0]-points[4][0])
        self.assertGreater(shaft_width,12)
        self.assertGreater(head_width,shaft_width*2)

    def test_knight_annotation_uses_a_right_angle_and_preserves_the_destination(self):
        arrow = chess_arrow_polygon((0,0),(120,60),60)
        points = list(zip(arrow[::2],arrow[1::2]))
        self.assertEqual(len(points),9)
        self.assertEqual(points[4],(120,60))
        self.assertAlmostEqual(points[0][1],points[1][1])
        self.assertAlmostEqual(points[1][0],points[2][0])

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
        self.assertEqual((game.size,game.board.count(0),game.board.count(1)),(6,2,2))
        self.assertFalse(game.play((31,25,33)))
        self.assertTrue(game.play((31,25,31)))
        self.assertEqual(game.board[25],0)
        self.assertEqual(game.board[31],BLOCK)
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

    def test_reversi_flips_all_eight_lines_on_the_same_turn(self):
        game = StrategyGame("reversi",42,"mittel")
        self.assertEqual(game.turn,0)
        board = [EMPTY]*64
        for dr,dc in product((-1,0,1),repeat=2):
            if dr or dc:
                board[(3+dr)*8+3+dc] = 1
                board[(3+2*dr)*8+3+2*dc] = 0
        game.board = tuple(board)
        self.assertTrue(game.play(27))
        self.assertEqual(game.board.count(1),0)

    def test_each_engine_returns_legal_moves_in_both_difficulties(self):
        for variant, level in product(TITLES,("mittel","schwer")):
            with self.subTest(variant=variant, level=level):
                game = StrategyGame(variant,42,level)
                for _ in range(4):
                    self.assertTrue(game.play(engine_move(game)))


class LogicLabTests(unittest.TestCase):
    def test_einstein_pair_excludes_the_rest_of_its_row_and_column(self):
        groups = (("Haus 1","Haus 2"),("Ada","Ben"),("Saft","Tee"))
        relations = EinsteinRelations(groups,{("Saft","Ada"):True})
        self.assertIs(relations.match("Saft","Ada"),True)
        self.assertIs(relations.match("Tee","Ada"),False)
        self.assertIs(relations.match("Saft","Ben"),False)
        self.assertIsNone(relations.match("Tee","Ben"))
        self.assertIsNone(relations.match("Saft","Haus 1"))

    def test_einstein_transfers_matches_and_exclusions_to_other_blocks(self):
        groups = (("Haus 1","Haus 2"),("Ada","Ben"),("Saft","Tee"))
        marks = {("Saft","Ada"):True,("Ada","Haus 2"):True,("Tee","Haus 2"):False}
        relations = EinsteinRelations(groups,marks)
        self.assertIs(relations.match("Saft","Haus 2"),True)
        self.assertIs(relations.match("Tee","Haus 2"),False)
        self.assertEqual(relations.house_assignments(groups[0]),{"Ada":1,"Saft":1})
        del marks["Ada","Haus 2"]
        edited = EinsteinRelations(groups,marks)
        self.assertIsNone(edited.match("Saft","Haus 2"))
        self.assertEqual(edited.house_assignments(groups[0]),{})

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

    def test_balance_inequalities_have_one_solution_and_only_medium_allows_trials(self):
        for level in ("mittel","schwer"):
            puzzle = generate("balkenwaage",42,level)
            keys = puzzle.view["symbols"]
            candidates = list(product(*(sorted(puzzle.model.domains[k]) for k in keys)))
            for row in puzzle.view["scales"]:
                coefficients = tuple(a-b for a,b in zip(row["left"],row["right"]))
                threshold = row["grams_right"]-row["grams_left"]
                candidates = [weights for weights in candidates
                              if (sum(a*b for a,b in zip(coefficients,weights))-threshold)*row["tilt"]>0]
            self.assertEqual(candidates,[tuple(puzzle.solution[k] for k in keys)])
            self.assertEqual(puzzle.view["experiment"],level=="mittel")

    def test_common_divisor_levels_increase_in_scale_and_required_deductions(self):
        levels = {
            "leicht": (4, 112),
            "mittel": (500, 14_999),
            "schwer": (100_001, 999_999),
            "profi": (1_000_000, 15_999_999),
        }
        self.assertEqual(puzzle_levels("gemeinsamer-teiler"), tuple(levels))
        for level, (low, high) in levels.items():
            for seed in range(12):
                with self.subTest(level=level, seed=seed):
                    puzzle = generate("gemeinsamer-teiler", seed, level)
                    values = puzzle.view["numbers"]
                    factor = puzzle.solution["Zahl"]
                    self.assertEqual(len(values), 6)
                    self.assertEqual(len(set(values)), 6)
                    self.assertTrue(all(low <= value <= high for value in values))
                    self.assertEqual(gcd(*values), factor)
                    self.assertEqual(puzzle.check(puzzle.solution), ("correct", []))
                    self.assertEqual(puzzle.check({"Zahl": factor + 1})[0], "wrong")
                    if level in ("mittel", "schwer"):
                        self.assertTrue(all(factor % small for small in (2, 3, 5)))
                        self.assertTrue(all(b % a and b - a > factor for a, b in combinations(sorted(values), 2)))
                        steps = range(3, 5) if level == "mittel" else range(5, 9)
                        self.assertIn(divisor_divisions(*values[:2]), steps)
                    if level == "profi":
                        self.assertTrue(all(gcd(a, b) > factor for a, b in combinations(values, 2)))

    def test_hard_missing_number_puzzles_use_real_fractions(self):
        forms = [generate("fehlende-zahl",seed,"schwer") for seed in range(16)]
        self.assertTrue(any(p.view["fraction_parts"] for p in forms))
        self.assertTrue(any("x²" in p.view["prompt"] for p in forms))

    def test_pattern_options_keep_all_layers_and_change_distinct_features(self):
        for level,layers in (("mittel",2),("schwer",3)):
            puzzle = generate("mustervervollstaendigung",42,level)
            view = puzzle.view
            answer = view["options"][puzzle.solution["Teil"]]
            self.assertEqual(len(answer),layers)
            self.assertEqual(len(view["options"]),len(set(view["options"])))
            self.assertTrue(all(sum(a!=b for a,b in zip(option,answer))==1 for option in view["options"] if option!=answer))

    def test_cube_choices_include_one_rotation_and_reject_reflections(self):
        for seed in range(12):
            puzzle = generate("wuerfelnetz",seed,"schwer")
            net = puzzle.view["net"]
            normals = fold_net({(r,c) for r,c,_ in net})
            faces = {letter:normals[r,c] for r,c,letter in net}
            valid = [i for i,(top,left,right) in enumerate(puzzle.view["options"])
                     if cross(faces[left],faces[right])==faces[top]]
            self.assertEqual(valid,[puzzle.solution["Würfel"]])
