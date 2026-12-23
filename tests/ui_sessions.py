"""Play boards through the browser adapter without a browser. Started by test_ui_sessions."""
import json
from pathlib import Path
import re
import sys
from types import ModuleType, SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "browser"), str(ROOT)]
sent = []
js = ModuleType("js")
js.atelierEmit = lambda text: sent.extend(json.loads(text))
js.atelierTimer = js.atelierCancelTimer = js.atelierGenerate = js.atelierSound = lambda *_: None
js.atelierSave = lambda *_: True
js.atelierPreferences = lambda: "{}"
js.atelierReducedMotion = lambda: True
sys.modules["js"] = js

import tkinter as tk
from app import start
from raetselkalender.catalog import BY_ID as TYPES, generate
from raetselkalender.checkpoint import unpack_checkpoint
from raetselkalender.history_ui import ASSUMPTION_TYPES
from raetselkalender.klondike import DRAW as STOCK_MOVE, STOCK
from raetselkalender.word_lattice import lattice_feedback

app = start()


def load(key, seed=0, level="mittel", **options):
    sent.clear()
    app.load_puzzle(generate(key, seed, level), **options)
    tk.flush()
    return app.puzzle


def last(operation):
    tk.flush()
    return next(item for item in reversed(sent) if item[0] == operation)


def point(x, y):
    zoom = app.canvas.zoom
    return SimpleNamespace(x=x*zoom, y=y*zoom, state=0)


def drag(*nodes):
    places = [point(*app.line_point(node)) for node in nodes]
    app.start_route_drag(places[0])
    for place in places[1:]:
        app.drag_route(place)
    app.finish_route_drag(places[-1])


def key(sequence):
    app.canvas.dispatch(sequence, SimpleNamespace(widget=app.canvas, state=0, x=0, y=0))


class TrackSessions(unittest.TestCase):
    def path(self):
        view, solution = app.puzzle.view, app.puzzle.solution
        links = {}
        for edge, a, b in view["edges"]:
            if solution[edge]:
                links.setdefault(a, []).append(b)
                links.setdefault(b, []).append(a)
        path = [view["start"]]
        while path[-1] != view["goal"]:
            path.append(next(node for node in links[path[-1]] if node not in path[-2:]))
        return path

    def test_one_drag_completes_the_track_and_undo_returns(self):
        load("gleisbau")
        drag(*self.path())
        self.assertTrue(app.success_visible)
        self.assertEqual(len(app.undo_stack), 1)
        app.undo_last()
        self.assertFalse(any(var.get() for var in app.vars.values()))
        app.redo_last()
        self.assertTrue(app.statistics_complete)

    def test_given_track_does_not_reverse_a_drag(self):
        for seed in range(30):
            load("gleisbau", seed)
            if app.puzzle.view["pieces"]:
                break
        drag(*self.path())
        self.assertTrue(app.success_visible)

    def laid(self):
        ends = app.line_ends
        return {frozenset(ends[key]) for key, var in app.vars.items() if var.get()}

    def links(self, *nodes):
        return {frozenset(pair) for pair in zip(nodes, nodes[1:])}

    def test_tap_removes_track_and_crosses_empty_cells(self):
        load("gleisbau", 2)
        self.assertFalse(app.puzzle.givens)
        drag("2,2")
        self.assertEqual(app.note_vars["cell:2,2"].get(), "x")
        drag(app.puzzle.view["goal"])
        self.assertEqual(app.note_vars[f"cell:{app.puzzle.view['goal']}"].get(), "")
        drag("2,1", "2,2", "2,3", "2,4")
        self.assertEqual(app.note_vars["cell:2,2"].get(), "")
        drag("2,2")
        self.assertEqual(self.laid(), self.links("2,3", "2,4"))
        app.undo_last()
        self.assertEqual(self.laid(), self.links("2,1", "2,2", "2,3", "2,4"))

    def test_dragging_back_takes_track_up(self):
        load("gleisbau", 2)
        drag("2,1", "2,2", "2,3", "3,3", "2,3", "2,2")
        self.assertEqual(self.laid(), self.links("2,1", "2,2"))
        drag("2,2", "2,3", "2,4")
        self.assertEqual(self.laid(), self.links("2,1", "2,2", "2,3", "2,4"))
        drag("2,4", "2,3", "2,2")
        self.assertEqual(self.laid(), self.links("2,1", "2,2"))

    def test_new_track_replaces_old_track_without_branches(self):
        load("gleisbau", 2)
        drag("2,0", "2,1", "2,2", "2,3")
        drag("2,2", "3,2", "4,2")
        self.assertEqual(self.laid(), self.links("2,0", "2,1", "2,2", "3,2", "4,2"))
        drag("3,1", "3,2", "3,3")
        degree = [sum(bool(app.track_values()[key]) for key in keys) for keys in app.line_links.values()]
        self.assertLessEqual(max(degree), 2)

    def test_shaky_finger_stays_on_the_track(self):
        load("gleisbau", 2)
        left, top, step = app.route_geometry
        zoom = getattr(app.canvas, "zoom", 1)
        places = [(2.5+.42*(-1)**i*(i % 3 > 0), 1.5+i*.25) for i in range(13)]
        events = [SimpleNamespace(x=(left+x*step)*zoom, y=(top+y*step)*zoom, widget=app.canvas) for y, x in places]
        app.start_route_drag(events[0])
        for event in events[1:]:
            app.drag_route(event)
        app.finish_route_drag(events[-1])
        self.assertEqual(self.laid(), self.links("2,1", "2,2", "2,3", "2,4"))

    def test_notes_mark_whole_cells(self):
        load("gleisbau")
        app.toggle_notes()
        drag("0,0", "0,1", "0,2")
        self.assertEqual([key for key, var in app.note_vars.items() if var.get()], ["cell:0,0", "cell:0,1", "cell:0,2"])
        self.assertFalse(any(var.get() for var in app.vars.values()))
        app.toggle_notes()

    def test_hints_alone_solve_both_levels(self):
        for level in ("mittel", "schwer"):
            for seed in range(4):
                with self.subTest(level=level, seed=seed):
                    puzzle = load("gleisbau", seed, level)
                    for _ in range(80):
                        if app.success_visible:
                            break
                        app.show_hint()
                        self.assertIn("␟", app.hint_message.cget("text"))
                        app.show_hint()
                        self.assertRegex(app.hint_message.cget("text"), "Reason: .+|Without the link")
                        key = app.track_step()[0]
                        self.assertEqual(puzzle.solution[key], 1)
                        app.vars[key].set("1")
                    self.assertTrue(app.success_visible)

    def test_cursor_draws_with_the_keyboard(self):
        load("gleisbau")
        path = self.path()
        key("<Right>")
        self.assertEqual(app.edge_cursor, path[0])
        key("<KeyPress-space>")
        names = {(0, 1): "<Right>", (0, -1): "<Left>", (1, 0): "<Down>", (-1, 0): "<Up>"}
        for a, b in zip(path, path[1:]):
            (r, c), (rr, cc) = (tuple(map(int, node.split(","))) for node in (a, b))
            edge = next(k for k in app.line_links[a] if k in app.line_links[b])
            if edge in app.puzzle.givens:
                continue
            key(names[rr-r, cc-c])
        if not app.puzzle.givens:
            self.assertTrue(app.success_visible)


