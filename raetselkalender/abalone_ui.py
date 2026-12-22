"""Abalone board: select a row of marbles, then tap a marked cell."""
from math import atan2, cos, hypot, pi, sin, sqrt
from secrets import randbits

from .abalone import CELLS, COORDS, DIRECTIONS, ENGINE, NEIGHBORS, PLAYER, TO_WIN, AbaloneGame, group_line, group_move
from .puzzle import Puzzle
from .solver import Model

ABALONE_TITLES = {"abalone": "Abalone"}
RULES = ("Schiebe sechs Kugeln der Engine vom Brett. Du spielst Blau und beginnst. Wähle eine eigene Kugel oder zwei bis "
         "drei in einer Reihe und tippe dann auf ein markiertes Feld. Eine Gruppe rückt um ein Feld in ihrer Richtung "
         "oder seitlich auf freie Felder. In Reihenrichtung schiebst du gegnerische Kugeln weg, wenn du mehr Kugeln "
         "hast als sie und hinter ihnen Platz oder der Brettrand ist: zwei gegen eine, drei gegen eine oder zwei.")
INK, BLUE, RED = "#233a32", "#286393", "#b24451"
STEP, RADIUS, CENTER_X, CENTER_Y = 38, 17, 179, 206
MOVE_COLOR, PUSH_COLOR = "#3fb27f", "#f08c1d"
# The dark theme lightens dark outlines, so these stay visible on both boards.
CHOSEN, MOVED = "#e8a90f", "#c9660a"


