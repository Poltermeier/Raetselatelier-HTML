"""Local Tk interface. Worker threads never access Tk widgets."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import unicodedata
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .logic_lab import DIVISOR_LEVEL_DESCRIPTIONS, DIVISOR_LEVELS
from .difficulty import CLASSIC_LEVELS, LEVEL_DESCRIPTIONS, STANDARD_LEVELS
from .discovery_puzzles import WAGER_POOLS
from .catalog import puzzle_levels, BY_ID, CATALOG, LEGACY_ONES_SIZES, generate
from .boards import Board, board_for
from .grid_ui import GridUI
from .rectangle_ui import RectangleUI
from .skyscraper_ui import SkyscraperUI
from .laser_ui import LaserUI
from .lock_ui import LockUI
from .notes_ui import NotesUI
from .nonogram_ui import NonogramUI
from .arithmetic_ui import ArithmeticUI
from .hashi_ui import HashiUI
from .click_boards import ClickBoardUI
from .history_ui import HistoryUI
from .edge_cursor_ui import EdgeCursorUI
from .hearts import HEARTS_LEVELS
from .chess_game_ui import ChessGameUI, CHESS_ELOS
from .chess_annotations import ChessAnnotationsUI
from .popout_ui import FOUR_LEVEL_LABELS, FOUR_TITLES, PopOutUI
from .network_puzzles import TOPOLOGY_FAMILIES
from .paired_maze import MAZE_FORMS, MAZE_TITLES, RANDOM_FORM, generate_maze
from .paired_maze_ui import PairedMazeUI
from .board_games_ui import BoardGamesUI
from .strategy_games import TITLES as BOARD_GAME_TITLES
from .logic_lab_ui import LogicLabUI
from .sequence_ui import SEQUENCE_TITLES, SequenceUI
from .abalone_ui import ABALONE_TITLES, AbaloneUI
from .memory_games import MEMORY_TITLES
from .memory_ui import MemoryUI
from .symbol_duel_ui import SymbolDuelUI
from .camping_ui import CampingUI
from .board_canvas import BoardCanvas, BoardEntry
from .feedback_ui import FeedbackUI
from .calendar_ui import CalendarUI
from .pouring_ui import PouringUI
from .matrix_ui import MatrixUI
from .route_ui import RouteUI
from .strategy_ui import StrategyUI
from .spring_ui import SpringUI
from .activity_ui import ActivityUI
from .deduction_ui import CASE_COLORS
from .assistance_ui import AssistanceUI
from .diagonal_ui import DiagonalUI,DIAGONAL_COLOR
from .preferences import load_preferences,VictorySound,save_preferences
from .settings_ui import SettingsUI
from .workshop_ui import WorkshopUI
from .pipes import PIPE_SIZES


def puzzle_sort_key(title):
    return "".join(c for c in unicodedata.normalize("NFKD", title.casefold())
                   if not unicodedata.combining(c))


SEARCH_NAMES = {
    "amazons": "Game of Amazonas Amazonenspiel", "reversi": "Othello",
    "farbfolge": "Simon", "farbfolge-extrem": "Simon Extreme", "symbol-duel": "Dobble",
    "zahlenaussage": "Zahlenaussagelogik", "gemeinsamer-teiler": "Gemeinsame Teiler ggT",
}

BG = "#f6f3eb"
PAPER = "#fffef9"
INK = "#233a32"
ACCENT = "#27644c"
MUTED = "#63736a"
LINE = "#d1d8cf"


class App(GridUI, SkyscraperUI, LaserUI, RectangleUI, LockUI, NotesUI, NonogramUI, ArithmeticUI, HashiUI, ClickBoardUI, HistoryUI, EdgeCursorUI, CampingUI, FeedbackUI, CalendarUI, PouringUI, MatrixUI, RouteUI, StrategyUI, ChessGameUI, ChessAnnotationsUI, PopOutUI, PairedMazeUI, BoardGamesUI, LogicLabUI, SequenceUI, SymbolDuelUI, MemoryUI, AbaloneUI, SpringUI, ActivityUI, AssistanceUI, DiagonalUI, SettingsUI, WorkshopUI):
    sudoku_diagonal_color = DIAGONAL_COLOR

    def __init__(self, root, type_id="random", seed=None, difficulty="schwer", *, board_scale=None, cat_size=6, pipe_size=5, ones_size=None, settings_path=None):
        if ones_size is None:
            ones_size = LEGACY_ONES_SIZES.get(type_id, 5)
        if type_id in BY_ID:
            type_id = BY_ID[type_id].id
        self.root = root
        self.preferences_file=settings_path
        self.preferences=load_preferences(settings_path)
        self.victory_sound=VictorySound()
        self.settings_window=None
        self.fixed_board_scale = board_scale
        self.fit_job = None
        self.last_canvas_size = None
        self.idle_diagnostics = None
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.future = None
        self.puzzle = None
        self.nonogram_lives = None
        self.vars = {}
        self.entries = {}
        self.diagonal_overlays={}
        self.diagonal_segments=[]
        self.pour_widgets = []
        self.pour_rows = []
        self.showing_solution = False
        self.updating = False
        self.busy = False
        self.init_notes()
        self.init_history()
        self.root.bind("<Control-z>", self.undo_last)
        self.root.bind("<Control-y>", self.redo_last)
        self.root.bind("<Escape>", self.escape)
        self.root.bind('<KeyPress-n>',self.notes_hotkey,add='+')
        self.root.bind('<KeyPress-N>',self.notes_hotkey,add='+')
        self.root.title("Simon's Rätselatelier")
        self.root.geometry("1140x880")
        self.root.minsize(860, 640)
        self.root.configure(bg=BG)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=INK, font=("Helvetica", 10))
        style.configure("TButton", font=("Helvetica", 10), padding=(12, 8))
        style.configure("SnakeLetter.TButton", font=("Helvetica", 16, "bold"), padding=(2, 1))
        style.configure("SnakeSelected.TButton", font=("Helvetica", 16, "bold"), padding=(2, 1),
                        background=ACCENT, foreground="white")
        style.configure("MazeDirection.TButton", background="#28584c", foreground="#fff9ea",
                        padding=(4, 4), font=("Helvetica", 16, "bold"))
        style.map("MazeDirection.TButton", background=[("active", "#377462"), ("disabled", "#cbd8ce")],
                  foreground=[("disabled", "#5b7369")])
        self.configure_sequence_styles(style)
        for name, background, foreground in (
            ("Deduction", "#f7f6ee", INK),
            ("DeductionSelected", ACCENT, "white"),
            ("DeductionLinked", "#fbebc9", INK),
            ("DeductionResolved", "#e4eee4", INK),
        ):
            style.configure(f"{name}.TButton", font=("Helvetica", 9, "bold"), padding=(3, 2),
                            background=background, foreground=foreground, justify="center")
        for color, (_, fill, border) in CASE_COLORS.items():
            for selected in ("", "Active"):
                name = f"Case{color.title()}{selected}.TButton"
                style.configure(name, background=border if selected else fill,
                                foreground="white" if selected else INK, padding=(3, 2),
                                font=("Helvetica", 9, "bold"), justify="center")
        style.configure("Accent.TButton", background=ACCENT, foreground="white")
        style.map("Accent.TButton", background=[("active", "#34775d")])
        style.configure("NotesOn.TButton", background=ACCENT, foreground="white")
        style.map("NotesOn.TButton", background=[("disabled", "#d1d8cf"), ("active", "#34775d")],
                  foreground=[("disabled", MUTED), ("active", "white")])
        style.configure("DifficultyOn.TButton",background=ACCENT,foreground="white")
        style.configure("LightOn.TButton", background="#f0ca6c", foreground="#493610")
        style.configure("LightOff.TButton", background="#e4ede6", foreground="#243d32")
        style.map("DifficultyOn.TButton",background=[("disabled","#d1d8cf"),("active","#34775d")],
                  foreground=[("disabled",MUTED),("active","white")])
        style.configure("TCombobox", padding=5)
        for name, color, background in (
            ("Card", INK, PAPER), ("CardRed", "#a02d37", PAPER), ("CardSelected", "#ffffff", ACCENT)
        ):
            style.configure(f"{name}.TButton", font=("Helvetica", 10, "bold"), padding=(3, 4),
                            anchor="nw", foreground=color, background=background)

        shell = ttk.Frame(root, padding=16)
        shell.pack(fill="both", expand=True)
        header=ttk.Frame(shell);header.pack(fill='x')
        ttk.Label(header, text="Simon's Rätselatelier", foreground=ACCENT,
                  font=("Helvetica", 11, "bold")).pack(side='left')
        self.settings_icon=tk.PhotoImage(master=root,width=19,height=19)
        for y,handle in ((4,5),(9,13),(14,8)):
            self.settings_icon.put(ACCENT,to=(1,y,18,y+1))
            self.settings_icon.put(ACCENT,to=(handle-2,y-2,handle+3,y+3))
            self.settings_icon.put(BG,to=(handle-1,y-1,handle+2,y+2))
        self.settings_button=ttk.Button(header,text='Einstellungen',image=self.settings_icon,compound='left',command=self.open_settings,padding=(8,2))
        self.settings_button.pack(side='right')
        body = ttk.Frame(shell)
        body.pack(fill="both", expand=True, pady=(8,0))
        sidebar = ttk.Frame(body, width=230)
        sidebar.pack(side="left", fill="y", padx=(0, 18))
        sidebar.pack_propagate(False)
        ttk.Label(sidebar, text="DEIN NÄCHSTES RÄTSEL", font=("Helvetica", 10, "bold")).pack(anchor="w")
        self.search_text = tk.StringVar()
        ttk.Label(sidebar, text="Rätsel suchen").pack(anchor="w", pady=(7, 0))
        self.search_entry = ttk.Entry(sidebar, textvariable=self.search_text, state="normal")
        self.search_entry.pack(fill="x", pady=(4, 3))
        self.search_feedback = ttk.Label(sidebar, text="", foreground=MUTED)
        self.search_feedback.pack(anchor="w")
        ordered_types = sorted((p for p in CATALOG if p.id != "hearts"),key=lambda p:puzzle_sort_key(p.title))
        self.labels = ["Zufälliger Rätseltyp"] + [p.title + (" · "+p.availability_label if not p.available else "") for p in ordered_types]
        self.type_ids = ["random"] + [p.id for p in ordered_types]
        self.puzzle_options = dict(zip(self.type_ids[1:], self.labels[1:]))
        self.choice = ttk.Combobox(sidebar, values=self.labels, state="readonly", width=24)
        self.choice.current(self.type_ids.index("random" if type_id == "hearts" else type_id))
        self.choice.pack(fill="x", pady=(10, 14))
        self.choice.bind("<<ComboboxSelected>>", self.selection_changed)
        ttk.Label(sidebar, text="Längere Denkspiele").pack(anchor="w")
        games = {"hearts": "Hearts", "schach": "Schach", **FOUR_TITLES,
                 "symbol-duel": "Symbolduell", **SEQUENCE_TITLES, **MAZE_TITLES, **BOARD_GAME_TITLES,
                 **ABALONE_TITLES, **{key: titles[0] for key, titles in MEMORY_TITLES.items()}}
        self.long_options = dict(sorted(games.items(), key=lambda pair:puzzle_sort_key(pair[1])))
        games = {None: "Spiel auswählen", **self.long_options}
        self.long_ids = tuple(games)
        self.long_choice = ttk.Combobox(sidebar, values=tuple(games.values()), state="readonly")
        self.long_choice.current(self.long_ids.index("hearts") if type_id == "hearts" else 0)
        self.long_choice.pack(fill="x", pady=(5,12))
        self.long_choice.bind("<<ComboboxSelected>>", self.selection_changed)
        self.level_label = ttk.Label(sidebar, text="Schwierigkeitsgrad")
        self.level_label.pack(anchor="w")
        self.level_descriptions = DIVISOR_LEVEL_DESCRIPTIONS if type_id == "gemeinsamer-teiler" else LEVEL_DESCRIPTIONS
        self.level = tk.StringVar(value=difficulty if difficulty in self.level_descriptions else "schwer")
        self.level_frame = ttk.Frame(sidebar)
        self.level_frame.pack(fill="x",pady=(5,12))
        self.level_buttons = {}
        for value in dict.fromkeys((*CLASSIC_LEVELS, *DIVISOR_LEVELS)):
            button = ttk.Button(self.level_frame,text=value.capitalize(),command=lambda v=value:self.level.set(v))
            self.level_buttons[value] = button
        self.level_description = ttk.Label(sidebar, wraplength=230, justify="left")
        self.level.trace_add("write",lambda *args:self.refresh_difficulty_buttons())
        self.refresh_difficulty_buttons()
        hearts_default = difficulty.capitalize() if type_id == "hearts" and difficulty in HEARTS_LEVELS else "Mittel"
        self.hearts_level = tk.StringVar(value=hearts_default)
        self.hearts_level_choice = ttk.Combobox(sidebar, textvariable=self.hearts_level,
            values=[value.capitalize() for value in HEARTS_LEVELS], state="readonly")
        self.popout_level = tk.StringVar(value="Mittel")
        self.popout_level_choice = ttk.Combobox(sidebar, textvariable=self.popout_level,
            values=tuple(FOUR_LEVEL_LABELS.values()), state="readonly")
        self.chess_settings = ttk.Frame(sidebar)
        ttk.Label(self.chess_settings, text="Stockfish-Elo").pack(anchor="w")
        self.chess_elo = tk.StringVar(value="1500")
        self.chess_elo_choice = ttk.Combobox(self.chess_settings, textvariable=self.chess_elo, values=CHESS_ELOS, state="readonly")
        self.chess_elo_choice.pack(fill="x", pady=(4,9))
        ttk.Label(self.chess_settings, text="Deine Farbe").pack(anchor="w")
        self.chess_color = tk.StringVar(value="Weiß")
        self.chess_color_choice = ttk.Combobox(self.chess_settings, textvariable=self.chess_color, values=("Weiß", "Schwarz"), state="readonly")
        self.chess_color_choice.pack(fill="x", pady=(4,0))
        self.cat_size=tk.IntVar(value=cat_size)
        self.cat_size_frame=ttk.Frame(sidebar)
        ttk.Label(self.cat_size_frame,text='Feldgröße Katzensuche').pack(anchor='w')
        self.cat_size_choice=ttk.Combobox(self.cat_size_frame,textvariable=self.cat_size,
            values=list(range(4,11)),state='readonly',width=8)
        self.cat_size_choice.pack(fill='x',pady=(4,0))
        self.ones_size = tk.StringVar(value=f"{ones_size} × {ones_size}")
        self.ones_size_frame = ttk.Frame(sidebar)
        ttk.Label(self.ones_size_frame, text="Feldgröße").pack(anchor="w")
        self.ones_size_choice = ttk.Combobox(self.ones_size_frame, textvariable=self.ones_size,
                                            values=("5 × 5", "6 × 6"), state="readonly", width=8)
        self.ones_size_choice.pack(fill="x", pady=(4, 0))
        self.pipe_size=tk.IntVar(value=pipe_size)
        self.pipe_size_frame=ttk.Frame(sidebar)
        ttk.Label(self.pipe_size_frame,text='Feldgröße Pipes').pack(anchor='w')
        self.pipe_size_choice=ttk.Combobox(self.pipe_size_frame,textvariable=self.pipe_size,values=PIPE_SIZES,state='readonly',width=8)
        self.pipe_size_choice.pack(fill='x',pady=(4,0))
        self.maze_form = tk.StringVar(value=RANDOM_FORM)
        self.maze_form_frame = ttk.Frame(sidebar)
        ttk.Label(self.maze_form_frame, text="Bauform").pack(anchor="w")
        self.maze_form_choice = ttk.Combobox(self.maze_form_frame, textvariable=self.maze_form,
                                            values=(RANDOM_FORM, *MAZE_FORMS), state="readonly")
        self.maze_form_choice.pack(fill="x", pady=(4, 0))
        self.topology_form = tk.StringVar(value=RANDOM_FORM)
        self.topology_form_frame = ttk.Frame(sidebar)
        ttk.Label(self.topology_form_frame, text="Netzform").pack(anchor="w")
        self.topology_form_choice = ttk.Combobox(self.topology_form_frame, textvariable=self.topology_form,
                                                values=(RANDOM_FORM, *TOPOLOGY_FAMILIES.values()), state="readonly")
        self.topology_form_choice.pack(fill="x", pady=(4, 0))
        self.wager_scenario = tk.StringVar(value=RANDOM_FORM)
        self.wager_scenario_frame = ttk.Frame(sidebar)
        ttk.Label(self.wager_scenario_frame, text="Szenario").pack(anchor="w")
        self.wager_scenario_choice = ttk.Combobox(self.wager_scenario_frame, textvariable=self.wager_scenario,
                                                  state="readonly")
        self.wager_scenario_choice.pack(fill="x", pady=(4, 0))
        self.level.trace_add("write", self.refresh_wager_scenarios)
        self.refresh_wager_scenarios()
        self.seed_label=ttk.Label(sidebar, text="Seed (optional)")
        self.seed_label.pack(anchor="w")
        self.seed = ttk.Entry(sidebar)
        if seed is not None:
            self.seed.insert(0, str(seed))
        self.seed.pack(fill="x", pady=(5, 12))
        self.new_button = ttk.Button(sidebar, text="Neues Rätsel", style="Accent.TButton", command=self.new_puzzle)
        self.new_button.pack(fill="x")
        self.random_button = ttk.Button(sidebar, text="Zufällig überraschen", command=self.random_puzzle)
        self.random_button.pack(fill="x", pady=(8, 12))
        self.note = ttk.Label(sidebar, text="", wraplength=235, foreground=MUTED)
        ttk.Separator(sidebar).pack(fill="x", pady=8)
        self.notes_button = ttk.Button(sidebar, text="Notizen (N)", command=self.toggle_notes, state="disabled")
        self.notes_button.pack(fill="x", pady=(8, 0))
        self.undo_button = ttk.Button(sidebar, text="Letzten Schritt zurücknehmen", command=self.undo_last, state="disabled")
        self.undo_button.pack(fill="x", pady=(8, 0))
        self.redo_button = ttk.Button(sidebar, text="Wiederholen", command=self.redo_last, state="disabled")
        self.redo_button.pack(fill="x", pady=(8, 0))
        self.branch_button = ttk.Button(sidebar, text="Annahme testen", command=self.toggle_branch, state="disabled")
        self.branch_button.pack(fill="x", pady=(8, 0))
        self.branch_keep_button = ttk.Button(sidebar, text="Annahme übernehmen", command=self.keep_branch, state="disabled")
        self.branch_keep_button.pack(fill="x", pady=(8, 0))
        self.solution_button = ttk.Button(sidebar, text="Lösung ansehen", command=self.toggle_solution, state="disabled")
        self.solution_button.pack(fill="x", pady=(10, 8))
        self.reset_button = ttk.Button(sidebar, text="Eingaben zurücksetzen", command=self.reset, state="disabled")
        self.reset_button.pack(fill="x", pady=(0, 8))
        self.export_button = ttk.Button(sidebar, text="Rätsel als JSON speichern", command=self.export, state="disabled")
        self.export_button.pack(fill="x")
        self.main = ttk.Frame(body)
        self.main.pack(side="left", fill="both", expand=True)
        self.title = ttk.Label(self.main, text="Simon's Rätselatelier", font=("Times", 23))
        self.title.pack(anchor="w")
        self.meta = ttk.Label(self.main, text="Wähle einen Rätseltyp oder lass dich überraschen.", foreground=MUTED)
        self.meta.pack(anchor="w", pady=(4, 8))
        self.rules = ttk.Label(self.main, text="", wraplength=730, justify="left", font=("Helvetica",12))
        self.rules.pack(anchor="w", pady=(0, 12))
        self.details_visible = True
        self.details_button = ttk.Button(sidebar, text="Titel und Regeln ausblenden", command=self.toggle_puzzle_details)
        self.details_button.pack(fill="x", pady=(8, 0))
        self.setup_assistance()
        self.setup_picture_nonogram_toolbar()
        self.board_holder = ttk.Frame(self.main)
        self.board_holder.pack(fill="both", expand=True)
        self.canvas = BoardCanvas(self.board_holder, bg=PAPER, highlightthickness=1,
                                highlightbackground=LINE)
        ybar = ttk.Scrollbar(self.board_holder, orient="vertical", command=self.canvas.yview)
        xbar = ttk.Scrollbar(self.board_holder, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=ybar.set, xscrollcommand=xbar.set)
        ybar.pack(side="right", fill="y")
        xbar.pack(side="bottom", fill="x")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self.request_board_fit)
        self.main.bind("<Configure>", self.resize_rules)
        self.status = ttk.Label(self.main, text="Noch kein Rätsel geladen.", wraplength=700,
                                font=("Helvetica", 11, "bold"))
        self.status.pack(anchor="w", pady=(14, 3))
        self.progress = ttk.Progressbar(self.main, mode="indeterminate")
        self.progress.pack(fill="x", pady=(4, 0))
        self.setup_feedback()
        self.search_text.trace_add("write", lambda *args:self.filter_puzzle_choices())
        self.search_entry.bind("<Return>", lambda event:self.new_puzzle() or "break")
        self.search_entry.bind("<Escape>", lambda event:self.search_text.set("") or "break")
        self.selection_changed()
        if type_id != "random" and BY_ID[type_id].available:
            root.after(100, self.new_puzzle)

    @property
    def board(self):
        """The methods behind the current puzzle, see boards.py."""
        return board_for(self.puzzle) if self.puzzle is not None else Board()

    def selected_long_game(self):
        return self.long_ids[max(0, self.long_choice.current())]

    def filter_puzzle_choices(self):
        tokens = puzzle_sort_key(self.search_text.get()).split()
        puzzle_id = self.type_ids[max(0, self.choice.current())]
        game_id = self.selected_long_game()

        def matches(type_id, title):
            aliases = " ".join(alias for alias, item in BY_ID.items() if item.id == type_id)
            haystack = puzzle_sort_key(f"{title} {type_id.replace('-', ' ')} {aliases} {SEARCH_NAMES.get(type_id, '')}")
            return all(token in haystack for token in tokens)

        puzzles = {key:title for key,title in self.puzzle_options.items() if matches(key,title)}
        games = {key:title for key,title in self.long_options.items() if matches(key,title)}
        self.type_ids = [None if tokens else "random", *puzzles]
        self.long_ids = (None, *games)
        self.choice.configure(values=("Rätsel auswählen" if tokens else "Zufälliger Rätseltyp", *puzzles.values()))
        self.long_choice.configure(values=("Spiel auswählen", *games.values()))
        self.choice.current(self.type_ids.index(puzzle_id) if puzzle_id in puzzles else 0)
        self.long_choice.current(self.long_ids.index(game_id) if game_id in games else 0)
        count = len(puzzles)+len(games)
        self.search_feedback.configure(text=(f"{count} Treffer" if count else "Keine Treffer") if tokens else "")
        if tokens and not (puzzle_id in puzzles or game_id in games) and count:
            best = min((*puzzles.items(), *games.items()),
                       key=lambda pair:(puzzle_sort_key(pair[1]) != " ".join(tokens), puzzle_sort_key(pair[1])))
            if best[0] in puzzles:
                self.choice.current(self.type_ids.index(best[0]))
            else:
                self.long_choice.current(self.long_ids.index(best[0]))
        self.selection_changed()

    def chess_available(self):
        return BY_ID["schachraetsel"].available

    def selection_changed(self, event=None):
        if event and event.widget is self.choice:
            self.long_choice.current(0)
        if event and event.widget is self.long_choice and self.selected_long_game():
            self.choice.current(0)
        long_game = self.selected_long_game()
        item = BY_ID.get(long_game or self.type_ids[max(0, self.choice.current())])
        choices = {"hearts": self.hearts_level_choice, **dict.fromkeys(FOUR_TITLES, self.popout_level_choice)}
        self.level_description.pack_forget()
        for widget in (self.level_label, self.level_frame, self.chess_settings, self.hearts_level_choice, self.popout_level_choice):
            widget.pack_forget()
        if long_game == "schach":
            self.seed_label.pack_forget()
            self.seed.pack_forget()
            self.chess_settings.pack(fill="x", pady=(0,12), before=self.new_button)
            for widget in (self.chess_elo_choice, self.chess_color_choice):
                widget.configure(state="disabled" if self.busy else "readonly")
        else:
            self.seed_label.pack(anchor="w", before=self.new_button)
            self.seed.pack(fill="x", pady=(5,12), before=self.new_button)
            if long_game != "symbol-duel" and long_game not in SEQUENCE_TITLES:
                self.level_label.pack(anchor="w", before=self.seed_label)
                difficulty_control = choices.get(long_game, self.level_frame)
                if difficulty_control is self.level_frame:
                    levels = CLASSIC_LEVELS if long_game in (*MEMORY_TITLES, *ABALONE_TITLES) else STANDARD_LEVELS if long_game else puzzle_levels(item.id if item else "random")
                    self.show_puzzle_levels(levels)
                difficulty_control.pack(fill="x", pady=(5,12), before=self.seed_label)
                if not long_game and difficulty_control is self.level_frame and len(levels) > 2:
                    self.level_description.pack(fill="x", pady=(0, 9), before=self.seed_label)
                if long_game in choices:
                    difficulty_control.configure(state="disabled" if self.busy else "readonly")
        if long_game in MAZE_TITLES:
            self.maze_form_frame.pack(fill="x", pady=(0, 12), before=self.seed_label)
            self.maze_form_choice.configure(state="disabled" if self.busy else "readonly")
        else:
            self.maze_form_frame.pack_forget()
        if item is not None and item.id == "netzwerktopologie":
            self.topology_form_frame.pack(fill="x", pady=(0, 12), before=self.seed_label)
            self.topology_form_choice.configure(state="disabled" if self.busy else "readonly")
        else:
            self.topology_form_frame.pack_forget()
        if item is not None and item.id == "wettlogik":
            self.wager_scenario_frame.pack(fill="x", pady=(0, 12), before=self.seed_label)
            self.wager_scenario_choice.configure(state="disabled" if self.busy else "readonly")
        else:
            self.wager_scenario_frame.pack_forget()
        if item is not None and item.id=='katzensuche':
            self.cat_size_frame.pack(fill='x',pady=(0,12),before=self.seed_label)
            self.cat_size_choice.configure(state='disabled' if self.busy else 'readonly')
        else:
            self.cat_size_frame.pack_forget()
        if item is not None and item.id == "lauter-einser-und-zweier":
            self.ones_size_frame.pack(fill="x", pady=(0, 12), before=self.seed_label)
            self.ones_size_choice.configure(state="disabled" if self.busy else "readonly")
        else:
            self.ones_size_frame.pack_forget()
        if item is not None and item.id=='pipes':
            self.pipe_size_frame.pack(fill='x',pady=(0,12),before=self.seed_label)
            self.pipe_size_choice.configure(state='disabled' if self.busy else 'readonly')
        else:self.pipe_size_frame.pack_forget()
        chosen = long_game or self.type_ids[max(0, self.choice.current())]
        available = (self.chess_available() if long_game == "schach" else
                     chosen is not None and (item is None or item.available))
        self.new_button.configure(text="Partie starten" if long_game else "Neues Rätsel",
                                  state="normal" if available and not self.busy else "disabled")
        if not available and chosen is not None:
            self.note.configure(text=(item or BY_ID["schachraetsel"]).unavailable_reason)
            self.note.pack(anchor="w", pady=(0,8))
        else:
            self.note.pack_forget()


    def show_puzzle_levels(self, levels):
        self.level_descriptions = DIVISOR_LEVEL_DESCRIPTIONS if levels == DIVISOR_LEVELS else LEVEL_DESCRIPTIONS
        for value, button in self.level_buttons.items():
            button.pack_forget()
            if value in levels:
                button.pack(side="left", fill="x", expand=True, padx=2)
        if self.level.get() not in levels:
            self.level.set("mittel" if self.level.get() == "leicht" else "schwer")
        else:
            self.refresh_difficulty_buttons()

    def refresh_difficulty_buttons(self):
        self.level_description.configure(text=self.level_descriptions[self.level.get()])
        for value,button in self.level_buttons.items():
            button.configure(style="DifficultyOn.TButton" if self.level.get()==value else "TButton",
                             state="disabled" if self.busy else "normal")

    def refresh_wager_scenarios(self, *_):
        pool = WAGER_POOLS.get(self.level.get(), ())
        self.wager_scenarios = {RANDOM_FORM: None, **{self.discovery_text(*entry.title): entry.key for entry in pool}}
        current = self.wager_scenario.get()
        self.wager_scenario_choice.configure(values=tuple(self.wager_scenarios))
        if current not in self.wager_scenarios:
            self.wager_scenario.set(RANDOM_FORM)

    def random_puzzle(self):
        if self.busy:
            return
        self.search_text.set("")
        self.choice.current(0)
        self.long_choice.current(0)
        self.seed.delete(0, "end")
        self.selection_changed()
        self.new_puzzle()

    def set_busy(self, value):
        if value:
            self.cancel_pentomino_drag(paint=False);self.finish_route_drag()
        self.busy = value
        if value:
            self.disabled_board_controls=[(widget,widget.cget('state')) for widget in getattr(self,'extra_widgets',[])]
            for widget,state in self.disabled_board_controls:widget.configure(state='disabled')
        else:
            for widget,state in getattr(self,'disabled_board_controls',[]):
                if widget.winfo_exists():widget.configure(state=state)
            self.disabled_board_controls=[]
        self.choice.configure(state="disabled" if value else "readonly")
        self.long_choice.configure(state="disabled" if value else "readonly")
        self.search_entry.configure(state="disabled" if value else "normal")
        self.refresh_difficulty_buttons()
        self.seed.configure(state="disabled" if value else "normal")
        self.random_button.configure(state="disabled" if value else "normal")
        ready = self.puzzle is not None and not value
        for button, method in ((self.solution_button, self.board.solution), (self.reset_button, self.board.reset),
                               (self.export_button, self.board.reset)):
            button.configure(state="normal" if ready and method else "disabled")
        self.update_notes_button()
        self.update_undo_button()
        self.update_assist_buttons()
        self.selection_changed()
        self.refresh_nonogram_toolbar()
        if value:
            self.cancel_pour_animation()
            if self.idle_diagnostics is not None:
                self.idle_diagnostics.generation_started()
            self.cancel_nonogram_clicks()
            self.cancel_validation()
            self.hide_success()
            self.dismiss_error()
            self.progress.start(60)
        else:
            self.progress.stop()

    def new_puzzle(self):
        if self.busy:
            return
        long_game = self.selected_long_game()
        if long_game == "schach":
            self.start_chess_match()
            return
        try:
            seed = int(self.seed.get()) if self.seed.get().strip() else None
        except ValueError:
            messagebox.showerror("Ungültiger Seed", "Der Seed muss eine ganze Zahl sein.", parent=self.root)
            return
        if long_game in FOUR_TITLES:
            self.start_popout(seed, long_game)
            return
        if long_game == "symbol-duel":
            self.start_symbol_duel(seed)
            return
        if long_game in SEQUENCE_TITLES:
            self.start_sequence(seed, long_game)
            return
        if long_game in ABALONE_TITLES:
            self.start_abalone(seed)
            return
        if long_game in MEMORY_TITLES:
            self.start_memory_game(long_game, seed)
            return
        if long_game in BOARD_GAME_TITLES:
            self.start_board_game(long_game, seed)
            return
        type_id = long_game or self.type_ids[max(0, self.choice.current())]
        if type_id is None:
            return
        if type_id not in MAZE_TITLES and type_id != "random" and not BY_ID[type_id].available:
            return
        generator = generate_maze if type_id in MAZE_TITLES else generate
        self.set_busy(True)
        self.status.configure(text="Erzeuge Rätsel und prüfe die Lösbarkeit …", foreground=INK)
        options = {}
        if type_id in MAZE_TITLES:
            options["form"] = self.maze_form.get()
        elif type_id == "netzwerktopologie":
            options["family"] = next((key for key, name in TOPOLOGY_FAMILIES.items()
                                      if name == self.topology_form.get()), None)
        elif type_id == "wettlogik":
            options["wager_scenario"] = self.wager_scenarios.get(self.wager_scenario.get())
        elif type_id == "lauter-einser-und-zweier":
            options["size"] = int(self.ones_size.get().split()[0])
        elif type_id == "katzensuche":
            options["size"] = self.cat_size.get()
        elif type_id == "pipes":
            options["size"] = self.pipe_size.get()
        level = self.hearts_level.get().lower() if type_id == "hearts" else self.level.get()
        self.future = self.pool.submit(generator, type_id, seed, level, **options)
        self.root.after(80, self.poll_generation)

    def poll_generation(self):
        if not self.future.done():
            self.root.after(80, self.poll_generation)
            return
        try:
            puzzle = self.future.result()
        except Exception as exc:
            self.set_busy(False)
            self.status.configure(text="Generierung fehlgeschlagen. Bitte erneut versuchen.", foreground="#9a3c30")
            messagebox.showerror("Generierung fehlgeschlagen", str(exc), parent=self.root)
            return
        self.load_puzzle(puzzle)

    def load_puzzle(self, puzzle):
        self.puzzle = puzzle
        if puzzle.type_id == "lauter-einser-und-zweier":
            size = puzzle.view["size"]
            self.ones_size.set(f"{size} × {size}")
        self.reset_nonogram_lives(new_puzzle=True)
        self.showing_solution = False
        self.solution_button.configure(text="Lösung anzeigen" if self.puzzle.type_id in MAZE_TITLES else "Lösung ansehen")
        self.set_busy(False)
        self.title.configure(text=puzzle.title)
        self.meta.configure(text=getattr(self, self.board.meta)())
        self.rules.configure(text=puzzle.rules.replace("−", "-").replace("–", "-"))
        self.render()
        self.on_change()
        if self.idle_diagnostics is not None:
            self.idle_diagnostics.arm()

    def certificate_text(self):
        """What was proven about the task, in the line below the title."""
        analysis, own = self.puzzle.analysis, self.board.certificate
        if analysis.get("mathematically_unique"):
            return "Mathematisch eindeutig" + (" · Didaktisch logisch lösbar" if analysis.get("didactic_logical")
                                               else " · Didaktischer Lösungsweg offen")
        if own is not None:
            return own(self.puzzle.view) if callable(own) else own
        return ("Eindeutigkeit geprüft" if analysis.get("unique") and not analysis.get("logical_solvable")
                else "Spielregeln geprüft")

    def level_meta(self):
        return f"{self.puzzle.difficulty.capitalize()}   ·   Seed {self.puzzle.seed}   ·   {self.certificate_text()}"

    def engine_meta(self):
        return f"{self.puzzle.difficulty.capitalize()} · Partie gegen die Engine · Seed {self.puzzle.seed}"

    def cancel_game_jobs(self):
        """Stop timers and moves of the board that is about to go away."""
        self.cancel_chess_match_request()
        self.cancel_popout()
        self.cancel_board_game()
        self.cancel_maze_turn()
        self.cancel_sequence_job()
        self.cancel_memory_job()
        self.cancel_abalone_job()
        self.cancel_pentomino_drag(paint=False)

    def clear_board(self):
        self.nonogram_toolbar.pack_forget()
        self.clear_symbol_controls()
        self.close_assistance()
        self.cancel_hearts_timer()
        self.cancel_game_jobs()
        self.classic_drag = None
        self.close_chess_menu()
        self.route_drag_active=False
        self.edge_pen=False
        self.cancel_pour_animation()
        self.cancel_nonogram_clicks()
        self.reset_feedback()
        self.updating = True
        for entry in self.entries.values():
            entry.destroy()
        for widget in self.pour_widgets:
            widget.destroy()
        for widget in getattr(self,'extra_widgets',[]):widget.destroy()
        self.extra_widgets=[]
        self.pour_widgets, self.pour_rows = [], []
        self.canvas.delete("all")
        self.canvas.unbind("<Button-1>")
        self.canvas.unbind("<Double-Button-1>")
        self.canvas.unbind("<Button-3>")
        for key in ("r","R","m","M","0","1","x","X","o","O"):self.canvas.unbind(f"<KeyPress-{key}>")
        self.canvas.unbind("<B1-Motion>")
        self.canvas.unbind("<ButtonRelease-1>")
        self.canvas.unbind("<Motion>")
        self.canvas.unbind("<Leave>")
        for sequence in ("<Left>", "<Right>", "<Up>", "<Down>", "<KeyPress-space>", "<Return>", "<BackSpace>", "<Delete>"):
            self.canvas.unbind(sequence)
        self.canvas.configure(cursor="")
        self.vars = {}
        self.entries = {}
        self.diagonal_overlays={}
        self.diagonal_segments=[]
        self.cell_bgs = {}
        self.init_notes()
        self.init_history()

    def add_entry(self, key, x, y, size=38, *, borderless=False, width=None, font_size=14, entry_options=None):
        var = tk.StringVar()
        validate = self.root.register(lambda s: s == "" or s == "-" or (len(s) <= 3 and s.lstrip("-").isdigit()))
        options = dict(justify="center", relief="flat",
                         bg=PAPER, fg=ACCENT, insertbackground=ACCENT,
                         font=("Helvetica", font_size, "bold"), width=3,
                         highlightthickness=0 if borderless else 1,
                         borderwidth=0 if borderless else 2, highlightbackground=LINE,
                         highlightcolor=ACCENT, validate="key", validatecommand=(validate, "%P"))
        options.update(entry_options or {})
        entry = BoardEntry(self.canvas, textvariable=var, **options)
        window = self.canvas.create_window(x, y, window=entry, width=size if width is None else width,
                                           height=size, tags=(f"assist-field:{key}",))
        self.vars[key] = var
        self.entries[key] = entry
        var.trace_add("write", lambda *args,k=key: self.on_change(k))
        entry.bind("<Up>", lambda e: self.move(key, -1, 0))
        entry.bind("<Down>", lambda e: self.move(key, 1, 0))
        entry.bind("<Left>", lambda e: self.move(key, 0, -1))
        entry.bind("<Right>", lambda e: self.move(key, 0, 1))
        self.register_notes(key, entry, window)
        self.register_input_commit(key,entry)

    def move(self, key, dr, dc):
        try:
            r, c = map(int, key.split(","))
        except ValueError:
            return
        view = self.puzzle.view
        rows, cols = view.get("rows", view.get("size", 0)), view.get("cols", view.get("size", 0))
        for _ in range(max(rows, cols)):
            r, c = r+dr, c+dc
            if not (0 <= r < rows and 0 <= c < cols):
                return "break"
            target = f"{r},{c}"
            if target in self.entries:
                self.entries[target].focus_set()
                self.entries[target].selection_range(0, "end")
                return "break"
        return "break"

    def render(self):
        self.clear_board()
        getattr(self, self.board.render)()
        self.updating = False
        self.history_state = self.capture_history()
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)
        self.request_board_fit()
        self.update_undo_button()
        self.update_notes_button()
        self.paint_color_labels()
        if self.entries:
            next(iter(self.entries.values())).focus_set()
        else:
            self.canvas.bind('<Button-1>',lambda event:self.canvas.focus_set(),add='+')
        if self.board.edge_cursor:
            self.init_edge_cursor()
            self.canvas.bind("<Button-1>", self.hide_edge_cursor, add="+")

    def toggle_puzzle_details(self):
        self.details_visible = not self.details_visible
        if not self.details_visible:
            self.title.pack_forget()
            self.rules.pack_forget()
            self.details_button.configure(text="Titel und Regeln einblenden")
        else:
            self.title.pack(anchor="w", before=self.meta)
            self.rules.pack(anchor="w", pady=(0, 12), after=self.meta)
            self.details_button.configure(text="Titel und Regeln ausblenden")

    def resize_rules(self, event):
        width = max(250,event.width-12)
        if int(self.rules.cget('wraplength')) != width:
            self.rules.configure(wraplength=width)
        if int(self.status.cget('wraplength')) != width:
            self.status.configure(wraplength=width)
        for label in (self.hint_message, self.review_message):
            if int(label.cget("wraplength")) != width:
                label.configure(wraplength=width)

    def request_board_fit(self, event=None):
        if event is not None:
            size = event.width, event.height
            if size == self.last_canvas_size:
                return
            self.last_canvas_size = size
        if self.fit_job is not None:
            self.root.after_cancel(self.fit_job)
        self.fit_job = self.root.after_idle(self.fit_board)

    def fit_board(self):
        self.fit_job = None
        if self.puzzle is None:
            return
        self.layout_symbol_duel()
        self.layout_maze_game()
        self.layout_power_grid(self.canvas.winfo_width())
        if self.fixed_board_scale is not None:
            zoom = self.fixed_board_scale
        else:
            x1,y1,x2,y2 = self.canvas.logical_region
            width,height = self.canvas.winfo_width()-8,self.canvas.winfo_height()-8
            zoom = max(1.0,min(1.7,width/max(1,x2-x1),height/max(1,y2-y1)))
            zoom = int(zoom*100)/100
        if self.canvas.set_zoom(zoom) and not self.is_click_board():
            self.refresh_note_previews()
        self.fit_hearts_hand()

    def on_change(self,edited_key=None):
        if self.updating or self.puzzle is None or self.showing_solution:
            return
        self.clear_hint()
        if self.assist_review:
            self.clear_assist_marks()
        self.apply_change(edited_key)
        if self.assist_review and not self.busy:
            self.dismiss_error()
            self.paint_assist_review()

    def apply_change(self, edited_key):
        if edited_key is not None:
            self.answer_edited(edited_key)
        self.record_history()
        if self.busy:
            return
        if self.board.change:
            getattr(self, self.board.change)()

    def check_entries(self):
        if self.note_mode:
            self.hide_success()
            self.dismiss_error()
            self.note_status()
            return
        values = {}
        invalid = []
        for key, var in self.vars.items():
            entry = self.entries[key]
            text = var.get()
            try:
                if text:
                    value = int(text)
                    if value not in self.puzzle.model.domains[key]:
                        invalid.append(key)
                    values[key] = value
            except ValueError:
                invalid.append(key)
            bg, fg = (ACCENT, "white") if (self.puzzle.view.get("binary_paint") and text == "1") else (self.cell_bgs.get(key, PAPER), ACCENT)
            entry.configure(bg=bg, fg=fg)
            if self.puzzle.view["kind"] == "pearls":
                self.canvas.itemconfigure(f"pearl:{key}", fill=bg)
        self.refresh_note_previews()
        if self.puzzle.type_id == "fillomino":
            self.paint_fillomino(values)
        complete = all(var.get() for var in self.vars.values())
        if invalid and not complete:
            self.hide_success(reset=True)
            self.dismiss_error(reset=True)
            self.status.configure(text="Ungültige Eingabe: Beachte den erlaubten Zahlenbereich.", foreground="#9a3c30")
            return
        state,wrong = self.puzzle.check(values)
        if complete and invalid:
            wrong = invalid
            state = "wrong"
        pending = self.pending_answer(wrong) if complete else None
        if not complete:
            self.hide_success(reset=True)
            self.dismiss_error(reset=True)
            self.status.configure(text=f"{len(values)} von {len(self.vars)} Feldern ausgefüllt · vollständige Eingaben werden automatisch geprüft.", foreground=MUTED)
        elif pending is not None:
            self.hide_success()
            self.dismiss_error(reset=True)
            self.error_count = None
            self.status.configure(text="Letzte Eingabe vervollständigen …",foreground=MUTED)
        elif state == "correct":
            self.show_success()
        else:
            self.show_error_count(len(wrong))

    def toggle_solution(self):
        self.close_assistance()
        self.cancel_pentomino_drag(paint=False)
        self.finish_route_drag()
        self.cancel_pour_animation()
        self.cancel_nonogram_clicks()
        self.cancel_validation()
        self.hide_success()
        self.dismiss_error()
        self.finish_rectangle_drag()
        if self.board.solution:
            getattr(self, self.board.solution)()
        self.update_assist_buttons()
        self.update_undo_button()

    def toggle_entry_solution(self):
        if not self.showing_solution:
            self.pause_notes_for_solution()
        self.showing_solution = not self.showing_solution
        self.updating = True
        if self.showing_solution:
            self.saved_values = {k: v.get() for k, v in self.vars.items()}
            for k, var in self.vars.items():
                var.set(str(self.puzzle.solution[k]))
                bg = self.cell_bgs[k] if self.puzzle.view["kind"] == "pearls" or self.puzzle.view.get('windows') else "#e6eee5"
                self.entries[k].configure(state="readonly", readonlybackground=bg, fg=INK)
                if self.puzzle.view["kind"] == "pearls":
                    self.canvas.itemconfigure(f"pearl:{k}", fill=bg)
            self.solution_button.configure(text="Zurück zu meinen Eingaben")
            self.status.configure(text="Lösungsansicht · deine bisherigen Eingaben bleiben erhalten.", foreground=INK)
            self.reset_button.configure(state="disabled")
            if self.puzzle.type_id == "fillomino":
                self.paint_fillomino(self.puzzle.solution)
        else:
            for k, var in self.vars.items():
                self.entries[k].configure(state="normal")
                var.set(self.saved_values[k])
            self.solution_button.configure(text="Lösung ansehen")
            self.reset_button.configure(state="normal")
        self.updating = False
        self.refresh_diagonal_entries()
        if not self.showing_solution:
            self.resume_notes_after_solution()
        self.update_notes_button()
        self.refresh_note_previews()
        if not self.showing_solution:
            self.on_change()

    def reset(self):
        if self.puzzle is None or self.showing_solution or not self.board.reset:
            return
        if not messagebox.askyesno("Eingaben zurücksetzen", "Alle eigenen Eingaben und Notizen dieses Rätsels leeren?", parent=self.root):
            return
        self.hide_success(reset=True)
        self.cancel_pentomino_drag(paint=False)
        self.finish_route_drag()
        self.close_chess_menu()
        self.cancel_nonogram_clicks()
        self.cancel_validation()
        self.finish_rectangle_drag()
        getattr(self, self.board.reset)()

    def clear_entries(self):
        self.updating = True
        for var in self.vars.values():
            var.set("")
        self.clear_notes()
        self.updating = False
        if self.note_mode:
            self.set_note_mode(True)

    def reset_entries(self):
        self.clear_entries()
        self.on_change()

    def export(self):
        if self.puzzle is None:
            return
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension=".json",
            initialfile=f"{self.puzzle.type_id}-{self.puzzle.seed}.json", filetypes=[("JSON", "*.json")])
        if not path:
            return
        # Export is deliberately spoiler-free; CLI --show-solution is explicit.
        try:
            with open(path, "w", encoding="utf-8") as stream:
                json.dump(self.puzzle.export(), stream, ensure_ascii=False, indent=2)
        except OSError as exc:
            messagebox.showerror("Speichern fehlgeschlagen", str(exc), parent=self.root)

    def close(self):
        self.cancel_symbol_timer()
        self.cancel_game_jobs()
        if self.settings_window is not None:save_preferences(self.preferences,self.preferences_file)
        self.close_chess_menu()
        self.cancel_pour_animation()
        if self.idle_diagnostics is not None:
            self.idle_diagnostics.close()
        self.cancel_nonogram_clicks()
        self.cancel_validation()
        self.stop_confetti()
        if self.fit_job is not None:
            self.root.after_cancel(self.fit_job)
            self.fit_job = None
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()


def run(type_id="random", seed=None, difficulty="schwer", *, diagnose_idle=None, cat_size=6, pipe_size=5, ones_size=None):
    root = tk.Tk()
    app = App(root, type_id, seed, difficulty, cat_size=cat_size, pipe_size=pipe_size, ones_size=ones_size)
    if diagnose_idle is not None:
        from .idle_diagnostics import IdleDiagnostics
        app.idle_diagnostics = IdleDiagnostics(app, diagnose_idle)
    root.mainloop()
