"""Word-search board, shared by Tk and the browser."""
from tkinter import ttk

from .suchsel import leftovers, neighbors, read
from .word_games import display_word

INK = "#233a32"
COLORS = ("#27644c", "#395c98", "#934371", "#99511c", "#257079", "#63509a")
GOLD = "#92660b"
BOARD = ("activity-board",)


class SuchselUI:
    def suchsel_center(self, i):
        n = self.puzzle.view["size"]
        pitch = 68 if n == 5 else 49
        r, c = divmod(i, n)
        return 182 + (c-(n-1)/2)*pitch, 116 + (r+.5)*pitch

    def render_suchsel(self):
        view = self.puzzle.view
        size = 60 if view["size"] == 5 else 43
        self.suchsel_tiles = []
        style = ttk.Style(self.root)
        for k, color in enumerate((*COLORS, GOLD, INK)):
            name = f"Suchsel{k}.TButton"
            style.configure(name, background=color, foreground="white", font=("Helvetica", 16, "bold"))
            style.map(name, background=[("disabled", color)], foreground=[("disabled", "white")])
        for i, letter in enumerate(view["letters"]):
            x, y = self.suchsel_center(i)
            button = self.activity_button(display_word(letter), lambda i=i: self.suchsel_pick(i),
                                          x, y, size, height=size, style="SnakeLetter.TButton")
            self.suchsel_tiles.append(button)
            r, c = divmod(i, view["size"])
            mark = display_word(letter)
            self.classic_label(button, f"{mark}, Zeile {r+1}, Spalte {c+1}", f"{mark}, row {r+1}, column {c+1}")
        self.suchsel_clear = self.activity_button(self.discovery_text("Auswahl löschen", "Clear selection"),
                                                 self.clear_suchsel, 281, 493, 144, height=41, style="TButton")
        self.paint_suchsel()

    def clear_suchsel(self):
        if not self.plan_locked() and self.activity_state["path"]:
            self.activity_state["path"] = []
            self.on_change()

    def suchsel_pick(self, index):
        if self.plan_locked():
            return
        view = self.puzzle.view
        n = view["size"]
        found, path = self.activity_state["found"], self.activity_state["path"]
        if any(index in word for word in found):
            return
        if index in path:
            del path[path.index(index):]
        elif len(found) == len(view["clues"]):
            if index != leftovers(n, found)[len(path)]:
                return self.plan_status("Lies die freien Felder zeilenweise von links nach rechts.",
                                        "Read the free tiles row by row from left to right.")
            path.append(index)
        elif path and index not in neighbors(n)[path[-1]]:
            return self.plan_status("Wähle ein Nachbarfeld. Diagonal geht auch.",
                                    "Choose an adjacent tile. Diagonals work too.")
        elif path and len(path) >= self.suchsel_limit():
            return self.plan_status("Kein Suchwort ist länger. Kürze die Auswahl.",
                                    "No word is longer. Shorten your selection.")
        else:
            path.append(index)
            if self.puzzle.compatible(found + [path]):
                found.append(path)
                self.activity_state["path"] = []
        self.on_change()

    def suchsel_limit(self):
        view = self.puzzle.view
        initial = view["letters"][self.activity_state["path"][0]]
        return next((len(clue) for clue in view["clues"] if clue[0] == initial), 1)

    def suchsel_continuations(self):
        found, path = self.activity_state["found"], self.activity_state["path"]
        return [route for solution in self.puzzle.compatible(found) for route in solution
                if list(route) not in found and list(route[:len(path)]) == path]

    def on_suchsel_change(self):
        state = self.activity_state
        state["won"] = self.puzzle.check(state)[0] == "correct"
        self.paint_activity()
        if state["won"]:
            self.show_success()
            return
        self.hide_success(reset=True)
        self.dismiss_error(reset=True)
        if len(state["found"]) == len(self.puzzle.view["clues"]):
            self.plan_status("Lösungswort · Tippe die übrigen Felder zeilenweise von links nach rechts an.",
                             "Final word · Tap the remaining tiles row by row, left to right.")
        elif state["path"] and len(state["path"]) == self.suchsel_limit():
            self.plan_status("Dieser Weg passt nicht zum restlichen Gitter. Kürze oder lösche die Auswahl.",
                             "This path does not fit the rest of the grid. Shorten or clear your selection.")
        else:
            self.plan_status("Folge den Buchstaben, auch diagonal. Fertige Wörter werden automatisch markiert.",
                             "Follow adjacent letters, including diagonals. Completed words are marked automatically.")

    def paint_suchsel(self):
        view, state = self.puzzle.view, self.activity_state
        found, path = state["found"], state["path"]
        clues, letters = view["clues"], view["letters"]
        final = len(found) == len(clues)
        locked = self.plan_locked()
        text = self.discovery_text
        heading_size = 13 if max(len(view["theme"]), len(view["english"])) > 21 else 15
        self.word_text(11, 6, text(view["theme"], view["english"]), size=heading_size, bold=True, width=281)
        self.word_text(310, 7, f"{len(found)}/{len(clues)}", size=14, bold=True)
        marked = {letters[p[0]]: p for p in found}
        groups = {}
        cols = len(clues)//2
        for i, clue in enumerate(clues):
            word = marked.get(clue[0])
            color = COLORS[i] if word else INK
            label = display_word(read(letters, word) if word else clue)
            x, y = 10 + (i % cols)*(345//cols), 46 + i//cols*33
            self.canvas.create_rectangle(x, y, x+345//cols-5, y+28, fill=color if word else "#edf3eb",
                                         outline="", tags=BOARD)
            self.centered(x+(345//cols-5)/2, y+14, label, size=11 if len(label) < 9 else 10,
                          color="#ffffff" if word else INK)
            if word:
                groups.update(dict.fromkeys(word, i))
                self.trace_suchsel(word, color)
        groups.update(dict.fromkeys(path, 6 if final else 7))
        if not final:
            self.trace_suchsel(path, INK)
        for i, button in enumerate(self.suchsel_tiles):
            group = groups.get(i)
            style = "SnakeLetter.TButton" if group is None else f"Suchsel{group}.TButton"
            disabled = locked or (group is not None and group < 6)
            button.configure(style=style, state="disabled" if disabled else "normal")
        self.suchsel_clear.configure(state="normal" if path and not locked else "disabled")
        self.word_text(12, 468, text("Lösungswort", "Final word") if final else text("Auswahl", "Selection"),
                       bold=True, size=11, color=GOLD if final else INK)
        draft = display_word(read(letters, path))
        if final:
            draft += "·"*(view["final_length"]-len(path))
        self.word_text(12, 488, draft or "—", size=15, bold=True, width=190)
        self.canvas.configure(scrollregion=(0, 0, 364, 524))

    def trace_suchsel(self, path, color):
        for a, b in zip(path, path[1:]):
            self.canvas.create_line(*self.suchsel_center(a), *self.suchsel_center(b),
                                    width=5, fill=color, tags=BOARD)

    def suchsel_hint(self):
        found, path = self.activity_state["found"], self.activity_state["path"]
        view = self.puzzle.view
        text = self.discovery_text
        if len(found) == len(view["clues"]):
            if not self.hint_stage:
                return text("Suche das erste freie Feld in Leserichtung.", "Find the first free tile in reading order.")
            remaining = leftovers(view["size"], found)[len(path):]
            if not remaining:
                return ""
            tile = remaining[0]
        else:
            options = self.suchsel_continuations()
            if not options:
                if not self.hint_stage:
                    return text("Prüfe, ab welchem Buchstaben der Weg in eine Sackgasse führt.",
                                "Look for the first letter that leads to a dead end.")
                routes = self.puzzle.compatible(found)
                for k in range(len(path)):
                    if not any(list(p[:k+1]) == path[:k+1] for solution in routes for p in solution):
                        return text(f"Gehe bis vor Buchstabe {k+1} zurück.", f"Go back to just before letter {k+1}.")
                return text("Lösche die Auswahl.", "Clear the selection.")
            route = options[0]
            if not self.hint_stage:
                return text(f"Suche ein Wort mit {len(route)} Buchstaben. Der Anfang liegt in Zeile {route[0]//view['size']+1}.",
                            f"Look for a {len(route)}-letter word starting in row {route[0]//view['size']+1}.")
            tile = route[len(path)]
        row, col = divmod(tile, view["size"])
        letter = display_word(view["letters"][tile])
        return text(f"Wähle {letter} in Zeile {row+1}, Spalte {col+1}.",
                    f"Choose {letter} in row {row+1}, column {col+1}.")
