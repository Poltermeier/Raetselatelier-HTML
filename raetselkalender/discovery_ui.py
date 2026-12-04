"""Boards and controls for the discovery puzzles."""
from fractions import Fraction
import tkinter as tk
from tkinter import font as tk_font

from .board_canvas import BoardEntry
from .meta_logic import TITLES as META_TITLES
from .meta_logic_ui import MetaLogicUI
from .discovery_puzzles import TITLES, dimensions, pattern_at, reconstruct, valid_maze_step

INK = "#233a32"
MUTED = "#546860"
PAPER = "#fffef9"
PALETTE = ("#f0c967", "#86bfda", "#bcb0df", "#e7a294", "#88c9a7")
GLYPHS = ("●", "▲", "◆", "■", "✚")
BOARD_TAG = ("activity-board",)


class DiscoveryUI(MetaLogicUI):
    @staticmethod
    def discovery_text(german, english):
        return german

    def discovery_pressed(self, button, pressed):
        button.configure(style="Accent.TButton" if pressed else "TButton")

    def initial_discovery_state(self):
        return {"entries": {}, "turn": 0, "color": 0, "draft": "", "submitted": False}

    def discovery_solution_state(self):
        return dict(self.initial_discovery_state(), entries=self.puzzle.solution.copy(), submitted=True)

    def discovery_label(self, x, y, de, en, **kwargs):
        self.word_text(x, y, self.discovery_text(de, en), **kwargs)

    def discovery_button(self, de, en, command, x, y, width, *, style="Accent.TButton"):
        return self.activity_button(self.discovery_text(de, en), command, x, y, width, style=style)

    def render_discovery(self):
        mode = self.puzzle.view["mode"]
        self.discovery_buttons = []
        self.discovery_feedback = None
        if mode in META_TITLES:
            self.render_meta_logic()
        elif mode == "musterwiedererkennung":
            self.discovery_button("↻ Drehen", "↻ Rotate", self.rotate_discovery_pattern, 284, 67, 133)
        elif mode == "farbenkarte":
            for i, glyph in enumerate(GLYPHS[:4]):
                de = ("Gelb", "Blau", "Violett", "Koralle")[i]
                en = ("Yellow", "Blue", "Purple", "Coral")[i]
                self.discovery_buttons.append(self.discovery_button(
                    f"{glyph} {de}", f"{glyph} {en}", lambda c=i: self.choose_discovery_color(c),
                    52+i*86, 62, 82, style="TButton"))
            self.discovery_button("Färbung prüfen", "Check coloring", self.check_discovery, 182, 431, 188)
        elif mode == "rekonstruktion":
            count = len(self.puzzle.view["options"])
            self.discovery_button("Teile prüfen", "Check pieces", self.check_discovery, 182,
                                  206+92*((count+3)//4)+18, 188)
        elif mode == "zahlenfolge":
            if not self.puzzle.view["intruder"]:
                self.discovery_var = tk.StringVar()
                entry = BoardEntry(self.canvas, textvariable=self.discovery_var, justify="center", font=("Helvetica", 14))
                self.extra_widgets.append(entry)
                self.activity_controls.append(entry)
                self.canvas.create_window(182, 204, window=entry, width=164, height=42)
                self.discovery_var.trace_add("write", self.edit_sequence_number)
                entry.bind("<Return>", lambda _: self.check_discovery())
                self.label_sequence_entry(entry)
            self.discovery_button("Antwort prüfen", "Check answer", self.check_discovery, 182, 260, 182)
        elif mode == "wettlogik":
            choices = self.puzzle.view.get("choices")
            if choices:
                view = self.puzzle.view
                prompt_y = 32 + self.wager_text_height(view["scenario_title"], 314, 15, bold=True)
                card_end = prompt_y + self.wager_text_height(view["scenario"], 314, 13) + 17
                self.wager_layout = (prompt_y, card_end)
                for i, labels in enumerate(choices):
                    self.discovery_buttons.append(self.discovery_button(
                        *labels, lambda index=i: self.place_wager(index), 182, card_end+34+52*i, 338,
                        style="TButton"))
            else:
                self.discovery_buttons.append(self.discovery_button("Annehmen", "Accept", lambda: self.place_wager(1), 93, 340, 158))
                self.discovery_buttons.append(self.discovery_button("Ablehnen", "Decline", lambda: self.place_wager(0), 271, 340, 158,
                                                                    style="TButton"))
        self.canvas.bind("<Button-1>", self.click_discovery)
        self.paint_discovery()

    def label_sequence_entry(self, entry):
        pass

    def edit_sequence_number(self, *_):
        if self.updating or self.showing_solution or self.busy:
            return
        self.activity_state["draft"] = self.discovery_var.get()
        self.activity_state["entries"].clear()
        self.activity_state["submitted"] = False
        self.discovery_feedback = None
        self.on_change()

    def rotate_discovery_pattern(self):
        if self.busy or self.showing_solution:
            return
        state = self.activity_state
        state["turn"] = (state["turn"]+1) % 4
        self.discovery_feedback = None
        self.on_change()

    def choose_discovery_color(self, color):
        if self.busy or self.showing_solution:
            return
        self.activity_state["color"] = color
        self.discovery_feedback = None
        self.on_change()

    def check_discovery(self):
        if self.busy or self.showing_solution:
            return
        state = self.activity_state
        if self.puzzle.type_id == "zahlenfolge" and not self.puzzle.view["intruder"]:
            text = state["draft"].strip().replace("−", "-")
            try:
                state["entries"] = {"answer": int(text)} if len(text) <= 24 else {}
            except ValueError:
                state["entries"] = {}
        state["submitted"] = True
        self.on_change()

    def place_wager(self, answer):
        if self.busy or self.showing_solution or self.activity_state["submitted"]:
            return
        self.activity_state.update(entries={"answer": answer}, submitted=True)
        self.on_change()

    def paint_discovery(self):
        mode = self.puzzle.type_id
        self.discovery_boxes = {}
        painters = {
            "musterwiedererkennung": self.paint_pattern_recognition,
            "rekonstruktion": self.paint_reconstruction,
            "farbenkarte": self.paint_color_map,
            "zahlenfolge": self.paint_number_sequence,
            "zahlenlabyrinth": self.paint_number_maze,
            "wettlogik": self.paint_betting_logic,
        }
        self.update_activity_controls()
        height = self.paint_meta_logic() if mode in META_TITLES else painters[mode]()
        self.canvas.configure(scrollregion=(0, 0, 364, height), cursor="hand2" if self.discovery_boxes else "")
        if mode == "wettlogik" and self.activity_state["submitted"]:
            for button in self.discovery_buttons:
                button.configure(state="disabled")

    def tile(self, box, fill, *, outline="#8da399", width=1, key=None):
        self.canvas.create_rectangle(*box, fill=fill, outline=outline, width=width, tags=BOARD_TAG)
        if key is not None:
            self.discovery_boxes[key] = box

    def centered(self, x, y, value, *, size=12, color=INK):
        self.canvas.create_text(x, y, text=str(value), fill=color, font=("Helvetica", size, "bold"), tags=BOARD_TAG)

    def paint_pattern_recognition(self):
        view = self.puzzle.view
        state = self.activity_state
        entries = state["entries"]
        size = view["size"]
        self.discovery_label(15, 13, f"Gefundene Muster · {len(entries)} / {view['count']}",
                             f"Patterns found · {len(entries)} / {view['count']}", bold=True)
        rotations = view["rotations"]
        turn = state["turn"] % len(rotations)
        for r, c, color, anchor in rotations[turn]:
            x, y = 16+c*20, 45+r*20
            self.tile((x, y, x+20, y+20), PALETTE[color], outline=INK if anchor else "#7c8e86", width=3 if anchor else 1)
            self.centered(x+10, y+10, GLYPHS[color], size=9)
        self.discovery_label(218, 96, "Dicker Rand = Klickfeld", "Thick border = anchor", size=9)
        step = 330/size
        y0 = 193
        seen = {}
        for key, index_turn in entries.items():
            anchor = int(key)
            r, c = divmod(anchor, size)
            rotation = rotations[index_turn]
            ar, ac = next((rr, cc) for rr, cc, _, is_anchor in rotation if is_anchor)
            for dr, dc, _, _ in rotation:
                seen[(r+dr-ar)*size+c+dc-ac] = True
        for i, color in enumerate(view["board"]):
            r, c = divmod(i, size)
            x, y = 17+c*step, y0+r*step
            self.tile((x, y, x+step, y+step), PALETTE[color], key=str(i))
            self.centered(x+step/2, y+step/2, GLYPHS[color], size=min(14, int(step/2.5)))
        for i in seen:
            x, y, xx, yy = self.discovery_boxes[str(i)]
            self.canvas.create_rectangle(x+2, y+2, xx-2, yy-2, outline="#fffef9", width=2, tags=BOARD_TAG)
        for key in entries:
            x, y, xx, yy = self.discovery_boxes[key]
            self.canvas.create_rectangle(x+1.5, y+1.5, xx-1.5, yy-1.5, outline=INK, width=3, tags=BOARD_TAG)
            self.centered((x+xx)/2, (y+yy)/2, "✓", size=13)
        return y0+350

    def paint_reconstruction(self):
        view = self.puzzle.view
        entries = self.activity_state["entries"]
        self.discovery_label(14, 12, f"Teile gewählt · {len(entries)} / {view['required']}",
                             f"Pieces selected · {len(entries)} / {view['required']}", bold=True)
        target = view["target"]
        height, width = dimensions(target)
        largest = max(max(dimensions(piece)) for piece in view["options"].values())
        step = min(12, 72/largest)
        covered = {}
        if self.showing_solution or (self.activity_state["submitted"] and self.puzzle.check(entries)[0] == "correct"):
            keys = sorted(entries)
            for i, moved in reconstruct(target, tuple(view["options"][k] for k in keys)):
                covered.update((cell, PALETTE[i]) for cell in moved)
        self.tile((12, 39, 352, 185), "#edf1ea")
        x0, y0 = 182-width*step/2, 112-height*step/2
        for r, c in target:
            x, y = x0+c*step, y0+r*step
            self.tile((x, y, x+step, y+step), covered.get((r, c), "#576e62"), outline="#edf1ea")
        for key, piece in view["options"].items():
            row, col = divmod(int(key), 4)
            x, y = 13+col*85, 197+row*92
            chosen = key in entries
            self.tile((x, y, x+81, y+88), "#eaf2e8" if chosen else PAPER, width=3 if chosen else 1,
                      outline="#27644c" if chosen else "#a5b6ae", key=key)
            h, w = dimensions(piece)
            xx, yy = x+40-w*step/2, y+40-h*step/2
            for r, c in piece:
                left, top = xx+c*step, yy+r*step
                self.tile((left, top, left+step, top+step), "#927bbf", outline="#e6dcef")
            number = chr(65+int(key))
            self.centered(x+40, y+72, f"{number} ✓" if chosen else number, size=9)
        return 264+92*((len(view["options"])+3)//4)

    def paint_color_map(self):
        state = self.activity_state
        for i, button in enumerate(self.discovery_buttons):
            self.discovery_pressed(button, i == state["color"])
        used = len(set(state["entries"].values()))
        self.discovery_label(14, 13, f"Verwendete Farben · {used}", f"Colors used · {used}", bold=True)
        for i, (x, y, w, h) in enumerate(self.puzzle.view["regions"]):
            key = str(i)
            left, top = 14+x*28, 89+y*26
            color = state["entries"].get(key)
            box = (left, top, left+w*28, top+h*26)
            self.tile(box, PAPER if color is None else PALETTE[color], outline=INK, width=2, key=key)
            self.centered(left+w*14, top+h*13, chr(65+i) if color is None else GLYPHS[color])
        return 464

    def paint_number_sequence(self):
        view = self.puzzle.view
        state = self.activity_state
        selected = state["entries"].get("answer") if view["intruder"] else None
        if view["intruder"]:
            self.discovery_label(14, 12, "Welche Zahl passt nicht?", "Which number does not fit?", bold=True)
            if view["complex_terms"]:
                self.discovery_label(14, 192, "Für die imaginäre Einheit gilt i² = −1.",
                                     "The imaginary unit satisfies i² = −1.", size=11)
        else:
            self.discovery_label(14, 12, "Welche Zahl fehlt?", "Which number is missing?", bold=True)
            desired = str(view["correct"]) if self.showing_solution else state["draft"]
            if self.discovery_var.get() != desired:
                previous = self.updating
                self.updating = True
                self.discovery_var.set(desired)
                self.updating = previous
        for i, value in enumerate(view["terms"]):
            r, c = divmod(i, 4)
            x, y = 13+c*85, 51+r*63
            active = i == selected or value is None
            self.tile((x, y, x+81, y+52), "#deebdf" if active else PAPER,
                      width=3 if active else 1, key=str(i) if view["intruder"] else None)
            text = view["correct"] if value is None and self.showing_solution else "□" if value is None else value
            self.centered(x+40, y+26, text, size=12 if len(str(text)) < 6 else 10)
        if self.showing_solution or (state["submitted"] and self.puzzle.check(state["entries"])[0] == "correct"):
            self.discovery_label(15, 294, *view["explanation"], size=12, width=334)
            return 382
        return 294

    def paint_number_maze(self):
        view = self.puzzle.view
        rows, cols = view["rows"], view["cols"]
        entries = self.activity_state["entries"]
        path = [entries[str(i)] for i in range(len(entries))]
        positions = dict(zip(path, range(len(path))))
        cycle = view["cycle"]
        step = 330/cols
        text = " → ".join(map(str, [*cycle, cycle[0]]))+" → …"
        self.discovery_label(16, 11, f"Teilbar durch · {text}", f"Divisible by · {text}", bold=True)
        done = bool(path) and path[-1] // cols == rows-1
        divisor = cycle[len(path) % len(cycle)]
        self.discovery_label(16, 41, "Ziel erreicht" if done else f"Nächster Teiler · {divisor}",
                             "Goal reached" if done else f"Next divisor · {divisor}", size=11)
        centers = []
        for i, value in enumerate(view["board"]):
            r, c = divmod(i, cols)
            x, y = 16+c*step, 73+r*step
            self.tile((x, y, x+step, y+step), "#cae5d3" if i in positions else "#edf1ea" if r in (0, rows-1) else PAPER,
                      key=str(i))
            centers.append((x+step/2, y+step/2))
        for a, b in zip(path, path[1:]):
            self.canvas.create_line(*centers[a], *centers[b], fill="#78af95", width=5, tags=BOARD_TAG)
        for i, value in enumerate(view["board"]):
            x, y = centers[i]
            if i in positions:
                self.canvas.create_oval(x-15, y-15, x+15, y+15, fill="#cae5d3", outline=INK if path[-1] == i else "",
                                        width=2, tags=BOARD_TAG)
            self.centered(x, y, value, size=min(14, int(step/3.5)))
        return 90+rows*step

    @staticmethod
    def wager_text_height(pair, width, size, *, bold=False):
        font = tk_font.Font(font=("Helvetica", size, "bold") if bold else ("Helvetica", size))

        def wrapped_lines(text):
            count = 0
            for paragraph in text.split("\n"):
                count += 1
                line = ""
                for word in paragraph.split():
                    candidate = f"{line} {word}" if line else word
                    if line and font.measure(candidate) > width-18:
                        count += 1
                        line = word
                    else:
                        line = candidate
            return count

        return max(map(wrapped_lines, pair)) * (font.metrics("linespace")+2)

    def paint_wager_decision(self, view, state):
        prompt_y, card_end = self.wager_layout
        self.tile((12, 12, 352, card_end), "#edf1ea")
        self.discovery_label(24, 23, *view["scenario_title"], size=15, bold=True, width=314)
        self.discovery_label(24, prompt_y, *view["scenario"], size=13, width=314)
        bottom = card_end+114
        if not state["submitted"]:
            return bottom
        correct = state["entries"] == self.puzzle.solution
        if correct:
            heading = ("Richtig entschieden", "Good decision")
        else:
            de, en = view["choices"][self.puzzle.solution["answer"]]
            heading = (f"Richtige Wahl · {de}", f"Correct choice · {en}")
        self.discovery_label(15, bottom+10, *heading, bold=True, width=334)
        argument_y = bottom + 19 + self.wager_text_height(heading, 334, 12, bold=True)
        self.discovery_label(15, argument_y, *view["argument"], size=11, width=334)
        return argument_y + self.wager_text_height(view["argument"], 334, 11) + 15

    def paint_betting_logic(self):
        view = self.puzzle.view
        state = self.activity_state
        if "choices" in view:
            return self.paint_wager_decision(view, state)
        self.tile((12, 12, 352, 296), "#edf1ea")
        title = view.get("scenario_title")
        if title:
            self.discovery_label(24, 23, *title, size=15, bold=True, width=314)
        self.discovery_label(24, 57 if title else 26, *view["scenario"], size=13, width=314)
        profit, stake = view["profit"], view["stake"]
        self.discovery_label(24, 221, f"Bei Gewinn · +{profit} Punkte", f"If you win · +{profit} points", bold=True)
        self.discovery_label(24, 252, f"Bei Verlust · −{stake} Punkte", f"If you lose · −{stake} points", bold=True)
        if state["submitted"]:
            win = Fraction(view["wins"], view["total"])
            loss = 1-win
            a, b = view["expectation"]
            result = f"{a}/{b}" if b != 1 else str(a)
            correct = state["entries"] == self.puzzle.solution
            headline = ("Richtig entschieden", "Good decision") if correct else ("Anders entscheiden", "Choose differently")
            self.discovery_label(15, 379, *headline, bold=True)
            math = f"({win}) × {profit} − ({loss}) × {stake} = {result}"
            self.discovery_label(15, 407, f"Gewinnwahrscheinlichkeit · {win}", f"Chance to win · {win}", size=11)
            self.word_text(15, 434, math, size=11, width=334)
            argument = view["argument"]
            self.discovery_label(15, 463, *argument, size=11, width=334)
            if a > 0:
                conclusion = ("Der Schnitt ist positiv. Nimm die Wette an.", "The average is positive. Accept the bet.")
            else:
                conclusion = ("Der Schnitt ist negativ. Lehne die Wette ab.", "The average is negative. Decline the bet.")
            self.discovery_label(15, 542, *conclusion, size=11, width=334)
            return 602
        return 371

    def click_discovery(self, event):
        if self.busy or self.showing_solution:
            return
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        key = next((k for k, (l, t, r, b) in self.discovery_boxes.items() if l <= x < r and t <= y < b), None)
        if key is None:
            return
        mode, view = self.puzzle.type_id, self.puzzle.view
        if mode == "regelmutation":
            self.move_mutation(int(key))
            return
        state = self.activity_state
        entries = state["entries"]
        i = int(key)
        self.discovery_feedback = None
        if mode == "musterwiedererkennung":
            turn = state["turn"] % len(view["rotations"])
            if key in entries:
                return
            if pattern_at(view["board"], view["size"], view["rotations"][turn], i):
                entries[key] = turn
            else:
                self.discovery_feedback = ("Die Farben passen an dieser Stelle noch nicht zur aktuellen Drehung.",
                                           "The colors here do not match the current rotation.")
        elif mode == "rekonstruktion":
            if key in entries:
                entries.pop(key)
            elif len(entries) < view["required"]:
                entries[key] = 1
            else:
                self.discovery_feedback = ("Entferne zuerst eines der gewählten Teile.", "Deselect one of the chosen pieces first.")
        elif mode == "farbenkarte":
            if entries.get(key) == state["color"]:
                entries.pop(key)
            else:
                entries[key] = state["color"]
        elif mode == "zahlenfolge":
            entries["answer"] = i
        elif mode == "zahlenlabyrinth":
            path = [entries[str(j)] for j in range(len(entries))]
            if i in path:
                state["entries"] = {str(j): cell for j, cell in enumerate(path[:path.index(i)+1])}
            elif valid_maze_step(view, path, i):
                entries[str(len(entries))] = i
            else:
                divisor = view["cycle"][len(path) % len(view["cycle"])]
                self.discovery_feedback = (
                    f"Wähle ein freies {'Nachbarfeld' if path else 'Feld oben'}, das durch {divisor} teilbar ist.",
                    f"Choose an unused {'neighboring cell' if path else 'cell in the top row'} divisible by {divisor}.")
        state["submitted"] = False
        self.on_change()

    def on_discovery_change(self):
        self.paint_activity()
        mode = self.puzzle.type_id
        state = self.activity_state
        entries = state["entries"]
        status = self.puzzle.check(entries)[0]
        ready = state["submitted"] or mode in {"musterwiedererkennung", "zahlenlabyrinth"}
        if ready and status == "correct":
            self.show_success()
            return
        self.hide_success(reset=True)
        self.dismiss_error(reset=True)
        feedback = self.discovery_feedback
        self.discovery_feedback = None
        if state["submitted"] and mode in META_TITLES:
            feedback = self.meta_logic_feedback()
        elif state["submitted"] and mode != "wettlogik":
            if status == "incomplete":
                feedback = ("Vervollständige zuerst deine Eingabe.", "Complete your answer first.")
            elif mode == "rekonstruktion":
                feedback = ("Diese Teile füllen die Silhouette noch nicht genau aus.", "These pieces do not fill the silhouette exactly.")
            elif mode == "farbenkarte":
                conflict = any(entries[a] == entries[b] for a, b in self.puzzle.view["edges"])
                feedback = (("Zwei Nachbarn teilen eine Farbe. Prüfe die gemeinsamen Kanten.",
                             "Two neighbors share a color. Check the shared edges.") if conflict else (
                             "Die Färbung ist gültig. Mit weniger Farben geht es auch.",
                             "The coloring is valid. Try using fewer colors."))
            elif mode == "zahlenfolge":
                feedback = ("Prüfe, ob deine Regel bei allen anderen Zahlen gilt.",
                            "Check whether your rule fits all the other numbers.")
        if mode == "wettlogik" and state["submitted"]:
            feedback = ("Die Begründung steht unter den Antwortmöglichkeiten.", "The explanation appears below the answer choices.")
        self.status.configure(text=self.discovery_text(*(feedback or ("", ""))), foreground=INK)

    def discovery_hint(self):
        view, entries = self.puzzle.view, self.activity_state["entries"]
        mode = self.puzzle.type_id
        if mode == "musterwiedererkennung":
            wanted = view["rotations"][self.activity_state["turn"] % len(view["rotations"])]
            colors = [GLYPHS[color] for _, _, color, _ in wanted]
            rare = min(colors, key=lambda mark: view["board"].count(GLYPHS.index(mark)))
            return self.discovery_text(f"Suche zuerst nach {rare}. Vergleiche die benachbarten Farben in dieser Drehung.",
                                       f"Start by finding {rare}. Compare the neighboring colors in this rotation.")
        if mode == "rekonstruktion":
            count = len(view["target"])
            return self.discovery_text(f"Die Silhouette besteht aus {count} Kästchen. Addiere die Flächen deiner Teile und vergleiche die Außenkanten.",
                                       f"The silhouette has {count} squares. Add up your pieces' areas and compare the outer edges.")
        if mode == "farbenkarte":
            for a, b in view["edges"]:
                if a in entries and entries[a] == entries.get(b):
                    for key in (a, b):
                        self.outline_assist(self.discovery_boxes[key], hint=True)
                    return self.discovery_text("Die markierten Rechtecke teilen eine Kante. Sie brauchen verschiedene Farben.",
                                               "The highlighted rectangles share an edge. They need different colors.")
            return self.discovery_text("Wenn sich drei Rechtecke paarweise eine Kante teilen, brauchen sie drei verschiedene Farben.",
                                       "If three rectangles all share edges with each other, they need three different colors.")
        if mode == "zahlenfolge":
            if view["complex_terms"]:
                return self.discovery_text("Vergleiche Real- und Imaginärteil. Was passiert mit beiden beim Multiplizieren mit 1 + i?",
                                           "Compare the real and imaginary parts. What happens to both when you multiply by 1 + i?")
            if self.puzzle.difficulty in ("schwer", "experte"):
                return self.discovery_text("Vergleiche jede zweite Stelle oder teste, ob zwei aufeinanderfolgende Zahlen die nächste bestimmen.",
                                           "Compare every other term, or test whether two consecutive terms determine the next.")
            return self.discovery_text("Vergleiche die Differenzen oder Quotienten einiger sichtbarer Nachbarzahlen.",
                                       "Compare the differences or ratios of a few visible neighboring terms.")
        if mode == "zahlenlabyrinth":
            divisor = view["cycle"][len(entries) % len(view["cycle"])]
            return self.discovery_text(f"Beim nächsten Schritt ist der Teiler {divisor}. Prüfe auch, ob danach ein weiterer Schritt möglich ist.",
                                       f"The next divisor is {divisor}. Check if another step is possible after that.")
        if mode in META_TITLES:
            return self.meta_logic_hint()
        if "hint" in view:
            return self.discovery_text(*view["hint"])
        return self.discovery_text("Multipliziere Gewinn und Verlust jeweils mit ihrer Wahrscheinlichkeit. Welcher Beitrag ist größer?",
                                   "Multiply the profit and the loss by their respective probabilities. Which contribution is larger?")
