from collections import Counter
import unittest

from raetselkalender.catalog import generate
from raetselkalender.generators import cell
from raetselkalender.network_puzzles import edge_key, flow_model, graph_neighbors, graph_distances, resilient
from raetselkalender.spatial_puzzles import orthogonal


class GeneratedBoards(unittest.TestCase):
    def board(self, name, level="mittel"):
        puzzle = generate(name, 426, level)
        self.assertTrue(puzzle.analysis["logical_solvable"])
        self.assertTrue(puzzle.analysis["unique"])
        self.assertEqual(puzzle.check(puzzle.solution)[0], "correct")
        return puzzle

    def test_galaxies_are_connected_and_rotationally_symmetric(self):
        puzzle = self.board("spiral-galaxien", "schwer")
        for index, (y, x) in enumerate(puzzle.view["centers"]):
            cells = {tuple(map(int, key.split(","))) for key, value in puzzle.solution.items() if value == index}
            self.assertEqual({(y-r, x-c) for r, c in cells}, cells)
            reached = {next(iter(cells))}
            while True:
                more = {p for start in reached for p in orthogonal(*start)} & cells
                if more <= reached:
                    break
                reached |= more
            self.assertEqual(reached, cells)

    def test_aquarium_levels_and_margin_totals(self):
        puzzle = self.board("aquarium", "schwer")
        tanks = puzzle.view["tanks"]
        for key, filled in puzzle.solution.items():
            r, _ = map(int, key.split(","))
            if filled:
                for other in tanks:
                    if tanks[key] == tanks[other] and int(other.split(",")[0]) >= r:
                        self.assertEqual(puzzle.solution[other], 1)
        for r, total in enumerate(puzzle.view["row_totals"]):
            self.assertEqual(total, sum(puzzle.solution[cell(r, c)] for c in range(puzzle.view["size"])))

    def test_fleet_has_correct_lengths_and_no_diagonal_contacts(self):
        puzzle = self.board("battleships", "schwer")
        remaining = {tuple(map(int, key.split(","))) for key, value in puzzle.solution.items() if value}
        lengths = []
        for r, c in remaining:
            self.assertFalse(any((r+dr, c+dc) in remaining for dr in (-1, 1) for dc in (-1, 1)))
        while remaining:
            r, c = min(remaining)
            dr, dc = (1, 0) if (r+1, c) in remaining else (0, 1)
            length = 0
            while (r, c) in remaining:
                remaining.remove((r, c))
                r, c = r+dr, c+dc
                length += 1
            lengths.append(length)
        self.assertEqual(Counter(lengths), Counter(puzzle.view["fleet"]))

    def test_network_survives_each_single_connection_failure(self):
        puzzle = self.board("netzwerktopologie", "schwer")
        edges = [edge for edge in puzzle.view["edges"] if puzzle.solution[edge_key(*edge)]]
        graph = graph_neighbors(puzzle.view["positions"], edges)
        self.assertTrue(resilient(graph, edges))
        self.assertEqual(len(graph_distances(graph, "A")), len(graph))

    def test_power_never_exceeds_capacity_and_supply_equals_demand(self):
        for difficulty, lines, multi_step in (("mittel", 15, 11), ("schwer", 23, 19)):
            views = []
            for seed in (0, 42, 426):
                with self.subTest(difficulty=difficulty, seed=seed):
                    puzzle = generate("stromnetz", seed, difficulty)
                    view = puzzle.view
                    views.append(view["edges"])
                    self.assertTrue(puzzle.analysis["logical_solvable"])
                    self.assertTrue(puzzle.analysis["unique"])
                    self.assertEqual(puzzle.check(puzzle.solution)[0], "correct")
                    self.assertEqual(len(puzzle.editable), lines)
                    balances = Counter()
                    saturated = unused = 0
                    for a, b in view["edges"]:
                        key = edge_key(a, b)
                        amount, capacity = puzzle.solution[key], view["capacities"][key]
                        self.assertGreater(capacity, 0)
                        self.assertLessEqual(amount, capacity)
                        saturated += amount == capacity
                        unused += amount == 0
                        balances[a] += amount
                        balances[b] -= amount
                    self.assertEqual(dict(balances), view["balances"])
                    self.assertGreaterEqual(saturated, 2)
                    self.assertGreaterEqual(unused, 2)
                    local = flow_model(view["edges"], view["capacities"], view["balances"])
                    immediate = set()
                    for rule in local.constraints:
                        choices = {key: local.domains[key].copy() for key in rule.keys}
                        rule.reduce(choices)
                        immediate.update(key for key, options in choices.items() if len(options) == 1)
                    self.assertGreaterEqual(lines - len(immediate), multi_step)
            self.assertGreater(len({tuple(edges) for edges in views}), 1)
