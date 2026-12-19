import json
import unittest

from raetselkalender.catalog import generate
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint
from raetselkalender.rotate_rings import (SLOTS, blockers, next_release, release_plan, settle, signed_steps, solve,
                                          turn, turnable, waves)


def board(*kinds, owner=0, rods=()):
    """A tiny hand-made board: ring A left of ring B, one socket between them on the owner ring."""
    rings = [{"x": 100 + 98*i, "y": 100, "kind": kind, "name": "AB"[i], "color": i} for i, kind in enumerate(kinds)]
    runner = 1 - owner
    cover = 4 if runner == 1 else 0  # the runner's slot that faces the owner
    return dict(rings=rings, rods=list(rods), neighbours=[[1], [0]],
                links=[{"rings": (owner, runner), "owner": owner, "runner": runner, "cover": cover,
                        "clip": (0, 0), "base": (0, 0)}])


class RotateRingsTests(unittest.TestCase):
    def test_socket_opens_with_the_runner_gap_and_blocks_its_owner(self):
        view = board("normal", "normal")
        present = [True, True]
        # B runs through A's socket: A cannot turn while B hangs in it.
        self.assertFalse(turnable(view, present, 0))
        self.assertTrue(turnable(view, present, 1))
        self.assertIsNone(turn(view, [0, 0], present, 0, 1))
        self.assertEqual(blockers(view, [0, 0], present, 0), [("link", 1)])
        # Only the runner's gap opens the socket, not the owner's.
        self.assertEqual(blockers(view, [4, 0], present, 0), [("link", 1)])
        self.assertEqual(blockers(view, [0, 4], present, 0), [])
        # With B out of the socket both rings are free and slide off together.
        self.assertEqual(settle(view, [0, 4], present), ([False, False], [0, 1]))
        # Once B has left, A can turn again.
        self.assertTrue(turnable(view, [True, False], 0))

    def test_rods_stop_gaps_until_one_of_their_rings_is_gone(self):
        rod = {"rings": (1, 2), "slots": (6, 2), "ends": ((0, 0), (0, 0))}
        view = board("normal", "normal")
        view["rings"].append({"x": 198, "y": 300, "kind": "normal", "name": "C", "color": 2})
        view["neighbours"].append([])
        view["rods"] = [rod]
        present = [True, True, True]
        # B's gap on 5 cannot turn counter-clockwise onto the rod end on 6.
        self.assertIsNone(turn(view, [0, 5, 0], present, 1, -1))
        self.assertIsNotNone(turn(view, [0, 5, 0], present, 1, 1))
        # From 5 to 4 is one clockwise step, away from the rod.
        self.assertEqual(signed_steps(view, present, 1, 5, 4), 1)
        # From 7 to 5 the short way passes the rod end on 6, so B goes six steps the other way round.
        self.assertEqual(signed_steps(view, present, 1, 7, 5), -6)
        self.assertEqual(signed_steps(view, [True, True, False], 1, 7, 5), 2)
        # Once ring C is gone, the rod falls away and B turns freely.
        self.assertIsNotNone(turn(view, [0, 5, 0], [True, True, False], 1, -1))

    def test_disc_double_and_ratchet_rings(self):
        view = board("disc", "double")
        self.assertIsNone(turn(view, [0, 0], [True, True], 0, 1))
        # A double ring with gaps on 0 and 4 lies open in the disc's socket.
        self.assertEqual(blockers(view, [0, 0], [True, True], 0), [])
        ratchet = board("ratchet", "normal", owner=1)
        ratchet["rings"][0]["spin"] = -1
        self.assertIsNone(turn(ratchet, [3, 0], [True, True], 0, 1))
        self.assertEqual(turn(ratchet, [3, 0], [True, True], 0, -1)[0], [4, 0])
        # Its plan only counts turns the ratchet can make: from 3 to 1 takes six counter-clockwise steps.
        self.assertEqual(signed_steps(ratchet, [True, True], 0, 3, 1), -6)
        self.assertEqual(signed_steps(view, [True, True], 1, 3, 1), 2)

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
                        kinds_here = {view["rings"][i]["kind"] for i in link["rings"]}
                        self.assertNotEqual(kinds_here, {"disc"})
                        self.assertNotEqual(view["rings"][link["runner"]]["kind"], "disc")
                        a, b = (view["rings"][i] for i in link["rings"])
                        self.assertNotEqual(a["color"], b["color"])
                    for i, a in enumerate(view["rings"]):
                        for b in view["rings"][i+1:]:
                            # Rings never overlap: they sit at least one ring step apart.
                            self.assertGreaterEqual(((a["x"]-b["x"])**2 + (a["y"]-b["y"])**2) ** .5, 97)
            expected = {"normal", "double", "disc"} | ({"ratchet"} if level == "schwer" else set())
            self.assertEqual(kinds, expected)

    def test_any_order_is_accepted_and_partial_play_is_incomplete(self):
        p = generate("rotate-rings", 11, "mittel")
        moves = list(p.solution.values())
        self.assertEqual(p.check(dict(enumerate(moves[:-1])))[0], "incomplete")
        self.assertEqual(p.check({0: (0, 2)}), ("invalid", []))
        # A detour of one full turn on a free ring still ends with every ring off the board.
        ring = next(i for i, r in enumerate(p.view["rings"])
                    if r["kind"] == "normal" and turnable(p.view, [True]*len(p.view["rings"]), i)
                    and not any(i in rod["rings"] for rod in p.view["rods"]))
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
            for ring in plan:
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
