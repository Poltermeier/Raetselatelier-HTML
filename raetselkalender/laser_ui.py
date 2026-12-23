"""Board and hints for Laserlabor. Tapping a cell goes through free, ╱ and ╲. The beams follow at once."""
from .assistance_ui import TIP
from .laser_puzzle import MIRRORS, follow, next_step

PAPER, INK, LINE, ACCENT = "#fffef9", "#233a32", "#c3cec4", "#27644c"
CROSS, HINT = "#738174", "#17619b"
BEAMS = "#b23a2c", "#1f669f", "#8a5a00", "#7a3f9d", "#1c7455", "#a8326e", "#4d5fae", "#6b6152"
MARGIN = 48
ORDER = "", "1", "2"


def named(letters, last):
    letters = list(letters)
    return letters[0] if len(letters) == 1 else f"{', '.join(letters[:-1])} {last} {letters[-1]}"


class LaserUI:
    def render_laser(self):
        size = self.puzzle.view["size"]
        step = 66 if size == 4 else 56
        # The two-state boards bring the keyboard cursor and share this geometry.
        self.two_state_geometry = MARGIN, MARGIN, step
        self.two_state_cursor = None
        for key in self.puzzle.solution:
            r, c = map(int, key.split(","))
            x, y = MARGIN+c*step, MARGIN+r*step
            self.canvas.create_rectangle(x, y, x+step, y+step, fill=PAPER, outline=LINE,
                                         tags=("laser-cell", f"laser-cell:{key}"))
            self.register_click_value(key)
        end = MARGIN+size*step
        self.canvas.create_rectangle(MARGIN, MARGIN, end, end, fill="", outline=INK, width=2, tags=("laser-frame",))
        self.canvas.configure(cursor="hand2", scrollregion=(0, 0, end+MARGIN, end+MARGIN))
        self.canvas.bind("<Button-1>", self.click_laser)
        for sequence, direction in (("<Left>", (0, -1)), ("<Right>", (0, 1)), ("<Up>", (-1, 0)), ("<Down>", (1, 0))):
            self.canvas.bind(sequence, lambda event, step=direction: self.move_two_state(*step))
        for sequence, value in (("<KeyPress-space>", None), ("<Return>", None), ("<KeyPress-slash>", "1"),
                                ("<KeyPress-backslash>", "2"), ("<KeyPress-1>", "1"), ("<KeyPress-2>", "2"),
                                ("<BackSpace>", ""), ("<Delete>", "")):
            self.canvas.bind(sequence, lambda event, value=value: self.type_laser(value))

    def click_laser(self, event):
        left, top, step = self.two_state_geometry
        r = int((self.canvas.canvasy(event.y)-top)//step)
        c = int((self.canvas.canvasx(event.x)-left)//step)
        self.two_state_cursor = None
        self.change_laser(f"{r},{c}")

    def type_laser(self, value):
        if self.busy or self.showing_solution:
            return "break"
        if self.two_state_cursor is None:
            return self.move_two_state(0, 0)
        self.change_laser(self.two_state_cursor, value)
        return "break"

    def change_laser(self, key, value=None):
        """Take the next state of a cell, or set one from the keyboard. Notes cross out free cells."""
        if self.busy or self.showing_solution or key not in self.vars:
            return
        if self.note_mode:
            if not self.vars[key].get():
                self.note_vars[key].set("" if self.note_vars[key].get() or value == "" else "x")
            return
        if value is None:
            value = ORDER[(ORDER.index(self.vars[key].get())+1) % 3]
        self.updating = True
        self.note_vars[key].set("")
        self.vars[key].set(value)
        self.updating = False
        self.on_change()

    def laser_mirrors(self):
        return {key: int(var.get()) for key, var in self.vars.items() if var.get() in ("1", "2")}

    def laser_place(self, end, depth=0):
        """Point outside the border place. `depth` moves it towards the lab."""
        left, top, step = self.two_state_geometry
        far = left+self.puzzle.view["size"]*step
        side, i = end
        middle = left+(i+.5)*step
        return {"left": (left-26+depth, middle), "right": (far+26-depth, middle),
                "top": (middle, top-26+depth), "bottom": (middle, far+26-depth)}[side]

    def laser_centre(self, key):
        left, top, step = self.two_state_geometry
        r, c = map(int, key.split(","))
        return left+(c+.5)*step, top+(r+.5)*step

    def paint_laser(self):
        self.canvas.delete("laser-mark")
        view, mirrors = self.puzzle.view, self.laser_mirrors()
        step = self.two_state_geometry[2]
        drawn = set()
        for i, (letter, start, goal) in enumerate(view["beams"]):
            color = BEAMS[i % len(BEAMS)]
            path, end = follow(view["size"], mirrors, start)
            arrived = end == goal
            points = [self.laser_place(start, 12), *map(self.laser_centre, path), self.laser_place(end, 12 if arrived else 20)]
            # A beam that runs into another sender lies on top of that beam.
            dash = (7, 6) if frozenset((start, end)) in drawn else ()
            drawn.add(frozenset((start, end)))
            self.canvas.create_line(*(value for point in points for value in point), fill=color, width=4, dash=dash,
                                    tags=("laser-mark", "laser-beam", f"laser-beam:{letter}"))
            if not arrived:
                x, y = points[-1]
                self.canvas.create_oval(x-4, y-4, x+4, y+4, fill=color, outline=color, tags=("laser-mark", "laser-lost"))
            for place, sender in ((start, True), (goal, False)):
                x, y = self.laser_place(place)
                full = sender or arrived
                self.canvas.create_oval(x-13, y-13, x+13, y+13, fill=color if full else PAPER, outline=color, width=3,
                                        tags=("laser-mark", f"laser-{'sender' if sender else 'receiver'}:{letter}"))
                self.canvas.create_text(x, y, text=letter, fill="#ffffff" if full else color,
                                        font=("Helvetica", 14, "bold"), tags=("laser-mark",))
        half = step*.33
        for key, var in self.vars.items():
            x, y = self.laser_centre(key)
            if var.get() in ("1", "2"):
                lean = 1 if var.get() == "1" else -1
                self.canvas.create_line(x-half, y+half*lean, x+half, y-half*lean, fill=INK, width=7, capstyle="round",
                                        tags=("laser-mark", "laser-mirror", f"laser-mirror:{key}"))
            elif self.note_vars[key].get() and not self.showing_solution:
                x, y = x+step/2-11, y-step/2+11
                for lean in (-1, 1):
                    self.canvas.create_line(x-5, y-5*lean, x+5, y+5*lean, fill=CROSS, width=2,
                                            tags=("laser-mark", f"laser-cross:{key}"))
        self.draw_two_state_cursor()

    def lost_beams(self):
        view, mirrors = self.puzzle.view, self.laser_mirrors()
        return [letter for letter, start, goal in view["beams"] if follow(view["size"], mirrors, start)[1] != goal]

    def on_laser_change(self):
        self.paint_laser()
        text = self.discovery_text
        if self.note_mode:
            self.hide_success()
            self.dismiss_error()
            self.note_status()
            return
        placed, count, lost = len(self.laser_mirrors()), self.puzzle.view["count"], self.lost_beams()
        if placed == count and not lost:
            self.show_success()
            return
        self.hide_success(reset=True)
        self.dismiss_error(reset=True)
        total = len(self.puzzle.view["beams"])
        if placed < count:
            state = text(f"{placed} von {count} Spiegeln gesetzt · {total-len(lost)} von {total} Strahlen am Ziel.",
                         f"{placed} of {count} mirrors placed · {total-len(lost)} of {total} beams on target.")
        elif placed > count:
            state = text(f"{placed} Spiegel sind zu viele, erlaubt sind genau {count}.",
                         f"{placed} mirrors are too many. Use exactly {count}.")
        else:
            state = text(f"Alle Spiegel stehen, aber {named(lost, 'und')} {'kommt' if len(lost) == 1 else 'kommen'} nicht am Ziel an.",
                         f"All mirrors are placed, but {named(lost, 'and')} {'misses its' if len(lost) == 1 else 'miss their'} target.")
        self.status.configure(text=state, foreground=INK)

    def laser_note_status(self):
        return self.discovery_text("Notizen aktiv · Klicke freie Felder an, um sie als leer durchzustreichen.",
                                   "Notes on · Click empty cells to cross them out as free.")

    def laser_known(self):
        """Mirrors of the player and correctly crossed out cells as masks."""
        known = [0, 0, 0]
        mirrors = self.laser_mirrors()
        for i, (key, value) in enumerate(self.puzzle.solution.items()):
            if mirrors.get(key) == value or not value and self.note_vars[key].get():
                known[value] |= 1 << i
        return known

    def mark_laser_free(self, keys):
        for key in keys:
            x, y = self.laser_centre(key)
            for lean in (-1, 1):
                self.canvas.create_line(x-9, y-9*lean, x+9, y+9*lean, fill=HINT, width=2, tags=(TIP, "laser-free"))

    def laser_hint(self):
        text, view = self.discovery_text, self.puzzle.view
        size, count = view["size"], view["count"]
        beams = [(start, goal) for _, start, goal in view["beams"]]
        known = self.laser_known()
        if (known[1] | known[2]).bit_count() == count:
            return text("Alle Spiegel stehen richtig.", "All mirrors are in place.")
        step = next_step(size, count, beams, known, view["need"])
        if step is None:
            return ""
        letters = [view["beams"][i][0] for i in step.beams]
        if not self.hint_stage:
            for letter in letters:
                self.mark_hint_target("laser-sender", letter)
                self.mark_hint_target("laser-receiver", letter)
            if len(letters) == 1:
                return text(f"Verfolge den Strahl {letters[0]}. Welche Wege vom Sender zum Empfänger kommen mit höchstens {count} Spiegeln aus?",
                            f"Follow beam {letters[0]}. Which ways from the sender to the receiver need no more than {count} mirrors?")
            return text(f"Vergleiche die Strahlen {named(letters, 'und')}. Welcher Spiegel hilft allen, ohne einen anderen zu stören?",
                        f"Compare the beams {named(letters, 'and')}. Which mirror suits all of them without disturbing another?")
        cells = list(self.puzzle.solution)
        value = 1 if step.mirrors[0] else 2
        index = (step.mirrors[value-1] & -step.mirrors[value-1]).bit_length()-1
        self.mark_hint_target("laser-cell", cells[index])
        r, c = divmod(index, size)
        de, en = f"In Zeile {r+1}, Spalte {c+1} steht {MIRRORS[value]}.", f"Row {r+1}, column {c+1} holds {MIRRORS[value]}."
        if step.because:
            marks, sources = 0, set()
            for mask, others in step.because:
                marks |= mask
                sources.update(others)
            self.mark_laser_free([cells[i] for i in range(len(cells)) if marks >> i & 1])
            sources = [view["beams"][i][0] for i in sorted(sources)]
            de += f" Die blau durchgestrichenen Felder bleiben wegen {named(sources, 'und')} frei."
            en += f" The cells crossed out in blue stay free because of {named(sources, 'and')}."
        if len(letters) == 1:
            de += (f" Damit bleibt für {letters[0]} nur ein Weg." if step.fits == 1 else
                   f" Für {letters[0]} sind noch {step.fits} Wege möglich, und alle nutzen diesen Spiegel.")
            en += (f" That leaves only one way for {letters[0]}." if step.fits == 1 else
                   f" {letters[0]} still has {step.fits} possible ways, and all of them use this mirror.")
        else:
            de += (f" Die Wege von {named(letters, 'und')} passen nur auf eine Art zusammen." if step.fits == 1 else
                   f" Die Wege von {named(letters, 'und')} passen auf {step.fits} Arten zusammen, und alle nutzen diesen Spiegel.")
            en += (f" The ways of {named(letters, 'and')} fit together in only one combination." if step.fits == 1 else
                   f" The ways of {named(letters, 'and')} fit together in {step.fits} combinations, and all of them use this mirror.")
        return text(de, en)
