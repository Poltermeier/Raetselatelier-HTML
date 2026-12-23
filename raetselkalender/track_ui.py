"""Drawing, tapping and hints for Gleisbau on the shared route board."""
import math
import tkinter as tk

from .route_generators import incident_edges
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

    def track_point(self, node):
        left, top, step = self.route_geometry
        r, c = track_cell(node)
        return left+(c+.5)*step, top+(r+.5)*step

    def render_track_extras(self):
        """Pencil marks belong to whole cells. Entrance and exit reach the border."""
        view = self.puzzle.view
        self.track_incident = incident_edges(view["edges"])
        self.track_ends = {key: (a, b) for key, a, b in view["edges"]}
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

    def start_track_drag(self, event):
        if self.busy or self.showing_solution:
            return
        node, position = self.grid_position(event)
        if node is None:
            return
        self.route_drag_active = True
        self.route_drag_before = self.capture_history()
        self.track_path = [node]
        self.track_pointer, self.track_rim = position, None
        self.track_drag_moved = False
        self.route_drag_value = None
        if self.note_mode:
            variable = self.note_vars[f"cell:{node}"]
            self.route_drag_value = "" if variable.get() else "x"
            variable.set(self.route_drag_value)
        else:
            self.paint_routes()

    def drag_track(self, event):
        if not self.route_drag_active:
            return
        _, position = self.grid_position(event)
        (y, x), (yy, xx) = self.track_pointer, position
        self.track_pointer = position
        before = list(self.track_path)
        # Fast pointers skip cells, so follow the line between two events.
        parts = max(1, math.ceil(max(abs(yy-y), abs(xx-x))*8))
        for i in range(1, parts+1):
            self.follow_track(y+(yy-y)*i/parts, x+(xx-x)*i/parts)
        if self.track_path == before:
            return
        self.track_drag_moved = True
        if self.note_mode:
            for node in self.track_path:
                self.note_vars[f"cell:{node}"].set(self.route_drag_value)
        else:
            self.lay_track()

    def follow_track(self, y, x):
        """Enter a cell only when the pointer is clearly inside, so grazing a neighbour changes nothing."""
        view = self.puzzle.view
        r, c = max(0, min(view["rows"]-1, int(y//1))), max(0, min(view["cols"]-1, int(x//1)))
        here = track_cell(self.track_path[-1])
        if (r, c) == here:
            self.track_rim = None
            return
        if max(abs(y-r-.5), abs(x-c-.5)) > .36 and 0 <= y < view["rows"] and 0 <= x < view["cols"]:
            self.track_rim = r, c
            return
        while here != (r, c):
            dr, dc = r-here[0], c-here[1]
            down, across = (here[0]+(dr > 0)-(dr < 0), here[1]), (here[0], here[1]+(dc > 0)-(dc < 0))
            if dr and dc:
                # A cut corner runs through the neighbour the pointer grazed.
                following = across if self.track_rim == across or self.track_rim != down and abs(dc) > abs(dr) else down
            else:
                following = down if dr else across
            if not self.extend_track(f"{following[0]},{following[1]}"):
                return
            here = following
        self.track_rim = None

    def extend_track(self, node):
        path = self.track_path
        if node in path:
            # Dragging back takes up the last pieces. A loop is cut off where it closes.
            del path[path.index(node)+1:]
            return True
        if not self.note_mode:
            key = self.track_link(path[-1], node)
            if key not in self.puzzle.givens or not self.puzzle.givens[key]:
                for end, earlier in ((path[-1], path[-2:-1]), (node, [])):
                    links = {k for k in self.track_incident[end] if self.puzzle.givens.get(k)}
                    links |= {self.track_link(end, other) for other in earlier}
                    if key in self.puzzle.givens or len(links) >= self.track_limit(end):
                        return False
        path.append(node)
        return True

    def track_link(self, a, b):
        return next(key for key in self.track_incident[a] if key in self.track_incident[b])

    def track_limit(self, node):
        return 1 if node in (self.puzzle.view["start"], self.puzzle.view["goal"]) else 2

    def track_side(self, node, key, links):
        """Number of links that hang on one side of a cell."""
        seen, queue = {key}, [next(end for end in self.track_ends[key] if end != node)]
        while queue:
            for link in self.track_incident[queue.pop()]:
                if link in links and link not in seen:
                    seen.add(link)
                    queue.extend(self.track_ends[link])
        return len(seen)

    def lay_track(self):
        """Lay the dragged path over the track from before the drag. Older pieces give way to it."""
        path, givens = self.track_path, {key for key, value in self.puzzle.givens.items() if value}
        links = givens | {key for key, value in self.route_drag_before["values"].items() if value == "1"}
        steps = [self.track_link(a, b) for a, b in zip(path, path[1:])]
        loose = path[0] not in (self.puzzle.view["start"], self.puzzle.view["goal"]) and sum(
            key in links for key in self.track_incident[path[0]]) == 1
        # Dragging from a loose end back over its track takes that track up.
        while loose and steps and steps[0] in links:
            links.discard(steps.pop(0))
        links |= givens
        fresh = set(steps)
        links |= fresh
        for node in path if steps else ():
            old = [key for key in self.track_incident[node] if key in links and key not in fresh]
            old.sort(key=lambda key: (key in givens, self.track_side(node, key, links)))
            room = self.track_limit(node)-sum(key in fresh for key in self.track_incident[node])
            links -= set(old[:max(0, len(old)-room)])-givens
        self.updating = True
        for key, var in self.vars.items():
            value = "1" if key in links else ""
            if var.get() != value:
                var.set(value)
        for name, before in self.route_drag_before["notes"].items():
            if name in self.note_vars:
                covered = name[5:] in path and any(key in links for key in self.track_incident[name[5:]])
                value = "" if covered else before
                if self.note_vars[name].get() != value:
                    self.note_vars[name].set(value)
        self.updating = False
        self.on_change()

    def finish_track_tap(self):
        if not self.track_drag_moved and not self.note_mode:
            self.tap_track(self.track_path[0])

    def tap_track(self, node):
        """Remove the track in one cell, or mark an empty cell with a cross."""
        laid = [key for key in self.track_incident[node] if key in self.vars and self.vars[key].get() == "1"]
        self.updating = True
        for key in laid:
            self.vars[key].set("")
        ends = self.puzzle.view["start"], self.puzzle.view["goal"]
        if not laid and node not in ends and not any(self.puzzle.givens.get(key) for key in self.track_incident[node]):
            variable = self.note_vars[f"cell:{node}"]
            variable.set("" if variable.get() else "x")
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
            degree = sum(values[key] for key in keys)
            if degree == 1 and node not in (view["start"], view["goal"]):
                self.canvas.create_line(x-.1, y, x+.1, y, fill=ACCENT, width=12, capstyle="round",
                                        tags=("route-mark", "track-end"))
            if degree > self.track_limit(node):
                self.canvas.create_oval(x-9, y-9, x+9, y+9, outline=WRONG, width=3, tags=("route-mark", "track-branch"))
            elif node not in used and self.note_vars[f"cell:{node}"].get() and not self.showing_solution:
                for direction in (-1, 1):
                    self.canvas.create_line(x-7, y-7*direction, x+7, y+7*direction, fill="#7a877d", width=2,
                                            tags=("route-mark", "route-cross"))
        if self.route_drag_active and not self.note_mode:
            x, y = self.track_point(self.track_path[-1])
            half = step/2-2
            self.canvas.create_rectangle(x-half, y-half, x+half, y+half, fill="", outline="#e8a90f", width=4,
                                         tags=("route-mark", "track-pointer"))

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
