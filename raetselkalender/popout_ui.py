"""Touch and keyboard controls for both four-in-a-row variants."""
from math import cos, pi, sin
from random import Random
from time import monotonic

from .popout import COLUMNS, HEIGHT, LEVELS, STRIDE, WIDTH, PopOutGame, engine_move, winning_cells
from .puzzle import Puzzle
from .solver import Model

INK = "#233a32"
LEFT, TOP, STEP = 18, 64, 58
DISC_COLORS = ("#ed882b", "#54bdd2")
LAST_BOT_COLOR = "#a0efff"
COIN_SECONDS = .64
STARTER_NOTICE_MS = 1100
BOT_PAUSE_MS = 650

FOUR_LEVEL_LABELS = {level: "Profi" if level == "experte" else level.capitalize() for level in LEVELS}
FOUR_TITLES = {"vier-gewinnt-klassisch": "Vier gewinnt", "vier-gewinnt": "Vier gewinnt - entfernen"}


class PopOutUI:
    animate_popout_coin = True

    def start_popout(self, seed, variant):
        from secrets import randbits

        label = self.popout_level.get()
        level = next(level for level, name in FOUR_LEVEL_LABELS.items() if name == label)
        allow_remove = variant == "vier-gewinnt"
        rules = ("Verbinde vier deiner Kugeln waagerecht, senkrecht oder diagonal. "
                 "Ein Münzwurf entscheidet, wer beginnt. "
                 "Tippe oben auf eine Spalte oder auf ein freies Feld, um eine Kugel einzuwerfen. ")
        if allow_remove:
            rules += ("Tippe auf eine eigene Kugel in der untersten Reihe, um sie zu entfernen. "
                      "Die Kugeln darüber rutschen nach. Entstehen gleichzeitig zwei Viererreihen, gewinnt die Seite am Zug. "
                      "Bei dreimal derselben Stellung mit demselben Zugrecht oder ohne legalen Zug endet die Partie remis. ")
        else:
            rules += "Ist das Feld voll und niemand hat vier verbunden, endet die Partie remis. "
        rules += "Mit der Tastatur wählst du die Spalte mit ← und → und wirfst mit ↓ ein"
        rules += ". Mit ↑ entfernst du die unterste eigene Kugel." if allow_remove else "."
        puzzle = Puzzle(variant, FOUR_TITLES[variant], rules, Model({}, []), {}, {},
                        {"kind": "popout", "allow_remove": allow_remove}, randbits(48) if seed is None else seed, level)
        self.load_puzzle(puzzle)

    def popout_meta(self):
        return f"{FOUR_LEVEL_LABELS[self.puzzle.difficulty]}   ·   Seed {self.puzzle.seed}   ·   {self.certificate_text()}"

    def render_popout(self):
        starter = Random(f"four-in-a-row starter:{self.puzzle.seed}").randrange(2)
        self.popout_game = PopOutGame(self.puzzle.seed, self.puzzle.difficulty,
                                     allow_remove=self.puzzle.view["allow_remove"], starter=starter)
        self.popout_column = 3
        self.popout_bot_move = None
        self.popout_tossing = True
        self.canvas.configure(cursor="hand2")
        self.canvas.bind("<Button-1>", self.click_popout)
        self.canvas.bind("<Left>", lambda event: self.focus_popout_column(-1))
        self.canvas.bind("<Right>", lambda event: self.focus_popout_column(1))
        self.canvas.bind("<Down>", lambda event: self.play_popout(self.popout_column) or "break")
        if self.popout_game.allow_remove:
            self.canvas.bind("<Up>", lambda event: self.play_popout(self.popout_column + WIDTH) or "break")
        self.paint_popout()
        if self.animate_popout_coin:
            self.advance_popout_toss(self.popout_game, monotonic())
        else:
            self.reveal_popout_starter(self.popout_game)

    def is_current_popout(self, game):
        return self.puzzle and self.puzzle.view["kind"] == "popout" and self.popout_game is game

    def advance_popout_toss(self, game, started):
        if not self.is_current_popout(game):
            return
        progress = (monotonic()-started)/COIN_SECONDS
        if progress >= 1:
            self.reveal_popout_starter(game)
        else:
            self.paint_popout_coin(game.turn, progress)
            self.popout_job = self.root.after(25, lambda: self.advance_popout_toss(game, started))

    def reveal_popout_starter(self, game):
        self.paint_popout_coin(game.turn)
        announcement = "Die Engine beginnt." if game.turn else "Du beginnst."
        self.status.configure(text=announcement, foreground=INK)
        self.popout_job = self.root.after(STARTER_NOTICE_MS, lambda: self.finish_popout_toss(game))

    def finish_popout_toss(self, game):
        if not self.is_current_popout(game):
            return
        self.popout_job = None
        self.popout_tossing = False
        self.canvas.delete("popout-toss")
        if game.turn:
            self.advance_popout(game)
        else:
            self.paint_popout()

    def paint_popout_coin(self, starter, progress=None):
        self.canvas.delete("popout-toss")
        tags = ("popout-toss",)
        x, y = LEFT+WIDTH*STEP/2, TOP+HEIGHT*STEP/2
        self.canvas.create_rectangle(x-132, y-83, x+132, y+83, fill="#fffdf3",
                                     outline="#376471", width=3, tags=tags)
        phase = cos((1-progress)*5.5*pi) if progress is not None else 1
        face = starter if phase >= 0 else 1-starter
        radius_x = 4+23*abs(phase)
        coin_y = y-12
        if progress is not None:
            coin_y -= 38*sin(pi*progress)
        self.canvas.create_oval(x-radius_x, coin_y-27, x+radius_x, coin_y+27,
                                fill=DISC_COLORS[face], outline="#53422f", width=3, tags=(*tags, "popout-coin"))
        if radius_x >= 14:
            self.canvas.create_text(x, coin_y, text="×" if face else "●", fill="#18384b",
                                    font=("Helvetica", 17, "bold"), tags=tags)
        title = "Die Engine beginnt." if starter else "Du beginnst."
        if progress is not None:
            title = "Münzwurf …"
        self.canvas.create_text(x, y+47, text=title, fill=INK,
                                font=("Helvetica", 13, "bold"), tags=(*tags, "popout-coin-caption"))

    def focus_popout_column(self, direction):
        if not self.popout_tossing:
            self.popout_column = (self.popout_column + direction) % WIDTH
            self.paint_popout()
        return "break"

    def click_popout(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        column = int((x-LEFT)//STEP)
        if not 0 <= column < WIDTH or not TOP-39 <= y < TOP+HEIGHT*STEP:
            return
        if y < TOP:
            self.play_popout(column)
            return
        row = HEIGHT-1-int((y-TOP)//STEP)
        first, second = self.popout_game.board
        bit = 1 << (column*STRIDE+row)
        if not (first | second) & bit:
            self.play_popout(column)
        elif self.popout_game.allow_remove and row == 0 and first & bit:
            self.play_popout(column+WIDTH)

    def cancel_popout(self):
        if getattr(self, "popout_job", None) is not None:
            self.root.after_cancel(self.popout_job)
        self.popout_job = None

    def play_popout(self, move):
        game = self.popout_game
        if self.busy or self.popout_tossing or game.turn != 0 or not game.play(move):
            return
        self.popout_bot_move = None
        self.popout_column = move % WIDTH
        self.paint_popout()
        if game.result is None:
            self.popout_job = self.root.after(BOT_PAUSE_MS, lambda: self.advance_popout(game))

    def advance_popout(self, game):
        if not self.is_current_popout(game):
            return
        self.popout_job = None
        if self.busy:
            self.popout_job = self.root.after(100, lambda: self.advance_popout(game))
            return
        if game.turn == 1 and game.result is None:
            move = engine_move(game)
            if game.play(move):
                self.popout_bot_move = move
                self.paint_popout()

    def paint_popout(self):
        game = self.popout_game
        tag = ("popout-board",)
        self.canvas.delete("popout-board")
        self.canvas.create_rectangle(LEFT, TOP, LEFT+WIDTH*STEP, TOP+HEIGHT*STEP, fill="#173e54",
                                     outline="#103448", width=3, tags=tag)
        winning = winning_cells(game.board[game.result]) if isinstance(game.result, int) else set()
        playable = game.turn == 0 and game.result is None and not self.busy and not self.popout_tossing
        moves = game.moves() if playable else ()
        last_disc = None
        if self.popout_bot_move is not None and self.popout_bot_move < WIDTH:
            column = self.popout_bot_move
            occupied = (game.board[0] | game.board[1]) & COLUMNS[column]
            last_disc = column, occupied.bit_count()-1
        for column in range(WIDTH):
            x = LEFT+(column+.5)*STEP
            outline = "#1d6b79" if column == self.popout_column else "#a0b9b9"
            self.canvas.create_rectangle(x-25, TOP-35, x+25, TOP-6, fill="#e4f2f2" if column in moves else "#f1f1e9",
                                         outline=outline, width=2 if column == self.popout_column else 1,
                                         tags=(*tag, f"popout-entry:{column}"))
            self.canvas.create_text(x, TOP-21, text="▾" if column in moves else "–", fill=outline,
                                    font=("Helvetica", 13, "bold"), tags=tag)
            for row in range(HEIGHT):
                y = TOP+(HEIGHT-row-.5)*STEP
                bit = 1 << (column*STRIDE+row)
                color = next((p for p in (0, 1) if game.board[p] & bit), None)
                is_last = (column, row) == last_disc
                fill = LAST_BOT_COLOR if is_last else DISC_COLORS[color] if color is not None else "#ebf0ed"
                is_win = (column, row) in winning
                can_pop = row == 0 and column+WIDTH in moves
                cell_tags = (*tag, f"popout-cell:{column},{row}")
                if is_last:
                    cell_tags += ("popout-last-bot-disc",)
                    self.canvas.create_oval(x-26, y-26, x+26, y+26, outline=LAST_BOT_COLOR,
                                            width=2, tags=tag)
                self.canvas.create_oval(x-22, y-22, x+22, y+22, fill=fill,
                                         outline="#ffef9c" if is_win else "#fffdf3" if can_pop else "#224b63",
                                         width=4 if is_win else 2 if can_pop else 1, tags=cell_tags)
                if color is not None:
                    mark = "×" if color else "●"
                    self.canvas.create_text(x, y, text=mark, fill="#15384b", font=("Helvetica", 16, "bold"), tags=tag)
        if self.popout_bot_move is not None and self.popout_bot_move >= WIDTH:
            column = self.popout_bot_move-WIDTH
            x = LEFT+column*STEP
            bottom = TOP+HEIGHT*STEP
            self.canvas.create_rectangle(x+2, TOP+3, x+STEP-2, bottom-3, outline=LAST_BOT_COLOR,
                                         width=3, dash=(7, 4), tags=(*tag, "popout-last-bot-pop"))
            self.canvas.create_text(x+STEP/2, bottom+10, text="↑", fill="#246d83",
                                    font=("Helvetica", 13, "bold"), tags=tag)
        text = {0: "Du gewinnst!", 1: "Die Engine gewinnt.", "draw": "Remis."}.get(
            game.result, "Du bist am Zug." if game.turn == 0 else "Die Engine denkt …")
        self.canvas.create_text(LEFT, 438, anchor="nw", text="●  Du (Orange)     ×  Engine (Blau)",
                                fill=INK, font=("Helvetica", 12, "bold"), tags=tag)
        self.canvas.configure(scrollregion=(0, 0, LEFT*2+WIDTH*STEP, 466))
        self.status.configure(text="Münzwurf …" if self.popout_tossing else text, foreground=INK)
        if game.result == 0:
            self.show_success(status=text)
