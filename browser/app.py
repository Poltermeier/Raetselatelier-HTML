"""Run the original atelier UI and generators in a browser worker."""
import asyncio
from concurrent.futures import Future
import json
import secrets

from js import atelierSound, atelierSave, atelierPreferences, atelierReducedMotion
import tkinter as tk

from raetselkalender import catalog, gui, settings_ui
from raetselkalender.chess_annotations import ANNOTATED_CHESS_TYPES
from raetselkalender.preferences import normalize_preferences
from raetselkalender.paired_maze import MAZE_TITLES, MOVE_NAMES, WAIT, generate_maze
from raetselkalender.sequence_ui import PADS
from raetselkalender.word_games import display_word
from raetselkalender.placement_puzzles import PIECE_NAMES

# The browser has a bundled UCI engine accessed by the chess adapter.
catalog.stockfish_path = lambda: "browser-stockfish"
gui.load_preferences = lambda path=None: normalize_preferences(json.loads(atelierPreferences()))
settings_ui.save_preferences = lambda values, path=None: atelierSave(json.dumps(normalize_preferences(values)))


class BrowserVictorySound:
    def play(self, volume, *, frequency=None, duration=.19):
        if volume:
            atelierSound(volume, frequency, duration)


gui.VictorySound = BrowserVictorySound


async def generate_in_browser(type_id, seed, difficulty, **options):
    if seed is None:
        seed = secrets.randbits(48)
    if type_id == "random":
        type_id = catalog.random_puzzle_type(seed, difficulty)
    if type_id in MAZE_TITLES:
        return generate_maze(type_id, seed, difficulty, **options)
    if type_id != "schachraetsel":
        return catalog.generate(type_id, seed, difficulty, **options)
    from chess_adapter import browser_chess_puzzle
    puzzle = await browser_chess_puzzle(seed, difficulty)
    puzzle.analysis.update(generation_attempts=1, generation_seed=seed)
    return puzzle


class BrowserExecutor:
    def submit(self, function, *args, **options):
        future = Future()

        async def run():
            try:
                future.set_result(await generate_in_browser(*args, **options))
            except Exception as error:
                future.set_exception(error)
        # Give the browser the disabled controls and progress state before generation.
        tk._root.after(16, lambda: asyncio.ensure_future(run()))
        return future

    def shutdown(self, **options):
        pass


gui.ThreadPoolExecutor = lambda **options: BrowserExecutor()


