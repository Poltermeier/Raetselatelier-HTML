"""Letter tiles for Wortgeflecht. Two taps or one drag swap a pair."""
from tkinter import ttk

from .word_games import display_word
from .word_lattice import CELLS, LINES, lattice_feedback, read_words

INK = "#233a32"
PITCH, TILE = 68, 60
STATES = {"exact": ("steht richtig", "correct"), "present": ("gehört an eine andere Stelle", "belongs elsewhere"),
          "absent": ("passt hier nicht", "not in this word")}


def line_name(line):
    index = 2*(line % 3)+1
    return (f"Zeile {index}", f"row {index}") if line < 3 else (f"Spalte {index}", f"column {index}")


class WordLatticeUI:
    def configure_tile_styles(self):
        style = ttk.Style(self.root)
        for name, background, foreground in (("Exact", "#27644c", "white"), ("Present", "#f3d58b", "#3f3000"),
                                              ("Absent", "#fffef9", INK), ("Missing", "#d5dad5", "#4f5b54"),
                                              ("Selected", "#17619b", "white")):
            style.configure(f"Tile{name}.TButton", background=background, foreground=foreground,
                            font=("Helvetica", 16, "bold"), padding=(1, 1))
            style.map(f"Tile{name}.TButton", background=[("disabled", background)], foreground=[("disabled", foreground)])

    def initial_lattice_state(self):
        return {"letters": list(self.puzzle.view["letters"]), "swaps": 0}

    def render_lattice(self):
        self.configure_tile_styles()
        self.lattice_tiles = [
            self.activity_button("", lambda i=i: self.pick_lattice_tile(i), 46+c*PITCH, 76+r*PITCH, TILE, height=TILE,
                                 style="TileAbsent.TButton")
            for i, (r, c) in enumerate(CELLS)]
        self.paint_lattice()

    def lattice_won(self):
        return self.puzzle.check(self.activity_state)[0] == "correct"

    def lattice_left(self):
        return self.puzzle.view["swaps"]-self.activity_state["swaps"]

    def pick_lattice_tile(self, index):
        if self.busy or self.showing_solution or self.lattice_won() or not self.lattice_left():
            return
        first, letters = self.activity_selected, self.activity_state["letters"]
        self.clear_hint()
        if first is None:
            self.activity_selected = index
        else:
            self.activity_selected = None
            if letters[first] != letters[index]:
                letters[first], letters[index] = letters[index], letters[first]
                self.activity_state["swaps"] += 1
                self.on_change()
                return
        self.paint_lattice()

    def paint_lattice(self):
        state, text = self.activity_state, self.discovery_text
        letters = state["letters"]
        won = self.lattice_won()
        marks = ["exact"]*len(CELLS) if won else lattice_feedback(letters, self.puzzle.target)
        left = self.lattice_left()
        self.word_text(16, 12, text("Lösung", "Solution") if self.showing_solution else
                       text(f"Noch {left} von {self.puzzle.view['swaps']} Zügen",
                            f"{left} of {self.puzzle.view['swaps']} swaps left"), size=14, bold=True)
        locked = self.busy or self.showing_solution or won or not left
        for i, button in enumerate(self.lattice_tiles):
            chosen = self.activity_selected == i
            button.configure(text=display_word(letters[i]), state="disabled" if locked else "normal",
                             style="TileSelected.TButton" if chosen else f"Tile{marks[i].capitalize()}.TButton")
            r, c = CELLS[i]
            de, en = ("ausgewählt", "selected") if chosen else STATES[marks[i]]
            mark = display_word(letters[i])
            self.classic_label(button, f"{mark}, Zeile {r+1}, Spalte {c+1}, {de}", f"{mark}, row {r+1}, column {c+1}, {en}")
        self.word_text(16, 384, text("Grün: steht richtig", "Green: in the right place"), size=11, color="#27644c", bold=True)
        self.word_text(16, 404, text("Gelb: gehört an eine andere Stelle im Wort", "Yellow: belongs elsewhere in the word"),
                       size=11, color="#694900")
        self.canvas.configure(scrollregion=(0, 0, 364, 428), cursor="")

    def on_lattice_change(self):
        self.paint_activity()
        if self.lattice_won():
            words = ", ".join(display_word(word) for word in read_words(self.activity_state["letters"]))
            self.show_success(explanation=words)
            return
        self.hide_success(reset=True)
        self.dismiss_error(reset=True)
        if self.lattice_left():
            self.plan_status("Tippe zwei Buchstaben an oder ziehe einen auf den anderen.",
                             "Tap two letters or drag one onto the other.")
        else:
            self.plan_status("Keine Züge mehr. Nimm Züge zurück oder sieh dir die Lösung an.",
                             "No swaps left. Undo some swaps or view the solution.")

    def lattice_hint(self):
        text = self.discovery_text
        if not self.lattice_left():
            return text("Keine Züge mehr. Nimm mindestens einen Zug zurück.", "No swaps left. Undo at least one swap.")
        letters = self.activity_state["letters"]
        line, count, index, basis = self.puzzle.next_letter(letters)
        de, en = line_name(line)
        cells = [self.lattice_box(i) for i in LINES[line]]
        if not self.hint_stage:
            self.outline_assist((cells[0][0], cells[0][1], cells[-1][2], cells[-1][3]), hint=True)
            if count == 1:
                return text(f"Beginne mit dem Wort in {de}. Zu den Farben und Buchstaben passt nur noch ein Wort.",
                            f"Start with the word in {en}. Only one word still fits the colors and letters.")
            return text(f"Beginne mit dem Wort in {de}. Zu den Farben und Buchstaben passen nur {count} Wörter.",
                        f"Start with the word in {en}. Only {count} words fit the colors and letters.")
        self.outline_assist(self.lattice_box(index), hint=True)
        r, c = CELLS[index]
        letter = display_word(self.puzzle.target[index])
        reason = {
            "line": ("Alle passenden Wörter haben dort diesen Buchstaben.", "Every fitting word has this letter there."),
            "crossing": ("Nur damit passen auch die kreuzenden Wörter.", "Only this letter also fits the crossing words."),
            "letters": ("Damit wird das nächste Wort eindeutiger.", "It narrows down the next word."),
        }[basis]
        return text(f"In Zeile {r+1}, Spalte {c+1} gehört {letter}. {reason[0]}",
                    f"Row {r+1}, column {c+1} needs {letter}. {reason[1]}")

    def lattice_box(self, index):
        r, c = CELLS[index]
        x, y, half = 46+c*PITCH, 76+r*PITCH, TILE/2+5
        return x-half, y-half, x+half, y+half
