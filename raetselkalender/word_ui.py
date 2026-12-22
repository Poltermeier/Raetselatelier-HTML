"""Interactive panels for the German word puzzles."""
import math
import tkinter as tk

from .board_canvas import BoardEntry
from .long_word_ui import LongWordsUI
from .word_games import ALPHABET, LONG_WORD_MODES, display_word, normalize_word, word_feedback

KEYBOARD = ("qwertzuiopü", "asdfghjklöä", "yxcvbnmß")
KEY_PITCH = 33
INK, ACCENT, PAPER = "#233a32", "#27644c", "#fffef9"
MUTED, LINE = "#63736a", "#c5d0c7"
WORD_WIDTH = 460
CIRCLE_INPUT_Y = 390
MARKS = {
    "exact": ("✓", "#d9eee0", "#27644c"),
    "present": ("↔", "#f6e8c7", "#694900"),
    "absent": ("–", "#eef0eb", "#536159"),
}
TRAIL_COLORS = {"exact": ("#27644c", "white"), "present": ("#f3d58b", "#3f3000"), "absent": ("#d5dad5", "#4f5b54")}
TRAIL_KEYS = {None: "TileAbsent.TButton", "exact": "TileExact.TButton", "present": "TilePresent.TButton",
              "absent": "TileMissing.TButton"}
TRAIL_NAMES = {None: ("", ""), "exact": (", richtig platziert", ", in the right place"),
               "present": (", an anderer Stelle", ", in another place"), "absent": (", fehlt", ", missing")}
RANK = {"absent": 0, "present": 1, "exact": 2}


