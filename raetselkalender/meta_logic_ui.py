"""Accessible controls and board rendering for the three meta-logic puzzles."""
from .meta_logic import (
    actual_direction, distance, equation_signatures, mutate, mutation_goal, mutation_path, mutation_wall,
    replay_mutation,
)

ARROWS = "↑→↓←"
DIRECTION_ARROWS = ARROWS + "↖↗↙↘"
DIRECTION_SLOTS = ((1, 0), (2, 1), (1, 2), (0, 1), (0, 0), (2, 0), (0, 2), (2, 2))
MOVE_LABELS = (("Oben", "Up"), ("Rechts", "Right"), ("Unten", "Down"), ("Links", "Left"),
               ("Oben links", "Up left"), ("Oben rechts", "Up right"),
               ("Unten links", "Down left"), ("Unten rechts", "Down right"))
MARKS = ("↔", "↻", "⇄")
MUTATION_COLORS = ("#3f628d", "#8d5725", "#755182")
LETTERS = "ABCDE"
TAGS = ("activity-board",)


def statement_text(statement):
    kind, a, b = statement
    a, b = LETTERS[a], LETTERS[b]
    return {
        "all": (f"Alle {a} sind {b}.", f"All {a} are {b}."),
        "none": (f"Kein {a} ist {b}.", f"No {a} are {b}."),
        "some": (f"Einige {a} sind {b}.", f"Some {a} are {b}."),
        "some_not": (f"Einige {a} sind keine {b}.", f"Some {a} are not {b}."),
    }[kind]


