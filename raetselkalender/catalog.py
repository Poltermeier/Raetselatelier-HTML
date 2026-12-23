from dataclasses import dataclass
from importlib.util import find_spec
import random
import secrets
import time

from . import generators as g
from . import calendar_generators as calendar
from . import new_calendar_generators as extra
from .pouring import pouring
from .nest_tens_generators import easter_nest, tens_grid
from . import route_generators as routes
from . import logic_generators as logic
from .cats import cats
from .jump_puzzle import jump_puzzle
from .shikaku import shikaku
from .spring_generators import window_sudoku,lanterns,hitori,treasure_logic
from .contact import contact
from .maze_puzzles import arrow_maze,chess_maze
from .card_code_matches import sets_puzzle,mastermind,matchsticks
from .moving_games import solitaire,water_sort
from .freecell import freecell
from .klondike import TITLE as KLONDIKE_TITLE, klondike
from .hearts import HEARTS_LEVELS, hearts
from .mahjong import mahjong
from .line_generators import abknicker,light_rays
from .workshop_games import cryptogram,target24,circuits,row_shift
from .pentomino import pentomino
from .word_games import WORD_VERSIONED_TYPES, wortspur, buchstabenwerkstatt, wortring
from .long_word_puzzles import schlaengelwort, woerter_im_wort
from .suchsel import suchsel
from .track_puzzle import track
from .laser_puzzle import TITLE as LASER_TITLE, laser_lab
from .skyscrapers import TITLE as SKYSCRAPER_TITLE, skyscrapers
from .word_lattice import wortgeflecht
from .gruppen import VERSION as GRUPPEN_VERSION, gruppen
from .ermittlungsakte import ermittlungsakte
from .pipes import pipes,PIPE_SIZES
from .solver import SearchLimit
from .difficulty import CLASSIC_LEVELS, GRADED_TYPES, GIVENS_PER_LEVEL, STANDARD_LEVELS, THREE_LEVELS, measure_difficulty, tune_difficulty
from .puzzle import LogicalProofMissing
from .sudoku_patterns import SUDOKU_PATTERN_TYPES, has_cyclic_pattern
from .chess_engine import CHESS_GENERATION_BUDGET,CHESS_PUZZLE_TITLE,stockfish_path,stockfish_missing_message
from .classic_puzzles import VERSIONED_GRIDS, arithmetic_chaos, divisions, magic_square, maze, professions
from .new_puzzles import distance, sum_product, twiddle
from .friedman import friedman
from .fillomino import fillomino
from .placement_puzzles import chess_placement, harakiri
from .spatial_puzzles import SPATIAL_TITLES, aquarium, battleships, galaxies
from .network_puzzles import NETWORK_TITLES, TOPOLOGY_FAMILIES, power_grid, topology
from .switch_matrix import switch_matrix
from .planning import GENERATORS as PLAN_GENERATORS, TITLES as PLAN_TITLES
from .rotate_rings import rotate_rings
from .meta_logic import GENERATORS as META_GENERATORS, TITLES as META_TITLES, VERSIONED_META_TYPES
from .discovery_puzzles import GENERATORS as DISCOVERY_GENERATORS, TITLES as DISCOVERY_TITLES
from .picture_nonogram import PICTURE_TITLE, PICTURE_TYPE, picture_nonogram
from .logic_lab import DIVISOR_LEVELS, GENERATORS as LAB_GENERATORS, TITLES as LAB_TITLES


def chess_puzzle(seed, difficulty):
    # Loading the catalog must also work before source dependencies are installed.
    from .chess_puzzle import chess_puzzle as generate_chess
    return generate_chess(seed, difficulty)


@dataclass(frozen=True)
class PuzzleType:
    id: str
    title: str
    generator: object = None
    clarification: str = ""
    dependency: str = ""

    @property
    def unavailable_reason(self):
        if self.generator is None:
            return f"{self.title}: Regeln noch offen. {self.clarification}"
        if self.dependency and find_spec(self.dependency) is None:
            return (f"{self.title} benötigt das Python-Paket '{self.dependency}'. "
                    "Im Projektordner mit demselben Python installieren:\n"
                    "python -m pip install .\nDanach das Programm neu starten. "
                    "Die übrigen Rätsel bleiben spielbar.")
        if self.id=='schachraetsel' and stockfish_path() is None:return stockfish_missing_message()
        return ""

    @property
    def available(self):
        return not self.unavailable_reason

    @property
    def availability_label(self):
        if self.available:
            return "spielbar"
        if self.id=='schachraetsel' and find_spec(self.dependency) is not None:return "Engine fehlt"
        return "Paket fehlt" if self.generator is not None else "Regeln offen"