class WordGamesUI(LongWordsUI):
    def render_word_game(self):
        mode = self.puzzle.view["mode"]
        if mode == "wortspur":
            self.render_word_trail()
            return
        y = CIRCLE_INPUT_Y
        if mode == "schlaengelwort":
            y = 342
        elif mode == "woerter-im-wort":
            y = self.words_in_word_input_y()
        self.create_word_entry(138, y, 222)
        self.activity_button("Wort prüfen", self.submit_word, 348, y, 150, tags=("word-game-controls",))
        self.activity_button("Auswahl leeren", self.clear_word_draft, 230, y + 49, 164, tags=("word-game-controls",))
        if mode == "wortring":
            self.canvas.bind("<Button-1>", self.click_word_ring)
        elif mode == "buchstabenwerkstatt":
            self.create_spelling_letters()
        elif mode == "schlaengelwort":
            self.render_snake_letters()
        elif mode == "woerter-im-wort":
            self.render_interval_notes()
        self.paint_activity()

    def create_word_entry(self, x, y, width):
        self.spelling_buttons = {}
        self.snake_buttons = []
        self.word_variable = tk.StringVar()
        self.word_entry = BoardEntry(self.canvas, textvariable=self.word_variable, font=("Helvetica", 17),
                                     bg=PAPER, fg=INK, justify="left", highlightthickness=1,
                                     highlightbackground=LINE)
        validator = self.root.register(lambda value: len(value) <= 24 and
                                       all(letter in ALPHABET for letter in normalize_word(value)))
        self.word_entry.configure(validate="key", validatecommand=(validator, "%P"))
        self.word_variable.trace_add("write", self.edit_word_draft)
        self.word_entry.bind("<Return>", self.submit_word)
        self.extra_widgets.append(self.word_entry)
        self.activity_controls.append(self.word_entry)
        self.canvas.create_window(x, y, window=self.word_entry, width=width, height=42,
                                  tags=("word-game-controls",))

    def render_word_trail(self):
        """The guesses fill a grid. The letter keys below show what is known so far."""
        self.configure_tile_styles()
        view = self.puzzle.view
        self.trail_pitch = 42 if view["length"] == 5 else 40
        bottom = 40 + view["attempts"]*self.trail_pitch
        self.create_word_entry(110, bottom + 28, 188)
        self.activity_button("Wort prüfen", self.submit_word, 284, bottom + 28, 144, tags=("word-game-controls",))
        self.trail_keys = {}
        for r, letters in enumerate(KEYBOARD):
            left = 182 - len(letters)*KEY_PITCH/2 - (KEY_PITCH if r == 2 else 0)
            for c, letter in enumerate(letters):
                self.trail_keys[letter] = self.activity_button(
                    display_word(letter), lambda value=letter: self.type_trail_letter(value),
                    left + (c+.5)*KEY_PITCH, bottom + 78 + r*44, 31, height=40, style="TileAbsent.TButton",
                    tags=("word-game-controls",))
            if r == 2:
                self.trail_delete = self.activity_button("⌫", self.delete_trail_letter,
                                                         left + (len(letters)+1)*KEY_PITCH, bottom + 78 + r*44, 63,
                                                         height=40, style="TButton", tags=("word-game-controls",))
        self.trail_height = bottom + 78 + 2*44 + 28
        self.paint_activity()

    def type_trail_letter(self, letter):
        word = normalize_word(self.word_variable.get())
        if not (self.busy or self.showing_solution or self.word_game_finished()) and len(word) < self.puzzle.view["length"]:
            self.word_variable.set(display_word(word + letter))

    def delete_trail_letter(self):
        if not (self.busy or self.showing_solution or self.word_game_finished()):
            self.word_variable.set(self.word_variable.get()[:-1])

    def create_spelling_letters(self):
        view = self.puzzle.view
        required = view["required"]
        center_x, center_y, radius = 230, 197, 105
        positions = [(required, center_x, center_y)]
        for index, letter in enumerate(letter for letter in view["letters"] if letter != required):
            angle = math.tau * (index + .5) / 8 - math.pi / 2
            positions.append((letter, center_x + radius * math.cos(angle), center_y + radius * math.sin(angle)))
        for letter, x, y in positions:
            style = "Accent.TButton" if letter == required else "TButton"
            self.spelling_buttons[letter] = self.activity_button(
                display_word(letter), lambda value=letter: self.add_spelling_letter(value),
                x, y, 76, height=76, style=style, tags=("spelling-letter",))

    def update_spelling_letters(self, disabled=False):
        used = normalize_word(self.word_variable.get())
        for letter, button in self.spelling_buttons.items():
            button.configure(state="disabled" if disabled or letter in used else "normal")

    def add_spelling_letter(self, letter):
        if self.busy or self.showing_solution or self.word_game_finished():
            return
        word = normalize_word(self.word_variable.get())
        if letter not in word and len(word) < len(self.spelling_buttons):
            self.word_variable.set(display_word(word + letter))

    def word_game_finished(self):
        words = self.activity_state["words"]
        return self.puzzle.is_solved(words) or len(words) >= self.puzzle.view.get("attempts", math.inf)

    def edit_word_draft(self, *_):
        if self.updating or self.busy or self.showing_solution:
            return
        self.clear_hint()
        self.activity_state["draft"] = self.word_variable.get()
        had_path = bool(self.activity_state["path"])
        self.activity_state["path"] = []
        if self.puzzle.type_id in LONG_WORD_MODES:
            self.paint_activity()
            self.record_history()
        elif had_path or self.puzzle.type_id == "wortspur":
            self.paint_activity()
        if self.spelling_buttons:
            self.update_spelling_letters(self.word_game_finished())
        self.refresh_assist_review()

    def clear_word_draft(self):
        if self.busy or self.showing_solution or self.word_game_finished():
            return
        self.activity_state.update(draft="", path=[])
        self.clear_hint()
        if self.puzzle.type_id in LONG_WORD_MODES:
            self.on_change()
        else:
            self.paint_activity()
            self.refresh_assist_review()

    def submit_word(self, event=None):
        if self.busy or self.showing_solution or self.word_game_finished():
            return "break"
        word = normalize_word(self.word_variable.get())
        state = self.activity_state
        message = self.puzzle.word_error(word)
        if word in state["words"]:
            message = "Dieses Wort hast du schon eingetragen."
        if message:
            self.status.configure(text=message, foreground="#94412d")
        else:
            state["words"].append(word)
            if self.puzzle.type_id == "schlaengelwort":
                state["path"] = list(self.puzzle.snake_path(word, state["path"]))
            else:
                state["path"] = []
            state["draft"] = ""
            self.on_change()
        return "break"

    def on_word_game_change(self):
        self.paint_activity()
        puzzle = self.puzzle
        words = self.activity_state["words"]
        if puzzle.is_solved(words):
            self.show_success()
            return
        self.hide_success(reset=True)
        self.dismiss_error(reset=True)
        if self.word_game_finished():
            text = "Die Versuche sind aufgebraucht. Du kannst die Lösung ansehen oder einen Versuch zurücknehmen."
        elif puzzle.view["mode"] == "wortspur" and words:
            marks = word_feedback(words[-1], puzzle.answer_words[0])
            text = f"Letzter Versuch: {marks.count('exact')} richtig platziert, {marks.count('present')} an anderer Stelle."
        elif puzzle.view["mode"] == "buchstabenwerkstatt":
            text = f'{len(words)} von {puzzle.view["goal"]} Wörtern gefunden.'
        else:
            text = "Wort eingeben und prüfen."
        self.status.configure(text=text, foreground=INK)

    def paint_word_game(self):
        state = self.activity_state
        if self.word_variable.get() != state["draft"]:
            previous = self.updating
            self.updating = True
            try:
                self.word_variable.set(state["draft"])
            finally:
                self.updating = previous
        self.canvas.itemconfigure("word-game-controls", state="hidden" if self.showing_solution else "normal")
        mode = self.puzzle.view["mode"]
        if mode == "wortspur":
            height = self.paint_word_trail()
        elif mode == "buchstabenwerkstatt":
            height = self.paint_letter_workshop()
        elif mode == "schlaengelwort":
            height = self.paint_snake_word()
        elif mode == "woerter-im-wort":
            height = self.paint_words_in_word()
        else:
            height = self.paint_word_ring()
        self.canvas.configure(scrollregion=(0, 0, 364 if mode == "wortspur" else WORD_WIDTH, height),
                              cursor="hand2" if mode == "wortring" and not self.showing_solution else "")

    def word_text(self, x, y, text, *, size=12, color=INK, bold=False, width=0, tags=()):
        font = ("Helvetica", size, "bold") if bold else ("Helvetica", size)
        self.canvas.create_text(x, y, text=text, fill=color, font=font, width=width,
                                anchor="nw", justify="left", tags=("activity-board", *tags))

    def paint_word_trail(self):
        view = self.puzzle.view
        length, attempts, pitch = view["length"], view["attempts"], self.trail_pitch
        target = self.puzzle.answer_words[0]
        words = [target] if self.showing_solution else self.activity_state["words"]
        draft = "" if self.showing_solution else normalize_word(self.word_variable.get())
        self.word_text(16, 9, "Lösung" if self.showing_solution else
                       f'{length} Buchstaben · {len(words)} von {attempts} Versuchen', size=13, bold=True)
        left, best = 182 - length*pitch/2, {}
        for row in range(attempts):
            word = words[row] if row < len(words) else draft[:length] if row == len(words) else ""
            ratings = word_feedback(word, target) if row < len(words) else ()
            for i in range(length):
                x, y = left + i*pitch + 2, 36 + row*pitch
                size = pitch - 4
                rating = ratings[i] if ratings else None
                fill, color = TRAIL_COLORS.get(rating, (PAPER, INK))
                self.canvas.create_rectangle(x, y, x + size, y + size, fill=fill, width=1.5,
                                             outline=ACCENT if row == len(words) and i < len(word) else LINE,
                                             tags=("activity-board", f"word-feedback:{rating}" if rating else "word-empty"))
                if i < len(word):
                    self.canvas.create_text(x + size/2, y + size/2, text=display_word(word[i]), fill=color,
                                            font=("Helvetica", 15, "bold"), tags=("activity-board",))
                    if rating:
                        # A symbol repeats the color for players who cannot tell the colors apart.
                        self.canvas.create_text(x + size - 7, y + 8, text=MARKS[rating][0], fill=color,
                                                font=("Helvetica", 7, "bold"), tags=("activity-board",))
                        if RANK[rating] > RANK.get(best.get(word[i]), -1):
                            best[word[i]] = rating
        for letter, button in self.trail_keys.items():
            rating = best.get(letter)
            button.configure(style=TRAIL_KEYS[rating])
            de, en = TRAIL_NAMES[rating]
            mark = display_word(letter)
            self.classic_label(button, mark + de, mark + en)
        return self.trail_height

    def paint_letter_workshop(self):
        view = self.puzzle.view
        found = self.activity_state["words"]
        self.word_text(26, 24, f'Pflichtbuchstabe: {display_word(view["required"])}', size=14, bold=True)
        words = self.puzzle.answer_words if self.showing_solution else reversed(found)
        heading = "Mögliche Wörter" if self.showing_solution else f'{len(found)} von {view["goal"]} Wörtern gefunden'
        heading_y = 368 if self.showing_solution else 481
        self.word_text(26, heading_y, heading, size=13, bold=True)
        start = heading_y + 40
        words = tuple(words)
        for i, word in enumerate(words):
            self.word_text(26 + (i % 2) * 210, start + (i // 2) * 27, display_word(word))
        return start + ((len(words) + 1) // 2) * 27 + 20

    def paint_word_ring(self):
        puzzle = self.puzzle
        view = puzzle.view
        letters = view["letters"]
        count = len(letters)
        center_x, center_y, radius = 230, 211, 127
        self.ring_letter_radius = min(23, radius * math.sin(math.pi / count) - 3)
        letter_radius = self.ring_letter_radius
        state = self.activity_state
        self.word_text(26, 20, f'Thema: {view["theme"]}', size=14, bold=True, width=410)
        self.canvas.create_oval(center_x - radius, center_y - radius, center_x + radius, center_y + radius,
                                outline=LINE, width=2, tags=("activity-board",))
        direction = puzzle.ring_direction
        path = [(puzzle.ring_start + direction*i) % count for i in range(count)] if self.showing_solution else state["path"]
        self.ring_centers = []
        for i, letter in enumerate(letters):
            angle = 2 * math.pi * i / count - math.pi / 2
            x, y = center_x + radius * math.cos(angle), center_y + radius * math.sin(angle)
            picked = i in path
            self.ring_centers.append((x, y))
            self.canvas.create_oval(x - letter_radius, y - letter_radius, x + letter_radius, y + letter_radius,
                                   fill="#d9eee0" if picked else PAPER,
                                   outline=ACCENT if picked else LINE, width=2, tags=("activity-board", f"ring-letter:{i}"))
            self.canvas.create_text(x, y, text=display_word(letter), fill=INK,
                                    font=("Helvetica", 17, "bold"), tags=("activity-board",))
            if picked:
                badge_x = center_x + (radius - 34) * math.cos(angle)
                badge_y = center_y + (radius - 34) * math.sin(angle)
                self.canvas.create_text(badge_x, badge_y, text=str(path.index(i) + 1), fill=ACCENT,
                                        font=("Helvetica", 9, "bold"), tags=("activity-board",))
        if self.showing_solution:
            word = display_word(puzzle.answer_words[0])
            sense = "im Uhrzeigersinn" if direction == 1 else "gegen den Uhrzeigersinn"
            self.word_text(26, 373, word, size=20, color=ACCENT, bold=True)
            self.word_text(26, 414, f'Bei Feld 1 beginnen und {sense} lesen.', width=408)
        return 480

    def click_word_ring(self, event):
        if self.busy or self.showing_solution or self.word_game_finished():
            return
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        index = next((i for i, (a, b) in enumerate(self.ring_centers)
                      if math.hypot(x-a, y-b) <= self.ring_letter_radius), None)
        if index is None:
            return
        state = self.activity_state
        letters = self.puzzle.view["letters"]
        count = len(letters)
        path = state["path"]
        if path and index == path[-1]:
            path.pop()
        elif index in path:
            return
        else:
            if path:
                step = (index - path[-1]) % count
                allowed = (1, count - 1) if len(path) == 1 else ((path[1] - path[0]) % count,)
                if step not in allowed:
                    self.status.configure(text="Wähle das nächste Feld in derselben Leserichtung.", foreground="#94412d")
                    return
            path.append(index)
        state["draft"] = display_word("".join(letters[i] for i in path))
        self.status.configure(text="Wort prüfen oder den Ring weiterlesen.", foreground=INK)
        self.paint_activity()
