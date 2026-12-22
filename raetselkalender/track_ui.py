"""Drawing, tapping and hints for Gleisbau on the shared route board."""
import tkinter as tk

from .route_generators import incident_edges
from .solver import Contradiction, Sum
from .track_puzzle import TrackJoin, TrackReach, track_constraints

INK, ACCENT, PAPER = "#233a32", "#27644c", "#fffef9"
GIVEN, DONE, WRONG = "#175ba2", "#72837a", "#9a3c30"


def track_cell(node):
    return tuple(map(int, node.split(",")))


def side_names(node, other):
    (r, c), (rr, cc) = track_cell(node), track_cell(other)
    return {(-1, 0): ("nach oben", "up"), (1, 0): ("nach unten", "down"),
            (0, -1): ("nach links", "left"), (0, 1): ("nach rechts", "right")}[rr-r, cc-c]


def cell_names(node):
    r, c = track_cell(node)
    return f"Zeile {r+1}, Spalte {c+1}", f"row {r+1}, column {c+1}"


class TrackUI:
    def is_track(self):
        return bool(self.puzzle and self.puzzle.view.get("mode") == "gleisbau")

    def track_point(self, node):
        left, top, step = self.route_geometry
        r, c = track_cell(node)
        return left+(c+.5)*step, top+(r+.5)*step

    def render_track_extras(self):
        """Pencil marks belong to whole cells. Entrance and exit reach the border."""
        view = self.puzzle.view
        self.track_incident = incident_edges(view["edges"])
        self.track_ends = {key: (a, b) for key, a, b in view["edges"]}
        self.track_tap = None
        for node in self.track_incident:
            self.register_track_note(node)
        left, top, step = self.route_geometry
        bottom = top+view["rows"]*step
        x, y = self.track_point(view["start"])
        self.canvas.create_line(left-9, y, x, y, fill=GIVEN, width=5, capstyle="round", tags=("track-border",))
        self.canvas.create_polygon(left-19, y-7, left-9, y, left-19, y+7, fill=GIVEN, outline="", tags=("track-border",))
        x, y = self.track_point(view["goal"])
        self.canvas.create_line(x, y, x, bottom+9, fill=GIVEN, width=5, capstyle="round", tags=("track-border",))
        self.canvas.create_polygon(x-7, bottom+9, x+7, bottom+9, x, bottom+19, fill=GIVEN, outline="", tags=("track-border",))

    def register_track_note(self, node):
        variable = self.note_vars[f"cell:{node}"] = tk.StringVar()
        variable.trace_add("write", lambda *args: self.on_change())

    def track_values(self):
        return self.puzzle.givens | {key: int(var.get() or 0) for key, var in self.vars.items()}

    def track_node_at(self, event):
        left, top, step = self.route_geometry
        x, y = self.canvas.canvasx(event.x)-left, self.canvas.canvasy(event.y)-top
        view = self.puzzle.view
        row, col = int(y//step), int(x//step)
        return f"{row},{col}" if 0 <= row < view["rows"] and 0 <= col < view["cols"] else None

    def start_track_drag(self, event):
        if self.busy or self.showing_solution:
            return
        node = self.track_node_at(event)
        if node is None:
            return
        self.route_drag_active = True
        self.route_drag_before = self.capture_history()
        self.track_drag_node = self.track_drag_start = node
        self.track_drag_moved = False
        self.route_drag_value = None
        if self.note_mode:
            variable = self.note_vars[f"cell:{node}"]
            self.route_drag_value = "" if variable.get() else "x"
            variable.set(self.route_drag_value)

    def drag_track(self, event):
        if not self.route_drag_active:
            return
        target = self.track_node_at(event)
        if target is None or target == self.track_drag_node:
            return
        self.track_drag_moved = True
        if self.note_mode:
            self.track_drag_node = target
            self.note_vars[f"cell:{target}"].set(self.route_drag_value)
            return
        # Fast pointers may skip a cell, so walk there one step at a time.
        while self.track_drag_node != target:
            (r, c), (rr, cc) = track_cell(self.track_drag_node), track_cell(target)
            if abs(rr-r) >= abs(cc-c):
                r += 1 if rr > r else -1
            else:
                c += 1 if cc > c else -1
            following = f"{r},{c}"
            self.set_track_link(self.track_drag_node, following)
            self.track_drag_node = following

    def set_track_link(self, a, b):
        key = next(key for key in self.track_incident[a] if key in self.track_incident[b])
        if key in self.puzzle.givens:
            return
        if self.route_drag_value is None:
            self.route_drag_value = "" if self.vars[key].get() else "1"
        if self.route_drag_value:
            for node in (a, b):
                self.note_vars[f"cell:{node}"].set("")
        self.vars[key].set(self.route_drag_value)

    def finish_track_tap(self):
        """A press without movement changes the shape inside one cell."""
        if not self.track_drag_moved and not self.note_mode:
            self.cycle_track(self.track_drag_start)

    def cycle_track(self, node):
        values = self.track_values()
        keys = self.track_incident[node]
        view = self.puzzle.view
        now = frozenset(key for key in keys if values[key])
        if self.track_tap is None or self.track_tap[0] != node or now != self.track_tap[2]:
            self.track_tap = node, now, now
        base = self.track_tap[1]
        fixed = {key for key in keys if self.puzzle.givens.get(key)}
        size = 1 if node in (view["start"], view["goal"]) else 2
        free = []
        for key in keys:
            other = next(end for end in self.track_ends[key] if end != node)
            limit = 1 if other in (view["start"], view["goal"]) else 2
            used = sum(values[k] for k in self.track_incident[other] if k != key)
            if key in now or key not in self.puzzle.givens and used < limit:
                free.append(key)
        shapes = ([frozenset((key,)) for key in free] if size == 1 else
                  [frozenset((a, b)) for i, a in enumerate(free) for b in free[i+1:]])
        shapes = [shape for shape in shapes if fixed <= shape]
        extending = [shape for shape in shapes if base < shape]
        order = [base, *(shape for shape in extending or shapes if shape != base)]
        empty = frozenset(fixed)
        if empty not in order:
            order.append(empty)
        following = order[(order.index(now)+1) % len(order)] if now in order else order[0]
        self.track_tap = node, base, following
        self.updating = True
        self.note_vars[f"cell:{node}"].set("")
        for key in keys:
            if key in self.vars:
                self.vars[key].set("1" if key in following else "")
        self.updating = False

    def track_counts(self, values):
        view = self.puzzle.view
        used = {node for node, keys in self.track_incident.items() if any(values[key] for key in keys)}
        rows = [sum(f"{r},{c}" in used for c in range(view["cols"])) for r in range(view["rows"])]
        cols = [sum(f"{r},{c}" in used for r in range(view["rows"])) for c in range(view["cols"])]
        return used, rows, cols

    def paint_track_extras(self):
        view = self.puzzle.view
        values = self.track_values()
        used, rows, cols = self.track_counts(values)
        left, top, step = self.route_geometry
        for targets, counts, place in (
                (view["row_hints"], rows, lambda i: (left+view["cols"]*step+17, top+(i+.5)*step)),
                (view["col_hints"], cols, lambda i: (left+(i+.5)*step, top-17))):
            for i, (target, count) in enumerate(zip(targets, counts)):
                color = WRONG if count > target else DONE if count == target else INK
                self.canvas.create_text(*place(i), text=str(target), fill=color,
                                        font=("Helvetica", 14, "bold") if count != target else ("Helvetica", 14),
                                        tags=("route-mark", "track-count"))
        for node, keys in self.track_incident.items():
            x, y = self.track_point(node)
            limit = 1 if node in (view["start"], view["goal"]) else 2
            if sum(values[key] for key in keys) > limit:
                self.canvas.create_oval(x-9, y-9, x+9, y+9, outline=WRONG, width=3, tags=("route-mark", "track-branch"))
            elif node not in used and self.note_vars[f"cell:{node}"].get() and not self.showing_solution:
                for direction in (-1, 1):
                    self.canvas.create_line(x-7, y-7*direction, x+7, y+7*direction, fill="#7a877d", width=2,
                                            tags=("route-mark", "route-cross"))

    def track_progress(self, values):
        view = self.puzzle.view
        used, rows, cols = self.track_counts(values)
        total = sum(view["row_hints"])
        ends = {view["start"], view["goal"]}
        joined = all(sum(values[key] for key in keys) in ((1,) if node in ends else (0, 2))
                     for node, keys in self.track_incident.items())
        ready = joined and rows == view["row_hints"] and cols == view["col_hints"]
        return ready, self.discovery_text(f"{len(used)} von {total} Gleisfeldern belegt.",
                                          f"{len(used)} of {total} track cells used.")

    def track_step(self):
        """Find the first required connection and the reasons that exclude the alternatives."""
        puzzle, view = self.puzzle, self.puzzle.view
        layout = view["edges"], view["rows"], view["start"], view["goal"], view["row_hints"], view["col_hints"]
        rules = [rule for group in track_constraints(*layout) for rule in group]
        known = puzzle.givens | {key: 1 for key, var in self.vars.items() if var.get() == "1"}
        domains = {key: {known[key]} if key in known else set(values) for key, values in puzzle.model.domains.items()}
        causes, found = {}, None
        changed = True
        while changed:
            changed = False
            # Return to the simple counting rules after every conclusion.
            for rule in rules:
                before = {key: len(domains[key]) for key in rule.keys}
                rule.reduce(domains)
                fresh = [key for key in rule.keys if len(domains[key]) < before[key]]
                if not fresh:
                    continue
                changed = True
                for key in fresh:
                    causes[key] = rule
                    if found is None and key.startswith("E") and domains[key] == {1}:
                        found = key, rule, dict(causes), {k: set(v) for k, v in domains.items()}
                break
        return found

    def track_reason(self, key, causes, line_names):
        rule = causes.get(key)
        if isinstance(rule, Sum):
            de, en = line_names[rule.keys]
            return f"{de} ist mit {rule.total} Gleisfeldern voll", f"{en} already has its {rule.total} track cells"
        if isinstance(rule, TrackJoin):
            return "ein anderer Anschluss würde das Gleis zu früh schließen", "another link would close the track too early"
        if isinstance(rule, TrackReach):
            return "ein anderer Anschluss führt in eine Sackgasse", "another link leads into a dead end"
        return None

    def track_hint(self):
        text = self.discovery_text
        view = self.puzzle.view
        try:
            step = self.track_step()
        except Contradiction:
            return text("Mindestens ein Gleisstück passt nicht zu den Randzahlen oder schneidet einen Teil ab. "
                        "Prüfe es mit „Falsche anzeigen“ oder nimm Schritte zurück.",
                        "At least one piece of track conflicts with the border numbers or cuts off a section. "
                        "Use “Show mistakes” or undo some steps.")
        if step is None:
            return ""
        key, rule, causes, domains = step
        ends = self.track_ends[key]
        size = view["rows"]
        line_names = {}
        for i in range(size):
            line_names[tuple(f"visit:{i},{c}" for c in range(size))] = f"Zeile {i+1}", f"Row {i+1}"
            line_names[tuple(f"visit:{r},{i}" for r in range(size))] = f"Spalte {i+1}", f"Column {i+1}"
        if isinstance(rule, TrackReach):
            node = ends[0]
        else:
            node = next(end for end in ends if f"visit:{end}" in rule.keys and set(rule.keys) >= set(self.track_incident[end]))
        other = next(end for end in ends if end != node)
        place, side = cell_names(node), side_names(node, other)
        x, y = self.track_point(node)
        half = self.route_geometry[2]/2
        if not self.hint_stage:
            self.outline_assist((x-half, y-half, x+half, y+half), hint=True)
            return text(f"Betrachte das Feld in {place[0]}. Welche Anschlüsse sind dort noch möglich?",
                        f"Look at the cell in {place[1]}. Which links are still possible there?")
        self.outline_assist(self.route_segments[key], hint=True, line=True)
        if isinstance(rule, TrackReach):
            return text(f"Ohne die Verbindung von {place[0]} {side[0]} wäre das Gleis zwischen Einfahrt und Ausfahrt unterbrochen.",
                        f"Without the link from {place[1]} going {side[1]}, the track between entrance and exit would be cut.")
        reasons = []
        used = causes.get(f"visit:{node}")
        if isinstance(used, Sum):
            de, en = line_names[used.keys]
            reasons.append((f"{de} hat nur noch so viele freie Felder, wie Gleise fehlen",
                            f"{en} has only as many free cells left as it still needs"))
        elif isinstance(used, TrackReach):
            reasons.append(("das Gleis muss durch dieses Feld führen", "the track has to pass through this cell"))
        for link in self.track_incident[node]:
            if domains[link] != {0} or link in self.puzzle.givens:
                continue
            peer = next(end for end in self.track_ends[link] if end != node)
            reason = (self.track_reason(link, causes, line_names) or
                      domains[f"visit:{peer}"] == {0} and self.track_reason(f"visit:{peer}", causes, line_names) or
                      ("ein Nachbarfeld hat schon alle Anschlüsse", "a neighbouring cell already has all its links"))
            if reason not in reasons:
                reasons.append(reason)
        if not reasons:
            reasons.append(("hier liegt schon ein Gleis und nur diese Richtung ist noch frei",
                            "this cell already has track and only this direction is still open"))
        reasons = reasons[:3]
        de = "; ".join(reason[0] for reason in reasons)
        en = "; ".join(reason[1] for reason in reasons)
        return text(f"Im Feld in {place[0]} geht es {side[0]} weiter. Grund: {de}.",
                    f"In {place[1]}, the track continues {side[1]}. Reason: {en}.")
