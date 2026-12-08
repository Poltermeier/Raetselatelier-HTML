"""Canvas controls for the classic activities."""
from math import ceil, hypot
import tkinter as tk

from .board_canvas import BoardEntry
from .classic_puzzles import (
    DIRECTIONS, OPERATORS, OPERATION_NAMES, PROFESSIONS, REGION_CELLS, SYMBOLS,
    maze_route, profession_matches, region_covers, unique_symbol_regions,
)

INK, PAPER = "#233a32", "#fffef9"
REGIONS = ("#b9dbe8", "#f0d7a7", "#c5e0bb", "#dfc5e5")
LOCATIONS = (("Links von", "Left of"), ("Rechts von", "Right of"),
             ("Über", "Above"), ("Unter", "Below"))
BOARD = ("activity-board",)


class ClassicPuzzlesUI:
    def initial_classic_activity(self):
        view = self.puzzle.view
        return dict(entries=view.get("locked", {}).copy())

    def classic_label(self, widget, de, en):
        """The browser adapter adds a translated accessible label."""

    def bind_classic_maze_cancel(self):
        """The browser provides a separate pointer-cancel event."""

    def render_classic_activity(self):
        view = self.puzzle.view
        mode = self.puzzle.type_id
        self.classic_region = 0
        self.classic_cursor = None
        self.classic_controls = []
        self.classic_vars = {}
        self.classic_drag = None
        if mode == "handwerklich-begabt":
            cols = view["cols"]
            pitch = 318 / cols
            for index, job in enumerate(view["board"]):
                row, col = divmod(index, cols)
                emoji, de, en = PROFESSIONS[job]
                control = self.activity_button(emoji, lambda i=index: self.pick_profession(i),
                                               23 + (col+.5)*pitch, 151 + (row+.5)*pitch,
                                               pitch-2, height=pitch-2, style="TButton")
                self.classic_label(control, f"{de}, Zeile {row+1}, Spalte {col+1}",
                                   f"{en}, row {row+1}, column {col+1}")
                self.classic_controls.append(control)
        elif mode == "teilbarkeit":
            for region in range(4):
                control = self.activity_button(
                    self.discovery_text(f"Gebiet {region+1}", f"Region {region+1}"),
                    lambda i=region: self.pick_classic_region(i), 51 + region*87, 326, 82, height=44)
                self.classic_controls.append(control)
            self.canvas.bind("<Button-1>", self.click_classic_region)
            for key, offset in (("Up", (-1, 0)), ("Down", (1, 0)), ("Left", (0, -1)), ("Right", (0, 1))):
                self.canvas.bind(f"<{key}>", lambda event, offset=offset: self.key_classic_region(*offset))
            self.canvas.bind("<KeyPress-space>", lambda event: self.assign_classic_region(self.classic_cursor))
        elif mode == "labyrinth":
            self.canvas.bind("<Button-1>", self.start_classic_maze)
            self.canvas.bind("<B1-Motion>", self.drag_classic_maze)
            self.canvas.bind("<ButtonRelease-1>", self.finish_classic_maze)
            self.bind_classic_maze_cancel()
            for key, offset in (("Up", (-1, 0)), ("Down", (1, 0)), ("Left", (0, -1)), ("Right", (0, 1))):
                self.canvas.bind(f"<{key}>", lambda event, offset=offset: self.key_classic_maze(*offset))
            for i, (arrow, de, en, dr, dc) in enumerate((
                    ("↑", "Oben", "Up", -1, 0), ("←", "Links", "Left", 0, -1),
                    ("↓", "Unten", "Down", 1, 0), ("→", "Rechts", "Right", 0, 1))):
                button = self.activity_button(arrow, lambda dr=dr, dc=dc: self.key_classic_maze(dr, dc),
                                              86 + i*64, 409, 54, height=42)
                self.classic_label(button, de, en)
        elif mode == "rechenchaos":
            check = self.root.register(lambda value: not value or len(value) <= 3 and value.isascii() and value.isdecimal())
            for index in range(len(view["tasks"])):
                key = str(index)
                col, row = divmod(index, len(view["tasks"])//2)
                variable = tk.StringVar()
                entry = BoardEntry(self.canvas, textvariable=variable, width=3, justify="center", font=("Helvetica", 17))
                entry.configure(validate="key", validatecommand=(check, "%P"))
                self.extra_widgets.append(entry)
                self.activity_controls.append(entry)
                self.canvas.create_window(132+col*175, 149+row*53, window=entry, width=59, height=41,
                                          tags=("activity-controls",))
                self.classic_label(entry, f"Ergebnis {index+1}", f"Result {index+1}")
                self.classic_vars[key] = variable
                variable.trace_add("write", lambda *_args, key=key: self.set_classic_result(key))
        self.paint_classic_activity()

    def pick_profession(self, index):
        if not (self.busy or self.showing_solution):
            self.activity_state["entries"]["answer"] = index
            self.on_change()

    def pick_classic_region(self, region):
        if not (self.busy or self.showing_solution):
            self.classic_region = region
            self.paint_activity()

    def click_classic_region(self, event):
        self.canvas.focus_set()
        return self.assign_classic_region(self.classic_index(self.classic_coordinates(event)))

    def key_classic_region(self, dr, dc):
        row, col = divmod(self.classic_cursor if self.classic_cursor is not None else 0, 5)
        r, c = row+dr, col+dc
        if 0 <= r < 5 and 0 <= c < 5:
            self.classic_cursor = r*5+c
            self.paint_activity()
        return "break"

    def assign_classic_region(self, index):
        if self.busy or self.showing_solution:
            return "break"
        if index is None or index == 12 or str(index) in self.puzzle.view["locked"]:
            return "break"
        self.classic_cursor = index
        key = str(index)
        entries = self.activity_state["entries"]
        if entries.get(key) == self.classic_region:
            del entries[key]
        else:
            entries[key] = self.classic_region
        self.on_change()
        return "break"

    def set_classic_result(self, key):
        if self.updating or self.busy or self.showing_solution:
            return
        text = self.classic_vars[key].get()
        entries = self.activity_state["entries"]
        if text:
            entries[key] = int(text)
        else:
            entries.pop(key, None)
        self.on_change()

    def classic_coordinates(self, event):
        return self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)

    def classic_index(self, point):
        left, top, pitch = self.classic_geometry
        size = self.puzzle.view["size"]
        col, row = (int((coordinate-origin)//pitch) for coordinate, origin in zip(point, (left, top)))
        return row*size+col if 0 <= row < size and 0 <= col < size else None

    def classic_center(self, index):
        left, top, pitch = self.classic_geometry
        row, col = divmod(index, self.puzzle.view["size"])
        return left+(col+.5)*pitch, top+(row+.5)*pitch

    def classic_path(self):
        return self.activity_state["entries"].get("path", (0,))

    def advance_classic_maze(self, path, index, *, tap=False):
        if index is None or index == path[-1]:
            return
        if tap and index in path:
            del path[path.index(index)+1:]
        elif index in self.puzzle.view["links"][path[-1]]:
            if len(path) > 1 and index == path[-2]:
                path.pop()
            elif index not in path:
                path.append(index)

    def start_classic_maze(self, event):
        if self.busy or self.showing_solution:
            return "break"
        self.canvas.focus_set()
        point = self.classic_coordinates(event)
        before = tuple(self.classic_path())
        path = list(before)
        self.advance_classic_maze(path, self.classic_index(point), tap=True)
        self.classic_drag = (before, path, point)
        self.paint_classic_trace()
        return "break"

    def drag_classic_maze(self, event):
        if self.classic_drag is None:
            return "break"
        before, path, (a, b) = self.classic_drag
        x, y = self.classic_coordinates(event)
        steps = max(1, ceil(hypot(x-a, y-b)/(self.classic_geometry[2]/4)))
        for i in range(1, steps+1):
            point = (a+(x-a)*i/steps, b+(y-b)*i/steps)
            self.advance_classic_maze(path, self.classic_index(point))
        self.classic_drag = before, path, (x, y)
        self.paint_classic_trace()
        return "break"

    def finish_classic_maze(self, event):
        if self.classic_drag is None:
            return "break"
        self.drag_classic_maze(event)
        before, path, _ = self.classic_drag
        self.classic_drag = None
        if tuple(path) != before and tuple(self.classic_path()) == before and not (self.busy or self.showing_solution):
            self.activity_state["entries"]["path"] = path
            self.on_change()
        else:
            self.paint_classic_trace()
        return "break"

    def cancel_classic_maze(self):
        if getattr(self, "classic_drag", None) is not None:
            self.classic_drag = None
            self.paint_classic_trace()

    def key_classic_maze(self, dr, dc):
        if self.busy or self.showing_solution or self.classic_drag is not None:
            return "break"
        size = self.puzzle.view["size"]
        path = list(self.classic_path())
        row, col = divmod(path[-1], size)
        r, c = row+dr, col+dc
        if 0 <= r < size and 0 <= c < size:
            self.advance_classic_maze(path, r*size+c)
            if tuple(path) != tuple(self.classic_path()):
                self.activity_state["entries"]["path"] = path
                self.on_change()
        return "break"

    def paint_classic_activity(self):
        mode = self.puzzle.type_id
        self.update_activity_controls()
        if mode == "handwerklich-begabt":
            height = self.paint_professions()
        elif mode == "teilbarkeit":
            height = self.paint_classic_regions()
        elif mode == "labyrinth":
            height = self.paint_classic_maze()
        else:
            height = self.paint_arithmetic_chaos()
        self.canvas.configure(scrollregion=(0, 0, 364, height))

    def paint_professions(self):
        view = self.puzzle.view
        entries = self.activity_state["entries"]
        for i, (direction, job, reach) in enumerate(view["clues"]):
            emoji, de, en = PROFESSIONS[job]
            left, right = LOCATIONS[direction]
            modifier = "Direkt " if reach == 1 else ""
            prefix = "Directly " if reach == 1 else ""
            self.centered(39, 27 + i*31, emoji, size=17)
            self.discovery_label(65, 16+i*31, f"{modifier}{left.lower() if modifier else left}: {de}",
                                 f"{prefix}{right.lower() if prefix else right}: {en}", size=12, bold=True)
        for index, button in enumerate(self.classic_controls):
            self.discovery_pressed(button, index == entries.get("answer"))
        return 165 + 318*view["rows"]/view["cols"]

    def paint_classic_maze(self):
        size = self.puzzle.view["size"]
        links = self.puzzle.view["links"]
        pitch = 330/size
        self.classic_geometry = (17, 15, pitch)
        self.tile((17, 15, 347, 345), PAPER, outline=INK, width=2)
        wall_width = min(2, pitch/11)
        for index in range(size*size):
            row, col = divmod(index, size)
            x, y = 17 + col*pitch, 15 + row*pitch
            if col+1 < size and index+1 not in links[index]:
                self.canvas.create_line(x+pitch, y, x+pitch, y+pitch, width=wall_width, fill=INK, tags=BOARD)
            if row+1 < size and index+size not in links[index]:
                self.canvas.create_line(x, y+pitch, x+pitch, y+pitch, width=wall_width, fill=INK, tags=BOARD)
        for index, glyph, color in ((0, "S", "#a9d8bd"), (size*size-1, "★", "#f0d7a7")):
            x, y = self.classic_center(index)
            r = pitch*.35
            self.canvas.create_oval(x-r, y-r, x+r, y+r, fill=color, outline="", tags=BOARD)
            self.centered(x, y, glyph, size=min(12, round(pitch*.6)))
        self.paint_classic_trace()
        self.discovery_label(17, 358, "Zeichnen, tippen oder Pfeile nutzen.",
                             "Draw, tap, or use the arrows.", width=330, size=11)
        return 438

    def paint_classic_trace(self):
        path = self.classic_drag[1] if self.classic_drag is not None else self.classic_path()
        self.canvas.delete("classic-maze-trace")
        tags = (*BOARD, "classic-maze-trace")
        radius = min(5, self.classic_geometry[2]*.23)
        if len(path) > 1:
            points = [coordinate for index in path for coordinate in self.classic_center(index)]
            self.canvas.create_line(*points, fill="#2b795a", width=radius, capstyle="round", joinstyle="round", tags=tags)
        x, y = self.classic_center(path[-1])
        self.canvas.create_oval(x-radius, y-radius, x+radius, y+radius, outline=PAPER, width=1.5, fill="#27644c", tags=tags)

    def paint_classic_regions(self):
        view = self.puzzle.view
        entries = self.activity_state["entries"]
        self.classic_geometry = (34, 12, 59)
        for index, symbol in enumerate(view["board"]):
            key = str(index)
            region = entries.get(key)
            x, y = self.classic_center(index)
            self.tile((x-29, y-29, x+29, y+29), INK if index == 12 else
                      PAPER if region is None else REGIONS[region],
                      outline="#246b91" if index == self.classic_cursor else "#8da399",
                      width=3 if index == self.classic_cursor else 1)
            if index != 12:
                glyph, color = SYMBOLS[symbol]
                self.centered(x, y, glyph, size=26, color=color)
                if region is not None:
                    self.centered(x-20, y-19, str(region+1), size=9)
                if key in view["locked"]:
                    self.centered(x+20, y-18, "•", size=11)
        for i, button in enumerate(self.classic_controls):
            self.discovery_pressed(button, i == self.classic_region)
        self.discovery_label(18, 355, "Gebiet wählen und Felder antippen. Mit Pfeiltasten und Leertaste geht es auch.",
                             "Choose a region and tap tiles, or use arrow keys and Space.", size=10, width=330)
        return 395

    def paint_arithmetic_chaos(self):
        view = self.puzzle.view
        mapping = view["mapping"]
        entries = self.activity_state["entries"]
        self.discovery_label(18, 12, "Zeichen lesen", "Read the signs", bold=True)
        for s, operation in enumerate(mapping):
            x = 26 + s*83
            self.tile((x-8, 41, x+70, 91), "#e8efe7")
            self.discovery_label(x, 47, f"{OPERATORS[s]} bedeutet", f"{OPERATORS[s]} means", size=9)
            self.centered(x+30, 75, OPERATORS[operation], size=17)
        previous = self.updating
        self.updating = True
        try:
            for index, (a, symbol, b) in enumerate(view["tasks"]):
                col, row = divmod(index, len(view["tasks"])//2)
                x, y = 14+col*175, 149+row*53
                self.discovery_label(x, y-30, f"Aufgabe {index+1}", f"Task {index+1}", size=9)
                self.word_text(x+5, y-10, f"{a} {OPERATORS[symbol]} {b} =", size=13, bold=True)
                variable = self.classic_vars[str(index)]
                if variable.get() != str(entries.get(str(index), "")):
                    variable.set(str(entries.get(str(index), "")))
        finally:
            self.updating = previous
        return 135 + len(view["tasks"])//2*53

    def on_classic_change(self):
        if self.puzzle.type_id == "labyrinth":
            self.paint_classic_trace()
        else:
            self.paint_activity()
        entries = self.activity_state["entries"]
        status, _ = self.puzzle.check(entries)
        if status == "correct":
            self.show_success()
            return
        self.hide_success(reset=True)
        self.dismiss_error(reset=True)
        if status == "wrong":
            message = {
                "handwerklich-begabt": ("Diese Figur erfüllt noch nicht alle Hinweise.", "This person does not fit every clue."),
                "teilbarkeit": ("Prüfe die sechs Symbole und den Zusammenhang jedes Gebiets.", "Check each region's six symbols and connectivity."),
                "rechenchaos": ("Vergleiche die eingetragenen Ergebnisse mit der Legende.", "Compare the entered results with the legend."),
            }.get(self.puzzle.type_id)
            if message:
                self.status.configure(text=self.discovery_text(*message), foreground="#94412d")
                return
        self.status.configure(text="", foreground=INK)

    def classic_hint(self):
        view, mode = self.puzzle.view, self.puzzle.type_id
        entries = self.activity_state["entries"]
        if mode == "handwerklich-begabt":
            _, job, _ = view["clues"][self.hint_stage]
            candidates = tuple(profession_matches(view["board"], view["cols"], view["clues"][:self.hint_stage+1]))
            _, de, en = PROFESSIONS[job]
            return self.discovery_text(f"Vergleiche die Reihe oder Spalte bei „{de}“. Nach den ersten {self.hint_stage+1} Hinweisen bleiben {len(candidates)} mögliche Figuren.",
                                       f"Compare the row or column containing a {en.lower()}. The first {self.hint_stage+1} clues leave {len(candidates)} possible people.")
        if mode == "labyrinth":
            path = self.classic_path()
            route = maze_route(view["links"], path[-1], view["size"]**2-1, path[:-1])
            if len(route) > 1:
                radius = min(8, self.classic_geometry[2]*.36)
                for index in route[:self.hint_stage+1]:
                    x, y = self.classic_center(index)
                    self.outline_assist((x-radius, y-radius, x+radius, y+radius), hint=True)
                return self.discovery_text("Prüfe den markierten offenen Gang.", "Check the highlighted open passage.")
            return self.discovery_text("Gehe zum letzten Abzweig zurück.", "Go back to the last junction.")
        if mode == "teilbarkeit":
            masks = unique_symbol_regions(view["board"])
            assignment = {i: {int(k) for k, value in entries.items() if value == i} for i in range(4)}
            if any(len({view["board"][k] for k in group}) < len(group) for group in assignment.values()):
                return self.discovery_text("In einem Gebiet kommt ein Symbol doppelt vor.", "A region contains a duplicate symbol.")
            # Find an unassigned tile that is in the only compatible region for a marked tile.
            covers = next(region_covers(masks))
            for group in assignment.values():
                if not group:
                    continue
                anchors = sum(1 << index for index in group)
                mask = next((region for region in covers if region & anchors == anchors), None)
                if mask is None:
                    return self.discovery_text("Einige Felder desselben Gebiets lassen sich nicht gemeinsam ergänzen.",
                                               "Some tiles assigned to one region cannot be completed together.")
                if self.hint_stage:
                    target = next((i for i in REGION_CELLS if mask >> i & 1 and str(i) not in entries), None)
                    if target is not None:
                        a, b = self.classic_center(next(iter(group)))
                        c, d = self.classic_center(target)
                        self.outline_assist((a-24, b-24, a+24, b+24), hint=True)
                        self.outline_assist((c-24, d-24, c+24, d+24), hint=True)
                        return self.discovery_text("Diese Felder können ins gleiche Gebiet.", "These tiles can share a region.")
            return self.discovery_text("Beginne am Rand. Suche für ein Gebiet je ein Exemplar der sechs Symbole.",
                                       "Start on the edge. Look for one of each of the six symbols.")
        index = next((i for i in range(len(view["tasks"])) if entries.get(str(i)) != self.puzzle.solution[str(i)]), 0)
        a, symbol, b = view["tasks"][index]
        de, en = OPERATION_NAMES[view["mapping"][symbol]]
        if self.hint_stage:
            de, en = f"{a} und {b}: {de}.", f"{a} and {b}: {en}."
        else:
            de, en = f"Prüfe Zeichen {OPERATORS[symbol]} in Aufgabe {index+1}.", f"Check the {OPERATORS[symbol]} sign in task {index+1}."
        return self.discovery_text(de, en)
