"""Concentric rings with turn buttons, ring clicks and a replayable solution."""
from math import cos, radians, sin

from .rotate_rings import RING_NAMES, acyclic, apply_turns, required_turns

INK, MUTED, ACCENT = "#233a32", "#63736a", "#27644c"
RING_COLORS = ("#27644c", "#17619b", "#b0662a", "#7a4f9a")
CENTER_X, CENTER_Y = 206, 194
ROWS_TOP, ROW_HEIGHT = 362, 48


def move_text(steps):
    direction = "im Uhrzeigersinn" if steps > 0 else "gegen den Uhrzeigersinn"
    count = abs(steps)
    return f"einen Schritt {direction}" if count == 1 else f"{count} Schritte {direction}"


class RotateRingsUI:
    def ring_radius(self, ring):
        rings = self.puzzle.view["rings"]
        step = 30 if rings == 4 else 38
        return 50 + ring*step

    def ring_rows_bottom(self):
        return ROWS_TOP + self.puzzle.view["rings"]*ROW_HEIGHT

    def render_rotate_rings(self):
        view = self.puzzle.view
        self.rings_step = 0
        self.rings_replay = ()
        self.ring_buttons = {}
        for ring in range(view["rings"]):
            y = ROWS_TOP + ring*ROW_HEIGHT + ROW_HEIGHT/2
            for x, direction, glyph in ((300, -1, "↺"), (356, 1, "↻")):
                self.ring_buttons[ring, direction] = self.activity_button(
                    glyph, lambda ring=ring, direction=direction: self.turn_ring(ring, direction),
                    x, y, 48, height=38, style="TButton", tags=("rings-play", f"ring-button:{ring}"))
        bottom = self.ring_rows_bottom()
        self.rings_navigation = [
            self.activity_button(label, lambda op=op: self.navigate_rings(op), 59+i*98, bottom+34, 88,
                                 tags=("rings-replay",), style="TButton")
            for i, (label, op) in enumerate((("Anfang", 0), ("Zurück", -1), ("Weiter", 1), ("Ziel", 2)))
        ]
        self.canvas.bind("<Button-1>", self.click_rings)
        self.canvas.bind("<Button-3>", lambda event: self.click_rings(event, direction=-1))
        self.paint_rotate_rings()

    def ring_at(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        distance = ((x-CENTER_X)**2 + (y-CENTER_Y)**2) ** .5
        ring = min(range(self.puzzle.view["rings"]), key=lambda i: abs(self.ring_radius(i)-distance))
        return ring if abs(self.ring_radius(ring)-distance) <= 13 else None

    def click_rings(self, event, direction=1):
        if self.busy or self.showing_solution:
            return
        ring = self.ring_at(event)
        if ring is not None:
            self.turn_ring(ring, direction)

    def turn_ring(self, ring, direction):
        if self.busy or self.showing_solution or not any(self.activity_state["board"]):
            return
        view = self.puzzle.view
        turns = [0]*view["rings"]
        turns[ring] = direction
        self.activity_state["board"] = list(apply_turns(self.activity_state["board"], view["matrix"], turns, view["slots"]))
        self.activity_state["moves"].append([ring, direction])
        self.on_change()

    def rings_solution_moves(self):
        return tuple((int(ring), 1 if steps > 0 else -1)
                     for ring, steps in self.puzzle.solution.items() for _ in range(abs(steps)))

    def prepare_rings_solution(self):
        view = self.puzzle.view
        replay = [tuple(view["initial"])]
        for ring, direction in self.rings_solution_moves():
            turns = [0]*view["rings"]
            turns[ring] = direction
            replay.append(apply_turns(replay[-1], view["matrix"], turns, view["slots"]))
        self.rings_replay = tuple(replay)
        self.rings_step = 0

    def navigate_rings(self, operator):
        last = len(self.rings_replay)-1
        if self.showing_solution and not self.busy:
            self.rings_step = {0: 0, -1: max(0, self.rings_step-1), 1: min(last, self.rings_step+1), 2: last}[operator]
            self.paint_activity()
            self.status.configure(text=f"Lösungsweg · {self.rings_step} von {last} Drehungen", foreground=INK)

    def ring_links_text(self, ring):
        links = [f"{RING_NAMES[target]} {'↻' if sign > 0 else '↺'}"
                 for source, target, sign in self.puzzle.view["links"] if source == ring]
        return f"nimmt mit: {' · '.join(links)}" if links else "bewegt nur sich selbst"

    def paint_rotate_rings(self):
        view = self.puzzle.view
        rings, slots = view["rings"], view["slots"]
        board = self.rings_replay[self.rings_step] if self.showing_solution else self.activity_state["board"]
        solved = not any(board)
        tags = ("activity-board",)
        outer = self.ring_radius(rings-1)
        self.canvas.create_oval(CENTER_X-outer-22, CENTER_Y-outer-22, CENTER_X+outer+22, CENTER_Y+outer+22,
                                fill="#edf3ee", outline="#bbcdc1", width=2, tags=tags)
        self.canvas.create_rectangle(CENTER_X-11, CENTER_Y-outer-22, CENTER_X+11, CENTER_Y,
                                     fill="#f8e7b4" if solved else "#fffef9", outline="", tags=tags)
        self.canvas.create_polygon(CENTER_X-12, CENTER_Y-outer-36, CENTER_X+12, CENTER_Y-outer-36,
                                   CENTER_X, CENTER_Y-outer-24, fill=ACCENT, outline="", tags=tags)
        self.word_text(CENTER_X+18, CENTER_Y-outer-41, "Ausgang", size=10, color=MUTED)
        width = 360/slots
        for slot in range(1, slots):
            # Rim marks count the steps between a gap and the exit.
            angle = radians(90 - slot*width)
            x, y = CENTER_X + (outer+13)*cos(angle), CENTER_Y - (outer+13)*sin(angle)
            self.canvas.create_oval(x-2.5, y-2.5, x+2.5, y+2.5, fill="#9db5a6", outline="", tags=tags)
        for ring in range(rings):
            radius = self.ring_radius(ring)
            box = (CENTER_X-radius, CENTER_Y-radius, CENTER_X+radius, CENTER_Y+radius)
            gap = 90 - board[ring]*width
            half = width*.34
            color = RING_COLORS[ring]
            self.canvas.create_arc(*box, start=gap+half, extent=360-2*half, style="arc", outline=color,
                                   width=14, tags=(*tags, f"ring:{ring}"))
            label_angle = gap + 180
            lx = CENTER_X + radius*cos(radians(label_angle))
            ly = CENTER_Y - radius*sin(radians(label_angle))
            self.canvas.create_text(lx, ly, text=RING_NAMES[ring], fill="#ffffff", font=("Helvetica", 10, "bold"),
                                    tags=tags)
        core = 24
        self.canvas.create_oval(CENTER_X-core, CENTER_Y-core, CENTER_X+core, CENTER_Y+core,
                                fill="#f0ca6c" if solved else "#e4ede6", outline="#8a6d1f" if solved else "#96b09b",
                                width=2, tags=tags)
        self.canvas.create_text(CENTER_X, CENTER_Y, text="★" if solved else "●", fill="#8a6d1f" if solved else MUTED,
                                font=("Helvetica", 16, "bold"), tags=tags)
        following = None
        if self.showing_solution and self.rings_step < len(self.rings_replay)-1:
            following = self.rings_solution_moves()[self.rings_step]
        for ring in range(rings):
            top = ROWS_TOP + ring*ROW_HEIGHT
            highlight = following is not None and following[0] == ring
            self.canvas.create_rectangle(16, top+3, 396, top+ROW_HEIGHT-3, fill="#f1f5ed",
                                         outline="#17619b" if highlight else "#d2ddd5", width=3 if highlight else 1,
                                         tags=(*tags, f"ring-row:{ring}"))
            self.canvas.create_oval(28, top+15, 46, top+33, fill=RING_COLORS[ring], outline="", tags=tags)
            aligned = "✓" if board[ring] == 0 else ""
            self.word_text(54, top+8, f"Ring {RING_NAMES[ring]} {aligned}".strip(), size=12, bold=True)
            self.word_text(54, top+27, self.ring_links_text(ring), size=10, color=MUTED, width=210)
        bottom = self.ring_rows_bottom()
        self.update_activity_controls()
        self.canvas.itemconfigure("rings-play", state="hidden" if self.showing_solution else "normal")
        self.update_activity_solution_navigation("rings-replay", self.rings_navigation,
                                                 self.rings_step, len(self.rings_replay)-1)
        if solved and not self.showing_solution:
            for button in self.ring_buttons.values():
                button.configure(state="disabled")
        if self.showing_solution:
            text = f"Lösungsweg · {self.rings_step} von {len(self.rings_replay)-1} Drehungen"
            if following:
                text += f" · als Nächstes Ring {RING_NAMES[following[0]]} {'↻' if following[1] > 0 else '↺'}"
            self.word_text(22, bottom+62, text, size=12, color=MUTED)
        else:
            self.word_text(22, bottom+8, "↻ gleiche Richtung · ↺ Gegenrichtung", size=10, color=MUTED)
        self.canvas.configure(scrollregion=(0, 0, 412, bottom+92), cursor="hand2")

    def rings_status(self):
        board = self.activity_state["board"]
        aligned = sum(position == 0 for position in board)
        moves = len(self.activity_state["moves"])
        return (f"{moves} {'Drehung' if moves == 1 else 'Drehungen'} · {aligned} von {len(board)} Lücken am Ausgang "
                f"· kürzester Weg {self.puzzle.view['minimum']}")

    def rings_hint(self):
        view = self.puzzle.view
        board = self.activity_state["board"]
        if not any(board):
            return "Alle Lücken stehen am Ausgang."
        turns = required_turns(board, view["inverse"], view["slots"])
        outward = acyclic(view["rings"], view["links"])
        if outward:
            ring = next(i for i, steps in enumerate(turns) if steps)
        else:
            ring = min((i for i, steps in enumerate(turns) if steps), key=lambda i: (abs(turns[i]), i))
        name, steps = RING_NAMES[ring], turns[ring]
        self.mark_hint_target("ring-row", ring)
        if not self.hint_stage:
            if outward and ring == 0:
                return f"Ring {name} wird nur von seinen eigenen Tasten bewegt. Wie weit steht seine Lücke vom Ausgang entfernt?"
            if outward:
                return f"Die Ringe innerhalb von Ring {name} stehen schon richtig. Welche Tasten bewegen diesen Ring jetzt noch?"
            return (f"Ring {name} muss noch gedreht werden. Die Reihenfolge der Drehungen ist egal – "
                    "entscheidend ist, wie oft jede Taste insgesamt gedreht wird.")
        if outward and ring == 0:
            return f"Ring {name} wird nur von seinen eigenen Tasten bewegt. Drehe ihn {move_text(steps)}."
        if outward:
            return (f"Die inneren Ringe sind ausgerichtet, also soll keine ihrer Tasten mehr gedreht werden. "
                    f"Dann bleibt nur Ring {name} selbst: Drehe ihn {move_text(steps)}.")
        return (f"Jede Lücke muss um ihren Abstand zurück, und jede Taste zählt bei allen Ringen mit, die sie bewegt. "
                f"Daraus folgt eindeutig: Ring {name} braucht insgesamt noch {move_text(steps)}.")