class MetaLogicUI:
    def render_meta_logic(self):
        view = self.puzzle.view
        mode = self.puzzle.type_id
        button = self.discovery_button
        self.meta_buttons = []
        if mode == "regelmutation":
            count = 8 if view.get("meta_version", 1) >= 2 else 4
            for i, (col, row) in enumerate(DIRECTION_SLOTS[:count]):
                direction = self.activity_button(DIRECTION_ARROWS[i], lambda i=i: self.move_mutation(i),
                                                 36 + col * 53, 282 + row * 50, 48, height=44,
                                                 tags=(f"mutation-direction-{i}",))
                self.label_mutation_control(direction, i)
                self.meta_buttons.append(direction)
        elif mode == "widerspruchsmechanik":
            for i, _ in enumerate(view["right"]):
                y = 83 + i * 43
                for delta, symbol in ((-1, "−"), (1, "+")):
                    control = button(f"{symbol}1", f"{symbol}1",
                                     lambda i=i, delta=delta: self.adjust_equation(i, delta),
                                     271 + 52 * (delta > 0), y, 46, style="TButton")
                    self.label_repair_control(control, i + 1, delta)
            button("Reparatur prüfen", "Check repair", self.check_discovery, 182,
                   102 + 43 * len(view["right"]), 200)
        else:
            choices_start = 89 + 23 * view["premises"]
            for i in range(view["premises"], len(view["chain"])):
                number = i - view["premises"]
                de, en = statement_text(view["chain"][i])
                self.meta_buttons.append(button(f"{i+1}. {de}", f"{i+1}. {en}",
                                                lambda i=i: self.select_invalid_step(i),
                                                182, choices_start + 43 * number, 336, style="TButton"))
            top = choices_start + 43 * len(self.meta_buttons)
            self.counterexample_buttons = []
            if view["construct"]:
                for row in range(view["slots"]):
                    columns = view.get("groups", 4)
                    pitch = 52 if columns == 5 else 64
                    self.counterexample_buttons.append([
                        button(letter, letter, lambda row=row, group=group: self.toggle_membership(row, group),
                               104 + group * pitch, top + 55 + row * 42, pitch - 7, style="TButton")
                        for group, letter in enumerate(LETTERS[:columns])
                    ])
                top += 63 + 42 * view["slots"]
            button("Antwort prüfen", "Check answer", self.check_discovery, 182, top + 12, 180)

    def label_repair_control(self, control, row, delta):
        pass

    def label_mutation_control(self, button, command):
        pass

    def update_meta_entries(self, entries, *, submitted=False):
        if self.busy or self.showing_solution:
            return
        self.activity_state["entries"].update(entries)
        self.activity_state["submitted"] = submitted
        self.on_change()

    def move_mutation(self, command):
        view = self.puzzle.view
        commands = self.activity_state["entries"].get("commands", [])
        state = replay_mutation(view, commands)
        if state is not None and mutate(view, state, command) is not None:
            self.update_meta_entries({"commands": [*commands, command]}, submitted=True)

    def adjust_equation(self, index, delta):
        view = self.puzzle.view
        right = list(self.activity_state["entries"].get("right", view["right"]))
        right[index] = max(1, min(6 * len(view["coefficients"][index]), right[index] + delta))
        self.update_meta_entries({"right": right})

    def select_invalid_step(self, index):
        self.update_meta_entries({"index": index})

    def toggle_membership(self, row, group):
        view = self.puzzle.view
        objects = list(self.activity_state["entries"].get("objects", [0] * view["slots"]))
        objects[row] ^= 1 << group
        self.update_meta_entries({"objects": objects})

    def paint_meta_logic(self):
        mode = self.puzzle.type_id
        view, entries = self.puzzle.view, self.activity_state["entries"]
        if mode == "regelmutation":
            return self.paint_mutation(view, entries)
        if mode == "widerspruchsmechanik":
            return self.paint_repair(view, entries)
        return self.paint_solver_audit(view, entries)

    def paint_mutation(self, view, entries):
        commands = entries.get("commands", ())
        state = replay_mutation(view, commands)
        cell, swapped, rotation, inverted, used = state
        step = 46 if view["cols"] == 7 else 49
        step = min(step, 238 // view["rows"])
        left = (364 - step * view["cols"]) // 2
        current = view.get("meta_version", 1) >= 2
        targets = {following[0]: command for command in range(8)
                   if (following := mutate(view, state, command)) is not None} if current else {}
        for index in range(view["rows"] * view["cols"]):
            row, col = divmod(index, view["cols"])
            x, y = left + col * step, 14 + row * step
            switch = view["switches"].index(index) if index in view["switches"] else None
            goal = index == mutation_goal(view)
            wall = mutation_wall(view, index, inverted)
            box = (x, y, x + step - 3, y + step - 3)
            available = index in targets and not self.showing_solution
            fill = "#83918b" if wall else "#cdebd3" if available else "#eef4ec"
            self.tile(box, fill, outline="#4a8a62" if available else "#8da399", width=2 if available else 1)
            if available:
                self.discovery_boxes[str(targets[index])] = box
            cx, cy = x + (step - 3) / 2, y + (step - 3) / 2
            if index == cell:
                accent = MUTATION_COLORS[switch] if switch is not None else "#856816" if goal else "#2d6a53"
                self.paint_mutation_player(cx, cy, accent)
            elif goal:
                self.centered(cx, cy, "★", size=22, color="#856816")
            elif switch is not None:
                if current:
                    self.paint_mutation_icon(switch, cx, cy, 11)
                else:
                    symbol = "✓" if used & (1 << switch) else MARKS[switch]
                    self.centered(cx, cy, symbol, size=18, color=MUTATION_COLORS[switch])
        for command, button in enumerate(self.meta_buttons):
            permitted = mutate(view, state, command) is not None
            if not current:
                actual = actual_direction(state, command)
                button.configure(text=f"{ARROWS[command]} · {ARROWS[actual]}")
            button.configure(state="normal" if permitted and not self.showing_solution and not self.busy else "disabled")
        if current:
            return self.paint_mutation_legend(view, used, inverted, commands)
        self.discovery_label(14, 418, f"Regelfelder {used.bit_count()}/3 · Züge {len(commands)}",
                             f"Rule tiles {used.bit_count()}/3 · Moves {len(commands)}", bold=True)
        self.discovery_label(14, 446, "Pfeile: Befehl · tatsächliche Richtung",
                             "Arrows: command · actual direction")
        self.discovery_label(14, 472, "↔ Achsen tauschen · ⇄ Wand und Weg tauschen",
                             "↔ Swap axes · ⇄ Swap walls and paths", size=11)
        rotate = "↻ Gegen den Uhrzeigersinn bei getauschten Achsen" if view["interaction"] else "↻ Befehle im Uhrzeigersinn drehen"
        rotate_en = "↻ Counterclockwise when axes are swapped" if view["interaction"] else "↻ Rotate commands clockwise"
        self.discovery_label(14, 496, rotate, rotate_en, size=10, width=336)
        self.discovery_label(14, 520, f"Achsen {'getauscht' if swapped else 'normal'} · Drehung {90*rotation}° · {'invertiert' if inverted else 'normal'}",
                             f"Axes {'swapped' if swapped else 'normal'} · Rotation {90*rotation}° · {'inverted' if inverted else 'normal'}", size=10)
        if self.showing_solution:
            arrows = " ".join(ARROWS[command] for command in commands)
            self.discovery_label(14, 545, "Eine kürzeste Befehlsfolge", "One shortest sequence of commands", bold=True)
            self.word_text(14, 568, arrows, size=11, width=336)
            return 622
        return 545

    def paint_mutation_player(self, x, y, accent):
        tags = (*TAGS, "mutation-player")
        self.canvas.create_oval(x-15, y-15, x+15, y+15, fill="#fffdf5", outline=accent, width=2, tags=tags)
        self.canvas.create_oval(x-4, y-10, x+4, y-2, fill="#245742", outline="", tags=tags)
        self.canvas.create_polygon(x-3, y-1, x+3, y-1, x+4, y+5, x+8, y+7, x+8, y+10,
                                   x-8, y+10, x-8, y+7, x-4, y+5, fill="#245742", outline="", tags=tags)

    def paint_mutation_icon(self, symbol, x, y, size, *, where="tile"):
        canvas = self.canvas
        color = MUTATION_COLORS[symbol]
        tags = (*TAGS, f"mutation-{where}-icon-{symbol}")

        def line(*points, arrow="none"):
            coords = [coordinate for a, b in points for coordinate in (x + a*size, y + b*size)]
            canvas.create_line(*coords, fill=color, width=max(1.3, size*.18), tags=tags,
                               arrow=arrow, arrowshape=(size*.34, size*.52, size*.22))

        if symbol == 0:
            line((-.72, .72), (.72, -.72), arrow="last")
        elif symbol == 1:
            line((-.88, .2), (-.55, -.5), (0, -.77), (.55, -.5), (.88, .2), arrow="last")
            canvas.create_rectangle(x-size*.2, y, x+size*.2, y+size*.76, fill=color, outline="", tags=tags)
        else:
            canvas.create_rectangle(x-size*.85, y-size*.24, x-size*.18, y+size*.27,
                                    fill=color, outline=color, tags=tags)
            canvas.create_rectangle(x+size*.18, y-size*.24, x+size*.85, y+size*.27,
                                    fill="", outline=color, width=1.3, tags=tags)
            line((-.57, -.58), (.57, -.58), arrow="last")
            line((.57, .58), (-.57, .58), arrow="last")

    def paint_mutation_legend(self, view, used, inverted, commands):
        effects = (("Diagonalzüge", "Diagonal moves"),
                   ("Sprung über Wand", "Jump over a wall"),
                   ("Wandwechsel", "Swap walls and paths"))
        for index, (de, en) in enumerate(effects):
            active = bool(used & (1 << index))
            y = 266 + index * 45
            self.paint_mutation_icon(index, 190, y + 13, 9, where="legend")
            self.discovery_label(207, y, de, en, size=11, bold=True, width=151)
            if index == 2 and view["meta_version"] == 3:
                de_status = "vertauscht" if inverted else "Grundstellung"
                en_status = "swapped" if inverted else "original layout"
            else:
                de_status, en_status = ("aktiv", "on") if active else ("inaktiv", "off")
            self.discovery_label(207, y + 18, de_status, en_status, size=10, color="#546860")
        self.discovery_label(14, 409, "Grüne Zielfelder antippen oder Richtung wählen.",
                             "Tap green destinations or use the arrow buttons.", size=11, width=336)
        if view["interaction"]:
            self.discovery_label(14, 433, "Diagonalzüge und Sprung zusammen erlauben diagonale Sprünge.",
                                 "Diagonal moves and jumping together allow diagonal jumps.", size=10, width=336)
        if self.showing_solution:
            self.discovery_label(14, 457, "Eine kürzeste Zugfolge", "One shortest route", bold=True)
            de = " · ".join(MOVE_LABELS[command][0] for command in commands)
            en = " · ".join(MOVE_LABELS[command][1] for command in commands)
            self.discovery_label(14, 482, de, en, size=11, width=336)
            return 482 + self.wager_text_height((de, en), 336, 11) + 18
        return 457 if view["interaction"] else 435

    def paint_repair(self, view, entries):
        right = entries.get("right", view["right"])
        changed = distance(right, view["right"])
        self.discovery_label(14, 12, f"Geänderte Zahlen: {changed}", f"Changed numbers: {changed}", bold=True)
        self.discovery_label(14, 37, "−1 und +1 ändern nur das Ergebnis der Zeile.",
                             "−1 and +1 change only the result in that row.", size=11, width=336)
        for index, (terms, value) in enumerate(zip(view["coefficients"], right, strict=True)):
            y = 83 + 43 * index
            original = view["right"][index]
            self.tile((13, y-18, 243, y+18), "#e8f2e7" if value != original else "#f5f4ed")
            expression = " + ".join(LETTERS[i] for i in terms)
            self.word_text(20, y-10, f"{index+1}. {expression}", size=13, tags=TAGS)
            self.word_text(155, y-10, "=", size=13, tags=TAGS)
            self.word_text(173, y-10, str(value), size=13, bold=True, tags=TAGS)
            if value != original:
                self.word_text(203, y-9, f"({original})", size=10, tags=TAGS)
        end = 138 + 43 * len(right)
        if self.activity_state["submitted"]:
            solutions = equation_signatures(view["coefficients"]).get(tuple(right), ())
            if len(solutions) == 1:
                assignment = " · ".join(f"{letter} = {value}" for letter, value in zip(LETTERS, solutions[0]))
                self.word_text(15, end, assignment, size=12, tags=TAGS)
            else:
                self.discovery_label(15, end, "Widerspruch" if not solutions else "Mehrere Belegungen",
                                     "Contradiction" if not solutions else "Multiple assignments")
            end += 28
        return end

    def paint_solver_audit(self, view, entries):
        self.discovery_label(15, 12, "Gegebene Aussagen", "Given statements", bold=True)
        for index, statement in enumerate(view["chain"][:view["premises"]]):
            de, en = statement_text(statement)
            self.discovery_label(15, 36 + index * 23, f"{index+1}. {de}", f"{index+1}. {en}", size=11)
        self.discovery_label(15, 44 + view["premises"] * 23,
                             "Welche Folgerung ist zuerst unbegründet?",
                             "Which inference is the first unsupported one?", bold=True, size=11)
        for index, button in enumerate(self.meta_buttons, view["premises"]):
            self.discovery_pressed(button, entries.get("index") == index)
        top = 89 + view["premises"] * 23 + 43 * len(self.meta_buttons)
        if view["construct"]:
            self.discovery_label(15, top+5, "Gegenbeispiel · Gruppen je Objekt wählen",
                                 "Counterexample · choose each object’s groups", bold=True, size=11)
            objects = entries.get("objects", [0] * view["slots"])
            for row, buttons in enumerate(self.counterexample_buttons):
                self.discovery_label(14, top+43+row*42, f"Objekt {row+1}", f"Object {row+1}", size=10)
                for group, button in enumerate(buttons):
                    present = bool(objects[row] & (1 << group))
                    label = f"{LETTERS[group]}{row+1} {'✓' if present else '–'}"
                    button.configure(text=label)
                    self.discovery_pressed(button, present)
            top += 63 + view["slots"] * 42
        if self.showing_solution and not view["construct"]:
            groups = ["".join(letter for group, letter in enumerate(LETTERS) if mask & (1 << group))
                      for mask in entries["objects"] if mask]
            model = " / ".join(groups) or "∅"
            self.discovery_label(15, top+41, f"Gegenbeispiel · Gruppen je Objekt: {model}",
                                 f"Counterexample · groups per object: {model}", width=330, size=11)
            return top + 84
        return top + 45

    def meta_logic_feedback(self):
        puzzle = self.puzzle
        entries = self.activity_state["entries"]
        if puzzle.type_id == "widerspruchsmechanik":
            view = puzzle.view
            right = entries.get("right", view["right"])
            models = equation_signatures(view["coefficients"]).get(tuple(right), ())
            if len(models) == 1:
                return "Die Reparatur ist eindeutig. Geht es mit weniger Änderungen?", "The repair is unique. Can you change fewer numbers?"
            return "Die Belegung muss eindeutig sein.", "The system must have exactly one assignment."
        if puzzle.type_id == "unzuverlaessiger-solver":
            if "index" not in entries:
                return "Wähle zuerst einen Schritt.", "Choose a step first."
            return ("Prüfe den markierten Schritt und gegebenenfalls dein Gegenbeispiel.",
                    "Check the selected step and your counterexample, if required.")
        return "", ""

    def meta_logic_hint(self):
        view, entries = self.puzzle.view, self.activity_state["entries"]
        if self.puzzle.type_id == "regelmutation":
            state = replay_mutation(view, entries.get("commands", ()))
            path = mutation_path(view, state) if state is not None else None
            if path:
                command = path[0]
                if view.get("meta_version", 1) >= 2:
                    de, en = MOVE_LABELS[command]
                    return self.discovery_text(f"Ziehe nach {de.lower()}. Von dort bleibt der Stern erreichbar.",
                                               f"Move {en.lower()}. The star remains reachable from there.")
                direction = ARROWS[actual_direction(state, command)]
                return self.discovery_text(f"Mit {ARROWS[command]} ziehst du jetzt {direction}. Von dort bleibt das Ziel erreichbar.",
                                           f"Command {ARROWS[command]} moves you {direction} now. The goal is still reachable from there.")
            return self.discovery_text("Gehe einen Zug zurück, wenn du feststeckst.",
                                       "If you are stuck, undo a move.")
        if self.puzzle.type_id == "widerspruchsmechanik":
            right = entries.get("right", view["right"])
            models = equation_signatures(view["coefficients"]).get(tuple(right), ())
            if len(models) > 1:
                return self.discovery_text("Mehrere Belegungen passen. Prüfe, wie die Grenzen 1 und 6 eine Variable festlegen können.",
                                           "Several assignments fit. Check how the bounds 1 and 6 can force a variable.")
            return self.discovery_text("Addiere die paarweisen Summen. Jede Variable kommt gleich oft vor. Vergleiche mit der Gesamtsumme.",
                                       "Add the pairwise sums. Each variable occurs equally often. Compare with the total.")
        return self.discovery_text("Suche für den gewählten Schritt ein Objekt, das die Folgerung widerlegt und alle vorherigen Aussagen respektiert.",
                                   "For the selected step, look for an object that refutes the conclusion while respecting the earlier statements.")
