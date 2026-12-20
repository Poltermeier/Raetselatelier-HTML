"""Shared activity controls for the three planning games."""
import tkinter as tk

from .board_canvas import BoardEntry
from .planning import (ARROWS, COMMANDS, LADDER, ROBOT, TICKS, TIME, onward,
                       replay, run_program, time_route, time_step, word_graph)
from .word_games import display_word, normalize_word

INK, GREEN, MUTED = "#233a32", "#27644c", "#63736a"
BOARD = ("activity-board",)
LABELS = (
    ("↑ Vor", "↑ Forward"), ("↶ Links", "↶ Left"), ("↷ Rechts", "↷ Right"),
    ("+ Nimm", "+ Take"), ("− Ablegen", "− Drop"), ("?▧ Wand", "?▧ Wall"),
    ("?● Blau", "?● Blue"), ("?◆ Paket", "?◆ Parcel"), ("?★ Ziel", "?★ Goal"),
    ("×32 Rest", "×32 Rest"), ("F Aufruf", "F Call"), ("ƒ Beginn", "ƒ Define"),
)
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
            for i, token in enumerate(COMMANDS):
                self.plan_button(*LABELS[i], lambda t=token: self.edit_program(t),
                                 50 + 88*(i%4), 406 + 46*(i//4), 85)
            for i, (de, en, command) in enumerate((
                    ("◀", "◀", lambda: self.move_cursor(-1)),
                    ("▶", "▶", lambda: self.move_cursor(1)),
                    ("Löschen", "Delete", lambda: self.edit_program(None)),
                    ("Schritt", "Step", self.step_program),
                    ("Testen", "Run", self.test_program))):
                self.plan_button(de, en, command, (28, 76, 144, 231, 317)[i], 545,
                                 (44, 44, 84, 82, 80)[i], i == 4)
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
        self.canvas.configure(scrollregion=(0, 0, 364, height))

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

    def paint_time(self, path):
        v = self.puzzle.view
        positions, key, won, tick = replay(v, path)
        current = len(positions)
        self.discovery_label(12, 6, f"Schleife {current}/{v['loops']}    Zug {tick}/12",
                             f"Loop {current}/{v['loops']}    Move {tick}/12", bold=True, size=14)
        self.discovery_label(233, 9, "◆ dabei" if key else "◆ fehlt", "◆ held" if key else "◆ needed", bold=True)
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
                for i, pos in enumerate(positions):
                    if pos == p:
                        active = i == current-1
                        cx, cy = (x+4, y+3) if active else (x-12+11*i, y+12)
                        radius = 11 if active else 6
                        self.canvas.create_oval(cx-radius, cy-radius, cx+radius, cy+radius, fill=GREEN if active else "#44628c",
                                                outline="#fffef9", tags=BOARD)
                        self.centered(cx, cy, i+1, size=11 if active else 7, color="#ffffff")
        self.discovery_label(12, 320, "◆ Schlüssel    ★ Ausgang    a öffnet A", "◆ Key    ★ Exit    a opens A", bold=True)
        for i in range(v["loops"]):
            y = 466 + 29*i
            self.centered(16, y, i+1, color=GREEN if i == current-1 else MUTED)
            for j in range(TICKS):
                x = 42 + j*27
                self.plan_tile(x, y, 26, "#d9eee0" if tick == j and i < current else "#edf0e7")
                k = TICKS*i+j
                if k < len(path):
                    self.centered(x, y, path[k], size=13)
        return y+24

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
                return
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
            return self.plan_status("Prüfe Bedingungen, Schleife und Funktion.", "Check conditions, loop and function.")
        step = state.get("step", 0)+1
        state["step"] = 0 if step >= max(len(t) for t, _ in runs) else step
        self.paint_activity()
        self.plan_status(f"Aktion {state['step']}", f"Action {state['step']}")

    def test_program(self):
        state = self.activity_state
        runs = run_program(self.puzzle.view, state["path"])
        if not runs:
            return self.plan_status("Prüfe Bedingungen, Schleife und Funktion.", "Check conditions, loop and function.")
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
        runs = run_program(v, path) if step else []
        for i, board in enumerate(v["boards"][:4]):
            x0, y0 = 32 + 174*(i%2), 17 + 160*(i//2)
            pos, facing, cargo = board["start"], board["facing"], False
            if runs:
                trace, result = runs[i]
                pos, facing, cargo = trace[min(len(trace)-1, step)]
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
            self.centered(x0+60, y0+139, self.discovery_text(*caption), size=10)
        self.discovery_label(9, 325, f"Programm   {len(path)}/{v['budget']}", f"Program   {len(path)}/{v['budget']}", bold=True)
        if len(v["boards"]) > 4:
            self.discovery_label(196, 325, "+ 2 verdeckte Tests", "+ 2 hidden tests", size=10)
        cursor = state.get("cursor", len(path))
        for i in range(v["budget"]):
            x = 22+29*i
            self.plan_tile(x, 364, 28, "#edf0e7")
            if i < len(path):
                self.centered(x, 364, path[i], size=10 if len(path[i]) > 1 else 14)
        x = 8+29*cursor
        self.canvas.create_line(x, 349, x, 379, fill=GREEN, width=3, tags=BOARD)
        return 578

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
        if v["launch"] and path[:len(v["launch"])] != v["launch"]:
            if self.hint_stage:
                turns = " ".join(v["launch"])
                return text(f"Setze {turns} vor ×32, um alle Figuren auszurichten.",
                            f"Use {turns} before ×32 to align all robots.")
            return text("Vergleiche die Startausrichtungen vor der Schleife.",
                        "Compare the starting directions before the loop.")
        if path and not runs:
            if not self.hint_stage:
                return text("Prüfe, was auf den letzten Baustein folgt.", "Check what follows the last block.")
            if path[-1] == "×32":
                return text("Stelle nach ×32 zuerst die Bedingung ?● für blaue Felder.",
                            "After ×32, start with the ?● condition for blue tiles.")
            return text("Auf ? folgt eine Aktion. Trenne die mit F aufgerufene Funktion mit ƒ ab.",
                        "Follow ? with an action. Use ƒ to define the function called by F.")
        if error in ("drop", "pickup") or (v["boards"][0]["box"] and "+" not in path and "↑" in path):
            if self.hint_stage:
                return text("Prüfe nach jedem Schritt ?◆ vor + und ?★ vor −.",
                            "After moving use ?◆ before + and ?★ before −.")
            return text("Wo darf der Roboter etwas greifen?", "Where may the robot handle the parcel?")
        turn = "↷" if v["turn"] == 1 else "↶"
        other = "↶" if v["turn"] == 1 else "↷"
        if self.hint_stage:
            return text(f"Wiederhole zuerst ?● {other}, dann ?▧ {turn}, dann ↑.",
                        f"Repeat ?● {other}, then ?▧ {turn}, then ↑.")
        return text("Vergleiche die blauen Kurven mit den Kurven vor einer Wand.",
                    "Compare blue bends with bends facing a wall.")
