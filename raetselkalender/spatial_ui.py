"""Puzzle boards for symmetric regions, water levels, fleets and networks."""
from collections import Counter
from math import hypot, inf

from .board_canvas import BoardCombobox
from .generators import cell, lines
from .network_puzzles import NETWORK_TITLES, edge_key
from .spatial_puzzles import SPATIAL_TITLES

BOARD_MODES = SPATIAL_TITLES.keys() | NETWORK_TITLES.keys()
INK, PAPER, LINE = "#233a32", "#fffef9", "#c3cec4"
BLUE, WATER = "#23618b", "#a9d8f6"
GRAPH_WIDTH = 520
POWER_COMPACT_WIDTH = 400
POWER_PANEL_WIDTH = 218
POWER_WIDE_AT = GRAPH_WIDTH + POWER_PANEL_WIDTH + 8
POWER_NODE_HALF_WIDTH, POWER_NODE_HALF_HEIGHT = 51, 36
MARGIN, STEP = 44, 44
GALAXY_COLORS = ("#efada0", "#abcef1", "#e7c0e8", "#a7d6bc", "#f0d291",
                 "#bcbbe9", "#a7d7da", "#e4c7a6", "#f1b6cd", "#bfd497")
GALAXY_OUTLINES = ("#973e33", "#2c608f", "#7d4083", "#23634a", "#885d13",
                   "#49459d", "#226774", "#794721", "#943d61", "#4d661e")