class LineSessions(unittest.TestCase):
    KINDS = "slitherlink", "numberlink", "country-road", "kontakt", "abknicker"

    def lines(self):
        """The solution as sequences of places, each one drag long."""
        view, solution = app.puzzle.view, app.puzzle.solution
        links = {}
        for key, a, b in view["edges"]:
            if solution[key]:
                links.setdefault(a, []).append((b, key))
                links.setdefault(b, []).append((a, key))
        seen, found = set(), []
        for node in sorted(links, key=lambda n: len(links[n])):
            path = [node]
            while step := next((link for link in links[node] if link[1] not in seen), None):
                node = step[0]
                seen.add(step[1])
                path.append(node)
            if len(path) > 1:
                found.append(path)
        return found

    def shifted(self, nodes, offset):
        step = app.route_geometry[2]
        places = [point(*(value+offset*step for value in app.line_point(node))) for node in nodes]
        app.start_route_drag(places[0])
        for place in places[1:]:
            app.drag_route(place)
        app.finish_route_drag(places[-1])

    def drawn(self):
        return {frozenset(app.line_ends[key]) for key, var in app.vars.items() if var.get()}

    def links(self, *nodes):
        return {frozenset(pair) for pair in zip(nodes, nodes[1:])}

    def test_quick_and_inexact_drags_solve_every_board(self):
        for kind in self.KINDS:
            for offset in (0, .25, -.25):
                with self.subTest(kind=kind, offset=offset):
                    load(kind, 3)
                    drags = self.lines()
                    for path in drags:
                        self.shifted(path, offset)
                    self.assertTrue(app.success_visible)
                    for _ in drags:
                        app.undo_last()
                    self.assertFalse(self.drawn())

    def test_going_past_the_closed_loop_keeps_it(self):
        load("slitherlink")
        drag("0,0", "0,1", "1,1", "1,0", "0,0", "0,1")
        self.assertEqual(self.drawn(), self.links("0,0", "0,1", "1,1", "1,0", "0,0"))
        drag("3,0", "3,1", "4,1", "4,0", "3,0", "4,0", "4,1")
        self.assertEqual(self.drawn(), self.links("0,0", "0,1", "1,1", "1,0", "0,0") | self.links("3,0", "3,1", "4,1"))

    def test_continue_take_up_and_reroute(self):
        load("country-road")
        drag("0,0", "0,1", "0,2", "0,3")
        # One place before the end still continues the line.
        drag("0,2", "0,3", "1,3")
        self.assertEqual(self.drawn(), self.links("0,0", "0,1", "0,2", "0,3", "1,3"))
        drag("1,3", "0,3", "0,2", "1,2")
        self.assertEqual(self.drawn(), self.links("0,0", "0,1", "0,2", "1,2"))
        drag("0,1", "0,2", "1,2")
        self.assertEqual(self.drawn(), self.links("0,0", "0,1"))
        drag("0,0", "0,1", "0,2")
        self.assertEqual(self.drawn(), self.links("0,0", "0,1", "0,2"))
        drag("0,2", "0,1", "0,0", "1,0")
        self.assertFalse(self.drawn())

    def test_a_new_line_never_branches(self):
        load("country-road")
        drag("1,0", "1,1", "1,2", "1,3")
        drag("0,1", "1,1", "2,1")
        self.assertEqual(self.drawn(), self.links("0,1", "1,1", "2,1") | self.links("1,2", "1,3"))

    def test_numbers_keep_a_single_line(self):
        load("numberlink")
        number = next(iter(app.puzzle.view["labels"]))
        neighbours = [next(end for end in app.line_ends[key] if end != number) for key in app.line_links[number]]
        for other in neighbours:
            drag(number, other)
            self.assertEqual(sum(number in pair for pair in self.drawn()), 1)

    def test_tap_and_short_drag_on_a_link(self):
        for kind in self.KINDS:
            with self.subTest(kind=kind):
                load(kind)
                key, a, b = next(edge for edge in app.puzzle.view["edges"] if edge[0] in app.vars)
                x1, y1, x2, y2 = app.route_segments[key]
                middle = point((x1+x2)/2, (y1+y2)/2)
                for value in ("1", ""):
                    app.start_route_drag(middle)
                    app.finish_route_drag(middle)
                    self.assertEqual(app.vars[key].get(), value)
                app.start_route_drag(middle)
                app.drag_route(point(x2, y2))
                app.finish_route_drag(point(x2, y2))
                self.assertEqual(self.drawn(), {frozenset((a, b))})

    def test_notes_cross_links_without_gaps(self):
        load("slitherlink")
        app.toggle_notes()
        drag("1,0", "1,4")
        crossed = {frozenset(app.line_ends[key]) for key, var in app.note_vars.items() if var.get()}
        self.assertEqual(crossed, self.links("1,0", "1,1", "1,2", "1,3", "1,4"))
        self.assertFalse(self.drawn())
        app.toggle_notes()

    def test_cancelled_drag_restores_the_board(self):
        load("country-road")
        drag("1,0", "1,1", "1,2")
        app.start_route_drag(point(*app.line_point("0,1")))
        app.drag_route(point(*app.line_point("2,1")))
        app.finish_route_drag(cancel=True)
        self.assertEqual(self.drawn(), self.links("1,0", "1,1", "1,2"))


