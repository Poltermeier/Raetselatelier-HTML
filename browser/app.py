"""Run the original atelier UI and generators in a browser worker."""
import asyncio
from base64 import b64decode, b64encode
import pickle
from collections import Counter
from concurrent.futures import Future
import json
import secrets

from js import atelierGenerate, atelierSound, atelierSave, atelierPreferences, atelierReducedMotion
import tkinter as tk

from raetselkalender import catalog, gui, settings_ui
from raetselkalender.generators import runs
from raetselkalender.history_ui import ASSUMPTION_TYPES
from raetselkalender.checkpoint import complete_options, generator_options, pack_checkpoint, unpack_checkpoint
from raetselkalender.chess_annotations import ANNOTATED_CHESS_TYPES
from raetselkalender.preferences import normalize_preferences
from raetselkalender.paired_maze import MAZE_TITLES, MOVE_NAMES, WAIT, generate_maze
from raetselkalender.sequence_ui import PADS
from raetselkalender.switch_matrix import SWITCH_GLYPHS
from raetselkalender.word_games import display_word
from raetselkalender.placement_puzzles import PIECE_NAMES
from raetselkalender.deduction_ui import CASE_COLORS
from raetselkalender.meta_logic_ui import MOVE_LABELS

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


async def generate_payload(request):
    """Serialize a puzzle from our own, same-version generator worker."""
    args, options = json.loads(request)
    try:
        puzzle = await generate_in_browser(*args, **options)
        return json.dumps({"puzzle": b64encode(pickle.dumps(puzzle)).decode("ascii")})
    except Exception as error:
        return json.dumps({"error": str(error)})


class GenerationCancelled(Exception):
    pass


async def run_generator(*args, **options):
    pending = atelierGenerate(json.dumps([args, options]))
    tk.send("generation-cancellable", tk._root.id)
    tk.flush()
    result = json.loads(await pending)
    if result.get("cancelled"):
        raise GenerationCancelled
    if "error" in result:
        raise ValueError(result["error"])
    return pickle.loads(b64decode(result["puzzle"]))


