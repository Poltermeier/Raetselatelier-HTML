"""Shared activity controls for the three planning games."""
import tkinter as tk

from .board_canvas import BoardCombobox, BoardEntry
from .planning import (ARROWS, COMMANDS, LADDER, REPEATS, ROBOT, TICKS, TIME, onward,
                       program_error, replay, run_program, time_route, time_step, word_graph)
from .word_games import display_word, normalize_word

INK, GREEN, MUTED = "#233a32", "#27644c", "#63736a"
BOARD = ("activity-board",)
TIMELINES = ("#20664c", "#3457ad", "#a74012", "#87348c")
LABELS = (
    ("1 Feld vorwärts", "Move one tile"), ("Nach links drehen", "Turn left"),
    ("Nach rechts drehen", "Turn right"), ("Paket aufnehmen", "Pick up parcel"),
    ("Paket ablegen", "Drop parcel"), ("Umdrehen (180°)", "Turn around (180°)"),
    ("Wenn Wand voraus", "If wall ahead"),
    ("Wenn auf Blau", "If on blue"), ("Wenn auf Paket", "If on parcel"),
    ("Wenn auf Stern", "If on star"), ("Wenn vorne frei", "If clear ahead"),
    ("Wenn links frei", "If clear on left"), ("Wenn rechts frei", "If clear on right"),
    ("Wenn Paket dabei", "If carrying parcel"), ("Wiederhole", "Repeat"),
    ("Schleife beenden", "End loop"), ("A ausführen", "Run A"), ("Ablauf A anlegen", "Define routine A"),
)
BLOCK_COLORS = {"motion": "#dbeafa", "test": "#fce5b5", "loop": "#d7efdf",
                "parcel": "#f9d9c8", "group": "#eadcf7"}


def block_type(token):
    if token.startswith("?"):
        return "test"
    if token in ("F", "ƒ"):
        return "group"
    if token in ("+", "−"):
        return "parcel"
    return "loop" if token in REPEATS or token == "end" else "motion"


def visible_actors(positions):
    # Later loops take precedence, so the active player always wins a tie.
    return {pos: i for i, pos in enumerate(positions)}


ERRORS = {
    "wall": ("Wand", "Wall"), "pickup": ("Kein Paket", "Cannot take"),
    "drop": ("Falsche Ablage", "Bad drop"), "end": ("Ziel verfehlt", "Missed goal"),
    "limit": ("Schrittlimit", "Step limit"), "ok": ("Geschafft", "Solved"),
}


