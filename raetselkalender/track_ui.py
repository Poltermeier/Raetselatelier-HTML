"""Drawing, tapping and hints for Gleisbau on the shared route board."""
import tkinter as tk

from .solver import Contradiction, Sum
from .track_puzzle import TrackJoin, TrackReach, track_constraints

INK, ACCENT = "#233a32", "#27644c"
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

    def render_track_extras(self):
        """Pencil marks belong to whole cells. Entrance and exit reach the border."""
        view = self.puzzle.view
        for node in self.line_links:
            self.register_track_note(node)
        left, top, step = self.route_geometry
        bottom = top+view["rows"]*step
        x, y = self.line_point(view["start"])
        self.canvas.create_line(left-9, y, x, y, fill=GIVEN, width=5, capstyle="round", tags=("track-border",))
        self.canvas.create_polygon(left-19, y-7, left-9, y, left-19, y+7, fill=GIVEN, outline="", tags=("track-border",))
        x, y = self.line_point(view["goal"])
        self.canvas.create_line(x, y, x, bottom+9, fill=GIVEN, width=5, capstyle="round", tags=("track-border",))
        self.canvas.create_polygon(x-7, bottom+9, x+7, bottom+9, x, bottom+19, fill=GIVEN, outline="", tags=("track-border",))

    def register_track_note(self, node):
        variable = self.note_vars[f"cell:{node}"] = tk.StringVar()
        variable.trace_add("write", lambda *args: self.on_change())

    def track_values(self):
        return self.puzzle.givens | {key: int(var.get() or 0) for key, var in self.vars.items()}

    def note_track(self, *, start=False):
        """Pencil marks for the whole cells along the drag."""
        if start:
            variable = self.note_vars[f"cell:{self.line_path[0]}"]
            self.route_drag_value = "" if variable.get() else "x"
        for node in self.line_path:
            self.note_vars[f"cell:{node}"].set(self.route_drag_value)

    def sync_track_notes(self, links):
        """Crosses give way to track and return when the drag goes back."""
        for name, before in self.route_drag_before["notes"].items():
            if name in self.note_vars:
                covered = name[5:] in self.line_path and any(key in links for key in self.line_links[name[5:]])
                value = "" if covered else before
                if self.note_vars[name].get() != value:
                    self.note_vars[name].set(value)

    def finish_track_tap(self):
        if not self.line_moved and not self.note_mode:
            self.tap_track(self.line_path[0])

    def tap_track(self, node):
        """Remove the track in one cell, or mark an empty cell with a cross."""
        laid = [key for key in self.line_links[node] if key in self.vars and self.vars[key].get() == "1"]
        self.updating = True
        for key in laid:
            self.vars[key].set("")
        ends = self.puzzle.view["start"], self.puzzle.view["goal"]
        if not laid and node not in ends and not any(self.puzzle.givens.get(key) for key in self.line_links[node]):
            variable = self.note_vars[f"cell:{node}"]
            variable.set("" if variable.get() else "x")
        self.updating = False

    def track_counts(self, values):
        view = self.puzzle.view
        used = {node for node, keys in self.line_links.items() if any(values[key] for key in keys)}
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
        for node, keys in self.line_links.items():
            x, y = self.line_point(node)
            degree = sum(values[key] for key in keys)
            if degree == 1 and node not in (view["start"], view["goal"]):
                self.canvas.create_line(x-.1, y, x+.1, y, fill=ACCENT, width=12, capstyle="round",
                                        tags=("route-mark", "track-end"))
            if degree > self.line_limit(node):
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
                     for node, keys in self.line_links.items())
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
        ends = self.line_ends[key]
        size = view["rows"]
        line_names = {}
        for i in range(size):
            line_names[tuple(f"visit:{i},{c}" for c in range(size))] = f"Zeile {i+1}", f"Row {i+1}"
            line_names[tuple(f"visit:{r},{i}" for r in range(size))] = f"Spalte {i+1}", f"Column {i+1}"
        if isinstance(rule, TrackReach):
            node = ends[0]
        else:
            node = next(end for end in ends if f"visit:{end}" in rule.keys and set(rule.keys) >= set(self.line_links[end]))
        other = next(end for end in ends if end != node)
        place, side = cell_names(node), side_names(node, other)
        x, y = self.line_point(node)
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
        for link in self.line_links[node]:
            if domains[link] != {0} or link in self.puzzle.givens:
                continue
            peer = next(end for end in self.line_ends[link] if end != node)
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
