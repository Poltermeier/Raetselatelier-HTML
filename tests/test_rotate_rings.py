import json
import unittest

from raetselkalender.catalog import generate
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint
from raetselkalender.rotate_rings import (SLOTS, blockers, next_release, release_plan, settle, solve, turn,
                                          turnable, waves)


def board(*kinds, links=((0, 1),), rods=()):
    """A tiny hand-made board: ring 0 left of ring 1, crossings on slots 1/11 and 5/7."""
    rings = [{"x": 100 + 60*i, "y": 100, "kind": kind, "name": "AB"[i]} for i, kind in enumerate(kinds)]
    return dict(rings=rings, rods=list(rods), neighbours=[[1], [0]],
                links=[{"rings": link, "cover": ((1, 11), (5, 7)), "points": ((0, 0), (0, 0))} for link in links])


class RotateRingsTests(unittest.TestCase):
    def test_link_opens_with_either_gap_and_rods_need_the_own_gap(self):
        view = board("normal", "normal", rods=[{"line": (0, 0, 0, 0), "rings": {1: (0, 6)}}])
        present = [True, True]
        self.assertEqual(blockers(view, [0, 0], present, 0), [("link", 1)])
        self.assertEqual(blockers(view, [1, 0], present, 0), [])
        self.assertEqual(blockers(view, [0, 5], present, 0), [])
        # Ring B's gap on the crossing frees A, but B still hangs on the rod.
        self.assertEqual(blockers(view, [0, 5], present, 1), [("rod", 0)])
        self.assertEqual(settle(view, [0, 5], present), ([False, True], [0]))
        self.assertEqual(settle(view, [0, 6], [False, True]), ([False, False], [1]))

    def test_rigid_double_locked_and_gear_rings(self):
        view = board("rigid", "double")
        self.assertIsNone(turn(view, [0, 0], [True, True], 0, 1))
        # A double ring with gaps on 1 and 7 opens the crossing on its 7 side.
        self.assertEqual(blockers(view, [0, 1], [True, True], 0), [])
        locked = board("locked", "key")
        locked["rings"][0]["key"], locked["rings"][1]["lock"] = 1, 0
        self.assertFalse(turnable(locked, [True, True], 0))
        self.assertTrue(turnable(locked, [True, False], 0))
        gear = board("gear", "normal")
        orient, _ = turn(gear, [0, 0], [True, True], 0, 1)
        self.assertEqual(orient, [SLOTS-1, 1])

    def test_generated_boards_are_solvable_and_levels_differ(self):
        for level in ("mittel", "schwer"):
            kinds = set()
            for seed in range(40):
                with self.subTest(level=level, seed=seed):
                    p = generate("rotate-rings", seed, level)
                    view = p.view
                    present = [True] * len(view["rings"])
                    self.assertEqual(settle(view, view["initial"], present)[1], [])
                    self.assertEqual(p.check(p.solution), ("correct", []))
                    kinds |= {ring["kind"] for ring in view["rings"]}
                    self.assertGreaterEqual(waves(view, view["initial"]), 3 if level == "mittel" else 4)
                    self.assertEqual(len(view["rings"]), 8 if level == "mittel" else 12)
                    self.assertEqual(len(view["rods"]), 1 if level == "mittel" else 2)
                    for link in view["links"]:
                        if "gear" == view["rings"][link["rings"][0]]["kind"]:
                            self.assertNotEqual(view["rings"][link["rings"][1]]["kind"], "gear")
            expected = {"normal", "double", "rigid", "locked", "key"} | ({"gear"} if level == "schwer" else set())
            self.assertEqual(kinds, expected)

    def test_any_order_is_accepted_and_partial_play_is_incomplete(self):
        p = generate("rotate-rings", 11, "mittel")
        moves = list(p.solution.values())
        self.assertEqual(p.check(dict(enumerate(moves[:-1])))[0], "incomplete")
        self.assertEqual(p.check({0: (0, 2)}), ("invalid", []))
        # A detour of one full turn on a free ring still ends with every ring off the board.
        ring = next(i for i, r in enumerate(p.view["rings"]) if r["kind"] == "normal")
        detour = [(ring, 1)] * SLOTS + moves
        self.assertEqual(p.check(dict(enumerate(detour)))[0], "correct")
        # Another player's order, found from a later position, also clears the board.
        state = p.replay(moves[:3])
        rest = solve(p.view, *state)
        self.assertEqual(p.check(dict(enumerate(moves[:3] + rest))), ("correct", []))

    def test_hint_plan_frees_the_named_ring(self):
        for level in ("mittel", "schwer"):
            p = generate("rotate-rings", 5, level)
            view = p.view
            orient, present = list(view["initial"]), [True] * len(view["rings"])
            _, index, plan = next_release(view, orient, present)
            self.assertIsNotNone(release_plan(view, orient, present, index))
            for ring in sorted(plan, key=lambda i: view["rings"][i]["kind"] != "gear"):
                orient[ring] = plan[ring]
            self.assertFalse(settle(view, orient, present)[0][index])

    def test_seed_reproducibility_and_checkpoint(self):
        for level in ("mittel", "schwer"):
            first, second = generate("rotate-rings", 99, level), generate("rotate-rings", 99, level)
            self.assertEqual((first.view, first.solution), (second.view, second.solution))
            state = {"activity": {"orient": [1, 2], "present": [True, False], "moves": [[0, 1]]}}
            key, seed, saved_level, options, progress = unpack_checkpoint(pack_checkpoint(first, state, [], {}))
            self.assertEqual((key, seed, saved_level, options), ("rotate-rings", 99, level, {}))
            self.assertEqual(json.loads(json.dumps(progress[0])), state)


if __name__ == "__main__":
    unittest.main()
