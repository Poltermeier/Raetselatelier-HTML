import unittest

from raetselkalender.catalog import generate
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint
from raetselkalender.planning_ui import TIMELINES, visible_actors
from raetselkalender.planning import (
    GENERATORS, LADDER, ROBOT, TICKS, TIME, compile_program, execute, onward, replay, run_program, time_step, word_graph,
)


class PlanningTests(unittest.TestCase):
    def test_seed_and_checkpoint(self):
        for kind in GENERATORS:
            for level in ("mittel", "schwer"):
                for seed in (0, 42, 426):
                    with self.subTest(kind=kind, level=level, seed=seed):
                        p = generate(kind, seed, level)
                        self.assertEqual(p.check(p.solution)[0], "correct")
                        self.assertNotEqual(p.check({})[0], "correct")
                        progress = {"activity": {"path": p.solution["path"][:2]}}
                        key, number, difficulty, options, (saved, _, _) = unpack_checkpoint(
                            pack_checkpoint(p, progress, [], {}))
                        restored = generate(key, number, difficulty, **options)
                        self.assertEqual(saved, progress)
                        self.assertEqual(restored.view, p.view)
                        self.assertEqual(restored.solution, p.solution)

    def test_program_alternatives_and_syntax(self):
        p = generate(ROBOT, 42, "mittel")
        self.assertEqual(len(p.view["boards"]), 2)
        code = p.solution["path"]
        alternative = ["×32", "F", "ƒ", *code[1:]]
        self.assertEqual(p.check({"path": alternative})[0], "correct")
        for bad in (alternative + ["↑"], ["F", "ƒ", "F"], ["×32"], ["?▧"], ["+"],
                    ["?", "↑"], ["×32", "×32", "↑"], ["F"], ["?◆", "?●", "↑"]):
            self.assertEqual(p.check({"path": bad})[0], "wrong")

    def test_repeat_sections_and_routines(self):
        for count in range(2, 33):
            code, sub = compile_program([f"×{count}", "F", "end", "×2", "↶", "ƒ", "×3", "↑"])
            self.assertEqual(code, [(None, "F")]*count + [(None, "↶")]*2)
            self.assertEqual(sub, [(None, "↑")]*3)
        for bad in (["×1", "↑"], ["×33", "↑"], ["×2", "end"], ["end"], ["×2", "×3", "↑"]):
            self.assertIsNone(compile_program(bad))

    def test_robot_directions_and_cargo(self):
        board = dict(start=20, facing=0, floor=[20, 19, 21, 29], turns=[], box=20, goal=29)
        code = ["?↑", "↑", "?←", "+", "?→", "↺", "?+", "↑", "−"]
        trace, result = execute(board, *compile_program(code))
        self.assertEqual(result, "ok")
        self.assertEqual([step[-1] for step in trace[1:]], ["+", "↺", "↑", "−"])

    def test_program_needs_delivery_on_all_four_boards(self):
        p = generate(ROBOT, 42, "schwer")
        code = p.solution["path"]
        self.assertEqual(len(run_program(p.view, code)), 4)
        self.assertEqual(p.check({"path": code[:-2]})[0], "wrong")
        p.view["boards"][-1]["goal"] = -1
        self.assertEqual(p.check(p.solution)[0], "wrong")

    def test_time_loops_replay_and_validate_old_moves(self):
        for level, count in (("mittel", 3), ("schwer", 4)):
            p = generate(TIME, 42, level)
            v, path = p.view, p.solution["path"]
            self.assertEqual(v["loops"], count)
            self.assertEqual(replay(v, path[:TICKS])[0], [v["start"]]*2)
            self.assertEqual(replay(v, path[:TICKS+1])[0][0], replay(v, path[:1])[0][0])
            self.assertEqual(p.check({"path": path[-(len(path) % TICKS or TICKS):]})[0], "wrong")
            self.assertEqual(p.check({"path": ["↑"]*TICKS})[0], "wrong")
            self.assertEqual(p.check({"path": ["·"]*(TICKS*count+1)})[0], "wrong")
            self.assertEqual(p.check({"path": path[:-1]})[0], "incomplete")
        p = generate(TIME, 42, "mittel")
        path = p.solution["path"]
        # The final actor can move first and wait at the first gate instead.
        self.assertEqual(p.check({"path": path[:24] + path[27:29] + path[24:27] + path[29:]})[0], "correct")

    def test_only_latest_actor_is_visible_per_tile(self):
        self.assertEqual(len(set(TIMELINES)), 4)
        self.assertEqual(visible_actors([10, 10, 10, 10]), {10: 3})
        self.assertEqual(visible_actors([10, 11, 10, 12]), {10: 2, 11: 1, 12: 3})

    def test_door_uses_positions_before_move(self):
        v = dict(floor=[10, 11, 12], doors=[12], plates=[11])
        self.assertIsNone(time_step(v, [10, 10], "↑", 0))
        v.update(floor=[10, 11, 19, 20], doors=[20])
        self.assertIsNone(time_step(v, [10, 19], "→", 1))
        self.assertEqual(time_step(v, [11, 19], "→", 1), 20)

    def test_ladder_accepts_other_routes_and_rejects_dead_ends(self):
        for level in ("mittel", "schwer"):
            p = generate(LADDER, 42, level)
            v = p.view
            path = p.solution["path"]
            self.assertEqual(path, onward(v, []))
            self.assertIn(len(path), range(4, 7) if level == "mittel" else range(8, 13))
            other = next(w for w in word_graph()[v["start"]] if w != path[0] and onward(v, [w]))
            self.assertEqual(p.check({"path": [other]})[0], "incomplete")
            self.assertEqual(p.check({"path": [other] + onward(v, [other])})[0], "correct")
            for bad in ([other, v["start"]], ["zzzzz"], [v["goal"]], ["wiese"]):
                self.assertEqual(p.check({"path": bad})[0], "wrong")
