"""Mouse marks for nonograms; unmarked cells can remain empty at completion."""
from functools import lru_cache

from .generators import runs
from .picture_nonogram import LIVES, line_patterns

INK, PAPER, RED = "#233a32", "#fffef9", "#a62531"
HEART_RED, HEART_GRAY = "#c3243c", "#8c9691"


class NonogramUI:
    def setup_picture_nonogram_toolbar(self):
        from tkinter import ttk

        self.nonogram_toolbar = ttk.Frame(self.main)
        self.nonogram_fill_button = ttk.Button(self.nonogram_toolbar, text="Ausmalen",
                                              command=lambda: self.select_nonogram_mark("1"))
        self.nonogram_cross_button = ttk.Button(self.nonogram_toolbar, text="Kreuz setzen",
                                               command=lambda: self.select_nonogram_mark("0"))
        self.nonogram_hearts = ttk.Frame(self.nonogram_toolbar)
        self.nonogram_heart_labels = tuple(
            ttk.Label(self.nonogram_hearts, text="♥", font=("Helvetica", 20, "bold")) for _ in range(LIVES)
        )
        self.nonogram_lives_label = ttk.Label(self.nonogram_hearts)
        for button in (self.nonogram_fill_button, self.nonogram_cross_button):
            button.pack(side="left", padx=(0, 7))
        self.nonogram_line_button = ttk.Button(self.nonogram_toolbar, text="Linie markieren",
                                              command=self.mark_nonogram_line)
        self.nonogram_line_button.pack(side="left", padx=(0, 7))
        self.nonogram_mode_button = ttk.Button(self.nonogram_toolbar, command=self.toggle_nonogram_lives)
        self.nonogram_mode_button.pack(side="left", padx=(0, 7))
        for heart in self.nonogram_heart_labels:
            heart.pack(side="left")
        self.nonogram_lives_label.pack(side="left", padx=(6, 0))

    def is_nonogram(self):
        return bool(self.puzzle and (self.puzzle.type_id == "nonogramm" or self.puzzle.view["kind"] == "picture-nonogram"))

    def picture_meta(self):
        puzzle, view = self.puzzle, self.puzzle.view
        return (f"{view['cols']} × {view['rows']} Felder · {puzzle.difficulty.capitalize()} · Seed {puzzle.seed} · "
                f"{self.certificate_text()}")

    def reset_nonogram(self):
        # Lost lives cannot be undone, so the history starts again.
        self.reset_nonogram_lives()
        self.init_history()
        self.update_assist_buttons()
        self.clear_entries()
        self.history_state = self.capture_history()
        self.on_change()

    def reset_nonogram_lives(self, *, new_puzzle=False):
        if new_puzzle:
            self.nonogram_life_mode = self.puzzle.view["kind"] == "picture-nonogram"
        self.nonogram_lives = LIVES if self.nonogram_life_mode else None
        self.nonogram_mode_locked = False
        self.nonogram_line = None
        self.nonogram_mark = "1"
        self.nonogram_mistake = None
        self.nonogram_won = False

    def toggle_nonogram_lives(self):
        if self.busy or self.showing_solution or self.nonogram_mode_locked or self.nonogram_won:
            return
        self.nonogram_life_mode = not self.nonogram_life_mode
        self.reset_nonogram_lives()
        self.on_change()
        self.update_assist_buttons()

    def select_nonogram_mark(self, mark):
        self.nonogram_mark = mark
        self.refresh_nonogram_toolbar()

    def refresh_nonogram_toolbar(self):
        if not self.is_nonogram():
            return
        active = not (self.busy or self.showing_solution or self.nonogram_won or self.nonogram_lives == 0)
        state = "normal" if active else "disabled"
        for tool, button in (("1", self.nonogram_fill_button), ("0", self.nonogram_cross_button)):
            style = "DifficultyOn.TButton" if self.nonogram_mark == tool else "TButton"
            button.configure(style=style, state=state)
        self.nonogram_line_button.configure(state=state if self.nonogram_line is not None and not self.note_mode else "disabled")
        self.nonogram_mode_button.configure(text="Fehlermodus: An" if self.nonogram_life_mode else "Fehlermodus: Aus",
                                            state=state if not self.nonogram_mode_locked else "disabled")
        if self.nonogram_lives is None:
            self.nonogram_hearts.pack_forget()
            return
        self.nonogram_hearts.pack(side="left", padx=(2, 0))
        for index, heart in enumerate(self.nonogram_heart_labels):
            active_heart = index < self.nonogram_lives
            heart.configure(text="♥" if active_heart else "♡",
                            foreground=HEART_RED if active_heart else HEART_GRAY)
        label = f"{self.nonogram_lives} von {LIVES} Leben" if self.nonogram_lives else "Verloren · 0 Leben"
        self.nonogram_lives_label.configure(text=label, foreground=RED if self.nonogram_lives < LIVES else INK)

    def cancel_nonogram_clicks(self):
        for job in getattr(self, 'nonogram_click_jobs', {}).values():
            self.root.after_cancel(job)
        self.nonogram_click_jobs = {}

    def nonogram_cell_at(self, event):
        left, top, step, rows, cols = self.nonogram_geometry
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        r, c = int((y-top)//step), int((x-left)//step)
        return f'{r},{c}' if 0 <= r < rows and 0 <= c < cols else None

    def click_nonogram(self, event, *, cross=False):
        if self.showing_solution or self.busy:
            return
        key = self.nonogram_cell_at(event)
        if key is None:
            left, top, step, rows, cols = self.nonogram_geometry
            x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
            row, col = int((y-top)//step), int((x-left)//step)
            selected = ("row", row) if col < 0 and 0 <= row < rows else (
                ("col", col) if row < 0 and 0 <= col < cols else None)
            if selected and not cross:
                self.nonogram_line = None if self.nonogram_line == selected else selected
                self.paint_nonogram()
                self.refresh_nonogram_toolbar()
                return "break"
            return
        self.canvas.focus_set()
        value = "0" if cross else self.nonogram_mark
        self.mark_nonogram(key, value)
        return 'break'

    def nonogram_line_keys(self, axis, index):
        _, _, _, rows, cols = self.nonogram_geometry
        if axis == "row":
            return [f"{index},{col}" for col in range(cols)]
        return [f"{row},{index}" for row in range(rows)]

    def mark_nonogram_line(self):
        if self.nonogram_line is None or self.note_mode:
            return
        keys = self.nonogram_line_keys(*self.nonogram_line)
        self.apply_nonogram_marks([key for key in keys if not self.vars[key].get()], self.nonogram_mark)

    def mark_nonogram(self, key, value):
        self.apply_nonogram_marks([key], value)

    def apply_nonogram_marks(self, keys, value):
        if self.showing_solution or self.busy or self.nonogram_lives == 0 or self.nonogram_won or not keys:
            return
        if self.note_mode:
            key = keys[0]
            if not self.vars[key].get():
                self.note_vars[key].set("" if self.note_vars[key].get() else "x")
            return
        self.nonogram_mode_locked = True
        self.nonogram_mistake = None
        self.updating = True
        for key in keys:
            var = self.vars[key]
            if var.get() == value:
                var.set("")
            elif self.nonogram_lives is not None and int(value) != self.puzzle.solution[key]:
                self.nonogram_lives -= 1
                self.nonogram_mistake = (key, value)
                if self.nonogram_lives == 0:
                    self.close_assistance()
                break
            else:
                self.note_vars[key].set("")
                var.set(value)
        self.updating = False
        self.on_change()

    def draw_nonogram_clues(self, left, top, step, rows, cols, automatic=()):
        self.canvas.delete("nonogram-clues")
        for axis, count in (("row", rows), ("col", cols)):
            for index in range(count):
                hints = self.puzzle.view[f"{axis}_hints"][index]
                values = tuple("0" if key in automatic else self.vars[key].get()
                               for key in self.nonogram_line_keys(axis, index))
                selected = self.nonogram_line == (axis, index)
                done = completed_clues(values, tuple(hints))
                for i, hint in enumerate(hints or [0]):
                    if axis == "row":
                        x, y = left-15-17*(len(hints or [0])-1-i), top+(index+.5)*step
                    else:
                        x, y = left+(index+.5)*step, top-13-15*(len(hints or [0])-1-i)
                    if selected:
                        self.canvas.create_rectangle(x-8, y-7, x+8, y+7, fill="#d5e9f2",
                                                     outline="", tags=("nonogram-clues",))
                    self.canvas.create_text(x, y, text=str(hint), fill="#52665f" if i in done else INK,
                                            font=("Helvetica", 10, "bold"),
                                            tags=("nonogram-clues", f"nonogram-{axis}-clue:{index}"))
                    if i in done:
                        span = 7 if hint > 9 else 5
                        self.canvas.create_line(x-span, y, x+span, y, fill="#52665f", width=1.5,
                                                tags=("nonogram-clues", "nonogram-completed"))
        if self.nonogram_line:
            axis, index = self.nonogram_line
            if axis == "row":
                box = (left+1, top+index*step+1, left+cols*step-1, top+(index+1)*step-1)
            else:
                box = (left+index*step+1, top+1, left+(index+1)*step-1, top+rows*step-1)
            self.canvas.create_rectangle(*box, outline="#30759c", width=2, tags=("nonogram-clues",))

    def paint_nonogram(self):
        values = {k: int(var.get() == '1') for k, var in self.vars.items()}
        clean = self.showing_solution or (self.nonogram_lives != 0 and not self.note_mode
                                          and self.puzzle.check(values)[0] == 'correct')
        self.canvas.delete('nonogram-cross')
        left, top, step, rows, cols = self.nonogram_geometry
        automatic = set()
        if self.puzzle.view["kind"] == "picture-nonogram" and not clean:
            for axis, count in (("row", rows), ("col", cols)):
                for index in range(count):
                    keys = self.nonogram_line_keys(axis, index)
                    if runs(values[key] for key in keys) == self.puzzle.view[f"{axis}_hints"][index]:
                        automatic.update(key for key in keys if not self.vars[key].get())
        mistake = self.nonogram_mistake if not self.showing_solution else None
        for key, var in self.vars.items():
            wrong_fill = mistake == (key, "1")
            wrong_cross = mistake == (key, "0")
            fill = "#f2a8af" if wrong_fill else "#ffe6e7" if wrong_cross else INK if values[key] else PAPER
            tag = f"cell:{key}"
            if self.nonogram_paints.get(key) != fill:
                self.canvas.itemconfigure(tag, fill=fill)
                self.nonogram_paints[key] = fill
            note = not var.get() and self.note_vars[key].get()
            crossed = key in automatic or var.get() == '0'
            if not clean and (wrong_cross or crossed or note):
                r, c = map(int, key.split(','))
                x, y = left + (c+.5)*step, top + (r+.5)*step
                span = min(8, step/4)
                color = RED if wrong_cross else '#63736a' if crossed else '#9a8f70'
                for dy in (-span, span):
                    self.canvas.create_line(x-span, y-dy, x+span, y+dy, fill=color, width=1.5,
                                            tags=('nonogram-cross', f'nonogram-cross:{key}'))
        self.draw_nonogram_clues(left, top, step, rows, cols, automatic)
        self.show_nonogram_result(clean)
        return clean

    def update_nonogram(self):
        self.nonogram_won = self.paint_nonogram()
        self.refresh_nonogram_toolbar()
        if self.nonogram_won:
            self.show_success()
            self.status.configure(text=f"Richtig gelöst! · {self.puzzle.result}", foreground=INK)
            return
        self.hide_success(reset=True)
        self.dismiss_error(reset=True)
        if self.note_mode:
            self.note_status()
            return
        if self.nonogram_lives == 0:
            text = "Verloren · Keine Leben mehr. Setze die Eingaben zurück oder starte ein neues Rätsel."
        elif self.nonogram_mistake:
            action = "Falsches Kreuz" if self.nonogram_mistake[1] == "0" else "Falsch ausgemalt"
            text = f"{action} · Ein Leben verloren."
        else:
            marked = sum(var.get() == "1" for var in self.vars.values())
            required = sum(self.puzzle.solution.values())
            text = f"{marked} von {required} Bildfeldern ausgemalt."
            if self.nonogram_lives is None and (marked >= required or all(var.get() for var in self.vars.values())):
                _, wrong = self.puzzle.check({key: int(var.get() == "1") for key, var in self.vars.items()})
                self.show_error_count(len(wrong))
                return
        self.status.configure(text=text, foreground=RED if self.nonogram_mistake else INK)

    def show_nonogram_result(self, visible):
        self.canvas.itemconfigure("puzzle-result", text=f"Ergebnis: {self.puzzle.result}" if visible else "")


@lru_cache(maxsize=512)
def completed_clues(values, hints):
    if not hints:
        return {0} if values and all(value == "0" for value in values) else set()
    if tuple(runs(value == "1" for value in values)) == hints:
        return set(range(len(hints)))
    if "1" not in values:
        return set()
    compatible = [pattern for pattern in line_patterns(len(values), hints)
                  if all(not value or str(bit) == value for bit, value in zip(pattern, values))]
    if not compatible:
        return set()
    start_lists = [[i for i, bit in enumerate(pattern) if bit and (i == 0 or not pattern[i-1])]
                   for pattern in compatible]
    possible_starts = zip(*start_lists)
    return {i for i, starts in enumerate(possible_starts)
            if min(starts) == max(starts) and all(value == "1" for value in values[starts[0]:starts[0]+hints[i]])}
