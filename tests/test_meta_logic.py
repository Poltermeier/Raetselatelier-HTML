import unittest

from raetselkalender.catalog import generate
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint
from raetselkalender.meta_logic import (
    GENERATORS, counterexample, equation_signatures, first_invalid, holds, mutate,
    mutation_path, mutation_start, repair_options, replay_mutation,
)


class MetaLogicTests(unittest.TestCase):
    def test_seeded_generators_and_checkpoint_round_trip(self):
        for kind in GENERATORS:
            for level in ("mittel", "schwer"):
                for seed in (0, 42, -7, 987654321):
                    with self.subTest(kind=kind, level=level, seed=seed):
                        puzzle = generate(kind, seed, level)
                        state = {"activity": {"entries": puzzle.solution}}
                        args = unpack_checkpoint(pack_checkpoint(puzzle, state, [], {}))
                        restored = generate(args[0], args[1], args[2], **args[3])
                        self.assertEqual(restored.export(True), puzzle.export(True))
                        self.assertEqual(args[4][0], state)
                        self.assertEqual(restored.check(puzzle.solution), ("correct", []))

    def test_mutation_applies_on_entry_and_swap_changes_rotation(self):
        view = dict(rows=2, cols=3, walls=(4,), switches=(1, 2, 3), initial=(0, 0, 0), interaction=True)
        first = mutate(view, mutation_start(view), 1)
        self.assertEqual(first, (1, 1, 0, 0, 1))
        second = mutate(view, first, 2)
        self.assertEqual(second, (2, 1, 3, 0, 3))
        self.assertIsNone(replay_mutation(view, (True,)))
        puzzle = generate("regelmutation", 42, "schwer")
        route = puzzle.solution["commands"]
        self.assertEqual(len(route), len(mutation_path(puzzle.view, mutation_start(puzzle.view))))
        self.assertEqual(puzzle.check({"commands": route[:1]})[0], "incomplete")

    def test_repair_rejects_contradictions_and_accepts_all_optima(self):
        for level, minimum in (("mittel", 1), ("schwer", 2)):
            puzzle = generate("widerspruchsmechanik", 42, level)
            view = puzzle.view
            options = list(repair_options(view["coefficients"], view["right"]))
            self.assertNotIn(view["right"], equation_signatures(view["coefficients"]))
            self.assertEqual(min(cost for cost, _ in options), minimum)
            for cost, candidate in options:
                self.assertEqual(puzzle.check({"right": candidate})[0] == "correct", cost == minimum)
            if level == "schwer":
                ambiguous = next(candidate for candidate, models in equation_signatures(view["coefficients"]).items()
                                 if len(models) > 1 and sum(a != b for a, b in zip(candidate, view["right"])) <= minimum)
                self.assertEqual(puzzle.check({"right": ambiguous})[0], "wrong")

    def test_false_inference_is_refuted_by_a_model_of_earlier_statements(self):
        premises = (("all", 0, 1), ("some", 1, 2))
        invalid = ("some", 0, 2)
        model = counterexample(premises, invalid)
        self.assertTrue(all(holds(rule, model) for rule in premises))
        self.assertFalse(holds(invalid, model))
        self.assertEqual(first_invalid((*premises, invalid), 2)[0], 2)
        puzzle = generate("unzuverlaessiger-solver", 42, "schwer")
        self.assertEqual(puzzle.check(dict(puzzle.solution, objects=[0] * puzzle.view["slots"]))[0], "wrong")
        self.assertEqual(puzzle.check(dict(puzzle.solution, objects=puzzle.solution["objects"][::-1]))[0], "correct")
