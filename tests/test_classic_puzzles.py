from dataclasses import replace
from itertools import combinations
import json
from random import Random
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from raetselkalender.catalog import BY_ID, generate
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint
from raetselkalender.classic_puzzles import REGION_CELLS, arithmetic_result, maze_route, profession_matches, region_covers, unique_symbol_regions
from raetselkalender.generators import lines
from raetselkalender.puzzle import LogicalProofMissing


class ClassicPuzzlesTests(unittest.TestCase):
    def test_reproducibility_and_goals(self):
        for level in ("mittel", "schwer"):
            for seed in range(12):
                for kind in ("magisches-quadrat", "handwerklich-begabt", "labyrinth", "teilbarkeit", "rechenchaos"):
                    p = generate(kind, seed, level)
                    self.assertEqual(p.check(p.solution)[0], "correct")
                    self.assertEqual(p.export(True), generate(kind, seed, level).export(True))

    def test_magic_has_25_distinct_numbers_and_both_diagonal_sums(self):
        p = generate("magisches-quadrat", 42, "schwer")
        self.assertEqual(set(p.solution.values()), set(range(1, 26)))
        diagonals = [tuple(f"{i},{i}" for i in range(5)), tuple(f"{i},{4-i}" for i in range(5))]
        self.assertTrue(all(sum(p.solution[key] for key in group) == 65 for group in lines(5) + diagonals))
        self.assertTrue(p.analysis["logical_solvable"])

    def test_people_use_all_four_clues(self):
        for level, rows, cols in (("mittel", 7, 9), ("schwer", 10, 12)):
            p = generate("handwerklich-begabt", 42, level)
            v = p.view
            self.assertEqual((v["rows"], v["cols"], len(v["board"])), (rows, cols, rows*cols))
            self.assertEqual(tuple(profession_matches(v["board"], cols, v["clues"])), (p.solution["answer"],))
            for subset in combinations(v["clues"], 3):
                self.assertGreaterEqual(len(tuple(profession_matches(v["board"], cols, subset))), 2)
            self.assertEqual(p.check({"answer": 0})[0], "wrong")

    def test_maze_does_not_accept_jumps_or_wall_crossings(self):
        for level, size, min_path in (("mittel", 15, 43), ("schwer", 21, 67)):
            p = generate("labyrinth", 42, level)
            links = p.view["links"]
            path = p.solution["path"]
            self.assertEqual((p.view["size"], len(links)), (size, size*size))
            self.assertGreaterEqual(len(path), min_path)
            self.assertEqual(p.check({"path": path[:-1]})[0], "incomplete")
            self.assertEqual(p.check({"path": (0, len(links)-1)})[0], "wrong")
            blocked = next(index for index in path[1:-1] if maze_route(links, 0, size*size-1, {index}))
            alternate = maze_route(links, 0, size*size-1, {blocked})
            self.assertEqual(p.check({"path": alternate})[0], "correct")
            self.assertGreaterEqual(sum(len(links[index]) >= 3 for index in path), len(path)//4)

    def test_maze_has_open_rooms_with_several_exits(self):
        for level, width, minimum in (("mittel", 3, 2), ("schwer", 4, 3)):
            p = generate("labyrinth", 42, level)
            size, links = p.view["size"], p.view["links"]
            rooms = 0
            for row in range(size-width):
                for col in range(size-width):
                    room = {r*size+c for r in range(row, row+width) for c in range(col, col+width)}
                    inner_edges = sum(other in room for cell in room for other in links[cell])
                    exits = sum(any(other not in room for other in links[cell]) for cell in room)
                    rooms += inner_edges == 4*width*(width-1) and exits >= 3
            self.assertGreaterEqual(rooms, minimum)

    def test_checkpoints_use_saved_grid_version(self):
        for kind in ("handwerklich-begabt", "labyrinth"):
            for version in (1, 2, 3):
                puzzle = generate(kind, 42, "schwer", classic_grid_version=version)
                state = {"entries": puzzle.solution}
                saved = json.loads(pack_checkpoint(puzzle, state, [], {}))
                if version == 1:
                    saved[4].clear()  # Before the larger grids there was no version option.
                key, seed, level, options, progress = unpack_checkpoint(json.dumps(saved))
                self.assertEqual(options, {"classic_grid_version": version})
                self.assertEqual(progress[0], state)
                self.assertEqual(generate(key, seed, level, **options).export(True), puzzle.export(True))

    def test_region_labels_are_interchangeable_without_locked_tiles(self):
        p = generate("teilbarkeit", 42, "schwer")
        masks = unique_symbol_regions(p.view["board"])
        self.assertEqual(len(tuple(region_covers(masks))), 1)
        self.assertEqual(set(p.solution), {str(i) for i in REGION_CELLS})
        alternate = {key: (value+1) % 4 for key, value in p.solution.items()}
        self.assertEqual(p.check(alternate)[0], "correct")
        alternate[next(iter(alternate))] = (next(iter(alternate.values()))+1) % 4
        self.assertEqual(p.check(alternate)[0], "wrong")

    def test_math_uses_all_four_remapped_operations(self):
        p = generate("rechenchaos", 42, "schwer")
        mapping = p.view["mapping"]
        self.assertTrue(all(i != op for i, op in enumerate(mapping)))
        self.assertEqual({symbol for _, symbol, _ in p.view["tasks"]}, set(range(4)))
        for i, (a, sign, b) in enumerate(p.view["tasks"]):
            operation = mapping[sign]
            self.assertEqual(p.solution[str(i)], arithmetic_result(a, b, operation))
            if operation == 3:
                self.assertEqual(a % b, 0)

    def test_chess_exhaustion_retries_with_the_next_seed(self):
        puzzle = SimpleNamespace(analysis={}, view={})

        def verify(seed, level):
            if seed == 42:
                raise LogicalProofMissing("Keine passende Stellung")
            return puzzle

        item = replace(BY_ID["schachraetsel"], generator=verify, dependency=None)
        observed = []
        with patch.dict(BY_ID, {"schachraetsel": item}), patch("raetselkalender.catalog.stockfish_path", return_value="/verified"):
            generate("schachraetsel", 42, "schwer", on_attempt=lambda n, seed: observed.append((n, seed)))
        self.assertEqual(observed, [(1, 42), (2, Random(42).getrandbits(48))])
        self.assertEqual(puzzle.seed, 42)