class BrowserApp(gui.App):
    symbol_faces_in_buttons = True
    animate_hearts_cards = animate_popout_coin = not atelierReducedMotion()

    sudoku_diagonal_color = "#367db859"  # 35% opacity.

    def select_for_browser(self, type_id, clear_seed):
        if self.busy or type_id not in self.puzzle_options and type_id not in self.long_options:
            return
        self.choice.current(self.type_ids.index(type_id) if type_id in self.puzzle_options else 0)
        self.long_choice.current(self.long_ids.index(type_id) if type_id in self.long_options else 0)
        if clear_seed:
            self.seed.delete(0, "end")
        self.selection_changed()
        tk.send("selection-ready", self.root.id, type_id)

    def selection_changed(self, event=None):
        super().selection_changed(event)
        if not self.selected_long_game():
            self.new_button.configure(text="Rätsel starten")

    def set_busy(self, value):
        super().set_busy(value)
        tk.send("generation", self.root.id, value)

    def set_assist_invalid(self, entry, invalid):
        tk.send("invalid", entry.id, invalid)

    def submit_chess_request(self, kind, board, argument):
        from chess_adapter import browser_chess_request

        return asyncio.ensure_future(browser_chess_request(kind, board, argument))

    def confirm_chess_resignation(self, callback):
        tk.confirm(self.root, "Aufgeben", "Möchtest du diese Partie aufgeben?", callback)

    def reset(self):
        if self.puzzle is None or self.busy or self.showing_solution:
            return
        puzzle = self.puzzle
        original_reset = super().reset

        def reset_current():
            if self.puzzle is puzzle:
                original_reset()

        tk.confirm(self.root, "Eingaben zurücksetzen",
                   "Alle eigenen Eingaben und Notizen dieses Rätsels leeren?", reset_current)

    def export(self):
        if self.puzzle is None:
            return
        tk.send("download", f"{self.puzzle.type_id}-{self.puzzle.seed}.json",
                json.dumps(self.puzzle.export(), ensure_ascii=False, indent=2))

    def add_entry(self, key, *args, **options):
        super().add_entry(key, *args, **options)
        coordinates = key.split(",")
        label = (f"Zeile {int(coordinates[0]) + 1}, Spalte {int(coordinates[1]) + 1}"
                 if len(coordinates) == 2 and all(part.isdecimal() for part in coordinates) else f"Rätselfeld {key}")
        if self.puzzle.view['kind'] == 'harakiri':
            ring, position = map(int, coordinates)
            label = f"Ring {ring+1}, Position {position+1}"
        tk.send("label", self.entries[key].id, label)

    def render_word_game(self):
        super().render_word_game()
        tk.send("label", self.word_entry.id, "Wort eingeben")
        for letter, button in self.spelling_buttons.items():
            tk.send("role", button.id, "spelling-letter")
            if letter == self.puzzle.view["required"]:
                tk.send("label", button.id, f"Pflichtbuchstabe {display_word(letter)}")

    def render_deduction(self):
        super().render_deduction()
        if self.puzzle.view["mode"] == "gruppen":
            for button in self.group_buttons.values():
                tk.send("role", button.id, "group-tile")
        else:
            for button in self.case_people.values():
                tk.send("role", button.id, "case-person")
            for label in self.case_coordinates:
                tk.send("role", label.id, "case-coordinate")
            tk.send("role", self.case_heading.id, "case-heading")
            tk.send("role", self.case_clue.id, "case-clue")
            tk.send("role", self.case_prompt.id, "case-prompt")

    def register_diagonal_entry(self, key):
        # Transparent inputs keep the board's diagonal visible through the cell.
        tk.send("role", self.entries[key].id, "diagonal-entry")

    def render_hearts(self):
        super().render_hearts()
        for button in self.hearts_cards:
            tk.send("role", button.id, "hearts-card")

    def render_new_activity(self):
        super().render_new_activity()
        if self.puzzle.view['mode'] == 'friedman':
            tk.send("label", self.friedman_entry.id, "Dein Ausdruck")
            names = ("Plus", "Minus", "Mal", "Geteilt", "Potenz", "Klammer auf", "Klammer zu")
            for button, label in zip(self.friedman_operators, names):
                tk.send("label", button.id, label)
        else:
            for (r, c), button in self.twiddle_buttons.items():
                tk.send("label", button.id, f"Block drehen ab Zeile {r+1}, Spalte {c+1}")

    def render_placement(self):
        super().render_placement()
        if self.puzzle.view['mode'] == 'schachaufstellung':
            for piece, button in self.placement_buttons.items():
                tk.send("label", button.id, PIECE_NAMES[piece])

    def set_sequence_pad(self, button, index, lit):
        pad = PADS[index]
        tk.send("sequence-pad", button.id, f"Feld {index + 1} · {pad.name}",
                pad.color, pad.ink, pad.flash, lit, self.puzzle.view["size"] == 2)

    def set_symbol_face(self, button, icon, card_position, scale, angle):
        tk.send("symbol-face", button.id, *icon, card_position, scale, angle)

    def render_maze_game(self):
        super().render_maze_game()
        for action, button in self.maze_action_buttons.items():
            label = "Warten" if action == WAIT else f"Nach {MOVE_NAMES[action].lower()}"
            tk.send("label", button.id, label)
            if action != WAIT:
                tk.send("maze-direction", button.id, action, len(self.maze_game.boards) == 2)

    def label_lab_control(self, widget, label):
        tk.send("label", widget.id, label)

    def set_chess_control_pressed(self, button, pressed):
        tk.send("pressed", button.id, pressed)

    def fit_board(self):
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        if self.puzzle is None or self.fixed_board_scale is not None or min(width, height) < 100:
            super().fit_board()
            return
        self.fit_job = None
        self.layout_symbol_duel()
        self.layout_maze_game()
        self.layout_power_grid(width)
        einstein = self.puzzle.type_id == "einsteinraetsel"
        if einstein:
            self.layout_einstein(width)
        x1, y1, x2, y2 = self.canvas.logical_region
        width_zoom = (width - 8) / max(1, x2 - x1)
        if self.puzzle.view["kind"] == "picture-nonogram":
            height_zoom = (height - 8) / max(1, y2 - y1)
            zoom = min(1.25, width_zoom, max(.9, height_zoom))
        elif self.puzzle.type_id == "stromnetz" and not self.power_wide:
            zoom = min(1.25, width_zoom)
        elif einstein and self.einstein_wide:
            # Fit the grid and its check button while allowing the full clue list to scroll.
            zoom = max(.9, min(1.35, width_zoom, (height - 8) / (self.lab_bottom + 60)))
        elif self.puzzle.view["kind"] == "logic-lab":
            # Long clue lists use scrolling without shrinking the assignment controls.
            zoom = max(.7, min(1.15, width_zoom))
        else:
            zoom = max(.65, min(1.7, width_zoom, (height - 8) / max(1, y2 - y1)))
        if self.canvas.set_zoom(int(zoom * 100) / 100) and not self.is_click_board():
            self.refresh_note_previews()
        self.fit_hearts_hand()

    def paint_network(self):
        super().paint_network()
        power = self.puzzle.view["mode"] == "stromnetz"
        amounts = self.spatial_progress()
        for key, control in self.spatial_buttons.items():
            tk.send("label", control.id, f"Leitung {key}" if power else f"Verbindung {key}")
            if not power:
                tk.send("pressed", control.id, bool(amounts[key]))

    def record_puzzle_solved(self):
        if not self.showing_solution and not self.busy and not self.statistics_complete:
            self.statistics_complete = True
            tk.send("puzzle-solved", self.main.id, self.statistics_key)

    def show_success(self):
        self.record_puzzle_solved()
        super().show_success()

    def update_maze_status(self, message=""):
        super().update_maze_status(message)
        if not self.maze_frames and self.maze_game.result(self.maze_state) == "won":
            self.record_puzzle_solved()

    def paint_popout(self):
        super().paint_popout()
        if self.popout_game.result == 0:
            self.record_puzzle_solved()

    def paint_board_game(self):
        super().paint_board_game()
        if self.game.result == 0:
            self.record_puzzle_solved()

    def paint_chess_match(self):
        super().paint_chess_match()
        result = self.chess_match.board.outcome()
        if result is not None and result.winner == self.chess_match.player:
            self.record_puzzle_solved()

    def paint_hearts(self):
        super().paint_hearts()
        game = self.hearts_game
        if game.stage == "over" and 0 in game.winners():
            self.record_puzzle_solved()

    def update_symbol_status(self):
        super().update_symbol_status()
        if self.symbol_duel.finished:
            self.record_puzzle_solved()

    def show_hint(self):
        super().show_hint()
        if self.hint_message.cget("text"):
            tk.send("puzzle-assisted", self.main.id, self.statistics_key)

    def toggle_assist_review(self):
        opened = self.assist_review
        super().toggle_assist_review()
        if not opened and self.assist_review:
            tk.send("puzzle-assisted", self.main.id, self.statistics_key)

    def toggle_solution(self):
        super().toggle_solution()
        if self.showing_solution:
            tk.send("puzzle-assisted", self.main.id, self.statistics_key)

    def load_puzzle(self, puzzle):
        seed = secrets.randbits(48) if puzzle.view["kind"] == "chess-match" else puzzle.seed
        level, form = puzzle.difficulty, puzzle.view.get("form")
        if puzzle.type_id == "gemeinsamer-teiler":
            if level == "leicht":
                # These are the same seeded tasks formerly labeled Medium.
                level = "mittel"
            else:
                form = puzzle.view["numbers"]
        self.statistics_key = json.dumps([puzzle.type_id, level, seed, puzzle.view.get("size"), form])
        self.statistics_complete = False
        super().load_puzzle(puzzle)
        tk.send("chess-puzzle", self.canvas.id, puzzle.type_id in ANNOTATED_CHESS_TYPES)
        tk.send("puzzle-ready", self.main.id, puzzle.type_id, puzzle.difficulty,
                puzzle.view["kind"], self.meta.cget("text"), self.rules.cget("text"), self.statistics_key)

    def open_settings(self):
        super().open_settings()
        # Persist on close, including Escape, as in the desktop dialog.
        if self.settings_window:
            tk.send("role", self.settings_window.id, "settings")


