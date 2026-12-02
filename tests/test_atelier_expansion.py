import unittest

from raetselkalender.assistance import model_hint
from raetselkalender.catalog import generate
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint
from raetselkalender.network_puzzles import TOPOLOGY_FAMILIES, edge_key, graph_neighbors, resilient
from raetselkalender.puzzle import Puzzle
from raetselkalender.solver import Model, Table
from raetselkalender.switch_matrix import solve_switches, switch_basis


class AtelierExpansionTests(unittest.TestCase):
    def test_graph_families_use_rules_instead_of_solution_tables(self):
        for level in ("mittel", "schwer"):
            families = set()
            for seed in range(16):
                p = generate("netzwerktopologie", seed, level)
                families.add(p.view["family"])
                self.assertTrue(p.analysis["mathematically_unique"])
                self.assertFalse(any(isinstance(rule, Table) for rule in p.model.constraints))
                active = [edge for edge in p.view["edges"] if p.solution[edge_key(*edge)]]
                self.assertTrue(resilient(graph_neighbors(p.view["positions"], active), active))
            self.assertEqual(families, TOPOLOGY_FAMILIES.keys())
            for family in families:
                chosen = generate("netzwerktopologie", 42, level, family=family)
                self.assertEqual(chosen.view["family"], family)
                self.assertEqual(chosen.view["requested_family"], family)

    def test_mathematical_proof_does_not_certify_an_opaque_table_as_didactic(self):
        p = Puzzle("test", "", "", Model({"x": {0, 1}}, [Table(("x",), ((1,),))]), {"x": 1}, {}, {}, 1, "mittel")
        p.certify()
        self.assertTrue(p.analysis["mathematically_unique"])
        self.assertFalse(p.analysis["didactic_logical"])

    def test_spatial_hints_still_work_without_the_sample_solution(self):
        for key in ("aquarium", "battleships", "spiral-galaxien", "netzwerktopologie"):
            with self.subTest(key=key):
                p = generate(key, 42, "mittel")
                original = model_hint(p, {})
                self.assertIsNotNone(original)
                p.solution.clear()
                self.assertEqual(model_hint(p, {}), original)
                if key == "aquarium":
                    self.assertIn("Wasserfelder", original.reasoning)

    def test_switch_matrix_ranks_and_completion(self):
        for level in ("mittel", "schwer"):
            for seed in range(8):
                p = generate("schaltmatrix", seed, level)
                board, masks = p.view["initial"], p.view["masks"]
                self.assertNotEqual(board, 0)
                basis = switch_basis(masks)
                self.assertEqual(p.analysis["mathematically_unique"], len(basis) == len(masks))
                solution = solve_switches(board, basis)
                self.assertIsNotNone(solution)
                self.assertEqual(p.check(p.solution), ("correct", []))
                self.assertEqual(p.check(dict.fromkeys(p.solution, 0)), ("wrong", []))
                if level == "schwer":
                    self.assertGreater(len(set(p.view["switches"])), 1)

    def test_checkpoint_round_trips_typed_state_without_rounding(self):
        p = generate("aquarium", 42, "mittel")
        state = {"values": {("a", "b"): "1"}, "activity": {"board": 2**143+1},
                 "borders": {("h", 1, 2)}}
        extras = {"nonogram": (True, 2, False)}
        saved = pack_checkpoint(p, state, [state], extras)
        self.assertEqual(unpack_checkpoint(saved), (p.type_id, 42, "mittel", {}, (state, [state], extras)))