class RaySessions(unittest.TestCase):
    def rays(self):
        return {ray: length for ray, length in app.ray_state()[0].items() if length}

    def ray(self, minimum=2, spare=0):
        """A ray from the solution, with its cells."""
        view, solution = app.puzzle.view, app.puzzle.solution
        for origin, patterns in view["patterns"].items():
            for i, length in enumerate(patterns[solution[origin]]):
                cells = app.ray_lines[origin, i]
                if length >= minimum and len(cells) >= length+spare:
                    return origin, i, length, cells
        raise AssertionError("no such ray")

    def test_pulling_every_ray_solves_the_puzzle(self):
        for seed in range(4):
            with self.subTest(seed=seed):
                puzzle = load("lichtstrahl", seed)
                count = 0
                for origin, patterns in puzzle.view["patterns"].items():
                    for i, length in enumerate(patterns[puzzle.solution[origin]]):
                        if length:
                            self.assertFalse(app.success_visible)
                            # One jump, as from a fast finger.
                            drag(origin, app.ray_lines[origin, i][length-1])
                            count += 1
                self.assertTrue(app.success_visible)
                self.assertEqual(len(app.undo_stack), count)

    def test_rays_stay_straight_and_never_join_numbers(self):
        puzzle = load("lichtstrahl")
        labels = puzzle.view["labels"]
        nodes = [f"{r},{c}" for r in range(8) for c in range(8)]
        for a in nodes:
            for b in (nodes[(nodes.index(a)*7+11) % 64], nodes[(nodes.index(a)*5+3) % 64]):
                drag(a, b)
                lit = {key for ray, length in self.rays().items() for key in app.ray_links[ray][:length]}
                self.assertEqual(lit, {key for key, var in app.vars.items() if var.get()})
                for origin, number in labels.items():
                    self.assertLessEqual(app.ray_total(app.ray_state()[0], origin), int(number))
        for key, a, b in puzzle.view["edges"]:
            if a in labels and b in labels:
                self.assertFalse(app.vars[key].get())

    def test_shorten_by_dragging_back_and_by_tapping(self):
        load("lichtstrahl")
        origin, i, length, cells = self.ray()
        drag(origin, cells[length-1], cells[0])
        self.assertEqual(self.rays(), {(origin, i): 1})
        drag(cells[0], cells[length-1])
        self.assertEqual(self.rays(), {(origin, i): length})
        drag(cells[length-1], origin)
        self.assertEqual(self.rays(), {})
        drag(cells[length-1], origin)
        self.assertEqual(self.rays(), {(origin, i): length})
        drag(cells[1])
        self.assertEqual(self.rays(), {(origin, i): 1})
        app.undo_last()
        self.assertEqual(self.rays(), {(origin, i): length})

    def test_tap_on_number_and_cell(self):
        load("lichtstrahl")
        origin, i, length, cells = self.ray()
        drag(origin)
        self.assertEqual(app.ray_selected, origin)
        drag(cells[length-1])
        self.assertEqual(self.rays(), {(origin, i): length})

    def test_keyboard_pen_draws_only_rays(self):
        load("lichtstrahl")
        origin, i, length, cells = self.ray()
        app.step_ray(origin, i, cells[0])
        app.step_ray(cells[0], i, cells[1])
        self.assertEqual(self.rays(), {(origin, i): 2})
        app.step_ray(cells[1], (i+2) % 4, cells[0])
        self.assertEqual(self.rays(), {(origin, i): 1})
        app.step_ray(cells[0], (i+1) % 4, "0,0")
        self.assertEqual(self.rays(), {(origin, i): 1})

    def test_old_bent_lines_disappear_with_the_next_ray(self):
        puzzle = load("lichtstrahl")
        origin, i, length, cells = self.ray()
        for key, _, _ in puzzle.view["edges"][:20]:
            app.vars[key].set("1")
        app.paint_routes()
        drag(origin, cells[length-1])
        lit = {key for ray, size in self.rays().items() for key in app.ray_links[ray][:size]}
        self.assertEqual(lit, {key for key, var in app.vars.items() if var.get()})

    def test_notes_still_cross_links(self):
        load("lichtstrahl")
        app.toggle_notes()
        key = app.puzzle.view["edges"][0][0]
        x1, y1, x2, y2 = app.route_segments[key]
        zoom = getattr(app.canvas, "zoom", 1)
        event = SimpleNamespace(x=(x1+x2)/2*zoom, y=(y1+y2)/2*zoom, widget=app.canvas)
        app.start_route_drag(event)
        app.finish_route_drag(event)
        self.assertEqual(app.note_vars[key].get(), "x")
        app.toggle_notes()