CATALOG = [
    *(PuzzleType(type_id, title, DISCOVERY_GENERATORS[type_id]) for type_id, title in DISCOVERY_TITLES.items()),
    *(PuzzleType(type_id, title, META_GENERATORS[type_id]) for type_id, title in META_TITLES.items()),
    *(PuzzleType(type_id, title, LAB_GENERATORS[type_id]) for type_id, title in LAB_TITLES.items()),
    PuzzleType("spiral-galaxien", SPATIAL_TITLES["spiral-galaxien"], galaxies),
    PuzzleType("aquarium", SPATIAL_TITLES["aquarium"], aquarium),
    PuzzleType("battleships", SPATIAL_TITLES["battleships"], battleships),
    PuzzleType("netzwerktopologie", NETWORK_TITLES["netzwerktopologie"], topology),
    PuzzleType("stromnetz", NETWORK_TITLES["stromnetz"], power_grid),
    PuzzleType("schaltmatrix", "Schaltmatrix", switch_matrix),
    PuzzleType("distance", "Distanz", distance),
    PuzzleType("fillomino", "Fillomino", fillomino),
    PuzzleType("harakiri", "Harakiri", harakiri),
    PuzzleType("schachaufstellung", "Schachaufstellung", chess_placement),
    PuzzleType("friedman-zahlen", "Friedman Zahlen", friedman),
    PuzzleType("summe-produkt", "Summe Produkt", sum_product),
    PuzzleType("twiddle", "Twiddle", twiddle),
    *(PuzzleType(key, PLAN_TITLES[key], generator) for key, generator in PLAN_GENERATORS.items()),
    PuzzleType("rotate-rings", "Rotate Rings", rotate_rings),
    PuzzleType("rechenfreude", "Rechenfreude", g.arithmetic),
    PuzzleType("perlenschnursudoku", "Perlenschnursudoku", g.pearls),
    PuzzleType("kistenguck", "Kistenguck", calendar.kistenguck),
    PuzzleType("breite-plus-hoehe", "Breite Plus Höhe", calendar.rectangles),
    PuzzleType("mein-guter-nachbar", "Mein guter Nachbar", calendar.neighbors),
    PuzzleType("binaersystem", "Binärsystem", g.binary),
    PuzzleType("beziehungskiste", "Beziehungskiste", calendar.relationship),
    PuzzleType("denk-denk", "Denk Denk", calendar.kenken),
    PuzzleType("kakuro-sudoku", "Kakuro Sudoku", calendar.kakuro),
    PuzzleType("camping", "Camping", g.camping),
    PuzzleType("kropki-sudoku", "Kropki Sudoku", g.kropki),
    PuzzleType("windrose", "Windrose", calendar.windrose),
    PuzzleType("rinjin-sudoku", "Rinjin-Sudoku", calendar.rinjin),
    PuzzleType("nonogramm", "Zahlen Nonogramm", g.nonogram),
    PuzzleType(PICTURE_TYPE, PICTURE_TITLE, picture_nonogram),
    PuzzleType("bienensudoku", "Bienensudoku", calendar.bees),
    PuzzleType("pontifex-hashikake", "Pontifex Hashikake", g.hashi),
    PuzzleType("kombinationsschloss", "Kombinationsschloss", calendar.combination_lock),
    PuzzleType("denk-denk-pyramide", "Denk Denk Pyramide", calendar.pyramid),
    PuzzleType("crossie", "Crossie", calendar.crossie),
    PuzzleType("sudoku", "Klassisches Sudoku", g.classic_sudoku),
    PuzzleType("formen-sudoku", "Formen Sudoku", calendar.jigsaw),
    PuzzleType("hidato", "Hidato", g.hidato),
    PuzzleType("lauter-einser-und-zweier", "Lauter Einser und Zweier", calendar.ones_twos),
    PuzzleType('mini-sudoku', 'Mini-Sudoku', extra.mini_sudoku),
    PuzzleType('strassen', 'Straßen', extra.streets),
    PuzzleType('kaesekaestchen', 'Käsekästchen', extra.cheese),
    PuzzleType('tuer-an-tuer-sudoku', 'Tür an Tür – Sudoku X', extra.doors),
    PuzzleType('von-1-bis-9', 'Von 1 bis 9', extra.one_to_nine),
    PuzzleType('optimal-umgefuellt', 'Optimal umgefüllt', pouring),
    PuzzleType('osternest-sudoku', 'Osternest Sudoku', easter_nest),
    PuzzleType('zehnergitter', 'Zehnergitter', tens_grid),
    PuzzleType('slitherlink', 'Slitherlink', routes.slitherlink),
    PuzzleType('killer-sudoku', 'Killer-Sudoku', logic.killer_sudoku),
    PuzzleType('numberlink', 'Numberlink', routes.numberlink),
    PuzzleType('gleisbau', 'Gleisbau', track),
    PuzzleType('hochhaeuser', SKYSCRAPER_TITLE, skyscrapers),
    PuzzleType('laserlabor', LASER_TITLE, laser_lab),
    PuzzleType('country-road', 'Country Road', routes.country_road),
    PuzzleType('minesweeper', 'Minesweeper', logic.minesweeper),
    PuzzleType('ripple-effect', 'Ripple Effect', logic.ripple_effect),
    PuzzleType('katzensuche', 'Katzensuche', cats),
    PuzzleType('logic-equations', 'Logic Equations', logic.logic_equations),
    PuzzleType('jump-puzzle', 'Jump Puzzle', jump_puzzle),
    PuzzleType('schachraetsel', CHESS_PUZZLE_TITLE, chess_puzzle, dependency='chess'),
    PuzzleType('shikaku', 'Shikaku', shikaku),
    PuzzleType("suguru", "Suguru", g.suguru),
    PuzzleType("tatami", "Tatami", calendar.tatami),
    PuzzleType("kontakt", "Kontakt", contact),
    PuzzleType("fensterkreuz-sudoku", "Fensterkreuz Sudoku X", window_sudoku),
    PuzzleType("leo-laternenmann", "Leo Laternenmann", lanterns),
    PuzzleType("hitori", "Hitori", hitori),
    PuzzleType("schatzkisten-logik", "Schatzkisten-Logik", treasure_logic),
    PuzzleType("pfeil-labyrinth", "Pfeil-Labyrinth", arrow_maze),
    PuzzleType("schach-labyrinth", "Schach-Labyrinth", chess_maze),
    PuzzleType("sets", "Sets", sets_puzzle),
    PuzzleType("superhirn", "Superhirn", mastermind),
    PuzzleType("solitaer", "Solitär", solitaire),
    PuzzleType("freecell", "FreeCell", freecell),
    PuzzleType("klondike", KLONDIKE_TITLE, klondike),
    PuzzleType("hearts", "Hearts", hearts),
    PuzzleType("mahjong", "Mahjong", mahjong),
    PuzzleType("streichholzraetsel", "Streichholzrätsel", matchsticks),
    PuzzleType("water-sort", "Water Sort", water_sort),
    PuzzleType("abknicker", "Abknicker", abknicker),
    PuzzleType("lichtstrahl", "Lichtstrahl", light_rays),
    PuzzleType('kryptogramm','Kryptogramm',cryptogram),
    PuzzleType('vier-zahlen-ein-ziel','Vier Zahlen – ein Ziel',target24),
    PuzzleType('logikschaltungen','Logikschaltungen',circuits),
    PuzzleType('pentomino-puzzle','Pentomino Puzzle',pentomino),
    PuzzleType('row-shift','Row Shift',row_shift),
    PuzzleType('pipes','Pipes',pipes),
    PuzzleType('wortspur', 'Wordle', wortspur),
    PuzzleType('buchstabenwerkstatt', 'Spelling Bee', buchstabenwerkstatt),
    PuzzleType('wortring', 'Wortring', wortring),
    PuzzleType('schlaengelwort', 'Schlängelwort', schlaengelwort),
    PuzzleType('wortgeflecht', 'Wortgeflecht', wortgeflecht),
    PuzzleType('suchsel', 'Suchsel', suchsel),
    PuzzleType('woerter-im-wort', 'Wörter im Wort', woerter_im_wort),
    PuzzleType('gruppen', 'Gruppen', gruppen),
    PuzzleType('ermittlungsakte', 'Ermittlungsakte', ermittlungsakte),
    PuzzleType("magisches-quadrat", "Magisches Quadrat", magic_square),
    PuzzleType("handwerklich-begabt", "Handwerklich begabt", professions),
    PuzzleType("labyrinth", "Labyrinth", maze),
    PuzzleType("teilbarkeit", "Teilbarkeit", divisions),
    PuzzleType("rechenchaos", "Rechenchaos", arithmetic_chaos),
]
BY_ID = {p.id: p for p in CATALOG}
THREE_LEVEL_TYPES = {"hochhaeuser", "laserlabor"}
BY_ID["distanz"] = BY_ID["distance"]
BY_ID["karakiri"] = BY_ID["harakiri"]
BY_ID["wordle"] = BY_ID["wortspur"]
BY_ID["spelling-bee"] = BY_ID["buchstabenwerkstatt"]
# Keep older command lines and exported type IDs usable.
BY_ID["katzenraetsel"] = BY_ID["katzensuche"]
BY_ID["rechenfreunde"] = BY_ID["rechenfreude"]
LEGACY_ONES_SIZES = {f"lauter-einser-und-zweier-{n}x{n}": n for n in (5, 6)}
for alias in LEGACY_ONES_SIZES:
    BY_ID[alias] = BY_ID["lauter-einser-und-zweier"]


