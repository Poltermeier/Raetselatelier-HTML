"""Pentomino selection, responsive layout and atomic moves."""
from .pentomino import normalize_shape, transform_shape


class PentominoDragUI:
    def render_pentomino(self):
        self.pentomino_drag = None
        self.pentomino_pivot = None
        self.pentomino_compact = None
        actions = (
            ("Drehen (R)", self.transform_workshop),
            ("Spiegeln (M)", lambda: self.transform_workshop(mirror=True)),
            ("Zurücklegen", self.return_pentomino),
        )
        self.pentomino_controls = [
            self.activity_button(label, command, 0, 0, tags=(f"pentomino-control-{index}",))
            for index, (label, command) in enumerate(actions)
        ]
        self.layout_pentomino(False)
        for key in ("r", "R", "m", "M"):
            self.canvas.bind(f"<KeyPress-{key}>", lambda event, key=key: self.transform_workshop(mirror=key.lower() == "m"))
        self.canvas.bind("<Button-1>", self.start_pentomino_drag)
        self.canvas.bind("<B1-Motion>", self.move_pentomino_drag)
        self.canvas.bind("<ButtonRelease-1>", self.finish_pentomino_drag)
        self.bind_pentomino_cancel()

    def bind_pentomino_cancel(self):
        # The browser adapter receives pointercancel separately from release.
        pass

    def layout_pentomino(self, compact):
        if self.pentomino_compact == compact:
            return False
        self.cancel_pentomino_drag(paint=False)
        self.pentomino_compact = compact
        view = self.puzzle.view
        if compact:
            width = 396
            step = (width - 28) // view["cols"]
            top = 48
            self.workshop_geometry = ((width - view["cols"] * step) / 2, top, step)
            # Keep touch hit targets away from the adjacent board and tray.
            control_y = top + view["rows"] * step + 55
            tray_y = control_y + 55
            self.pentomino_palette = (8, tray_y, 6, 60, 67, 64, 72, 8)
            controls = [(68 + index * 130, control_y, 124, 54) for index in range(3)]
            self.pentomino_extent = (width, tray_y + 72 + 67 + 8)
        else:
            self.workshop_geometry = (28, 72, 38)
            right = 28 + view["cols"] * 38 + 32
            self.pentomino_palette = (right, 54, 3, 97, 99, 105, 107, 12)
            controls = [(right + 153, 500 + index * 42, 190, 38) for index in range(3)]
            self.pentomino_extent = (right + 314, 612)
        for index, (x, y, width, height) in enumerate(controls):
            tag = f"pentomino-control-{index}"
            self.canvas.coords(tag, x, y)
            self.canvas.itemconfigure(tag, width=width, height=height)
        return True

    def update_pentomino_controls(self):
        name = self.activity_selected
        can_edit = not (self.busy or self.showing_solution) and name is not None
        for index, button in enumerate(self.pentomino_controls):
            enabled = can_edit and (index != 2 or name in self.activity_state["placements"])
            button.configure(state="normal" if enabled else "disabled")

    def pentomino_grid_cell(self, x, y):
        left, top, step = self.workshop_geometry
        return int((y - top) // step), int((x - left) // step)

    def pentomino_at(self, cell):
        row, col = cell
        view = self.puzzle.view
        if not (0 <= row < view["rows"] and 0 <= col < view["cols"]):
            return None
        point = row * view["cols"] + col
        return next((name for name, index in self.activity_state["placements"].items()
                     if point in self.puzzle.options[name][index]), None)

    def pentomino_points(self, name):
        index = self.activity_state["placements"][name]
        return tuple(divmod(cell, self.puzzle.view["cols"]) for cell in self.puzzle.options[name][index])

    def pentomino_shape(self, name):
        if name in self.activity_state["placements"]:
            return normalize_shape(self.pentomino_points(name))
        shape = self.puzzle.view["shapes"][name]
        if name == self.activity_selected:
            return transform_shape(shape, self.workshop_turns, self.workshop_mirror)
        return normalize_shape(shape)

    def select_pentomino(self, name, pivot=None):
        shape = self.pentomino_shape(name)
        original = self.puzzle.view["shapes"][name]
        self.activity_selected = name
        self.workshop_turns, self.workshop_mirror = next(
            (turn, mirror) for turn in range(4) for mirror in (False, True)
            if transform_shape(original, turn, mirror) == shape)
        if pivot is None and name in self.activity_state["placements"]:
            pivot = self.pentomino_points(name)[0]
        self.pentomino_pivot = pivot

    def tap_pentomino(self, x, y):
        for name, (box, _, _, _) in self.pentomino_tray.items():
            left, top, right, bottom = box
            if left <= x < right and top <= y < bottom:
                self.select_pentomino(name)
                self.paint_activity()
                return
        cell = self.pentomino_grid_cell(x, y)
        placed = self.pentomino_at(cell)
        if placed is not None:
            self.select_pentomino(placed, cell)
            self.paint_activity()
            return
        name = self.activity_selected
        if name is None or name in self.activity_state["placements"]:
            return
        row, col = cell
        view = self.puzzle.view
        if 0 <= row < view["rows"] and 0 <= col < view["cols"]:
            points = tuple((row + r, col + c) for r, c in self.pentomino_shape(name))
            cells = self.pentomino_valid_cells(name, points)
            if cells:
                self.place_pentomino(name, cells, points[0])
            else:
                self.status.configure(text="Hier passt das Teil nicht hin.", foreground="#94412d")

    def cancel_pentomino_drag(self, *, paint=True):
        drag = getattr(self, "pentomino_drag", None)
        if drag is None:
            return
        self.pentomino_drag = None
        self.canvas.delete("pentomino-drag")
        self.activity_selected, self.workshop_turns, self.workshop_mirror, self.pentomino_pivot = drag["selection_before"]
        if paint and self.puzzle is drag["puzzle"]:
            self.paint_activity()

    def start_pentomino_drag(self, event):
        if self.busy or self.showing_solution:
            return "break"
        self.canvas.focus_set()
        self.cancel_pentomino_drag(paint=False)
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        drag = dict(puzzle=self.puzzle, origin=(x, y), pointer=(x, y), active=False, piece=None,
                    selection_before=(self.activity_selected, self.workshop_turns, self.workshop_mirror, self.pentomino_pivot))
        pivot = None
        for name, (box, sx, sy, tile) in self.pentomino_tray.items():
            left, top, right, bottom = box
            if left <= x < right and top <= y < bottom:
                shape = self.pentomino_shape(name)
                # The entire card is draggable. Anchor the closest filled square
                # when the gesture starts over the label or an empty corner.
                grab = min(shape, key=lambda p: (sx + (p[1] + .5) * tile - x)**2 +
                                                (sy + (p[0] + .5) * tile - y)**2)
                drag.update(piece=name, shape=shape, grab=grab)
                break
        else:
            cell = self.pentomino_grid_cell(x, y)
            name = self.pentomino_at(cell)
            if name is not None:
                points = self.pentomino_points(name)
                row, col = cell
                pivot = cell
                drag.update(piece=name, shape=normalize_shape(points),
                            grab=(row - min(r for r, _ in points), col - min(c for _, c in points)))
        self.pentomino_drag = drag
        if drag["piece"] is not None:
            self.select_pentomino(drag["piece"], pivot)
            self.paint_activity()
        return "break"

    def pentomino_valid_cells(self, name, points):
        view = self.puzzle.view
        if not all(0 <= row < view["rows"] and 0 <= col < view["cols"] for row, col in points):
            return ()
        cells = tuple(sorted(row * view["cols"] + col for row, col in points))
        occupied = {cell for other, index in self.activity_state["placements"].items()
                    if other != name for cell in self.puzzle.options[other][index]}
        return cells if occupied.isdisjoint(cells) else ()

    def pentomino_drop(self, drag):
        row, col = self.pentomino_grid_cell(*drag["pointer"])
        gr, gc = drag["grab"]
        points = tuple((row - gr + dr, col - gc + dc) for dr, dc in drag["shape"])
        return points, self.pentomino_valid_cells(drag["piece"], points)

    def paint_pentomino_drag(self):
        self.canvas.delete("pentomino-drag")
        drag = self.pentomino_drag
        if drag is None or not drag["active"] or drag["piece"] is None:
            return
        points, cells = self.pentomino_drop(drag)
        left, top, step = self.workshop_geometry
        color = self.puzzle.piece_colors[drag["piece"]]
        for row, col in points:
            x, y = left + col * step, top + row * step
            tag = "pentomino-drop-valid" if cells else "pentomino-drop-invalid"
            self.canvas.create_rectangle(x+1, y+1, x+step-1, y+step-1, fill=color, stipple="gray50",
                                         outline="#175ba2" if cells else "#9a3c30", width=3, tags=("pentomino-drag", tag))
        self.canvas.tag_raise("pentomino-drag")

    def move_pentomino_drag(self, event):
        drag = self.pentomino_drag
        if drag is None:
            return "break"
        if self.busy or self.showing_solution or self.puzzle is not drag["puzzle"]:
            self.cancel_pentomino_drag(paint=False)
            return "break"
        x, y = drag["pointer"] = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        ox, oy = drag["origin"]
        if not drag["active"] and ((x-ox)**2 + (y-oy)**2) * self.canvas.zoom**2 < 16:
            return "break"
        drag["active"] = True
        if drag["piece"] is not None:
            self.paint_pentomino_drag()
        return "break"

    def finish_pentomino_drag(self, event):
        drag = self.pentomino_drag
        if drag is None:
            return "break"
        if self.busy or self.showing_solution or self.puzzle is not drag["puzzle"]:
            self.cancel_pentomino_drag(paint=False)
            return "break"
        if not drag["active"]:
            self.cancel_pentomino_drag(paint=False)
            self.tap_pentomino(self.canvas.canvasx(event.x), self.canvas.canvasy(event.y))
        elif drag["piece"] is None:
            self.cancel_pentomino_drag()
        else:
            drag["pointer"] = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
            _, cells = self.pentomino_drop(drag)
            if cells:
                self.pentomino_drag = None
                self.canvas.delete("pentomino-drag")
                self.place_pentomino(drag["piece"], cells, self.pentomino_grid_cell(*drag["pointer"]))
            else:
                self.cancel_pentomino_drag()
                self.status.configure(text="Hier passt das Teil nicht hin.", foreground="#94412d")
        return "break"

    def place_pentomino(self, name, cells, pivot):
        placements = self.activity_state["placements"]
        index = self.puzzle.options[name].index(cells)
        changed = placements.get(name) != index
        placements[name] = index
        self.select_pentomino(name, pivot)
        if changed:
            self.activity_state["moves"].append((name, index))
            self.on_change()
        else:
            self.paint_activity()

    def return_pentomino(self):
        name = self.activity_selected
        if self.busy or self.showing_solution or name not in self.activity_state["placements"]:
            return
        del self.activity_state["placements"][name]
        self.pentomino_pivot = None
        self.on_change()

    def transform_workshop(self, mirror=False):
        name = self.activity_selected
        if self.busy or self.showing_solution or self.puzzle is None or self.puzzle.view.get("mode") != "pentomino" or name is None:
            return
        drag = self.pentomino_drag
        if drag is not None and drag["piece"] is not None:
            old = drag["shape"]
            row, col = drag["grab"]
            drag["grab"] = ((row, max(c for _, c in old)-col) if mirror else
                            (col, max(r for r, _ in old)-row))
            drag["shape"] = transform_shape(old, 0 if mirror else 1, mirror)
        elif name in self.activity_state["placements"]:
            points = self.pentomino_points(name)
            row, col = self.pentomino_pivot if self.pentomino_pivot in points else points[0]
            offsets = [(r-row, c-col) for r, c in points]
            transformed = tuple((row+r, col-c) if mirror else (row+c, col-r) for r, c in offsets)
            cells = self.pentomino_valid_cells(name, transformed)
            if cells:
                self.place_pentomino(name, cells, (row, col))
            else:
                self.status.configure(text="Hier ist kein Platz zum Drehen oder Spiegeln.", foreground="#94412d")
            self.canvas.focus_set()
            return "break"
        if mirror:
            self.workshop_turns = (-self.workshop_turns) % 4
            self.workshop_mirror = not self.workshop_mirror
        else:
            self.workshop_turns = (self.workshop_turns + 1) % 4
        self.paint_activity()
        self.canvas.focus_set()
        return "break"