class CursorSessions(unittest.TestCase):
    def test_every_board_with_links(self):
        for kind in ("slitherlink", "numberlink", "country-road", "kontakt", "abknicker"):
            with self.subTest(kind=kind):
                load(kind)
                key("<Right>")
                key("<KeyPress-space>")
                before = len(app.undo_stack)
                for sequence in ("<Right>", "<Down>", "<Left>"):
                    key(sequence)
                self.assertGreater(len(app.undo_stack), before)
                self.assertTrue(any(var.get() for var in app.vars.values()))
                app.escape()
                self.assertFalse(app.edge_pen)

    def test_bridges_and_rectangles(self):
        load("pontifex-hashikake")
        key("<Right>")
        key("<KeyPress-space>")
        for sequence in ("<Right>", "<Down>"):
            key(sequence)
        self.assertTrue(any(var.get() == "1" for var in app.vars.values()))
        load("shikaku")
        key("<Right>")
        key("<Down>")
        key("<KeyPress-space>")
        key("<Right>")
        self.assertEqual(app.borders, {("h", 1, 0)})


class SkylineSessions(unittest.TestCase):
    def states(self, side, index):
        item = app.canvas.find_withtag(f"skyline-clue:{side}:{index}")[0]
        return next(tag for tag in ("skyline-open", "skyline-done", "skyline-wrong") if item in app.canvas.find_withtag(tag))

    def test_border_numbers_follow_the_entries(self):
        for level in ("leicht", "mittel", "schwer"):
            with self.subTest(level=level):
                puzzle = load("hochhaeuser", 4, level)
                size, numbers = puzzle.view["size"], puzzle.view["skyline"]
                side, index = next((side, i) for side in ("left", "right") for i in range(size)
                                   if 1 < numbers[side][i] < size)
                self.assertEqual(self.states(side, index), "skyline-open")
                row = [f"{index},{c}" for c in range(size)]
                for key in row:
                    app.vars[key].set(str(puzzle.solution[key]))
                self.assertEqual(self.states(side, index), "skyline-done")
                # Seen from the left a rising street shows every house, from the right only one.
                for c, key in enumerate(row):
                    app.vars[key].set(str(c+1))
                self.assertEqual(self.states(side, index), "skyline-wrong")
                for _ in row:
                    app.undo_last()
                for key, value in puzzle.solution.items():
                    app.vars[key].set(str(value))
                app.commit_answer()
                self.assertTrue(app.success_visible)

    def test_hints_alone_solve_every_level(self):
        for level in ("leicht", "mittel", "schwer"):
            puzzle = load("hochhaeuser", 9, level)
            for _ in puzzle.solution:
                app.show_hint()
                app.show_hint()
                text = app.hint_message.cget("text")
                self.assertIn("␟", text)
                place = re.search(r"In Zeile (\d), Spalte (\d) steht die (\d)", text)
                r, c, height = map(int, place.groups())
                app.vars[f"{r-1},{c-1}"].set(str(height))
            app.commit_answer()
            self.assertTrue(app.success_visible)


