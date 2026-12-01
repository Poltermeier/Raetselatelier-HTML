"""Puzzle boards for symmetric regions, water levels, fleets and networks."""
from collections import Counter

from .board_canvas import BoardCombobox
from .generators import cell, lines
from .network_puzzles import NETWORK_TITLES, edge_key
from .spatial_puzzles import SPATIAL_TITLES

BOARD_MODES = SPATIAL_TITLES.keys() | NETWORK_TITLES.keys()
INK, PAPER, LINE = "#233a32", "#fffef9", "#c3cec4"
BLUE, WATER = "#23618b", "#a9d8f6"
GRAPH_WIDTH = 520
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
            for a, b in view["edges"]:
                key = edge_key(a, b)
                if key in self.puzzle.givens:
                    continue
                (x1, y1), (x2, y2) = view["positions"][a], view["positions"][b]
                fraction = .37 if view["mode"] == "stromnetz" else .50
                x, y = x1+(x2-x1)*fraction, y1+(y2-y1)*fraction
                if view["mode"] == "stromnetz":
                    cap = view["capacities"][key]
                    control = BoardCombobox(self.canvas, state="readonly",
                                           values=[f"{amount} / {cap}" for amount in range(cap+1)])
                    self.extra_widgets.append(control)
                    self.activity_controls.append(control)
                    self.canvas.create_window(x, y, window=control, width=82, height=39,
                                              tags=("activity-controls", f"spatial-control:{key}"))
                    control.bind("<<ComboboxSelected>>", lambda event, key=key: self.set_spatial_flow(key))
                else:
                    control = self.activity_button("", lambda key=key: self.toggle_spatial_edge(key),
                                                   x, y, 65, height=39, style="TButton",
                                                   tags=(f"spatial-control:{key}",))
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
            self.activity_state["placed"][key] = value
            self.on_change()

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

    def paint_network(self):
        view, values = self.puzzle.view, self.spatial_progress()
        power = view["mode"] == "stromnetz"
        tags = ("activity-board",)
        positions = view["positions"]
        incoming, outgoing = Counter(), Counter()
        for a, b in view["edges"]:
            key = edge_key(a, b)
            amount = values[key]
            if power and not view["capacities"][key]:
                continue
            x1, y1 = positions[a]
            x2, y2 = positions[b]
            length = ((x2-x1)**2+(y2-y1)**2)**.5
            dx, dy = 27*(x2-x1)/length, 27*(y2-y1)/length
            self.canvas.create_line(x1+dx, y1+dy, x2-dx, y2-dy, fill="#227459" if amount else "#9aaca4",
                                    width=5 if amount else 2, dash=() if amount else (6, 5),
                                    arrow="last" if power else "none", tags=(*tags, f"spatial-edge:{key}"))
            if key in self.spatial_buttons:
                control = self.spatial_buttons[key]
                if power:
                    if control.current() != amount:
                        control.current(amount)
                else:
                    text = f"{a}✓{b}" if amount else f"{a}–{b}"
                    control.configure(text=text, style="DifficultyOn.TButton" if amount else "TButton")
            outgoing[a] += amount
            incoming[b] += amount
        for node, (x, y) in positions.items():
            target = view["balances"][node] if power else None
            self.canvas.create_oval(x-24, y-24, x+24, y+24, fill="#dcf0df" if not power or outgoing[node]-incoming[node] == target else "#f5ebd7",
                                    outline="#4a7663", width=2, tags=tags)
            self.canvas.create_text(x, y, text=node, fill=INK, font=("Helvetica", 16, "bold"), tags=tags)
            if power:
                label = (f"Quelle +{target}" if target > 0 else f"Bedarf {-target}" if target < 0 else "Verteiler")
                self.canvas.create_text(x, y+29, text=label, anchor="n", fill=INK, font=("Helvetica", 11, "bold"), tags=tags)
                progress = (f"{outgoing[node]} / {target}" if target > 0 else
                            f"{incoming[node]} / {-target}" if target < 0 else
                            f"{incoming[node]} → {outgoing[node]}")
                self.canvas.create_text(x, y+47, text=progress, anchor="n", fill=BLUE, font=("Helvetica", 11), tags=tags)
        bottom = 455
        if not power:
            for clue in view["clues"]:
                self.word_text(25, bottom-45, f"• {clue}", size=12, width=470)
                bottom += 42
        self.canvas.configure(scrollregion=(0, 0, GRAPH_WIDTH, bottom))

    def spatial_hint(self):
        puzzle = self.puzzle
        mode = puzzle.view["mode"]
        values = self.spatial_values()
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
        elif mode == "netzwerktopologie":
            text = "Prüfe, wie diese Verbindung die Nachbarzahlen, den kürzesten Weg und alternative Wege beeinflusst."
        else:
            text = "Vergleiche an beiden Enden dieser Leitung die noch fehlende Menge mit den Kapazitäten der anderen Leitungen."
        self.assist_position(key, hint=True)
        return text

    def on_spatial_change(self):
        self.paint_activity()
        values = self.spatial_progress()
        if self.puzzle.check(values)[0] == "correct":
            self.show_success()
            return
        self.hide_success(reset=True)
        self.dismiss_error(reset=True)
        mode = self.puzzle.view["mode"]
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
