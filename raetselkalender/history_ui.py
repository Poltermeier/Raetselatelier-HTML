"""Undo user edits across numeric, note, click and border input."""
from copy import deepcopy

# Boards on which one entry forces others and visible clues expose a contradiction.
# Guesses with feedback, revealed clues, single answers and move sequences do not qualify.
ASSUMPTION_TYPES = frozenset("""
abknicker aquarium battleships beziehungskiste bienensudoku bild-nonogramm binaersystem breite-plus-hoehe
camping country-road crossie denk-denk denk-denk-pyramide distance einsteinraetsel farbenkarte
fensterkreuz-sudoku fillomino formen-sudoku gleisbau h2o harakiri hidato hitori kaesekaestchen kakuro-sudoku
katzensuche killer-sudoku kistenguck kontakt kropki-sudoku kryptogramm lauter-einser-und-zweier
leo-laternenmann lichtstrahl logic-equations logikschaltungen luegnerdorf magisches-quadrat
mein-guter-nachbar minesweeper mini-sudoku netzwerktopologie nonogramm numberlink osternest-sudoku
pentomino-puzzle perlenschnursudoku pipes pontifex-hashikake rinjin-sudoku ripple-effect schachaufstellung
shikaku slitherlink spiral-galaxien strassen stromnetz sudoku suguru tatami teilbarkeit
tuer-an-tuer-sudoku von-1-bis-9 windrose zehnergitter zeitliniendetektiv
""".split())