class LaserSessions(unittest.TestCase):
    def click(self, key):
        left, top, step = app.two_state_geometry
        r, c = map(int, key.split(","))
        app.click_laser(SimpleNamespace(x=left+(c+.5)*step, y=top+(r+.5)*step))

    def test_clicks_go_through_both_mirrors_and_can_be_undone(self):
        load("laserlabor", 3, "leicht")
        for expected in ("1", "2", "", "1"):
            self.click("1,1")
            self.assertEqual(app.vars["1,1"].get(), expected)
        app.undo_last()
        self.assertEqual(app.vars["1,1"].get(), "")
        app.redo_last()
        self.assertEqual(app.vars["1,1"].get(), "1")
        self.click("9,9")
        app.reset_entries()
        self.assertEqual(app.vars["1,1"].get(), "")
        app.toggle_notes()
        self.click("0,0")
        self.assertEqual((app.vars["0,0"].get(), app.note_vars["0,0"].get()), ("", "x"))
        app.toggle_notes()
        self.click("0,0")
        self.assertEqual((app.vars["0,0"].get(), app.note_vars["0,0"].get()), ("1", ""))

    def test_keyboard_moves_and_places_mirrors(self):
        load("laserlabor", 3, "leicht")
        app.move_two_state(0, 1)
        app.move_two_state(0, 1)
        app.type_laser("2")
        self.assertEqual(app.vars["0,1"].get(), "2")
        app.type_laser(None)
        self.assertEqual(app.vars["0,1"].get(), "")

    def test_finishing_needs_every_beam_on_target(self):
        for level in ("leicht", "mittel", "schwer"):
            with self.subTest(level=level):
                puzzle = load("laserlabor", 5, level)
                mirrors = [(key, value) for key, value in puzzle.solution.items() if value]
                for key, value in mirrors[:-1]:
                    for _ in range(value):
                        self.click(key)
                key, value = mirrors[-1]
                app.vars[key].set(str(3-value))
                self.assertFalse(app.success_visible)
                self.assertIn("nicht am Ziel", app.status.cget("text"))
                app.vars[key].set(str(value))
                self.assertTrue(app.success_visible)

    def test_hints_alone_solve_every_level(self):
        for level, seeds in (("leicht", 4), ("mittel", 4), ("schwer", 2)):
            for seed in range(seeds):
                with self.subTest(level=level, seed=seed):
                    puzzle = load("laserlabor", seed, level)
                    for _ in range(puzzle.view["count"]):
                        app.show_hint()
                        self.assertRegex(app.hint_message.cget("text"), "Strahl")
                        app.show_hint()
                        r, c, mirror = re.search(r"In Zeile (\d), Spalte (\d) steht (.)", app.hint_message.cget("text")).groups()
                        app.vars[f"{int(r)-1},{int(c)-1}"].set({"╱": "1", "╲": "2"}[mirror])
                    self.assertTrue(app.success_visible)

    def test_a_wrong_mirror_is_named_first(self):
        puzzle = load("laserlabor", 1, "mittel")
        key = next(key for key, value in puzzle.solution.items() if not value)
        self.click(key)
        app.show_hint()
        app.show_hint()
        self.assertIn("widerspricht", app.hint_message.cget("text"))