class SpatialUI:
    def render_spatial_activity(self):
        view = self.puzzle.view
        self.spatial_buttons = {}
        self.spatial_water = False
        if view["mode"] in NETWORK_TITLES:
            power = view["mode"] == "stromnetz"
            self.power_wide = power and self.canvas.winfo_width() >= POWER_WIDE_AT
            self.power_selected_edge = None
            for a, b in view["edges"]:
                key = edge_key(a, b)
                if key in self.puzzle.givens:
                    continue
                tag = f"spatial-control:{key}"
                if power:
                    cap = view["capacities"][key]
                    control = BoardCombobox(self.canvas, state="readonly",
                                           values=[f"{amount} / {cap}" for amount in range(cap+1)])
                    self.extra_widgets.append(control)
                    self.activity_controls.append(control)
                    self.canvas.create_window(0, 0, window=control, width=82, height=39,
                                              tags=("activity-controls", tag))
                    control.bind("<<ComboboxSelected>>", lambda event, key=key: self.set_spatial_flow(key))
                    control.bind("<FocusIn>", lambda event, key=key: self.focus_power_line(key))
                else:
                    (x1, y1), (x2, y2) = view["positions"][a], view["positions"][b]
                    control = self.activity_button("", lambda key=key: self.toggle_spatial_edge(key),
                                                   (x1+x2)/2, (y1+y2)/2, 65, height=39, style="TButton",
                                                   tags=(tag,))
                self.spatial_buttons[key] = control
        else:
            self.canvas.configure(cursor="hand2")
            self.canvas.bind("<Button-1>", self.click_spatial_board)
            if view["mode"] == "battleships":
                self.canvas.bind("<Button-3>", lambda event: self.click_spatial_board(event, water=True))
                bottom = MARGIN + view["size"]*STEP
                self.spatial_buttons["ship"] = self.activity_button(
                    "Schiff", lambda: self.spatial_mark_water(False), 101, bottom+58, 110, style="TButton")
                self.spatial_buttons["water"] = self.activity_button(
                    "Wasser", lambda: self.spatial_mark_water(True), 220, bottom+58, 110, style="TButton")
        self.paint_activity()

    def spatial_values(self):
        return self.puzzle.solution if self.showing_solution else self.puzzle.givens | self.activity_state["placed"]

    def spatial_progress(self):
        mode = self.puzzle.view["mode"]
        values = self.spatial_values()
        if mode != "spiral-galaxien":
            return {key: values.get(key, 0) for key in self.puzzle.model.domains}
        return values

    def spatial_mark_water(self, value):
        self.spatial_water = value
        self.paint_activity()

    def toggle_spatial_orientation(self, key, value):
        placed = self.activity_state["placed"]
        if placed.get(key) == value:
            placed.pop(key)
        else:
            placed[key] = value

    def click_spatial_board(self, event, *, water=False):
        if self.busy or self.showing_solution:
            return
        view = self.puzzle.view
        mode, size = view["mode"], view["size"]
        x = self.canvas.canvasx(event.x)-MARGIN
        y = self.canvas.canvasy(event.y)-MARGIN
        r, c = int(y//STEP), int(x//STEP)
        if not (0 <= r < size and 0 <= c < size):
            return
        key = cell(r, c)
        if mode == "spiral-galaxien":
            centers = view["centers"]
            for index, (cy, cx) in enumerate(centers):
                if (x-(cx+1)*STEP/2)**2+(y-(cy+1)*STEP/2)**2 <= 15**2:
                    self.activity_selected = index
                    self.paint_activity()
                    return "break"
            index = self.activity_selected
            if index is None or index not in self.puzzle.model.domains[key] or key in self.puzzle.givens:
                return
            cy, cx = centers[index]
            mate = cell(cy-r, cx-c)
            values = self.spatial_values()
            if mate in self.puzzle.givens:
                return
            placed = self.activity_state["placed"]
            remove = placed.get(key) == index
            for point in (key, mate):
                old = values.get(point)
                if old is not None:
                    pr, pc = map(int, point.split(","))
                    oy, ox = centers[old]
                    placed.pop(cell(oy-pr, ox-pc), None)
                placed.pop(point, None)
            if not remove:
                placed.update({key: index, mate: index})
        elif mode == "aquarium":
            if self.note_mode:
                notes = self.activity_state["notes"]
                mark = notes.get(key)
                if mark == "wet":
                    del notes[key]
                else:
                    notes[key] = "wet" if mark == "dry" else "dry"
            else:
                tanks = view["tanks"]
                placed = self.activity_state["placed"]
                tank = [k for k, number in tanks.items() if number == tanks[key]]
                rows = {k: int(k.split(",")[0]) for k in tank}
                height = min((rows[k] for k in tank if placed.get(k) == 1), default=size)
                height = size if height == r else r
                placed.update({k: int(rows[k] >= height) for k in tank})
        elif key not in self.puzzle.givens:
            self.toggle_spatial_orientation(key, 0 if self.spatial_water or water else 1)
        self.on_change()
        return "break"

    def toggle_spatial_edge(self, key):
        if self.busy or self.showing_solution:
            return
        placed = self.activity_state["placed"]
        placed[key] = 1 - placed.get(key, 0)
        self.on_change()

    def set_spatial_flow(self, key):
        if self.busy or self.showing_solution:
            return
        value = self.spatial_buttons[key].current()
        if value >= 0:
            self.power_selected_edge = key
            self.activity_state["placed"][key] = value
            self.on_change()

    def focus_power_line(self, key):
        if not self.busy and not self.showing_solution and self.power_selected_edge != key:
            self.power_selected_edge = key
            self.paint_activity()
            self.refresh_assist_review()

    def layout_power_grid(self, width):
        if self.puzzle.type_id == "stromnetz":
            wide = width >= POWER_WIDE_AT
            if wide != self.power_wide:
                self.power_wide = wide
                self.clear_hint()
                self.paint_activity()
                self.refresh_assist_review()

    def paint_spatial_activity(self):
        view = self.puzzle.view
        if view["mode"] in NETWORK_TITLES:
            self.paint_network()
        else:
            self.paint_spatial_grid()
        self.update_activity_controls()

    def paint_spatial_grid(self):
        view = self.puzzle.view
        mode, size = view["mode"], view["size"]
        values, tags = self.spatial_values(), ("activity-board",)
        notes = self.activity_state["notes"] if mode == "aquarium" and not self.showing_solution else {}
        end = MARGIN+size*STEP
        for r in range(size):
            for c in range(size):
                key = cell(r, c)
                value = values.get(key)
                x, y = MARGIN+c*STEP, MARGIN+r*STEP
                color = PAPER
                if mode == "spiral-galaxien" and value is not None:
                    color = GALAXY_COLORS[value % len(GALAXY_COLORS)]
                elif value == 1:
                    color = WATER if mode == "aquarium" else "#173b61"
                elif value == 0 and mode == "battleships":
                    color = "#e7f2f7"
                self.canvas.create_rectangle(x, y, x+STEP, y+STEP, fill=color,
                                             outline=LINE, tags=(*tags, f"spatial-cell:{key}"))
                if key in notes:
                    self.paint_aquarium_note(key, notes[key], x, y)
                if mode == "battleships":
                    mark = "·" if key in self.puzzle.givens else "×" if value == 0 else ""
                    if mark:
                        self.canvas.create_text(x+STEP/2, y+STEP/2, text=mark,
                                                font=("Helvetica", 22), fill=PAPER if value else BLUE, tags=tags)
        if mode != "battleships":
            owners = view["tanks"] if mode == "aquarium" else values
            for r in range(size):
                for c in range(size):
                    x, y = MARGIN+c*STEP, MARGIN+r*STEP
                    owner = owners.get(cell(r, c))
                    if c and owner != owners.get(cell(r, c-1)):
                        self.canvas.create_line(x, y, x, y+STEP, fill=INK, width=2, tags=tags)
                    if r and owner != owners.get(cell(r-1, c)):
                        self.canvas.create_line(x, y, x+STEP, y, fill=INK, width=2, tags=tags)
        self.canvas.create_rectangle(MARGIN, MARGIN, end, end, outline=INK, width=2, tags=tags)
        if mode == "spiral-galaxien":
            for index, (r, c) in enumerate(view["centers"]):
                x, y = MARGIN+(c+1)*STEP/2, MARGIN+(r+1)*STEP/2
                active = index == self.activity_selected
                radius = 11 if active else 8
                self.canvas.create_oval(x-radius, y-radius, x+radius, y+radius, fill=PAPER,
                                        outline=GALAXY_OUTLINES[index % len(GALAXY_OUTLINES)],
                                        width=4 if active else 2, tags=(*tags, f"galaxy-center:{index}"))
            bottom = end+20
        else:
            for i, (keys, total) in enumerate(zip(lines(size), view["row_totals"]+view["col_totals"])):
                count = sum(values.get(key, 0) for key in keys)
                row = i < size
                x = MARGIN-19 if row else MARGIN+(i-size+.5)*STEP
                y = MARGIN+(i+.5)*STEP if row else MARGIN-20
                self.canvas.create_text(x, y, text=str(total), fill="#a43737" if count > total else INK,
                                        font=("Helvetica", 16, "bold"), tags=tags)
            bottom = end+20
            if mode == "battleships":
                description = "Flotte · " + "   ".join(f"{count} × {length}" for length, count in Counter(view["fleet"]).items())
                self.word_text(MARGIN, end+14, description, size=11, bold=True)
                for key in ("ship", "water"):
                    self.spatial_buttons[key].configure(style="DifficultyOn.TButton" if self.spatial_water == (key == "water") else "TButton")
                bottom = end+90
        self.canvas.configure(scrollregion=(0, 0, end+MARGIN, bottom))

    def paint_aquarium_note(self, key, mark, x, y):
        x, y = x+STEP-10, y+10
        tags = ("activity-board", f"aquarium-note:{key}")
        self.canvas.create_oval(x-6, y-6, x+6, y+6, fill=PAPER, outline="#a9bbbd", tags=tags)
        if mark == "wet":
            self.canvas.create_oval(x-3, y-3, x+3, y+3, fill=BLUE, outline="", tags=tags)
        else:
            for rise in (-3, 3):
                self.canvas.create_line(x-3, y-rise, x+3, y+rise, fill="#7b5133", width=1.5, tags=tags)

    def paint_network(self):
        view, values = self.puzzle.view, self.spatial_progress()
        if view["mode"] == "stromnetz":
            self.paint_power_grid(view, values)
            return
        tags = ("activity-board",)
        positions = view["positions"]
        for a, b in view["edges"]:
            key = edge_key(a, b)
            amount = values[key]
            x1, y1 = positions[a]
            x2, y2 = positions[b]
            length = hypot(x2-x1, y2-y1)
            dx, dy = 27*(x2-x1)/length, 27*(y2-y1)/length
            self.canvas.create_line(x1+dx, y1+dy, x2-dx, y2-dy, fill="#227459" if amount else "#9aaca4",
                                    width=5 if amount else 2, dash=() if amount else (6, 5),
                                    tags=(*tags, f"spatial-edge:{key}"))
            if key in self.spatial_buttons:
                text = f"{a}✓{b}" if amount else f"{a}–{b}"
                self.spatial_buttons[key].configure(text=text, style="DifficultyOn.TButton" if amount else "TButton")
        for node, (x, y) in positions.items():
            self.canvas.create_oval(x-24, y-24, x+24, y+24, fill="#dcf0df", outline="#4a7663", width=2, tags=tags)
            self.canvas.create_text(x, y, text=node, fill=INK, font=("Helvetica", 16, "bold"), tags=tags)
        bottom = 455
        for clue in view["clues"]:
            self.word_text(25, bottom-45, f"• {clue}", size=12, width=470)
            bottom += 42
        self.canvas.configure(scrollregion=(0, 0, GRAPH_WIDTH, bottom))

    def paint_power_grid(self, view, values):
        tags = ("activity-board",)
        positions = view["positions"] if self.power_wide else {
            node: (13+.72*x, 10+.82*y) for node, (x, y) in view["positions"].items()
        }
        incoming, outgoing = Counter(), Counter()
        links = [(a, b) for a, b in sorted(view["edges"]) if edge_key(a, b) in self.spatial_buttons]
        # Draw the selected line last so it stays visible where lines cross.
        focused = self.power_selected_edge if not self.showing_solution else None
        for a, b in sorted(links, key=lambda link: edge_key(*link) == focused):
            key = edge_key(a, b)
            x1, y1 = positions[a]
            x2, y2 = positions[b]
            dx, dy = x2-x1, y2-y1
            inset = min((POWER_NODE_HALF_WIDTH+4)/abs(dx) if dx else inf,
                        (POWER_NODE_HALF_HEIGHT+4)/abs(dy) if dy else inf)
            amount = values[key]
            active = key == focused
            color = BLUE if active else "#227459" if amount else "#8c9f96"
            self.canvas.create_line(x1+inset*dx, y1+inset*dy, x2-inset*dx, y2-inset*dy,
                                    fill=color, width=5 if active else 4 if amount else 2,
                                    dash=() if amount or active else (5, 5), arrow="last",
                                    tags=(*tags, f"spatial-edge:{key}"))
            outgoing[a] += amount
            incoming[b] += amount
        for node, (x, y) in positions.items():
            target = view["balances"][node]
            ready = outgoing[node]-incoming[node] == target
            self.canvas.create_rectangle(x-POWER_NODE_HALF_WIDTH, y-POWER_NODE_HALF_HEIGHT,
                                         x+POWER_NODE_HALF_WIDTH, y+POWER_NODE_HALF_HEIGHT,
                                         fill="#e2f0e5" if ready else "#f7efdf", outline="#81998b", width=2,
                                         tags=(*tags, "power-node"))
            label = (f"Quelle +{target}" if target > 0 else f"Bedarf {-target}" if target < 0 else "Verteiler")
            progress = (f"{outgoing[node]} / {target}" if target > 0 else
                        f"{incoming[node]} / {-target}" if target < 0 else
                        f"{incoming[node]} → {outgoing[node]}")
            self.canvas.create_text(x, y-20, text=node, fill=INK, font=("Helvetica", 16, "bold"), tags=tags)
            self.canvas.create_text(x, y+1, text=label, fill=INK, font=("Helvetica", 11, "bold"), tags=tags)
            self.canvas.create_text(x, y+20, text=progress, fill=BLUE, font=("Helvetica", 12), tags=tags)
        width = GRAPH_WIDTH + POWER_PANEL_WIDTH if self.power_wide else POWER_COMPACT_WIDTH
        graph_bottom = max(y for _, y in positions.values())+POWER_NODE_HALF_HEIGHT+16
        panel_x, panel_y = (GRAPH_WIDTH+7, 23) if self.power_wide else (12, graph_bottom)
        panel_width = width-panel_x-12
        columns = 1 if self.power_wide else 2
        column_width = panel_width/columns
        rows = (len(links)+columns-1)//columns
        bottom = panel_y+62+rows*46
        self.canvas.create_rectangle(panel_x, panel_y, width-12, bottom, fill="#eef3ed", outline="#c3d3c8", tags=tags)
        self.word_text(panel_x+13, panel_y+8, "Leitungen", size=13, bold=True)
        self.word_text(panel_x+13, panel_y+31, "Menge / Kapazität", size=10, color=INK)
        for index, (a, b) in enumerate(links):
            key = edge_key(a, b)
            row, column = divmod(index, columns)
            x = panel_x+column*column_width
            y = panel_y+59+row*46
            if key == focused:
                self.canvas.create_rectangle(x+5, y-1, x+column_width-5, y+42,
                                             fill="#daebf2", outline="", tags=tags)
            self.canvas.create_text(x+12, y+20, text=f"{a} → {b}", anchor="w", fill=INK,
                                    font=("Helvetica", 11, "bold"), tags=tags)
            self.canvas.coords(f"spatial-control:{key}", x+column_width-54, y+20)
            control = self.spatial_buttons[key]
            if control.current() != values[key]:
                control.current(values[key])
        self.canvas.configure(scrollregion=(0, 0, width, max(graph_bottom, bottom+10)))

    def spatial_hint(self):
        puzzle = self.puzzle
        mode = puzzle.view["mode"]
        values = self.spatial_values()
        if mode == "stromnetz":
            from .assistance import model_hint
            if self.puzzle.check(self.spatial_progress())[0] == "correct":
                return "Alle Felder sind ausgefüllt und stimmen."
            return self.display_hint_step(model_hint(puzzle, values))
        open_keys = [key for key in puzzle.editable if key not in values]
        if mode != "spiral-galaxien":
            open_keys = [key for key in open_keys if puzzle.solution[key] != 0] or open_keys
        if not open_keys:
            return "Alle Felder sind ausgefüllt und stimmen."
        key = open_keys[0]
        if mode == "spiral-galaxien":
            index = puzzle.solution[key]
            self.mark_hint_target("galaxy-center", index)
            text = "Prüfe, welche Drehung um 180° das markierte Feld und seinen Partner in derselben Galaxie hält."
        elif mode == "aquarium":
            text = "Vergleiche für das markierte Becken die möglichen Wasserstände mit den Randzahlen. Jeder Stand füllt auch die tieferen Reihen dieses Beckens."
        elif mode == "battleships":
            text = "Prüfe die Randzahlen am markierten Feld und die Diagonalen der bereits gesetzten Schiffsfelder."
        else:
            text = "Prüfe, wie diese Verbindung die Nachbarzahlen, den kürzesten Weg und alternative Wege beeinflusst."
        self.assist_position(key, hint=True)
        return text

    def on_spatial_change(self):
        self.paint_activity()
        mode = self.puzzle.view["mode"]
        if mode == "aquarium" and self.note_mode:
            self.note_status()
            return
        values = self.spatial_progress()
        if self.puzzle.check(values)[0] == "correct":
            self.show_success()
            return
        self.hide_success(reset=True)
        self.dismiss_error(reset=True)
        if mode == "spiral-galaxien":
            text = f"{len(values)} von {len(self.puzzle.solution)} Feldern einer Galaxie zugeordnet."
        elif mode == "aquarium":
            text = "Setze die Wasserstände so, dass alle Randzahlen stimmen."
        elif mode == "battleships":
            text = f'{sum(values.values())} von {sum(self.puzzle.view["fleet"])} Schiffsfeldern markiert.'
        elif mode == "stromnetz":
            text = "Stelle die Leitungen so ein, dass Quellen, Verteiler und Verbraucher ausgeglichen sind."
        else:
            text = "Prüfe, ob das aktive Netz alle Bedingungen gemeinsam erfüllt."
        self.status.configure(text=text, foreground=INK)