class HistoryUI:
    def init_history(self):
        self.undo_stack = []
        self.redo_stack = []
        self.branch_state = None
        self.history_state = None
        self.history_restoring = False
        self.border_drag_active = False
        self.route_drag_active = False

    def capture_history(self):
        rectangles = self.puzzle and self.puzzle.view["kind"] == "rectangles"
        hashi = self.puzzle and self.puzzle.view["kind"] == "hashi"
        state = dict(values={} if rectangles else {k: v.get() for k, v in self.vars.items()},
                    notes={k: v.get() for k, v in self.note_vars.items()},
                    borders=set(self.borders) if rectangles else set(),
                    directions=dict(self.hashi_directions) if hashi else {})
        if self.puzzle and self.puzzle.view['kind'] == 'pouring':
            state['pour_rows'] = self.pour_row_values()
        if self.puzzle and self.puzzle.view['kind']=='jump':
            state['jump_path']=self.jump_path.copy()
        if self.puzzle and self.puzzle.view['kind']=='chess':
            state['chess_move']=self.chess_move
        if self.puzzle and self.puzzle.view['kind']=='activity':
            state['activity']=deepcopy(self.activity_state)
        return state

    def update_undo_button(self):
        if hasattr(self, "undo_button"):
            active = bool(self.undo_stack) and not self.busy and not self.showing_solution and self.nonogram_lives != 0
            self.undo_button.configure(state="normal" if active else "disabled")
        if hasattr(self, "redo_button"):
            active = bool(self.redo_stack) and not self.busy and not self.showing_solution and self.nonogram_lives != 0
            self.redo_button.configure(state="normal" if active else "disabled")
            self.update_branch_buttons()

    def branch_supported(self):
        # Returning to an earlier board would restore lost lives.
        return bool(self.puzzle and self.puzzle.type_id in ASSUMPTION_TYPES and self.nonogram_lives is None)

    def update_branch_buttons(self):
        available = self.branch_supported() and not self.busy and not self.showing_solution
        trying = self.branch_state is not None
        self.branch_button.configure(
            text="Zurück zum Zwischenstand" if trying else "Annahme testen",
            style="NotesOn.TButton" if trying else "TButton", state="normal" if available else "disabled")
        self.branch_keep_button.configure(state="normal" if available and trying else "disabled")

    def toggle_branch(self):
        """Remember the board, or return to it as one step that can be undone."""
        if self.busy or self.showing_solution or not self.branch_supported():
            return
        self.settle_history_input()
        if self.branch_state is None:
            self.branch_state = self.capture_history()
            text = self.discovery_text("Zwischenstand gemerkt. Probiere deine Annahme aus und kehre bei Bedarf zurück.",
                                       "Position saved. Try your assumption and return here if it fails.")
        else:
            state, self.branch_state = self.branch_state, None
            if state != self.history_state:
                self.undo_stack.append(self.history_state)
                self.redo_stack.clear()
                self.restore_history(state)
            text = self.discovery_text("Der gemerkte Zwischenstand ist wiederhergestellt.",
                                       "The saved position has been restored.")
        self.update_branch_buttons()
        self.status.configure(text=text, foreground="#233a32")

    def keep_branch(self):
        if self.branch_state is not None and not self.busy:
            self.branch_state = None
            self.update_branch_buttons()
            self.status.configure(text=self.discovery_text("Annahme übernommen. Der Zwischenstand ist verworfen.",
                                                           "Assumption kept. The saved position is discarded."),
                                  foreground="#233a32")

    def settle_history_input(self):
        """Finish or cancel input that is still in progress before the board changes."""
        if getattr(self, 'pentomino_drag', None) is not None:
            self.cancel_pentomino_drag()
        self.finish_route_drag(cancel=True)
        self.cancel_nonogram_clicks()
        self.cancel_validation()
        if self.puzzle.view['kind'] == 'activity':
            self.cancel_pour_animation()
            self.activity_selected = None
        if self.border_drag_active:
            self.finish_rectangle_drag()

    def record_history(self):
        if (self.history_state is None or self.updating or self.showing_solution
                or self.history_restoring or self.route_drag_active):
            return
        state = self.capture_history()
        if state != self.history_state:
            self.undo_stack.append(self.history_state)
            self.redo_stack.clear()
            self.history_state = state
        self.update_undo_button()

    def undo_last(self, event=None):
        if self.busy or self.showing_solution or self.nonogram_lives == 0:
            return "break"
        if getattr(self,'pentomino_drag',None) is not None:
            self.cancel_pentomino_drag();return 'break'
        if self.route_drag_active:
            self.finish_route_drag(cancel=True)
            return 'break'
        if getattr(self, 'nonogram_click_jobs', {}):
            self.cancel_nonogram_clicks()
            return "break"
        self.cancel_validation()
        if self.puzzle and self.puzzle.view['kind']=='activity':
            self.cancel_pour_animation();self.activity_selected=None
        if self.puzzle and self.puzzle.view['kind'] == 'pouring':
            self.cancel_pour_animation()
            if not self.undo_stack:
                self.on_pour_change()
                return 'break'
        if self.border_drag_active:
            self.finish_rectangle_drag()
            return "break"
        if not self.undo_stack:
            return "break"
        self.redo_stack.append(self.history_state)
        self.restore_history(self.undo_stack.pop())
        return "break"

    def redo_last(self, event=None):
        if self.busy or self.showing_solution or self.nonogram_lives == 0 or not self.redo_stack:
            return "break"
        self.settle_history_input()
        if self.redo_stack:
            self.undo_stack.append(self.history_state)
            self.restore_history(self.redo_stack.pop())
        return "break"

    def restore_history(self, state):
        self.close_chess_menu()
        active_notes = self.note_mode
        self.history_restoring = True
        self.updating = True
        if active_notes:
            self.set_note_mode(False)
        if self.puzzle.view['kind'] == 'pouring':
            self.set_pour_rows(state['pour_rows'])
        if self.puzzle.view['kind']=='jump':
            self.jump_path=state['jump_path'].copy()
        if self.puzzle.view['kind']=='chess':
            self.chess_move=state['chess_move'];self.chess_selected=None
        if self.puzzle.view['kind']=='activity':self.activity_state=deepcopy(state['activity'])
        for key, value in state["values"].items():
            self.vars[key].set(value)
        for key, value in state["notes"].items():
            self.note_vars[key].set(value)
        if self.puzzle.view["kind"] == "rectangles":
            self.borders = set(state["borders"])
            self.refresh_borders()
        if self.puzzle.view["kind"] == "hashi":
            self.hashi_directions = dict(state["directions"])
        self.updating = False
        if active_notes:
            self.set_note_mode(True)
        self.history_state = state
        self.on_change()
        self.history_restoring = False
        self.update_undo_button()