class KlondikeSessions(unittest.TestCase):
    def centre(self, place, amount):
        a, b, c, d, _ = next(hit for hit in reversed(app.tabletop_hits) if hit[4] == (place, amount))
        # The upper edge of a card stays visible below the next one.
        zoom = app.canvas.zoom
        return SimpleNamespace(x=(a+c)/2*zoom, y=(b+4)*zoom)

    def tap(self, place, amount=1):
        event = self.centre(place, amount)
        app.press_klondike(event)
        app.release_klondike(event)

    def drag(self, source, amount, target):
        start = self.centre(source, amount)
        a, b, *_ = next(hit for hit in reversed(app.tabletop_hits) if hit[4][0] == target)
        end = SimpleNamespace(x=(a+25)*app.canvas.zoom, y=(b+8)*app.canvas.zoom)
        app.press_klondike(start)
        for part in (.2, .6, 1):
            app.drag_klondike(SimpleNamespace(x=start.x+(end.x-start.x)*part, y=start.y+(end.y-start.y)*part))
        app.release_klondike(end)

    def test_the_verified_line_wins_by_tapping_and_dragging(self):
        for level, act in (("mittel", self.tap), ("schwer", self.drag)):
            with self.subTest(level=level):
                puzzle = load("klondike", 2, level)
                # Phones show the table smaller.
                app.canvas.set_zoom(.7)
                self.addCleanup(app.canvas.set_zoom, 1)
                for step, (source, target, amount) in enumerate(puzzle.solution.values(), 1):
                    if source == STOCK:
                        self.tap(STOCK)
                    elif act == self.drag:
                        self.drag(source, amount, target)
                    else:
                        self.tap(source, amount)
                        self.tap(target, next(hit for hit in reversed(app.tabletop_hits) if hit[4][0] == target)[4][1])
                    self.assertEqual(len(app.activity_state["moves"]), step)
                self.assertTrue(app.success_visible)

    def test_second_tap_puts_a_card_away(self):
        puzzle = load("klondike", 2, "mittel")
        for move in puzzle.solution.values():
            if move[0] < 7 and move[1] >= 8:
                self.tap(move[0])
                self.tap(move[0])
                self.assertEqual(app.activity_state["moves"][-1], move)
                break
            app.apply_klondike(move)

    def test_wrong_drop_returns_the_card(self):
        load("klondike", 2, "mittel")
        before = [item[2] for item in app.canvas.items.values()]
        app.press_klondike(self.centre(3, 1))
        app.drag_klondike(SimpleNamespace(x=5, y=5))
        app.release_klondike(SimpleNamespace(x=5, y=5))
        self.assertEqual(app.activity_state["moves"], [])
        self.assertEqual([item[2] for item in app.canvas.items.values()], before)
        self.assertIn("passt dort nicht", app.status.cget("text"))

    def test_undo_redo_reset_and_solution(self):
        puzzle = load("klondike", 5, "schwer")
        moves = list(puzzle.solution.values())[:12]
        for move in moves:
            app.apply_klondike(move)
        board = app.klondike_board()
        app.undo_last()
        self.assertEqual(len(app.activity_state["moves"]), 11)
        app.redo_last()
        self.assertEqual(app.klondike_board(), board)
        app.toggle_activity_solution()
        app.navigate_tabletop(2)
        self.assertEqual(sum(app.tabletop_preview[app.tabletop_step].foundations), 52)
        app.toggle_activity_solution()
        self.assertEqual(app.klondike_board(), board)
        app.reset_activity()
        self.assertEqual(app.activity_state["moves"], [])

    def test_remaining_cards_are_put_away_in_one_step(self):
        puzzle = load("klondike", 2, "mittel")
        for move in puzzle.solution.values():
            if app.canvas.itemcget("klondike-finish", "state") == "normal":
                break
            app.apply_klondike(move)
        self.assertFalse(app.success_visible)
        app.finish_klondike()
        self.assertTrue(app.success_visible)
        app.undo_last()
        self.assertFalse(app.success_visible)

    def test_hints_follow_the_player_and_name_a_way_back(self):
        puzzle = load("klondike", 3, "mittel")
        app.show_hint()
        app.show_hint()
        self.assertRegex(app.hint_message.cget("text"), r"␞.*[Ll]ege .+ auf .+\. .+␟.*[Mm]ove .+ to .+\. ")
        app.show_hint()
        # Turning over the stock leaves the stored line, but not the way to win.
        for _ in range(3):
            app.apply_klondike(STOCK_MOVE)
        app.show_hint()
        app.show_hint()
        self.assertNotIn("zurück", app.hint_message.cget("text"))
        app.show_hint()
        app.klondike_tip = tuple(map(tuple, app.activity_state["moves"])), (), 2
        app.show_hint()
        app.show_hint()
        self.assertIn("Nimm 2 Züge zurück", app.hint_message.cget("text"))
        self.assertTrue(puzzle.solution)

    def test_keyboard(self):
        load("klondike", 2, "mittel")
        app.move_klondike_cursor(0, 1)
        self.assertEqual(app.klondike_cursor, (STOCK, 1))
        app.press_klondike_cursor()
        self.assertEqual(app.activity_state["moves"], [STOCK_MOVE])
        app.move_klondike_cursor(0, 1)
        app.press_klondike_cursor()
        self.assertEqual(app.activity_selected, (7, 1))
        app.move_klondike_cursor(1, 0)
        self.assertEqual(app.klondike_cursor, (1, 1))


class LatticeSessions(unittest.TestCase):
    def test_hints_solve_within_the_swaps(self):
        for level in ("mittel", "schwer"):
            for seed in range(4):
                with self.subTest(level=level, seed=seed):
                    puzzle = load("wortgeflecht", seed, level)
                    while not app.success_visible:
                        letters = app.activity_state["letters"]
                        app.show_hint()
                        app.show_hint()
                        self.assertIn("␟", app.hint_message.cget("text"))
                        index = puzzle.next_letter(letters)[2]
                        shown = lattice_feedback(letters, puzzle.target)
                        other = next(i for i, letter in enumerate(letters)
                                     if letter == puzzle.target[index] and shown[i] != "exact")
                        app.pick_lattice_tile(index)
                        app.pick_lattice_tile(other)
                    self.assertLessEqual(app.activity_state["swaps"], puzzle.view["swaps"])

    def test_swaps_run_out_and_undo_gives_them_back(self):
        load("wortgeflecht")
        letters = app.puzzle.view["letters"]
        other = next(i for i, letter in enumerate(letters) if letter != letters[0])
        for _ in range(app.puzzle.view["swaps"]):
            app.pick_lattice_tile(0)
            app.pick_lattice_tile(other)
        self.assertEqual(app.lattice_left(), 0)
        app.pick_lattice_tile(0)
        self.assertIsNone(app.activity_selected)
        app.undo_last()
        self.assertEqual(app.lattice_left(), 1)