def start():
    root = tk.Tk()
    app = BrowserApp(root, difficulty="mittel")
    app.undo_button.configure(text="Rückgängig")
    root.atelier_select = app.select_for_browser
    sidebar = app.choice.master
    roles = {
        root: "app", sidebar.master.master: "shell", app.settings_button.master: "header",
        sidebar.master: "body", sidebar: "sidebar", app.main: "main",
        app.title: "title", app.meta: "metadata", app.rules: "rules",
        app.settings_button: "open-settings",
        app.board_holder: "board-holder", app.canvas: "board", app.status: "status",
        app.nonogram_toolbar: "nonogram-toolbar", app.nonogram_hearts: "nonogram-hearts",
        app.nonogram_lives_label: "nonogram-lives",
        **dict.fromkeys(app.nonogram_heart_labels, "nonogram-heart"),
        app.hint_message: "hint-message", app.review_message: "review-message",
        app.progress: "progress", app.success_panel: "success",
        app.error_panel: "error", app.confetti_canvas: "confetti",
        app.level_label: "setup-difficulty", app.level_frame: "setup-difficulty-options",
        app.level_description: "setup-difficulty-description",
        app.hearts_level_choice: "setup-hearts", app.popout_level_choice: "setup-four",
        app.chess_settings: "setup-chess", app.cat_size_frame: "setup-cats",
        app.pipe_size_frame: "setup-pipes", app.maze_form_frame: "setup-maze",
        app.seed_label: "setup-seed-label", app.seed: "setup-seed", app.new_button: "setup-start",
        app.assist_panel: "assist", app.hint_button: "game-hint", app.review_button: "game-review",
        app.notes_button: "game-notes", app.undo_button: "game-undo",
        app.solution_button: "game-solution", app.reset_button: "game-reset",
        app.export_button: "game-export",
        app.success_random_button: "restart-random", app.success_same_button: "restart-same",
    }
    for widget, role in roles.items():
        tk.send("role", widget.id, role)
    for widget, label in ((app.choice, "Rätseltyp"), (app.seed, "Seed (optional)"), (app.search_entry, "Rätsel suchen"),
                          (app.long_choice, "Längere Denkspiele"), (app.chess_elo_choice, "Stockfish-Elo"),
                          (app.chess_color_choice, "Deine Farbe"),
                          (app.popout_level_choice, "Vier gewinnt – Schwierigkeit"),
                          (app.hearts_level_choice, "Hearts-Schwierigkeit"),
                          (app.cat_size_choice, "Feldgröße Katzensuche"),
                          (app.pipe_size_choice, "Feldgröße Pipes"),
                          (app.maze_form_choice, "Bauform")):
        tk.send("label", widget.id, label)
    tk.flush()
    return app