class AbaloneUI:
    def start_abalone(self, seed):
        self.load_puzzle(Puzzle("abalone", ABALONE_TITLES["abalone"], RULES, Model({}, []), {}, {}, {"kind": "abalone"},
                                randbits(48) if seed is None else seed, self.level.get()))

    def render_abalone(self):
        self.activity_controls = []
        self.abalone = AbaloneGame(self.puzzle.seed, self.puzzle.difficulty)
        self.abalone_group = ()
        self.abalone_focus = None
        self.canvas.configure(cursor="hand2")
        self.canvas.bind("<Button-1>", self.click_abalone)
        for key, dx, dy in (("<Up>", 0, -1), ("<Down>", 0, 1), ("<Left>", -1, 0), ("<Right>", 1, 0)):
            self.canvas.bind(key, lambda event, x=dx, y=dy: self.move_abalone_focus(x, y))
        for key in ("<Return>", "<KeyPress-space>"):
            self.canvas.bind(key, self.enter_abalone_cell)
        self.paint_abalone()

    def cancel_abalone_job(self):
        if getattr(self, "abalone_job", None) is not None:
            self.root.after_cancel(self.abalone_job)
        self.abalone_job = None

    @staticmethod
    def abalone_position(cell):
        q, r = COORDS[cell]
        return CENTER_X+STEP*(q+r/2), CENTER_Y+STEP*sqrt(3)/2*r

    def abalone_targets(self):
        """One cell per direction. No two directions share a cell, so a tap is never ambiguous."""
        line = group_line(self.abalone_group)
        if line is None:
            return {}
        cells, axis = line
        targets = {}
        for direction in range(6):
            move = group_move(self.abalone.board, PLAYER, cells, direction)
            if move is None:
                continue
            anchor = cells[len(cells)//2]
            if axis is not None and direction % 3 == axis % 3:
                anchor = cells[-1] if direction == axis else cells[0]
            targets[NEIGHBORS[anchor][direction]] = direction, move
        return targets

    def click_abalone(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        distance, cell = min((hypot(x-cx, y-cy), cell) for cell in range(CELLS)
                             for cx, cy in (self.abalone_position(cell),))
        if distance <= STEP*.6:
            self.abalone_focus = None
            self.select_abalone_cell(cell)

    def move_abalone_focus(self, dx, dy):
        if self.abalone_focus is None:
            self.abalone_focus = CELLS//2
        else:
            q, r = COORDS[self.abalone_focus]
            if dx:
                goal = NEIGHBORS[self.abalone_focus][0 if dx > 0 else 3]
            else:
                # Rows are offset by half a cell. Alternate sides to go straight up and down.
                left, right = ((-1, 1), (0, 1)) if dy > 0 else ((0, -1), (1, -1))
                order = (left, right) if r % 2 else (right, left)
                goal = next((COORDS.index((q+a, r+b)) for a, b in order if (q+a, r+b) in COORDS), CELLS)
            if goal < CELLS:
                self.abalone_focus = goal
        self.paint_abalone()
        return "break"

    def enter_abalone_cell(self, event):
        if self.abalone_focus is not None:
            self.select_abalone_cell(self.abalone_focus)
        return "break"

    def select_abalone_cell(self, cell):
        game = self.abalone
        if self.busy or game.turn != PLAYER or game.result is not None:
            return
        target = self.abalone_targets().get(cell)
        if target is not None:
            self.play_abalone(target[1])
            return
        if game.board[cell] != PLAYER:
            self.abalone_group = ()
        else:
            self.abalone_group = self.changed_abalone_group(cell)
        self.paint_abalone()

    def changed_abalone_group(self, cell):
        group = self.abalone_group
        if cell in group:
            rest = tuple(other for other in group if other != cell)
            # Without its middle marble a group is no longer a row.
            return rest if len(rest) < 2 or group_line(rest) else (cell,)
        if len(group) == 1:
            # Tapping both ends of a row of three also takes the marble in between.
            for direction in range(6):
                middle = NEIGHBORS[group[0]][direction]
                if middle < CELLS and NEIGHBORS[middle][direction] == cell and self.abalone.board[middle] == PLAYER:
                    return (*group, middle, cell)
        larger = (*group, cell)
        return larger if group_line(larger) else (cell,)

    def play_abalone(self, move):
        game = self.abalone
        if not game.play(move):
            return
        self.abalone_group = ()
        self.paint_abalone()
        self.schedule_abalone(game)

    def schedule_abalone(self, game):
        self.cancel_abalone_job()
        if game.turn == ENGINE and game.result is None:
            self.abalone_job = self.root.after(220, lambda: self.advance_abalone(game))

    def advance_abalone(self, game):
        self.abalone_job = None
        if self.puzzle.view["kind"] != "abalone" or game is not self.abalone:
            return
        if not self.busy:
            game.play(game.engine_move())
            self.paint_abalone()
        self.schedule_abalone(game)

    def paint_abalone(self):
        canvas, game = self.canvas, self.abalone
        canvas.delete("abalone")
        edge = 4.62*STEP
        canvas.create_polygon(*(value for i in range(6) for value in
                                (CENTER_X+edge*cos(i*pi/3), CENTER_Y+edge*sin(i*pi/3))),
                              fill="#e9dcc3", outline="#a48b62", width=3, joinstyle="round", tags="abalone")
        ready = game.turn == PLAYER and game.result is None
        targets = self.abalone_targets() if ready else {}
        moved = {cell for cell, value in game.last.changes if value} if game.last else set()
        for cell, value in enumerate(game.board):
            x, y = self.abalone_position(cell)
            tags = ("abalone", f"abalone-cell:{cell}")
            canvas.create_oval(x-RADIUS, y-RADIUS, x+RADIUS, y+RADIUS, fill="#d9c8a6", outline="#bda981", tags=tags)
            if value:
                chosen = cell in self.abalone_group
                canvas.create_oval(x-RADIUS+1, y-RADIUS+1, x+RADIUS-1, y+RADIUS-1,
                                   fill=BLUE if value == PLAYER else RED,
                                   outline=CHOSEN if chosen else MOVED if cell in moved else "#31464a",
                                   width=4 if chosen else 3 if cell in moved else 1.5, tags="abalone")
                if value == ENGINE:
                    # A mark besides the color, for players who cannot tell the colors apart.
                    canvas.create_oval(x-4, y-4, x+4, y+4, fill="#f7f2e4", outline="", tags="abalone")
            if cell in targets:
                self.paint_abalone_arrow(x, y, *targets[cell])
            if cell == self.abalone_focus:
                canvas.create_oval(x-RADIUS-1, y-RADIUS-1, x+RADIUS+1, y+RADIUS+1, fill="", outline="#2471a6", width=3,
                                   tags="abalone")
        score = self.discovery_text(
            f"Hinausgeschoben: Du {game.scores[PLAYER]} · Engine {game.scores[ENGINE]} (Ziel {TO_WIN})",
            f"Pushed off: You {game.scores[PLAYER]} · Engine {game.scores[ENGINE]} (goal {TO_WIN})")
        canvas.create_text(6, 16, anchor="w", text=score, fill=INK, width=340, font=("Helvetica", 12, "bold"), tags="abalone")
        if game.result is not None:
            status = "Du gewinnst!" if game.result == PLAYER else "Die Engine gewinnt."
        elif not ready:
            status = "Die Engine denkt …"
        elif not self.abalone_group:
            status = "Du bist am Zug."
        elif targets:
            status = self.discovery_text("Tippe auf einen Pfeil oder wähle weitere Kugeln der Reihe.",
                                         "Tap an arrow or add more marbles of the row.")
        else:
            status = self.discovery_text("Diese Auswahl kann nicht ziehen.", "This selection cannot move.")
        self.status.configure(text=status, foreground=INK)
        canvas.configure(scrollregion=(0, 0, 2*CENTER_X, CENTER_Y+edge+8))
        if game.result == PLAYER:
            self.show_success(status=status, explanation=score)

    def paint_abalone_arrow(self, x, y, direction, move):
        q, r = DIRECTIONS[direction]
        angle = atan2(r*sqrt(3)/2, q+r/2)
        points = []
        for along, across in ((12, 0), (-7, 9), (-3, 0), (-7, -9)):
            points += [x+along*cos(angle)-across*sin(angle), y+along*sin(angle)+across*cos(angle)]
        self.canvas.create_polygon(*points, fill=PUSH_COLOR if move.pushed else MOVE_COLOR, outline=INK, width=1.5,
                                   joinstyle="round", tags=("abalone", "abalone-target"))