class BrowserExecutor:
    def submit(self, function, *args, **options):
        future = Future()

        async def run():
            try:
                future.set_result(await run_generator(*args, **options))
            except GenerationCancelled:
                future.cancel()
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

    @staticmethod
    def discovery_text(german, english):
        return f"␞{german}␟{english}" if german or english else ""

    def discovery_pressed(self, button, pressed):
        super().discovery_pressed(button, pressed)
        tk.send("pressed", button.id, pressed)

    def label_repair_control(self, control, row, delta):
        de = "erhöhen" if delta > 0 else "verringern"
        en = "increase" if delta > 0 else "decrease"
        tk.send("label", control.id, self.discovery_text(f"Zeile {row}: Ergebnis um 1 {de}",
                                                       f"Row {row}: {en} result by 1"))

    def label_mutation_control(self, button, command):
        tk.send("label", button.id, self.discovery_text(*MOVE_LABELS[command]))
        if self.puzzle.view.get("meta_version", 1) >= 2:
            tk.send("mutation-direction", button.id, (0, 90, 180, 270, 315, 45, 225, 135)[command])

    def label_sequence_entry(self, entry):
        tk.send("label", entry.id, self.discovery_text("Fehlende Zahl", "Missing number"))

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

    def poll_generation(self):
        if self.future.cancelled():
            self.set_busy(False)
            return
        super().poll_generation()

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
                tk.send("notepad-reset", self.main.id, self.statistics_key)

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

    def render_lock(self):
        super().render_lock()
        entry = self.entries["Code"]
        tk.send("role", entry.id, "lock-code")
        tk.send("label", entry.id, "Dein vierstelliger Code")

    def render_word_game(self):
        super().render_word_game()
        tk.send("label", self.word_entry.id, "Wort eingeben")
        for letter, button in self.spelling_buttons.items():
            tk.send("role", button.id, "spelling-letter")
            if letter == self.puzzle.view["required"]:
                tk.send("label", button.id, f"Pflichtbuchstabe {display_word(letter)}")

    def render_suchsel(self):
        super().render_suchsel()
        for button in self.suchsel_tiles:
            tk.send("role", button.id, "suchsel-letter")

    def render_lattice(self):
        super().render_lattice()
        for button in self.lattice_tiles:
            tk.send("role", button.id, "lattice-letter")

    def render_word_trail(self):
        super().render_word_trail()
        tk.send("role", self.word_entry.id, "word-trail-entry")
        tk.send("label", self.trail_delete.id, self.discovery_text("Letzten Buchstaben löschen", "Delete last letter"))
        for button in self.trail_keys.values():
            tk.send("role", button.id, "word-trail-key")

    def label_snake_letter(self, button, index, letter):
        row, col = self.snake_cell(index)
        value = display_word(letter)
        tk.send("label", button.id, self.discovery_text(f"{value}, Zeile {row+1}, Spalte {col+1}",
                                                       f"{value}, row {row+1}, column {col+1}"))

    def label_interval_note(self, entry, index):
        tk.send("role", entry.id, "interval-note")
        tk.send("label", entry.id, self.discovery_text(f"Buchstabennotiz für Feld {index+1}",
                                                      f"Letter notes for tile {index+1}"))

    def set_snake_letter_selected(self, button, selected):
        super().set_snake_letter_selected(button, selected)
        tk.send("pressed", button.id, selected)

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

    def set_case_color(self, button, color, *, palette=False, pressed=False):
        if palette:
            tk.send("pressed", button.id, pressed)
        label, fill, border = CASE_COLORS[color] if color is not None else ("", "", "")
        tk.send("case-color", button.id, label, fill, border, palette)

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
        elif self.puzzle.view["mode"] == "twiddle":
            for (r, c), button in self.twiddle_buttons.items():
                tk.send("label", button.id, f"Block drehen ab Zeile {r+1}, Spalte {c+1}")

    def label_switch(self, button, index, lit):
        row, col = divmod(index, self.puzzle.view["size"])
        glyph = SWITCH_GLYPHS[self.puzzle.view["switches"][index]]
        tk.send("label", button.id, f"Schalter {chr(65+col)}{row+1} {glyph}")
        tk.send("pressed", button.id, lit)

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

    def bind_pentomino_cancel(self):
        self.canvas.bind("<ButtonCancel-1>", lambda event: self.cancel_pentomino_drag())

    def bind_classic_maze_cancel(self):
        self.canvas.bind("<ButtonCancel-1>", lambda event: self.cancel_classic_maze())

    def program_block_style(self, button, category):
        tk.send("role", button.id, "program-" + category)

    def classic_label(self, widget, de, en):
        tk.send("label", widget.id, self.discovery_text(de, en))

    def clear_board(self):
        super().clear_board()
        self.canvas.unbind("<ButtonCancel-1>")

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
        robot = self.puzzle.type_id == "programm-ohne-programmierer"
        if robot and self.program_wide != (width >= 704):
            self.layout_program(width >= 704)
            self.paint_activity()
        pentomino = self.puzzle.type_id == "pentomino-puzzle"
        if pentomino and self.layout_pentomino(width < 680):
            self.clear_hint()
            self.paint_activity()
        x1, y1, x2, y2 = self.canvas.logical_region
        width_zoom = (width - 8) / max(1, x2 - x1)
        if self.puzzle.view["kind"] == "picture-nonogram":
            height_zoom = (height - 8) / max(1, y2 - y1)
            zoom = min(1.25, width_zoom, max(.9, height_zoom))
        elif robot:
            zoom = min(1.25, width_zoom)
        elif pentomino:
            zoom = min(1.05, width_zoom)
        elif self.puzzle.type_id in {"handwerklich-begabt", "labyrinth", "suchsel"}:
            zoom = min(1.55, width_zoom)
        elif self.puzzle.type_id == "binaersystem":
            zoom = max(.6, min(1.7, width_zoom, (height - 8) / max(1, y2 - y1)))
        elif self.puzzle.type_id in {"wortgeflecht", "wortspur"}:
            zoom = min(1.15, width_zoom)
        elif self.puzzle.type_id == "stromnetz":
            zoom = min(1.25, width_zoom)
        elif einstein and self.einstein_wide:
            # Fit the grid and its check button while allowing the full clue list to scroll.
            zoom = max(.9, min(1.35, width_zoom, (height - 8) / (self.lab_bottom + 60)))
        elif self.puzzle.view["kind"] == "logic-lab" or self.puzzle.type_id == "unzuverlaessiger-solver":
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

    def show_success(self, **feedback):
        shown = super().show_success(**feedback)
        if shown:
            self.finish_notepad()
        if shown and not self.statistics_complete:
            self.statistics_complete = True
            if self.statistics_key is not None:
                tk.send("puzzle-solved", self.main.id, self.statistics_key)
        return shown

    def finish_notepad(self):
        key = getattr(self, "statistics_key", None)
        if key is not None:
            tk.send("notepad-finished", self.main.id, key)

    def paint_board_game(self):
        super().paint_board_game()
        if self.game.result is not None:
            self.finish_notepad()

    def paint_abalone(self):
        super().paint_abalone()
        if self.abalone.result is not None:
            self.finish_notepad()

    def paint_popout(self):
        super().paint_popout()
        if self.popout_game.result is not None:
            self.finish_notepad()

    def paint_chess_match(self):
        super().paint_chess_match()
        if self.chess_match.result:
            self.finish_notepad()

    def paint_hearts(self):
        super().paint_hearts()
        if self.hearts_game.stage == "over" and not self.hearts_pause:
            self.finish_notepad()

    def update_sequence_status(self, message, *, finished=False):
        super().update_sequence_status(message, finished=finished)
        if finished:
            self.finish_notepad()

    def render_memory_game(self):
        super().render_memory_game()
        tk.send("role", self.memory_start.id, "memory-start")

    def show_memory_round(self):
        # The display time is short, so the whole board has to be on the screen.
        tk.send("reveal", self.canvas.id)
        super().show_memory_round()

    def paint_memory_game(self):
        super().paint_memory_game()
        if self.memory_game.finished:
            self.finish_notepad()

    def record_history(self):
        state = self.history_state
        super().record_history()
        if self.history_state is not state:
            self.save_progress()

    def on_change(self, edited_key=None):
        previous = self.history_state
        super().on_change(edited_key)
        if self.is_nonogram() and self.nonogram_lives == 0:
            self.finish_notepad()
        if (self.history_state is not previous and self.statistics_key is not None
                and not (self.busy or self.updating or self.note_mode or self.history_restoring
                         or self.showing_solution or self.statistics_complete or self.error_visible)):
            self.report_unfinished_board()
        if self.history_restoring or (self.is_nonogram()
                                      and self.nonogram_lives != getattr(self, "checkpoint_lives", None)):
            self.save_progress()

        if self.puzzle and self.puzzle.type_id == "wettlogik" and self.statistics_key is not None:
            self.report_decision_simulation()
        self.update_pad()

    def setup_pad(self):
        """Offer a number pad on every board with plain number cells."""
        self.pad_values = None
        self.pad_total = None
        domains = self.puzzle.model.domains
        keys = list(self.entries)
        if keys and set(keys) <= domains.keys() and all(type(v) is int for key in keys for v in domains[key]):
            values = sorted(set().union(*(domains[key] for key in keys)))
            self.pad_direct = len(values) <= 12
            self.pad_values = values if self.pad_direct else list(range(10))
            size, givens = self.puzzle.view.get("size"), self.puzzle.givens
            # The rest per number is only a rule, not a spoiler, if every line contains all numbers.
            totals = Counter(self.puzzle.solution.get(key) for key in {*keys, *givens})
            if len(keys) + len(givens) == (size or 0)**2 and totals == dict.fromkeys(values, size):
                self.pad_total = size
            negative = not self.pad_direct and any(value < 0 for value in values)
        else:
            negative = False
        self.pad_counts = None
        tk.send("number-pad", self.main.id, self.pad_values, negative, self.pad_values is not None and not self.pad_direct)
        self.update_pad()

    def update_pad(self):
        if getattr(self, "pad_values", None) is None:
            return
        counts = None
        if self.pad_total and not self.showing_solution:
            placed = Counter(self.puzzle.givens.values())
            placed.update(int(var.get()) for var in self.vars.values() if var.get().isdecimal())
            counts = [self.pad_total - placed[value] for value in self.pad_values]
        state = [counts, self.note_mode, self.busy or self.showing_solution]
        if state != self.pad_counts:
            self.pad_counts = state
            tk.send("number-pad-state", self.main.id, *state)

    def press_pad(self, value):
        if self.busy or self.showing_solution or getattr(self, "pad_values", None) is None:
            return
        if value == "notes":
            self.toggle_notes()
            return
        key = self.last_note_key if self.last_note_key in self.entries else next(iter(self.entries))
        variable = self.vars[key]
        self.entries[key].focus_set()
        if self.note_mode:
            if variable.get():
                return
            self.press_note_pad(self.note_vars[key], value)
            return
        text = variable.get()
        if value == "delete":
            text = "" if self.pad_direct else text[:-1]
        elif self.pad_direct:
            text = str(value)
        elif value == "-":
            text = text[1:] if text.startswith("-") else "-" + text
        elif len(text.lstrip("-")) < 3:
            text += str(value)
        variable.set(text)
        if self.pad_direct:
            self.commit_answer(key)

    def press_note_pad(self, variable, value):
        text = variable.get()
        if value == "delete":
            text = text[:-1].rstrip(", ") if not self.pad_direct else ""
        elif self.pad_direct:
            notes = set(text.replace(",", " ").split()) ^ {str(value)}
            text = ",".join(sorted(notes, key=lambda note: int(note) if note.lstrip("-").isdigit() else 0))
        else:
            text += str(value)
        variable.set(text)

    def update_notes_button(self):
        super().update_notes_button()
        self.update_pad()

    def report_decision_simulation(self):
        view = self.puzzle.view
        experiment = None
        if self.activity_state["submitted"]:
            if "profit" in view:
                experiment = ["points", view["wins"] / view["total"], view["profit"], view["stake"]]
            elif view.get("scenario_id") == "bus":
                experiment = ["bus", 0.3]
            elif view.get("scenario_id") == "monty_hall":
                experiment = ["doors", 2 / 3]
        tk.send("decision-simulation", self.main.id, experiment)

    def report_unfinished_board(self):
        view = self.puzzle.view
        zoom = self.canvas.zoom
        if self.is_nonogram():
            if self.nonogram_lives == 0:
                return
            left, _, step, _, _ = self.nonogram_geometry
            columns = [
                (left + (i + .5)*step,
                 tuple(runs(self.vars[k].get() == "1" for k in self.nonogram_line_keys("col", i))) == tuple(clues))
                for i, clues in enumerate(view["col_hints"])
            ]
        elif view["kind"] == "rectangles":
            columns = [(28+(c+.5)*52, bool(self.vars[key].get())) for key, _, c, _ in view["clues"]]
        elif view["kind"] == "routes":
            columns = self.route_scroll_progress()
        elif view.get("mode") == "pentomino":
            left, _, step = self.workshop_geometry
            occupied = {cell for name, index in self.activity_state["placements"].items()
                        for cell in self.puzzle.options[name][index]}
            columns = [(left+(i % view["cols"]+.5)*step, i in occupied)
                       for i in range(view["rows"]*view["cols"])]
            columns += [((x+xx)/2, name in self.activity_state["placements"])
                        for x, _, xx, _, (kind, name) in self.workshop_hitboxes if kind == "piece"]
        elif (self.entries and self.entries.keys() == self.vars.keys()
              and self.entries.keys() <= self.puzzle.model.domains.keys()):
            keys = {entry: key for key, entry in self.entries.items()}
            columns = []
            for _, kind, coords, options in self.canvas.items.values():
                if kind != "window" or options["window"] not in keys or options.get("state") == "hidden":
                    continue
                key = keys[options["window"]]
                value = self.vars[key].get().strip()
                filled = value.lstrip("-").isdigit() and int(value) in self.puzzle.model.domains[key]
                columns.append((coords[0] / zoom, filled))
        else:
            return
        if columns and not all(filled for _, filled in columns):
            tk.send("board-unfinished", self.canvas.id, [(x*zoom, filled) for x, filled in columns])

    def route_scroll_progress(self):
        view = self.puzzle.view
        left, _, step = self.route_geometry
        mode = view["mode"]
        values = self.puzzle.givens | {k: int(var.get() or 0) for k, var in self.vars.items()}
        selected = [(a, b) for k, a, b in view["edges"] if values[k]]
        degree = Counter(node for pair in selected for node in pair)
        if mode == "slitherlink":
            edges = {frozenset(pair) for pair in selected}
            columns = []
            for key, target in view["labels"].items():
                r, c = map(int, key.split(","))
                corners = [f"{r},{c}", f"{r},{c+1}", f"{r+1},{c+1}", f"{r+1},{c}"]
                used = sum(frozenset((a, b)) in edges for a, b in zip(corners, corners[1:]+corners[:1]))
                columns.append((left+(c+.5)*step, used == int(target)))
            return columns
        if mode == "country-road":
            columns = []
            for i, region in enumerate(view["regions"]):
                boundary = sum((a in region) != (b in region) for a, b in selected)
                used = sum(degree[k] == 2 for k in region)
                complete = boundary == 2 and used == view["region_clues"].get(i, used)
                columns.extend((left+(int(k.split(",")[1])+.5)*step, complete) for k in region)
            return columns
        if mode == "gleisbau":
            used, _, counts = self.track_counts(values)
            return [(left+(c+.5)*step, count == target) for c, (count, target) in enumerate(zip(counts, view["col_hints"]))]
        terminals = view["labels"].keys() | set(view.get("plates", ()))
        columns = []
        for r in range(view["rows"]):
            for c in range(view["cols"]):
                key = f"{r},{c}"
                complete = degree[key] > 0 if mode == "lichtstrahl" else degree[key] == (1 if key in terminals else 2)
                columns.append((left+(c+.5)*step, complete))
        return columns

    def test_machine(self, a, b):
        super().test_machine(a, b)
        self.save_progress()

    def save_progress(self):
        p = self.puzzle
        if not getattr(self, "statistics_key", None) or self.statistics_complete or self.showing_solution or self.busy:
            return
        if p.view["kind"] in {"chess-match", "popout", "strategy-game", "symbol-duel", "sequence", "maze-game", "memory-game",
                              "abalone"}:
            return
        if p.view.get("mode") in {"hearts", "freecell"}:
            return
        extras = {}
        if self.branch_state is not None:
            extras["branch"] = self.branch_state
        if p.type_id == "buchstabenwerkstatt":
            extras["bee_word_list"] = p.view.get("bee_version", 2)
        if p.view["kind"] == "logic-lab":
            extras["tests"] = self.lab_tests
        if self.is_nonogram():
            extras["nonogram"] = self.nonogram_life_mode, self.nonogram_lives, self.nonogram_mode_locked
            self.checkpoint_lives = self.nonogram_lives
        try:
            snapshot = pack_checkpoint(p, self.capture_history(), self.undo_stack[-12:], extras)
        except TypeError:
            return
        if len(snapshot) > 250_000:
            snapshot = pack_checkpoint(p, self.capture_history(), [], extras)
        if len(snapshot) <= 250_000:
            tk.send("puzzle-progress", self.main.id, p.type_id, p.difficulty, snapshot)

    def resume_progress(self, snapshot):
        if self.busy:
            return
        self.set_busy(True)

        async def restore():
            try:
                key, seed, level, options, progress = unpack_checkpoint(snapshot)
                puzzle = await run_generator(key, seed, level, **options)
                self.load_puzzle(puzzle, progress=progress)
            except GenerationCancelled:
                self.set_busy(False)
                tk.send("resume-failed", self.main.id, "Generierung abgebrochen.")
            except Exception as error:
                # A seed regenerates the same board, so a failure here means
                # the saved progress no longer fits the current version.
                print(f"Spielstand nicht wiederherstellbar: {type(error).__name__}: {error}")
                self.set_busy(False)
                tk.send("resume-failed", self.main.id, "incompatible")
            finally:
                # Nothing else flushes the queue after this task, e.g. when the
                # checkpoint fails and no board is drawn.
                tk.flush()

        self.root.after(16, lambda: asyncio.ensure_future(restore()))

    def share_link(self, puzzle):
        """Type, level, seed and generator options, or None for games that a seed does not rebuild."""
        if puzzle.type_id not in catalog.BY_ID and puzzle.type_id not in MAZE_TITLES:
            return None
        options = {"form": puzzle.view["form"]} if puzzle.type_id in MAZE_TITLES else generator_options(puzzle)
        return [puzzle.type_id, puzzle.difficulty, str(puzzle.seed), options]

    def open_shared(self, link):
        if self.busy:
            return
        self.set_busy(True)

        async def generate():
            try:
                key, level, seed, options = link
                puzzle = await run_generator(key, None if seed is None else int(seed), level,
                                             **(options if key in MAZE_TITLES or options is None else complete_options(key, options)) or {})
                self.load_puzzle(puzzle)
            except GenerationCancelled:
                self.set_busy(False)
                tk.send("shared-failed", self.main.id, "Generierung abgebrochen.")
            except Exception as error:
                print(f"Rätsellink nicht verwendbar: {type(error).__name__}: {error}")
                self.set_busy(False)
                tk.send("shared-failed", self.main.id, "")
            finally:
                tk.flush()

        self.root.after(16, lambda: asyncio.ensure_future(generate()))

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

    def load_puzzle(self, puzzle, *, progress=None):
        seed = secrets.randbits(48) if puzzle.view["kind"] == "chess-match" else puzzle.seed
        level, form = puzzle.difficulty, puzzle.view.get("form") or puzzle.view.get("family")
        if puzzle.type_id == "gemeinsamer-teiler":
            if level == "leicht":
                # These are the same seeded tasks formerly labeled Medium.
                level = "mittel"
            else:
                form = puzzle.view["numbers"]
        if puzzle.type_id == "buchstabenwerkstatt":
            form = f'bee-{puzzle.view.get("bee_version", 2)}'
        if puzzle.type_id == "wettlogik":
            form = puzzle.view.get("scenario_id")
            if puzzle.view.get("wager_version", 1) >= 3:
                form = [puzzle.view["wager_version"], form]
        if puzzle.view.get("circuit_version") == 2:
            form = 2
        if "snake_version" in puzzle.view:
            form = puzzle.view["snake_version"]
        if puzzle.view.get("intervals_version") in (2, 3) or puzzle.view.get("classic_grid_version") == 3:
            form = puzzle.view.get("intervals_version") or puzzle.view["classic_grid_version"]
        if "picture_version" in puzzle.view:
            form = puzzle.view["picture_version"]
        if puzzle.type_id == "rinjin-sudoku" and puzzle.view.get("sudoku_version") == 2:
            form = "sudoku-2"
        if puzzle.type_id == "kropki-sudoku" and puzzle.view.get("sudoku_version") == 3:
            form = "sudoku-3"
        if "meta_version" in puzzle.view:
            form = puzzle.view["meta_version"]
        self.statistics_key = None
        self.statistics_complete = False
        super().load_puzzle(puzzle)
        if progress is not None:
            state, undo, extras = progress
            if (state["values"].keys() != self.vars.keys() and puzzle.view["kind"] != "rectangles"
                    or state["notes"].keys() != self.note_vars.keys()):
                raise ValueError("Checkpoint does not match the generated board")
            if "tests" in extras:
                self.lab_tests = extras["tests"]
            if "nonogram" in extras:
                self.nonogram_life_mode, self.nonogram_lives, self.nonogram_mode_locked = extras["nonogram"]
            if puzzle.type_id == "buchstabenwerkstatt" and extras.get("bee_word_list") != puzzle.view.get("bee_version", 2):
                # Earlier checkpoints carry the words, but not the old letter layout.
                letters = set(puzzle.view["letters"])
                for snapshot in (state, *undo):
                    activity = snapshot["activity"]
                    activity["words"] = [word for word in activity["words"] if not puzzle.word_error(word)]
                    if not set(activity["draft"]) <= letters:
                        activity["draft"] = ""
            self.undo_stack = undo
            self.branch_state = extras.get("branch") if puzzle.type_id in ASSUMPTION_TYPES else None
            self.restore_history(state)
        self.statistics_key = json.dumps([puzzle.type_id, level, seed, puzzle.view.get("size"), form])
        tk.send("chess-puzzle", self.canvas.id, puzzle.type_id in ANNOTATED_CHESS_TYPES)
        tk.send("puzzle-ready", self.main.id, puzzle.type_id, puzzle.difficulty,
                puzzle.view["kind"], self.meta.cget("text"), self.rules.cget("text"), self.statistics_key, progress is not None,
                puzzle.analysis.get("difficulty_metrics"), self.share_link(puzzle))
        self.setup_pad()
        if puzzle.type_id == "wettlogik":
            self.report_decision_simulation()
        if self.statistics_complete:
            tk.send("puzzle-solved", self.main.id, self.statistics_key)
        else:
            self.save_progress()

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
    root.atelier_resume = app.resume_progress
    root.atelier_shared = app.open_shared
    root.atelier_pad = app.press_pad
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
        app.ones_size_frame: "setup-ones",
        app.pipe_size_frame: "setup-pipes", app.maze_form_frame: "setup-maze", app.topology_form_frame: "setup-topology",
        app.wager_scenario_frame: "setup-wager-scenario",
        app.seed_label: "setup-seed-label", app.seed: "setup-seed", app.new_button: "setup-start",
        app.assist_panel: "assist", app.hint_button: "game-hint", app.review_button: "game-review",
        app.notes_button: "game-notes", app.undo_button: "game-undo",
        app.redo_button: "game-redo", app.branch_button: "game-branch", app.branch_keep_button: "game-branch-keep",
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
                          (app.ones_size_choice, "Feldgröße"),
                          (app.pipe_size_choice, "Feldgröße Pipes"),
                          (app.maze_form_choice, "Bauform"), (app.topology_form_choice, "Netzform"),
                          (app.wager_scenario_choice, "Szenario")):
        tk.send("label", widget.id, label)
    tk.flush()
    return app
