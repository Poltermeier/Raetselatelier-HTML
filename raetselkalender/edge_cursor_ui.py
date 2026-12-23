"""Keyboard drawing for boards made of links: arrows move, Space lifts and lowers the pen."""
import math

from .line_generators import RAY_DIRECTIONS

DIRECTIONS = {"<Left>": (0, -1), "<Right>": (0, 1), "<Up>": (-1, 0), "<Down>": (1, 0)}
TAG = "edge-cursor"
BLUE = "#17619b"


class EdgeCursorUI:
    def init_edge_cursor(self):
        """Bind the keys after a board with links was drawn."""
        self.edge_cursor = None
        self.edge_pen = False
        self.edge_links = {}
        self.edge_points = {}
        kind = self.puzzle.view["kind"]
        if kind == "routes":
            for key, a, b in self.puzzle.view["edges"]:
                x1, y1, x2, y2 = self.route_segments[key]
                self.edge_points[a], self.edge_points[b] = (x1, y1), (x2, y2)
                self.link_points(a, b, key)
        elif kind == "hashi":
            for key, a, b in self.puzzle.view["edges"]:
                self.edge_points[a], self.edge_points[b] = self.hashi_xy(a), self.hashi_xy(b)
                self.link_points(a, b, key)
        elif kind == "rectangles":
            rows, cols = self.puzzle.view["rows"], self.puzzle.view["cols"]
            for r in range(rows+1):
                for c in range(cols+1):
                    self.edge_points[f"{r},{c}"] = 28+c*52, 28+r*52
                    if c < cols:
                        self.link_points(f"{r},{c}", f"{r},{c+1}", ("h", r, c))
                    if r < rows:
                        self.link_points(f"{r},{c}", f"{r+1},{c}", ("v", r, c))
        else:
            return
        for sequence, direction in DIRECTIONS.items():
            self.canvas.bind(sequence, lambda event, step=direction: self.move_edge_cursor(*step))
        self.canvas.bind("<KeyPress-space>", self.toggle_edge_pen)
        self.canvas.bind("<Return>", self.press_edge_cursor)

    def link_points(self, a, b, key):
        (r, c), (rr, cc) = (tuple(map(int, node.split(","))) for node in (a, b))
        direction = (rr > r)-(rr < r), (cc > c)-(cc < c)
        self.edge_links[a, direction] = b, key
        self.edge_links[b, (-direction[0], -direction[1])] = a, key

    def edge_cursor_blocked(self):
        return self.busy or self.showing_solution or self.route_drag_active or self.border_drag_active

    def place_edge_cursor(self):
        if self.edge_cursor is None:
            self.edge_cursor = min(self.edge_points, key=lambda key: tuple(map(int, key.split(","))))
            if self.is_track():
                self.edge_cursor = self.puzzle.view["start"]
            return True
        return False

    def move_edge_cursor(self, dr, dc):
        if self.edge_cursor_blocked():
            return "break"
        if self.place_edge_cursor():
            self.edge_status()
            return "break"
        found = self.edge_links.get((self.edge_cursor, (dr, dc)))
        if found is None:
            return "break"
        target, key = found
        if not self.edge_pen:
            self.edge_cursor = target
            self.edge_status()
            return "break"
        if self.puzzle.view["kind"] == "hashi":
            # Bridges have a count, so the cursor stays and the same arrow continues.
            self.change_hashi(key)
        else:
            node, self.edge_cursor = self.edge_cursor, target
            if self.is_rays() and not self.note_mode:
                self.step_ray(node, RAY_DIRECTIONS.index((dr, dc)), target)
            else:
                self.toggle_edge_link(key, target)
        self.draw_edge_cursor()
        return "break"

    def toggle_edge_link(self, key, target):
        if self.puzzle.view["kind"] == "rectangles":
            if key in self.border_items:
                self.toggle_border(key)
            return
        if self.is_track() and self.note_mode:
            variable = self.note_vars[f"cell:{target}"]
        elif key in self.puzzle.givens:
            return
        else:
            variable = self.note_vars[key] if self.note_mode else self.vars[key]
        variable.set("" if variable.get() else "x" if self.note_mode else "1")

    def toggle_edge_pen(self, event=None):
        if not self.edge_cursor_blocked():
            self.place_edge_cursor()
            self.edge_pen = not self.edge_pen
            self.edge_status()
        return "break"

    def press_edge_cursor(self, event=None):
        if not self.is_track() or self.edge_cursor_blocked() or self.edge_cursor is None:
            return self.toggle_edge_pen()
        if self.note_mode:
            variable = self.note_vars[f"cell:{self.edge_cursor}"]
            variable.set("" if variable.get() else "x")
        else:
            self.tap_track(self.edge_cursor)
            self.on_change()
        self.draw_edge_cursor()
        return "break"

    def lift_edge_pen(self):
        """Used by Escape. Returns whether there was something to lift."""
        if not getattr(self, "edge_pen", False):
            return False
        self.edge_pen = False
        self.edge_status()
        return True

    def hide_edge_cursor(self, event=None):
        self.edge_pen = False
        self.canvas.delete(TAG)

    def draw_edge_cursor(self):
        self.canvas.delete(TAG)
        x, y = self.edge_points[self.edge_cursor]
        radius = 27 if self.puzzle.view["kind"] == "hashi" else 11
        self.canvas.create_oval(x-radius, y-radius, x+radius, y+radius, outline=BLUE, width=3,
                                fill="", tags=(TAG,))
        if self.edge_pen:
            for angle in range(4):
                a = math.pi/2*angle
                self.canvas.create_line(x+radius*math.cos(a), y+radius*math.sin(a),
                                        x+(radius+6)*math.cos(a), y+(radius+6)*math.sin(a),
                                        fill=BLUE, width=3, tags=(TAG,))

    def edge_status(self):
        self.draw_edge_cursor()
        r, c = (int(part)+1 for part in self.edge_cursor.split(","))
        de = "Stift unten. Pfeiltasten zeichnen." if self.edge_pen else "Stift oben. Leertaste senkt ihn."
        en = "Pen down. Arrow keys draw." if self.edge_pen else "Pen up. Space lowers it."
        self.status.configure(text=self.discovery_text(f"Zeile {r}, Spalte {c} · {de}", f"Row {r}, column {c} · {en}"),
                              foreground="#233a32")
