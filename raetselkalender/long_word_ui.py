"""Path and interval boards for the two long-word puzzles."""
from collections import Counter
from itertools import combinations
import tkinter as tk

from .board_canvas import BoardEntry
from .long_word_puzzles import neighbors_of, signature
from .word_games import ALPHABET, display_word, normalize_word


class LongWordsUI:
    def snake_cell(self, index):
        view = self.puzzle.view
        return view["cells"][index] if "cells" in view else divmod(index, view["cols"])

    def snake_centers(self):
        view = self.puzzle.view
        return [(230 + (col - (view["cols"] - 1) / 2) * 74, 79 + row * 65)
                for row, col in map(self.snake_cell, range(len(view["letters"])))]

    def render_snake_letters(self):
        for index, ((x, y), letter) in enumerate(zip(self.snake_centers(), self.puzzle.view["letters"], strict=True)):
            button = self.activity_button(display_word(letter), lambda i=index: self.pick_snake_letter(i),
                                          x, y, 48, height=44, style="SnakeLetter.TButton", tags=("snake-letter",))
            self.snake_buttons.append(button)
            self.label_snake_letter(button, index, letter)

    def label_snake_letter(self, button, index, letter):
        pass

    def set_snake_letter_selected(self, button, selected):
        button.configure(style="SnakeSelected.TButton" if selected else "SnakeLetter.TButton")

    def pick_snake_letter(self, index):
        if self.busy or self.showing_solution or self.word_game_finished():
            return
        state = self.activity_state
        view = self.puzzle.view
        path = state["path"]
        if path and path[-1] == index:
            path.pop()
        elif index in path:
            self.status.configure(text=self.discovery_text("Dieses Feld liegt schon auf deinem Weg.", "That tile is already on your path."))
            return
        elif len(path) >= view["length"]:
            self.status.configure(text=self.discovery_text("Prüfe das Wort oder nimm einen Schritt zurück.",
                                                           "Check your word or undo a step."))
            return
        elif path and index not in neighbors_of(len(view["letters"]), view["edges"])[path[-1]]:
            self.status.configure(text=self.discovery_text("Wähle ein Feld, das durch eine Linie verbunden ist.",
                                                           "Choose a tile joined by a line."))
            return
        else:
            path.append(index)
        state["draft"] = display_word("".join(view["letters"][cell] for cell in path))
        self.on_change()

    def paint_snake_word(self):
        view = self.puzzle.view
        state = self.activity_state
        length = view["length"]
        self.word_text(20, 15, f'Thema: {view["theme"]}', size=14, bold=True, width=420)
        path = self.puzzle.solution["path"] if self.showing_solution else state["path"]
        centers = self.snake_centers()
        for a, b in view["edges"]:
            self.canvas.create_line(*centers[a], *centers[b], fill="#b0bfb4", width=2, tags=("activity-board",))
        for a, b in zip(path, path[1:]):
            self.canvas.create_line(*centers[a], *centers[b], fill="#27644c", width=5, tags=("activity-board",))
        for index, button in enumerate(self.snake_buttons):
            # Real buttons remain available in the solution view to display the route.
            self.set_snake_letter_selected(button, index in path)
            if index in path:
                x, y = centers[index]
                self.word_text(x+26, y-18, str(path.index(index)+1), size=9, bold=True, color="#27644c")
        if self.showing_solution:
            self.word_text(20, 323, display_word(self.puzzle.solution["word"]), size=17, bold=True, width=420)
        else:
            count = len(normalize_word(state["draft"]))
            self.word_text(20, 301, self.discovery_text(f"{count} von {length} Buchstaben", f"{count} of {length} letters"), size=11)
        return 432

    def words_in_word_input_y(self):
        return 116 + 46 * len(self.puzzle.view["clues"])

    def interval_cell_layout(self):
        length = self.puzzle.view["length"]
        pitch = min(36, 420 // length)
        return (460 - pitch * length) / 2, pitch

    def render_interval_notes(self):
        self.interval_notes = []
        left, pitch = self.interval_cell_layout()
        validator = self.root.register(lambda value: len(value) <= 4 and
                                       all(letter in ALPHABET for letter in normalize_word(value)))
        for index in range(self.puzzle.view["length"]):
            variable = tk.StringVar()
            entry = BoardEntry(self.canvas, textvariable=variable, bg="#eef3ed", fg="#27644c",
                               font=("Helvetica", 9, "bold"), justify="center", highlightthickness=0)
            entry.configure(validate="key", validatecommand=(validator, "%P"))
            variable.trace_add("write", lambda *_args, i=index: self.edit_interval_note(i))
            self.extra_widgets.append(entry)
            self.activity_controls.append(entry)
            self.interval_notes.append((variable, entry))
            x = left + index * pitch
            self.canvas.create_window(x + (pitch-2)/2, 70, window=entry, width=pitch-4, height=21,
                                      tags=("word-game-controls",))
            self.label_interval_note(entry, index)
        self.canvas.bind("<Button-1>", self.focus_interval_note)

    def label_interval_note(self, entry, index):
        pass

    def focus_interval_note(self, event):
        if self.busy or self.showing_solution:
            return
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        left, pitch = self.interval_cell_layout()
        index = int((x-left)//pitch)
        if 32 <= y <= 82 and 0 <= index < len(self.interval_notes):
            self.interval_notes[index][1].focus_set()
            return "break"

    def edit_interval_note(self, index):
        if self.updating or self.busy or self.showing_solution or self.word_game_finished():
            return
        notes = self.activity_state.setdefault("letter_notes", {})
        value = self.interval_notes[index][0].get().strip()
        if value:
            notes[index] = value
        else:
            notes.pop(index, None)
        self.record_history()

    def sync_interval_notes(self):
        notes = self.activity_state.get("letter_notes", {})
        previous = self.updating
        self.updating = True
        try:
            for index, (variable, _) in enumerate(self.interval_notes):
                value = notes.get(index, "")
                if variable.get() != value:
                    variable.set(value)
        finally:
            self.updating = previous

    def paint_words_in_word(self):
        puzzle = self.puzzle
        view = puzzle.view
        state = self.activity_state
        word = puzzle.solution["word"] if self.showing_solution else state["words"][-1] if state["words"] else state["draft"]
        word = normalize_word(word)
        length = view["length"]
        left, pitch = self.interval_cell_layout()
        self.sync_interval_notes()
        for index in range(length):
            x = left + index * pitch
            bottom = 82 if not self.showing_solution else 65
            self.canvas.create_rectangle(x, 32, x + pitch - 2, bottom, fill="#fffef9", outline="#9dad9f", tags=("activity-board",))
            if index < len(word):
                self.canvas.create_text(x + (pitch - 2) / 2, 49, text=display_word(word[index]), fill="#233a32",
                                        font=("Helvetica", 13, "bold"), tags=("activity-board",))
            self.canvas.create_text(x + (pitch - 2) / 2, 19, text=str(index+1), fill="#52665a",
                                    font=("Helvetica", 9), tags=("activity-board",))
        colors = ("#3a7566", "#52678d", "#8b5a28", "#7d547b")
        for index, (start, end, clue) in enumerate(view["clues"]):
            y = 106 + index * 46
            color = colors[index]
            a, b = left + start * pitch, left + end * pitch - 2
            self.canvas.create_line(a, y - 5, a, y, b, y, b, y - 5, fill=color, width=3, tags=("activity-board",))
            done = len(word) >= end and signature(word[start:end]) == signature(clue)
            mark = "  ✓" if done else ""
            hint = display_word(clue)
            if clue == puzzle.solution["word"][start:end]:
                # Older saved boards may have used the original letter order.
                hint = " ".join(display_word(letter) for letter in signature(clue))
            self.word_text(20, y+7, f"{start+1}–{end}  ·  {hint}{mark}", size=12, bold=True, color=color)
        return self.words_in_word_input_y() + 82

    def snake_hint(self):
        puzzle = self.puzzle
        path = self.activity_state["path"]
        word = puzzle.solution["word"]
        completion = puzzle.snake_path(word, path)
        if completion is None:
            return self.discovery_text("Der gewählte Weg führt zu keinem vollständigen Lösungswort. Nimm einen Buchstaben zurück.",
                                       "The selected path cannot complete the word. Undo a letter.")
        if len(path) == len(word):
            return self.discovery_text("Prüfe jetzt das ausgewählte Wort.", "Check the selected word now.")
        row, col = self.snake_cell(completion[len(path)])
        return self.discovery_text(f"Versuche als Nächstes das Feld in Zeile {row+1}, Spalte {col+1}.",
                                   f"Try the tile in row {row+1}, column {col+1} next.")

    def intervals_hint(self):
        clues = self.puzzle.view["clues"]
        draft = normalize_word(self.activity_state["draft"])
        overlaps = []
        for (a, b, first), (c, d, second) in combinations(clues, 2):
            start, end = max(a, c), min(b, d)
            if start < end:
                shared = Counter(first) & Counter(second)
                matches_draft = len(draft) >= end and not Counter(draft[start:end]) - shared
                overlaps.append((matches_draft, sum(shared.values()), start, end, shared))
        _, _, start, end, shared = min(overlaps, key=lambda value: value[:4])
        letters = ", ".join(display_word(letter) for letter in sorted(shared))
        return self.discovery_text(
            f"In den Feldern {start+1}–{end} können nur gemeinsame Buchstaben stehen: {letters}.",
            f"Tiles {start+1}–{end} can only use letters shared by both clues: {letters}.",
        )
