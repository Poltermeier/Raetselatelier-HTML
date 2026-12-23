"""What each kind of board brings to the shared window.

The window calls these methods by name, so a new kind needs one entry here and a module with the methods.
"""
from dataclasses import dataclass, replace

NOTES = "Notizen aktiv · "


def chess_certificate(view):
    return "Matt & Stockfish geprüft" if view["task"] == "mate" else "Stockfish geprüft"


@dataclass(frozen=True)
class Board:
    render: str = "render_grid"
    # Runs after every entry. Games without entries leave it out and are not saved.
    change: str | None = "check_entries"
    # Redraws a board that is played by clicking instead of typing.
    paint: str | None = None
    # Left out when a board offers no solution or cannot be cleared.
    solution: str | None = "toggle_entry_solution"
    reset: str | None = "reset_entries"
    # Line below the title.
    meta: str = "level_meta"
    certificate: object = None
    # Extra state for undo, saved games and the comparison of two answers.
    capture: str | None = None
    restore: str | None = None
    signature: str = "entry_signature"
    # Ends a selection before undo or redo changes the board.
    settle: str | None = None
    notes: bool = True
    note_status: str | None = None
    edge_cursor: bool = False


def click_board(render, paint, change="on_click_board_change", **options):
    return Board(render, change, paint, "toggle_click_solution", **options)


def game(render, meta, **options):
    return Board(render, None, solution=options.pop("solution", None), reset=None, meta=meta, **options)


ACTIVITY = Board("render_activity", "on_activity_change", solution="toggle_activity_solution", reset="reset_activity",
                 certificate="Spielregeln geprüft", capture="capture_activity", restore="restore_activity",
                 signature="activity_signature", settle="settle_activity")
CROSSES = NOTES + "Felder anklicken zum manuellen Durchstreichen. Automatische Kreuze folgen deinen Auswahlen."
MATRIX = click_board("render_matrix", "paint_matrix", "on_matrix_change", note_status=CROSSES)
TWO_STATE = click_board("render_two_state", "paint_two_state")

BOARDS = {
    "grid": Board(),
    "cheese": Board(),
    "diagram": Board("render_diagram"),
    "pearls": Board("render_pearls"),
    "kakuro": Board("render_kakuro"),
    "harakiri": Board("render_harakiri"),
    "distance": Board("render_distance"),
    "skyline": Board("render_skyline", "on_skyline_change"),
    "arithmetic": Board("render_arithmetic"),
    "lock": Board("render_lock", "on_lock_change", solution="toggle_lock_solution", notes=False),
    "rectangles": Board("render_rectangles", "on_rectangle_change", solution="toggle_rectangle_solution",
                        reset="reset_rectangles", capture="capture_rectangles", restore="restore_rectangles",
                        signature="rectangle_signature", notes=False, edge_cursor=True),
    "hashi": click_board("render_hashi", "paint_hashi", reset="reset_hashi", capture="capture_hashi",
                         restore="restore_hashi", edge_cursor=True),
    "routes": click_board("render_routes", "paint_routes", "on_routes_change", edge_cursor=True,
                          note_status=NOTES + "Kanten oder Zwischenräume anklicken zum Durchstreichen."),
    "nest": click_board("render_nest", "paint_nest"),
    "mines": click_board("render_mines", "paint_mines"),
    "laser": click_board("render_laser", "paint_laser", "on_laser_change"),
    "cats": MATRIX,
    "matrix": MATRIX,
    "binary-symbols": click_board("render_symbol_grid", "paint_symbol_grid", "on_symbol_change"),
    "treasure": click_board("render_treasure", "paint_treasure", "on_treasure_change",
                            note_status=NOTES + "Kisten anklicken zum manuellen Durchstreichen."),
    "picture-nonogram": click_board("render_grid", "paint_nonogram", "update_nonogram", reset="reset_nonogram",
                                    meta="picture_meta", notes=False),
    "pouring": Board("render_pouring", "on_pour_change", solution="toggle_pour_solution", reset="reset_pouring",
                     certificate="Optimalität geprüft", capture="capture_pouring", restore="restore_pouring",
                     signature="pour_signature", notes=False),
    "jump": Board("render_jump", "on_jump_change", solution="toggle_strategy_solution", reset="reset_jump",
                  certificate="Optimalität geprüft", capture="capture_jump", restore="restore_jump",
                  signature="jump_signature", notes=False),
    "chess": Board("render_chess", "on_chess_change", solution="toggle_strategy_solution", reset="reset_chess",
                   certificate=chess_certificate, capture="capture_chess", restore="restore_chess",
                   signature="chess_signature", notes=False),
    "logic-lab": Board("render_logic_lab", "on_lab_change", solution="toggle_logic_lab_solution", reset="reset_logic_lab"),
    "activity": ACTIVITY,
    "maze-game": game("render_maze_game", "maze_meta", solution="toggle_maze_solution"),
    "chess-match": game("render_chess_match", "chess_match_meta"),
    "popout": game("render_popout", "popout_meta", certificate="Spielregeln geprüft"),
    "strategy-game": game("render_board_game", "engine_meta"),
    "abalone": game("render_abalone", "engine_meta"),
    "sequence": game("render_sequence", "sequence_meta"),
    "memory-game": game("render_memory_game", "memory_meta"),
    "symbol-duel": game("render_symbol_duel", "symbol_duel_meta"),
}

# Puzzle types that differ from other boards of their kind.
TYPE_BOARDS = {
    "camping": click_board("render_camping", "paint_camping"),
    "kistenguck": click_board("render_boxes", "paint_boxes"),
    "nonogramm": click_board("render_grid", "paint_nonogram", "update_nonogram", reset="reset_nonogram"),
    "binaersystem": TWO_STATE,
    "kaesekaestchen": replace(TWO_STATE, note_status=NOTES + "Freie Felder anklicken für X, O oder X,O. "
                                                             "Erneut auf Notizen klicken beendet den Modus."),
    "hearts": replace(ACTIVITY, solution=None),
}


def board_for(puzzle):
    return TYPE_BOARDS.get(puzzle.type_id) or BOARDS[puzzle.view["kind"]]