def puzzle_levels(type_id):
    if type_id in META_TITLES:
        return STANDARD_LEVELS
    if type_id == "hearts":
        return HEARTS_LEVELS
    item = BY_ID.get(type_id)
    if item and item.id == "gemeinsamer-teiler":
        return DIVISOR_LEVELS
    if item and item.id in THREE_LEVEL_TYPES:
        return THREE_LEVELS
    return CLASSIC_LEVELS if type_id == "random" or item and item.id in GRADED_TYPES | DISCOVERY_TITLES.keys() else STANDARD_LEVELS


def random_puzzle_type(seed, difficulty):
    choices = [p.id for p in CATALOG if p.available and p.id != "hearts" and difficulty in puzzle_levels(p.id)]
    return random.Random(seed).choice(choices)


def generate(type_id="random", seed=None, difficulty="schwer", *, size=None, family=None, wager_version=None, wager_scenario=None, circuit_version=None, meta_version=None, snake_version=None, sudoku_version=None, bee_version=None, picture_version=None, classic_grid_version=None, intervals_version=None, word_version=None, gruppen_version=None, on_attempt=None):
    levels = puzzle_levels(type_id)
    if difficulty not in levels:
        raise ValueError("Schwierigkeit muss eine der folgenden Stufen sein: " + ", ".join(levels))
    if seed is None:
        seed = secrets.randbits(48)
    if type(seed) is not int:
        raise ValueError("Seed muss eine ganze Zahl sein")
    if type_id == "random":
        # Only playable types; pending rules must never produce a different puzzle.
        type_id = random_puzzle_type(seed, difficulty)
    if type_id not in BY_ID:
        raise ValueError(f"Unbekannter Rätseltyp: {type_id}")
    item = BY_ID[type_id]
    if size is None:
        size = LEGACY_ONES_SIZES.get(type_id)
    if size is not None:
        valid = type(size) is int and (
            item.id == "katzensuche" and 4 <= size <= 10
            or item.id == "pipes" and size in PIPE_SIZES
            or item.id == "lauter-einser-und-zweier" and size in (5, 6))
        if not valid:
            raise ValueError("Größenauswahl: Katzensuche 4–10, Lauter Einser und Zweier 5 oder 6, Pipes 4, 5, 7, 10, 12, 15 oder 20")
    if family is not None and (item.id != "netzwerktopologie" or type(family) is not str or family not in TOPOLOGY_FAMILIES):
        raise ValueError("Unbekannte Netzform")
    options = {}
    if classic_grid_version is not None:
        if item.id not in VERSIONED_GRIDS or type(classic_grid_version) is not int or not 1 <= classic_grid_version <= 3:
            raise ValueError("Unbekannte Gitterversion")
        options["classic_grid_version"] = classic_grid_version
    if picture_version is not None:
        if item.id != PICTURE_TYPE or type(picture_version) is not int or not 1 <= picture_version <= 5:
            raise ValueError("Unbekannte Motiv-Version")
        options["picture_version"] = picture_version
    if meta_version is not None:
        maximum = 3 if item.id == "regelmutation" else 2
        if item.id not in VERSIONED_META_TYPES or type(meta_version) is not int or not 1 <= meta_version <= maximum:
            raise ValueError("Unbekannte Rätselversion")
        options["meta_version"] = meta_version
    if circuit_version is not None:
        if item.id != "logikschaltungen" or type(circuit_version) is not int or circuit_version not in (1, 2):
            raise ValueError("Unbekannte Schaltungsversion")
        options["circuit_version"] = circuit_version
    if snake_version is not None:
        if item.id != "schlaengelwort" or type(snake_version) is not int or snake_version not in (1, 2):
            raise ValueError("Unbekannte Schlängelwort-Version")
        options["snake_version"] = snake_version
    if intervals_version is not None:
        if item.id != "woerter-im-wort" or type(intervals_version) is not int or intervals_version not in (1, 2, 3):
            raise ValueError("Unbekannte Wörter-im-Wort-Version")
        options["intervals_version"] = intervals_version
    if sudoku_version is not None:
        if item.id not in SUDOKU_PATTERN_TYPES or type(sudoku_version) is not int or not 1 <= sudoku_version <= (3 if item.id in GIVENS_PER_LEVEL else 2):
            raise ValueError("Unbekannte Sudoku-Version")
    if item.id in ("rinjin-sudoku", "kakuro-sudoku"):
        options["sudoku_version"] = sudoku_version or 2
    if bee_version is not None:
        if item.id != "buchstabenwerkstatt" or type(bee_version) is not int or bee_version not in (2, 3, 4):
            raise ValueError("Unbekannte Spelling-Bee-Version")
        options["bee_version"] = bee_version
    if word_version is not None:
        if item.id not in WORD_VERSIONED_TYPES or type(word_version) is not int or word_version not in (1, 2):
            raise ValueError("Unbekannte Wortlistenversion")
        options["word_version"] = word_version
    if gruppen_version is not None:
        # Only the current catalog exists. Older checkpoints fail here and the
        # browser offers to start the puzzle again.
        if item.id != "gruppen" or gruppen_version != GRUPPEN_VERSION:
            raise ValueError("Unbekannte Gruppen-Version")
    if wager_version is not None:
        if item.id != "wettlogik" or type(wager_version) is not int or wager_version not in (1, 2, 3, 4):
            raise ValueError("Unbekannte Szenarioversion")
        options["wager_version"] = wager_version
    if wager_scenario is not None:
        if item.id != "wettlogik" or type(wager_scenario) is not str or wager_version in (1, 2):
            raise ValueError("Unbekanntes Szenario")
        options["wager_scenario"] = wager_scenario
    if size is not None:
        options["size"] = size
    if family is not None:
        options["family"] = family
    if not item.available:
        raise ValueError(item.unavailable_reason)
    retries = random.Random(seed)
    deadline = time.monotonic() + (CHESS_GENERATION_BUDGET if item.id == "schachraetsel" else 20)
    for attempt in range(3 if item.id == "schachraetsel" else 32):
        candidate_seed = seed if attempt == 0 else retries.getrandbits(48)
        if on_attempt is not None:
            on_attempt(attempt+1, candidate_seed)
        try:
            generator_level = "schwer" if item.id in GRADED_TYPES else difficulty
            puzzle = item.generator(candidate_seed, generator_level, **options)
            if item.id in SUDOKU_PATTERN_TYPES and sudoku_version != 1:
                if has_cyclic_pattern(puzzle.solution, puzzle.view["size"]):
                    raise LogicalProofMissing("Das Sudoku-Gitter hat zyklische Zeilen oder Spalten.")
                puzzle.view["sudoku_version"] = sudoku_version or (3 if item.id in GIVENS_PER_LEVEL else 2)
            if item.id in GRADED_TYPES:
                bounds = GIVENS_PER_LEVEL[item.id][difficulty] if puzzle.view.get("sudoku_version") == 3 else None
                tune_difficulty(puzzle, difficulty, deadline=min(deadline, time.monotonic()+1.5),
                                bounds=bounds, bounds_deadline=deadline)
        except LogicalProofMissing:
            if time.monotonic() > deadline:
                break
            continue
        if item.id in GRADED_TYPES or puzzle.view.get("circuit_version") == 2:
            try:
                puzzle.analysis["difficulty_metrics"] = measure_difficulty(
                    puzzle, deadline=time.monotonic() + 0.75)
            except SearchLimit:
                puzzle.analysis["difficulty_metrics_status"] = "timeout"
        puzzle.seed = seed
        puzzle.analysis.update(generation_attempts=attempt+1, generation_seed=candidate_seed)
        return puzzle
    raise ValueError(f"{item.title}: Kein Rätsel mit vollständigem Lösungsweg ohne Raten im Versuchslimit gefunden")