class PlanningUI:
    def plan_button(self, de, en, callback, x, y, width, primary=False):
        button = self.activity_button(self.discovery_text(de, en), callback, x, y, width,
                                      height=42, style="Accent.TButton" if primary else "TButton")
        return button

    def render_planning(self):
        mode = self.puzzle.type_id
        if mode == LADDER:
            self.ladder_word = tk.StringVar()
            field = BoardEntry(self.canvas, textvariable=self.ladder_word, font=("Helvetica", 17),
                               justify="center")
            field.bind("<Return>", self.submit_ladder)
            self.extra_widgets.append(field)
            self.activity_controls.append(field)
            self.canvas.create_window(114, 137, window=field, width=190, height=44, tags=("activity-controls",))
            self.classic_label(field, "Nächstes Wort", "Next word")
            self.plan_button("Eintragen", "Submit", self.submit_ladder, 283, 137, 124, True)
        elif mode == TIME:
            for i, key in enumerate(("Up", "Right", "Down", "Left")):
                action = lambda event=None, i=i: self.time_move(ARROWS[i])
                self.canvas.bind(f"<{key}>", action)
                x, y = ((82, 374), (138, 420), (82, 420), (26, 420))[i]
                button = self.activity_button(ARROWS[i], action, x, y, 52, height=42)
                self.classic_label(button, ("Oben", "Rechts", "Unten", "Links")[i], key)
            self.plan_button("Warten", "Wait", lambda: self.time_move("·"), 264, 374, 168)
            self.plan_button("Rest warten", "Wait to end", lambda: self.time_move("·", True), 264, 420, 168)
            self.canvas.bind("<KeyPress-space>", lambda _: self.time_move("·"))
        else:
            self.render_program_controls()
        self.paint_planning()

    def plan_status(self, de, en):
        self.status.configure(text=self.discovery_text(de, en), foreground=INK)

    def plan_locked(self):
        return self.busy or self.showing_solution or self.activity_state.get("won")

    def paint_planning(self):
        self.update_activity_controls()
        if self.activity_state.get("won"):
            for control in self.activity_controls:
                control.configure(state="disabled")
        mode = self.puzzle.type_id
        path = self.activity_state["path"]
        if mode == LADDER:
            height = self.paint_ladder(path)
        elif mode == TIME:
            height = self.paint_time(path)
        else:
            height = self.paint_program(path)
        width = 738 if mode == ROBOT and self.program_wide else 364
        self.canvas.configure(scrollregion=(0, 0, width, height))

    def on_planning_change(self):
        state = self.activity_state
        if self.puzzle.type_id != ROBOT or state.get("won"):
            state["won"] = self.puzzle.check(state)[0] == "correct"
        self.paint_activity()
        if state.get("won"):
            self.show_success()
        else:
            self.hide_success(reset=True)
            self.dismiss_error(reset=True)
            if self.puzzle.type_id == TIME and len(state["path"]) == TICKS*self.puzzle.view["loops"]:
                self.plan_status("Keine Züge mehr. Nutze Rückgängig oder setze zurück.",
                                 "Out of moves. Undo or reset.")
            else:
                self.plan_status(*state.get("message", ("", "")))

    def plan_tile(self, x, y, size, fill, border="#c5d0c7"):
        half = size/2
        self.canvas.create_rectangle(x-half, y-half, x+half, y+half, fill=fill,
                                     outline=border, tags=BOARD)

    def submit_ladder(self, event=None):
        if self.plan_locked():
            return
        word = normalize_word(self.ladder_word.get())
        v = self.puzzle.view
        path = self.activity_state["path"]
        last = path[-1] if path else v["start"]
        if word == v["start"] or word in path:
            self.plan_status("Dieses Wort kam schon vor.", "That word was already used.")
        elif len(word) != len(last) or sum(a != b for a, b in zip(last, word)) != 1:
            self.plan_status("Ändere genau einen Buchstaben.", "Change exactly one letter.")
        elif word not in word_graph():
            self.plan_status("Dieses Wort fehlt im Atelier-Wortschatz.", "Not in the studio dictionary.")
        elif onward(v, path + [word]) is None:
            self.plan_status("Sackgasse. Ohne Wiederholung geht es hier nicht weiter.",
                             "Dead end. There is no route without repeating a word.")
        else:
            path.append(word)
            self.ladder_word.set("")
            self.on_change()
        return "break"

    def paint_ladder(self, path):
        v = self.puzzle.view
        if not path or self.showing_solution:
            self.ladder_word.set("")
        self.discovery_label(20, 12, "Start", "Start", bold=True)
        self.discovery_label(221, 12, "Ziel", "Goal", bold=True)
        self.centered(81, 49, display_word(v["start"]), size=19)
        self.centered(182, 49, "→", size=20, color=MUTED)
        self.centered(282, 49, display_word(v["goal"]), size=19, color=GREEN)
        current = display_word(path[-1] if path else v["start"])
        self.discovery_label(20, 80, f"Weiter ab {current}", f"Continue from {current}", size=14, bold=True)
        count = len(v["start"])
        self.discovery_label(20, 174, f"{len(path)} Schritte · {len(self.puzzle.solution['path'])} im kürzesten Weg",
                             f"{len(path)} moves · shortest route {len(self.puzzle.solution['path'])}", size=11)
        chain = [v["start"], *path]
        for i, word in enumerate(chain):
            y = 224+44*i
            self.centered(28, y, i, color=MUTED)
            for j, letter in enumerate(display_word(word)):
                x = 186 + (j-(count-1)/2)*46
                changed = i and word[j] != chain[i-1][j]
                self.plan_tile(x, y, 40, "#d9eee0" if changed else "#fffef9")
                self.centered(x, y, letter, size=17, color=GREEN if changed else INK)
        return max(350, y+36)

    def time_move(self, action, rest=False):
        if self.plan_locked():
            return
        v, state = self.puzzle.view, self.activity_state
        path = state["path"]
        positions, _, _, tick = replay(v, path)
        if tick == TICKS:
            return self.plan_status("Keine Züge mehr. Nutze Rückgängig oder setze zurück.",
                                    "Out of moves. Undo or reset.")
        if time_step(v, positions, action, -1) is None:
            return self.plan_status("Wand oder geschlossene Tür. Warten kostet einen Zug.",
                                    "Wall or closed door. Waiting costs one move.")
        path.extend([action] * (TICKS-tick if rest else 1))
        self.on_change()
        return "break"

    def time_figure(self, x, y, index, scale=1):
        color = TIMELINES[index]
        tags = (*BOARD, "time-figure", f"actor-{index}")
        for dx, top, bottom in ((10, -1, 13), (6, -13, -1)):
            self.canvas.create_oval(x-dx*scale, y+top*scale, x+dx*scale, y+bottom*scale,
                                    fill=color, outline="#fffef9", width=1.3, tags=tags)

    def paint_time(self, path):
        v = self.puzzle.view
        positions, key, won, tick = replay(v, path)
        current = len(positions)
        actors = visible_actors(positions)
        self.time_figure(17, 16, current-1, .72)
        self.discovery_label(34, 6, f"Schleife {current}/{v['loops']}    Zug {tick}/12",
                             f"Loop {current}/{v['loops']}    Move {tick}/12", bold=True, size=14)
        self.discovery_label(248, 9, "◆ dabei" if key else "◆ fehlt", "◆ held" if key else "◆ needed", bold=True)
        for r in range(7):
            for c in range(7):
                p = (r+1)*9+c+1
                x, y = 182+(c-3)*40, 54+r*40
                color = "#fffef9" if p in v["floor"] else "#63736a"
                label = ""
                if p in v["plates"]:
                    label, color = "abc"[v["plates"].index(p)], "#f6e8c7"
                if p in v["doors"]:
                    i = v["doors"].index(p)
                    label = "ABC"[i]
                    color = "#d9eee0" if v["plates"][i] in positions else "#f7d8d1"
                if p == v["goal"]:
                    label = "★"
                if p == v["key"] and not key:
                    label = "◆"
                if p == v["start"]:
                    label = "S"
                self.plan_tile(x, y, 40, color)
                if label:
                    occupied = p in positions
                    self.centered(x-11 if occupied else x, y-10 if occupied else y, label,
                                  size=10 if occupied else 17)
                if p in actors:
                    self.time_figure(x+4 if label else x, y+2 if label else y, actors[p])
        self.discovery_label(12, 320, "◆ Schlüssel    ★ Ausgang    a öffnet A", "◆ Key    ★ Exit    a opens A", bold=True)
        for i in range(v["loops"]):
            y = 466 + 29*i
            self.time_figure(16, y, i, .75)
            for j in range(TICKS):
                x = 42 + j*27
                self.plan_tile(x, y, 26, "#d9eee0" if tick == j and i < current else "#edf0e7")
                k = TICKS*i+j
                if k < len(path):
                    self.centered(x, y, path[k], size=13)
        return y+24

    def program_block_style(self, button, category):
        """The browser styles each block like its matching instruction."""

    def render_program_controls(self):
        self.program_wide = False
        self.program_windows = []
        self.program_rows = 320 if self.puzzle.difficulty == "schwer" else 160
        self.plan_button("Einzelschritt", "Step", self.step_program, 89, self.program_rows+28, 158)
        self.plan_button("Testen", "Run", self.test_program, 270, self.program_rows+28, 162, True)
        self.repeat_controls = {}
        order = ["↑", "↶", "↷", "↺", "×32", "end", "?▧", "?●", "?↑", "?←", "?→"]
        if self.puzzle.difficulty == "schwer":
            order += ["?◆", "+", "?★", "−", "?+"]
        self.palette_bottom = 82 + 45*len(order)
        order += ["ƒ", "F"]
        for i, token in enumerate(order):
            name = self.discovery_text(*LABELS[COMMANDS.index(token)])
            tag = f"program-choice-{i}"
            button = self.activity_button(name, lambda t=token: self.edit_program(t),
                                          0, 0, 152, tags=(tag,), height=40, style="TButton")
            self.program_block_style(button, block_type(token))
            if token in ("ƒ", "F"):
                row = 133 + 39*self.puzzle.view["budget"]
                self.program_windows.append((tag, 264, row + (51 if token == "ƒ" else 96)))
            else:
                self.program_windows.append((tag, 82, 102+45*i))
        for i, (de, en, command) in enumerate((
                ("↑", "↑", lambda: self.move_cursor(-1)),
                ("↓", "↓", lambda: self.move_cursor(1)),
                ("Löschen", "Delete", lambda: self.edit_program(None)))):
            tag = f"program-edit-{i}"
            button = self.activity_button(self.discovery_text(de, en), command, 0, 0,
                                          (46, 46, 86)[i], height=40, tags=(tag,), style="TButton")
            if i < 2:
                self.classic_label(button, ("Einfügemarke hoch", "Einfügemarke runter")[i],
                                   ("Insert higher", "Insert lower")[i])
            self.program_windows.append((tag, (193, 244, 315)[i], 102))
        self.layout_program(False)
        self.canvas.bind("<Button-1>", self.select_program_row)

    def layout_program(self, wide):
        self.program_wide = wide
        self.editor_x = 374 if wide else 0
        self.editor_y = 0 if wide else self.program_rows+56
        for tag, x, y in self.program_windows:
            self.canvas.coords(tag, self.editor_x+x, self.editor_y+y)

    def select_program_row(self, event):
        if self.plan_locked():
            return
        x = self.canvas.canvasx(event.x) - self.editor_x
        y = self.canvas.canvasy(event.y) - self.editor_y - 133
        if 168 <= x <= 360 and y >= 0:
            self.activity_state["cursor"] = min(len(self.activity_state["path"]), int(y/39+.5))
            self.paint_activity()

    def program_help(self, path, cursor):
        token = path[cursor-1] if cursor else None
        if token and token.startswith("?"):
            return ("Wähle jetzt eine Aktion. Nur wenn die Bedingung stimmt, führt der Roboter sie aus.",
                    "Choose an action next. Each robot only performs it if the condition is true.")
        if token in REPEATS:
            return ("Wähle im grünen Block die Anzahl. Die grüne Linie zeigt, welche Schritte sich wiederholen.",
                    "Choose a count in the green block. Steps repeat up to “End loop” or the end of the section.")
        if token == "end":
            return ("Die nächsten Schritte laufen erst nach der letzten Wiederholung.",
                    "The next steps run after the final repetition.")
        if token == "ƒ":
            return ("Lege hier die Schritte für A fest, z. B. links drehen und vorwärts. Nur „A ausführen“ startet sie.",
                    "Add steps for A here, e.g. turn left and move. Only “Run A” starts them.")
        if token == "F":
            return ("Hier führt der Roboter alle Schritte von A aus. Lege sie am Ende unter „Ablauf A anlegen“ fest.",
                    "The robot runs A here, then continues. List its steps under “Define routine A” at the end.")
        if cursor < len(path):
            return ("Hier fügst du den nächsten Baustein ein. „Löschen“ entfernt den Baustein über der Linie.",
                    "Insert the next block here. Delete removes the block above the line.")
        if token in ("↷", "↶", "↺"):
            return ("Eine Drehung ändert die Blickrichtung. Der Roboter bleibt auf seinem Feld.",
                    "Turning changes the direction the robot faces. It stays on its tile.")
        if token in ("+", "−"):
            return ("Nimm das Paket nur auf ◆ auf. Lege es nur auf dem Stern ab.",
                    "Only pick up the parcel on ◆ and drop it on the star.")
        if token == "↑":
            return ("Der Roboter geht ein Feld in Pfeilrichtung. Bei einer Wand hält er mit einem Fehler an.",
                    "Move one tile in the arrow direction. Walking into a wall stops the run.")
        return ("Tippe links auf einen Baustein. Er erscheint rechts an der grünen Linie.",
                "Tap a block on the left. It appears at the green line on the right.")

    def change_repeat(self, index, control):
        if self.plan_locked():
            return
        path = self.activity_state["path"].copy()
        path[index] = f"×{control.current()+2}"
        self.activity_state = dict(path=path, cursor=index+1)
        self.on_change()

    def repeat_control(self, index, token, x, y):
        if index not in self.repeat_controls:
            control = BoardCombobox(self.canvas, state="readonly", values=[f"{n}×" for n in REPEATS.values()])
            control.bind("<<ComboboxSelected>>", lambda event: self.change_repeat(index, control))
            self.classic_label(control, f"Wiederholungen in Zeile {index+1}", f"Repeats in row {index+1}")
            self.repeat_controls[index] = control
            self.extra_widgets.append(control)
            self.activity_controls.append(control)
        control = self.repeat_controls[index]
        control.current(REPEATS[token]-2)
        control.configure(state="disabled" if self.plan_locked() else "readonly")
        self.canvas.create_window(x, y, window=control, width=74, height=32, tags=BOARD)

    def paint_blocks(self, path):
        x, y = self.editor_x, self.editor_y
        budget = self.puzzle.view["budget"]
        cursor = self.activity_state.get("cursor", len(path))
        help_text = self.activity_state.get("message") or self.program_help(path, cursor)
        self.discovery_label(x+7, y+5, *help_text, width=350, size=11)
        self.discovery_label(x+7, y+55, "Bausteine", "Blocks", bold=True)
        self.discovery_label(x+170, y+55, f"Programm   {len(path)}/{budget}",
                             f"Program   {len(path)}/{budget}", bold=True)
        top = y+133
        for i, control in list(self.repeat_controls.items()):
            if i >= len(path) or path[i] not in REPEATS:
                self.activity_controls.remove(control)
                self.extra_widgets.remove(control)
                control.destroy()
                del self.repeat_controls[i]
        group = loop = condition = False
        for i in range(budget):
            row = top+39*i
            if i >= len(path):
                self.canvas.create_rectangle(x+171, row+3, x+357, row+36, fill="#edf0e7",
                                             outline="#c5d0c7", tags=BOARD)
                continue
            token = path[i]
            if token == "ƒ":
                group = loop = condition = False
            left, right = x+171, x+357
            self.canvas.create_rectangle(left, row+1, right, row+37, fill=BLOCK_COLORS[block_type(token)],
                                         outline="#8da399", tags=BOARD)
            # Fixed lanes keep nested scopes aligned across every row.
            for lane, active, color in ((0, group, "#804d9e"), (1, loop, GREEN), (2, condition, "#9a570a")):
                if active:
                    rail = left+5+6*lane
                    self.canvas.create_line(rail, row-1, rail, row+38, width=3, fill=color, tags=BOARD)
            label = "×32" if token in REPEATS else token
            self.discovery_label(left+24, row+11, *LABELS[COMMANDS.index(label)], size=11, bold=True)
            if token in REPEATS:
                self.repeat_control(i, token, right-41, row+19)
                loop = True
            if token == "end":
                loop = False
            group |= token == "ƒ"
            condition = token.startswith("?")
        if not self.showing_solution:
            line = top+39*cursor
            self.canvas.create_line(x+168, line, x+359, line, fill=GREEN, width=3, tags=BOARD)
        bottom = top + 39*budget
        self.discovery_label(x+171, bottom+7, "Eigener Ablauf (optional)", "Custom routine (optional)",
                             size=11, bold=True)
        self.discovery_label(x+171, bottom+122,
                             "Füge unter „Ablauf A anlegen“ z. B. Drehen und Gehen ein. Jedes „A ausführen“ oben startet beide Schritte.",
                             "Add a turn and a move below “Define routine A”. Each “Run A” above performs both steps.",
                             width=184, size=10)
        return max(y+self.palette_bottom, bottom+216)

    def move_cursor(self, delta):
        state = self.activity_state
        n = len(state["path"])
        state["cursor"] = min(n, max(0, state.get("cursor", n)+delta))
        self.paint_activity()

    def edit_program(self, token):
        if self.plan_locked():
            return
        state = self.activity_state
        path = state["path"]
        i = state.get("cursor", len(path))
        if token is None:
            if not i:
                return self.plan_status("Über der Linie steht kein Baustein.", "There is no block above the line.")
            path.pop(i-1)
            i -= 1
        else:
            if len(path) >= self.puzzle.view["budget"]:
                return self.plan_status("Kein Platz. Lösche einen Baustein.", "No space. Delete a block.")
            path.insert(i, token)
            i += 1
        self.activity_state = dict(path=path, cursor=i)
        self.on_change()

    def step_program(self):
        state = self.activity_state
        runs = run_program(self.puzzle.view, state["path"])
        if not runs:
            state["message"] = program_error(state["path"])
            self.paint_activity()
            return self.plan_status(*state["message"])
        state.pop("message", None)
        step = state.get("step", 0)+1
        state["step"] = 0 if step >= max(len(t) for t, _ in runs) else step
        self.paint_activity()
        self.plan_status(f"Aktion {state['step']}", f"Action {state['step']}")

    def test_program(self):
        state = self.activity_state
        runs = run_program(self.puzzle.view, state["path"])
        if not runs:
            state["message"] = program_error(state["path"])
            self.paint_activity()
            return self.plan_status(*state["message"])
        state["step"] = max(len(trace) for trace, _ in runs)-1
        state["won"] = all(result == "ok" for _, result in runs)
        passed = sum(result == "ok" for _, result in runs)
        if not state["won"]:
            i, error = next((i, result) for i, (_, result) in enumerate(runs, 1) if result != "ok")
            de, en = ERRORS[error]
            state["message"] = (f"{passed}/{len(runs)} geschafft · Feld {i} · {de}",
                                f"{passed}/{len(runs)} passed · Board {i} · {en}")
        self.on_change()

    def paint_program(self, path):
        v, state = self.puzzle.view, self.activity_state
        step = state.get("step", 0)
        runs = run_program(v, path) if step or state.get("message") else []
        for i, board in enumerate(v["boards"]):
            x0, y0 = 32 + 174*(i%2), 17 + 160*(i//2)
            pos, facing, cargo = board["start"], board["facing"], False
            if runs:
                trace, result = runs[i]
                pos, facing, cargo, action = trace[min(len(trace)-1, step)]
            for r in range(7):
                for c in range(7):
                    p, x, y = 9*(r+1)+c+1, x0+20*c, y0+20*r
                    self.plan_tile(x, y, 20, "#fffef9" if p in board["floor"] else "#63736a")
                    if p in board["turns"]:
                        self.centered(x, y, "●", size=12, color="#1c63a1")
                    if p == board["box"] and not cargo:
                        self.centered(x, y, "◆", size=12, color="#a44908")
                    if p == board["goal"]:
                        self.centered(x, y, "★", size=13, color="#785704")
                    if p == pos:
                        self.plan_tile(x, y, 19, "#a44908" if cargo else GREEN)
                        self.centered(x, y, ARROWS[facing], size=14, color="#ffffff")
            caption = (f"Feld {i+1}", f"Board {i+1}")
            if runs and step >= len(trace)-1:
                caption = tuple(f"{i+1} · {text}" for text in ERRORS[result])
            elif runs and action:
                caption = tuple(f"{i+1} · {text}" for text in LABELS[COMMANDS.index(action)])
            self.centered(x0+60, y0+139, self.discovery_text(*caption), size=10)
        return self.paint_blocks(path)

    def planning_hint(self):
        v, path = self.puzzle.view, self.activity_state["path"]
        text = self.discovery_text
        if self.puzzle.type_id == LADDER:
            next_words = onward(v, path)
            if not next_words:
                return text("Prüfe das Zielwort.", "Check the target word.")
            word = next_words[0]
            prev = path[-1] if path else v["start"]
            pos = next(i+1 for i, (a, b) in enumerate(zip(prev, word)) if a != b)
            if not self.hint_stage:
                return text(f"Prüfe Buchstabe {pos} im letzten Wort.", f"Look at letter {pos} of the last word.")
            return text(f"{display_word(word)} lässt noch {len(next_words)-1} Schritte bis zum Ziel.",
                        f"{display_word(word)} leaves {len(next_words)-1} steps to the goal.")
        if self.puzzle.type_id == TIME:
            positions, _, _, tick = replay(v, path)
            target = [*v["plates"], v["goal"]][len(positions)-1]
            route = time_route(v, path, target)
            name = "abc"[v["plates"].index(target)] if target in v["plates"] else "★"
            if route is None:
                if self.hint_stage:
                    return text("Gehe zurück, bis die vorige Figur ihre Platte vor dem Türzug hält.",
                                "Undo until the previous actor holds its plate before the door move.")
                return text(f"Für {name} reicht die Zeit oder die Türöffnung nicht.", f"Check timing and door access for {name}.")
            if not self.hint_stage:
                return text(f"Plane die übrigen {TICKS-tick} Züge bis {name}.", f"Plan the remaining {TICKS-tick} moves to {name}.")
            if not route or route[0] == "·":
                return text("Warte hier, damit die Platten rechtzeitig besetzt sind.", "Wait here to synchronize the plates.")
            return text(f"Mit {route[0]} erreichst du {name} in {len(route)} Zügen.",
                        f"Start with {route[0]} to reach {name} in {len(route)} moves.")
        runs = run_program(v, path)
        error = next((result for _, result in runs if result != "ok"), None)
        if v["launch"] == ["↷", "↷"] and path[:1] == ["↺"]:
            aligned = True
        else:
            aligned = path[:len(v["launch"])] == v["launch"]
        if not aligned:
            if self.hint_stage:
                turns = " → ".join(LABELS[COMMANDS.index(t)][0] for t in v["launch"])
                english = " → ".join(LABELS[COMMANDS.index(t)][1] for t in v["launch"])
                return text(f"Setze {turns} vor „Wiederhole“, um alle Figuren auszurichten.",
                            f"Use {english} before “Repeat” to align all robots.")
            return text("Vergleiche die Startausrichtungen vor der Schleife.",
                        "Compare the starting directions before the loop.")
        if path and not runs:
            if not self.hint_stage:
                return text("Prüfe, was auf den letzten Baustein folgt.", "Check what follows the last block.")
            if path[-1] in REPEATS:
                return text("Wähle jetzt „Wenn auf Blau“ und danach eine Drehung.",
                            "Choose “If on blue” followed by a turn.")
            return text(*program_error(path))
        if error == "end" and any(t in REPEATS and t != "×32" for t in path):
            return text("Erhöhe die Zahl bei „Wiederhole“, wenn der Weg vor dem Stern endet.",
                        "Increase the repeat count if the robot stops short of the star.")
        if error in ("drop", "pickup") or (v["boards"][0]["box"] and "+" not in path and "↑" in path):
            if self.hint_stage:
                return text("Setze „Wenn auf Paket“ vor „Paket aufnehmen“ und „Wenn auf Stern“ vor „Paket ablegen“.",
                            "Use “If on parcel” before picking up and “If on star” before dropping.")
            return text("Wo darf der Roboter etwas greifen?", "Where may the robot handle the parcel?")
        if self.hint_stage:
            wall, blue = (2, 1) if v["turn"] == 1 else (1, 2)
            return text(f"Auf Blau {LABELS[blue][0].lower()}, vor einer Wand {LABELS[wall][0].lower()}. Dann ein Feld vorwärts.",
                        f"On blue {LABELS[blue][1].lower()}, at a wall {LABELS[wall][1].lower()}. Then move one tile.")
        return text("Vergleiche die blauen Kurven mit den Kurven vor einer Wand.",
                    "Compare blue bends with bends facing a wall.")