class HistorySessions(unittest.TestCase):
    def fill(self, count, start=0):
        keys = list(app.entries)[start:start+count]
        for field in keys:
            app.vars[field].set(str(app.puzzle.solution[field]))
        return keys

    def test_redo_ends_with_a_new_entry(self):
        load("sudoku")
        a, b = self.fill(2)
        app.undo_last()
        app.undo_last()
        self.assertEqual((app.vars[a].get(), app.vars[b].get()), ("", ""))
        app.redo_last()
        self.assertTrue(app.vars[a].get())
        self.assertEqual(app.redo_button.cget("state"), "normal")
        self.fill(1, 5)
        self.assertEqual(app.redo_button.cget("state"), "disabled")

    def test_assumption_returns_survives_saving_and_can_be_kept(self):
        puzzle = load("sudoku")
        first, = self.fill(1)
        app.toggle_branch()
        guess = self.fill(3, 1)
        snapshot = last("puzzle-progress")[4]
        load("sudoku", 1)
        app.load_puzzle(puzzle, progress=unpack_checkpoint(snapshot)[4])
        self.assertTrue(app.vars[guess[0]].get())
        app.toggle_branch()
        self.assertEqual(app.vars[first].get(), str(puzzle.solution[first]))
        self.assertFalse(any(app.vars[field].get() for field in guess))
        app.undo_last()
        self.assertTrue(all(app.vars[field].get() for field in guess))
        app.toggle_branch()
        app.keep_branch()
        self.assertIsNone(app.branch_state)
        self.assertTrue(all(app.vars[field].get() for field in guess))

    def test_activities_and_drawings_share_the_same_history(self):
        load("wortgeflecht")
        app.pick_lattice_tile(0)
        app.pick_lattice_tile(next(i for i, x in enumerate(app.puzzle.view["letters"]) if x != app.puzzle.view["letters"][0]))
        self.assertEqual(app.activity_state["swaps"], 1)
        app.undo_last()
        self.assertEqual(app.activity_state["swaps"], 0)

        load("gleisbau")
        app.toggle_branch()
        drag(*self.track_start())
        self.assertTrue(any(var.get() for var in app.vars.values()))
        app.toggle_branch()
        self.assertFalse(any(var.get() for var in app.vars.values()))

    def track_start(self):
        solution = app.puzzle.solution
        return next((a, b) for key, a, b in app.puzzle.view["edges"] if solution[key] and key not in app.puzzle.givens)

    def test_assumptions_are_offered_for_deduction_boards_only(self):
        self.assertLessEqual(ASSUMPTION_TYPES, set(TYPES))
        for name in ("sudoku", "slitherlink", "shikaku", "pontifex-hashikake", "battleships", "luegnerdorf", "kryptogramm"):
            with self.subTest(offered=name):
                load(name)
                self.assertEqual(str(app.branch_button.cget("state")), "normal")
        for name in ("wortspur", "superhirn", "kombinationsschloss", "gruppen", "ermittlungsakte", "wortgeflecht",
                     "solitaer", "zahlenfolge"):
            with self.subTest(missing=name):
                load(name)
                self.assertEqual(str(app.branch_button.cget("state")), "disabled")
                app.toggle_branch()
                self.assertIsNone(app.branch_state)


class AbaloneSessions(unittest.TestCase):
    def start(self, text, player=0, engine=0):
        """Fill the middle row: o player, x engine, . empty."""
        from raetselkalender.abalone import CELLS, INDEX
        app.level.set("leicht")
        app.start_abalone(3)
        board = [0]*CELLS
        for q, char in enumerate(text, -4):
            board[INDEX[q, 0]] = {"o": 1, "x": -1, ".": 0}[char]
        app.abalone.board, app.abalone.scores = tuple(board), {1: player, -1: engine}
        return lambda q: app.select_abalone_cell(INDEX[q, 0])

    def test_selecting_and_pushing_the_sixth_marble_wins(self):
        tap = self.start("x.....oox", player=5)
        tap(3)
        self.assertEqual(len(app.abalone_group), 1)
        tap(4)  # One marble alone cannot push.
        self.assertEqual((app.abalone.turn, app.abalone_group), (1, ()))
        tap(2)
        tap(3)
        tap(4)
        self.assertEqual(app.abalone.result, 1)
        self.assertTrue(app.success_visible)

    def test_a_lost_game_shows_no_success(self):
        from raetselkalender.abalone import INDEX, group_move
        tap = self.start("xxo.o....", engine=5)
        tap(0)
        self.assertEqual(len(app.abalone_targets()), 6)
        self.start("oxx.....o", engine=5)
        app.abalone.turn = -1
        app.abalone.play(group_move(app.abalone.board, -1, [INDEX[-3, 0], INDEX[-2, 0]], 3))
        app.paint_abalone()
        self.assertEqual(app.abalone.result, -1)
        self.assertIn("Engine gewinnt", app.status.cget("text"))
        self.assertFalse(app.success_visible)


