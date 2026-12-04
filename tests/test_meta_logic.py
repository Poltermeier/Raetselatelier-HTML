import json
import unittest

from raetselkalender.catalog import generate
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint
from raetselkalender.meta_logic import (
    GENERATORS, counterexample, equation_signatures, first_invalid, holds, mutate,
    mutation_path, mutation_route_profile, mutation_start, mutation_won, repair_options, replay_mutation,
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

    def test_new_mutations_are_necessary_for_physical_reachability(self):
        for level in ("mittel", "schwer"):
            for seed in (18, 42, 49):
                with self.subTest(level=level, seed=seed):
                    puzzle = generate("regelmutation", seed, level)
                    view = puzzle.view
                    start = mutation_start(view)
                    end = replay_mutation(view, puzzle.solution["commands"])
                    self.assertTrue(mutation_won(view, (*end[:-1], 0)))
                    for index in range(3):
                        self.assertIsNone(mutation_path(view, start, disabled_switch=index))

    def test_branched_layouts_cover_more_board_and_vary_the_switch_order(self):
        for level, cells, branches, area in (("mittel", 17, 2, 26), ("schwer", 21, 3, 34)):
            orders, boards, repeat = set(), set(), set()
            for seed in range(24):
                puzzle = generate("regelmutation", seed, level)
                view, path = puzzle.view, puzzle.solution["commands"]
                boards.add((view["rows"], view["cols"], view["start"], view["switches"], view["walls"]))
                metrics = mutation_route_profile(view, path)
                self.assertTrue(all(measured >= minimum for measured, minimum in zip(metrics, (cells, branches, area))))
                state = mutation_start(view)
                order = []
                for command in path:
                    following = mutate(view, state, command)
                    order.extend(i for i in range(3) if (following[-1] ^ state[-1]) & (1 << i))
                    state = following
                orders.add(tuple(order))
                repeat.add(puzzle.analysis["repeated_swap_required"])
            self.assertEqual(len(boards), 24)
            self.assertGreaterEqual(len(orders), 3)
            self.assertEqual(repeat, {False, True})

    def test_wall_switch_toggles_on_each_entry_in_new_layouts(self):
        view = dict(rows=3, cols=4, walls=(), switches=(5, 6, 1), initial=(0, 0, 0),
                    interaction=False, meta_version=3)
        state = mutate(view, mutation_start(view), 1)
        self.assertEqual(state, (1, 0, 0, 1, 4))
        state = mutate(view, state, 3)
        self.assertEqual(mutate(view, state, 1), (1, 0, 0, 0, 4))

    def test_existing_version_two_checkpoint_replays_original_wall_phase(self):
        legacy = generate("regelmutation", 42, "mittel", meta_version=2)
        key, seed, level, options, _ = unpack_checkpoint(pack_checkpoint(legacy, {}, [], {}))
        self.assertEqual(options, {"meta_version": 2})
        self.assertNotEqual(generate(key, seed, level).view, legacy.view)
        self.assertEqual(generate(key, seed, level, **options).export(True), legacy.export(True))

    def test_diagonal_wall_jump_depends_on_both_rules_on_hard(self):
        view = dict(rows=4, cols=4, walls=(5,), switches=(1, 2, 3), initial=(0, 0, 0),
                    interaction=True, meta_version=2)
        for enabled in (0, 1, 2):
            self.assertIsNone(mutate(view, (0, 0, 0, 0, enabled), 7))
        self.assertEqual(mutate(view, (0, 0, 0, 0, 3), 7), (10, 0, 0, 0, 3))
        self.assertIsNone(mutate(dict(view, interaction=False), (0, 0, 0, 0, 3), 7))

    def test_existing_checkpoints_keep_the_original_layout(self):
        for kind in ("regelmutation", "unzuverlaessiger-solver"):
            legacy = generate(kind, 42, "mittel", meta_version=1)
            raw = json.loads(pack_checkpoint(legacy, {}, [], {}))
            raw[4].clear()
            key, seed, level, options, _ = unpack_checkpoint(json.dumps(raw))
            self.assertEqual(options, {"meta_version": 1})
            self.assertEqual(generate(key, seed, level, **options).export(True), legacy.export(True))
            self.assertNotEqual(generate(key, seed, level).solution, legacy.solution)

    def test_solver_always_has_choices_before_and_after_the_first_invalid_step(self):
        for level, given_count, choices in (("mittel", 4, 6), ("schwer", 5, 8)):
            for seed in range(20):
                with self.subTest(level=level, seed=seed):
                    puzzle = generate("unzuverlaessiger-solver", seed, level)
                    chain = puzzle.view["chain"]
                    self.assertEqual(puzzle.view["premises"], given_count)
                    self.assertEqual(len(chain), given_count + choices)
                    invalid, _ = first_invalid(chain, given_count)
                    self.assertGreater(invalid, given_count)
                    self.assertLess(invalid, len(chain) - 1)
                    self.assertEqual(puzzle.solution["index"], invalid)
                    trusted = (*chain[:invalid], *chain[invalid+1:])
                    self.assertEqual(sum(counterexample(chain[:given_count], step) is None
                                         for step in trusted[given_count:]), choices - 1)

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