class TwoStateSessions(unittest.TestCase):
    def fill(self, name, wrong=0):
        """Fill the board from the solution and leave the last cells with the other value."""
        puzzle = load(name)
        keys = list(puzzle.editable)
        for index, key in enumerate(keys):
            value = puzzle.solution[key] ^ (index >= len(keys)-wrong)
            app.change_two_state(key, str(value))
        return keys

    def test_clicks_follow_the_same_order_and_keep_notes_apart(self):
        for name, order in (("binaersystem", "01"), ("kaesekaestchen", "10")):
            with self.subTest(name=name):
                key = load(name).editable[0]
                r, c = map(int, key.split(","))
                left, top, step = app.two_state_geometry
                seen = []
                for _ in range(3):
                    app.click_two_state(point(left+(c+.5)*step, top+(r+.5)*step))
                    seen.append(app.vars[key].get())
                self.assertEqual(seen, [*order, ""])
                app.toggle_notes()
                notes = []
                for _ in range(4):
                    app.change_two_state(key)
                    notes.append(app.note_vars[key].get())
                self.assertEqual(notes[-1], "")
                self.assertEqual(len(set(notes)), 4)
                self.assertEqual(app.vars[key].get(), "")

    def test_a_single_mistake_in_the_last_cell_waits(self):
        for name in ("binaersystem", "kaesekaestchen"):
            with self.subTest(name=name):
                last_key = self.fill(name, 1)[-1]
                self.assertTrue(app.puzzle.analysis["unique"])
                self.assertFalse(app.error_visible)
                self.assertIsNotNone(app.validation_job)
                tk._timers[app.validation_job]()
                self.assertTrue(app.error_visible)
                self.assertEqual(app.error_count, 1)
                app.change_two_state(last_key, str(app.puzzle.solution[last_key]))
                self.assertTrue(app.success_visible)
                self.assertFalse(app.error_visible)

    def test_other_mistakes_are_reported_at_once(self):
        self.fill("binaersystem", 2)
        self.assertTrue(app.error_visible)
        self.assertEqual(app.error_count, 2)
        keys = self.fill("binaersystem")
        self.assertTrue(app.success_visible)
        first, last_key = keys[0], keys[-1]
        app.change_two_state(last_key, "")
        app.change_two_state(first, str(1-app.puzzle.solution[first]))
        app.change_two_state(last_key, str(app.puzzle.solution[last_key]))
        self.assertTrue(app.error_visible)
        self.assertEqual(app.error_count, 1)

    def test_keyboard_and_undo_cancel_the_wait(self):
        load("binaersystem")
        key("<Right>")
        cell = app.two_state_cursor
        key("<KeyPress-1>")
        self.assertEqual(app.vars[cell].get(), "1")
        key("<BackSpace>")
        self.assertEqual(app.vars[cell].get(), "")
        self.fill("binaersystem", 1)
        app.undo_last()
        self.assertIsNone(app.validation_job)
        self.assertFalse(app.error_visible)


class PadSessions(unittest.TestCase):
    def test_direct_pad_counts_notes_and_delete(self):
        puzzle = load("sudoku")
        field = next(iter(app.entries))
        app.entries[field].focus_set()
        app.remember_note_focus(field)
        value = puzzle.solution[field]
        before = last("number-pad-state")[2]
        app.press_pad(value)
        self.assertEqual(app.vars[field].get(), str(value))
        index = app.pad_values.index(value)
        self.assertEqual(last("number-pad-state")[2][index], before[index]-1)
        app.press_pad("delete")
        self.assertEqual(app.vars[field].get(), "")
        app.press_pad("notes")
        for number in (3, 1, 3, 2):
            app.press_pad(number)
        self.assertEqual(app.note_vars[field].get(), "1,2")
        app.press_pad("notes")
        self.assertFalse(app.note_mode)

    def test_long_numbers_are_typed_and_sums_reveal_no_counts(self):
        load("hidato", 0, "schwer")
        self.assertFalse(app.pad_direct)
        field = next(iter(app.entries))
        app.remember_note_focus(field)
        app.press_pad(1)
        app.press_pad(2)
        self.assertEqual(app.vars[field].get(), "12")
        app.press_pad("delete")
        self.assertEqual(app.vars[field].get(), "1")
        load("fillomino")
        self.assertIsNone(app.pad_total)
        load("slitherlink")
        self.assertIsNone(app.pad_values)


class ShareSessions(unittest.TestCase):
    def test_link_rebuilds_the_board(self):
        for kind in ("sudoku", "wettlogik", "pipes", "gleisbau", "wortgeflecht", "netzwerktopologie", "wortspur"):
            with self.subTest(kind=kind):
                puzzle = load(kind, 7)
                type_id, level, seed, options = json.loads(json.dumps(last("puzzle-ready")[-1]))
                again = generate(type_id, int(seed), level, **options)
                self.assertEqual(again.view, puzzle.view)


class WordTrailSessions(unittest.TestCase):
    def test_keys_fill_the_grid_and_keep_the_best_mark(self):
        for level in ("mittel", "schwer"):
            puzzle = load("wortspur", 3, level)
            target = puzzle.answer_words[0]
            for letter in target[:-1]:
                app.type_trail_letter(letter)
            app.delete_trail_letter()
            for letter in target[-2:] + "x":
                app.type_trail_letter(letter)
            self.assertEqual(app.word_variable.get().lower(), target)
            app.submit_word()
            self.assertTrue(app.success_visible)
            self.assertEqual(app.trail_keys[target[0]].cget("style"), "TileExact.TButton")
            app.toggle_solution()
            app.toggle_solution()


if __name__ == "__main__":
    unittest.main()
