"""Boards for the chimp test, memory pairs and the missing symbols."""
from secrets import randbits
from time import monotonic

from .memory_games import GAMES, LEVELS, MEMORY_TITLES, ChimpTest
from .puzzle import Puzzle
from .solver import Model
from .symbol_duel_ui import SYMBOL_STROKE, native_symbol_points
from .symbol_icons import ICONS

RULES = {
    "affentest": (
        "Starte die Runde und merke dir, wo die Zahlen stehen. Nach kurzer Zeit werden sie verdeckt. Tippe die Felder"
        " dann in der Reihenfolge 1, 2, 3 und so weiter an. Weißt du schon alles, kannst du die 1 früher antippen. "
        "Beim ersten falschen Feld endet die Runde. Mit der Stufe kommen Zahlen dazu und die Zeit wird kürzer."),
    "memory": (
        "Nach dem Start siehst du alle Karten für kurze Zeit. Danach drehst du immer zwei Karten um. Gleiche Symbole "
        "bleiben offen, verschiedene werden wieder verdeckt. Die Partie endet, wenn alle Paare offen liegen. "
        "Höhere Stufen haben mehr Karten und zeigen sie etwas länger."),
    "was-fehlt": (
        "Merke dir nach dem Start die Symbole. Danach siehst du sie ohne eines oder zwei davon wieder. Wähle unten "
        "aus, was fehlt. Auf Leicht bleibt die Reihenfolge gleich, ab Mittel ist sie gemischt. Ab Schwer fehlen zwei "
        "Symbole. Auf Experte zeigst du zum Schluss, wo die beiden am Anfang standen. Ein Fehler beendet die Runde."),
}
INK, ERROR = "#233a32", "#943b34"
WIDTH, LEFT, TOP = 332, 6, 54
TICK_MS, MISMATCH_MS = 100, 1100
COVERED, OPEN, RIGHT, WRONG = "#3c7a63", "#fffef9", "#cfe9d6", "#f6cfc8"


class MemoryUI:
    def start_memory_game(self, kind, seed):
        self.load_puzzle(Puzzle(kind, MEMORY_TITLES[kind][0], RULES[kind], Model({}, []), {}, {},
                                {"kind": "memory-game"}, randbits(48) if seed is None else seed, self.level.get()))

    def memory_level_text(self):
        level = LEVELS[self.puzzle.type_id][self.puzzle.difficulty]
        de, en = {"affentest": ("Zahlen", "numbers"), "memory": ("Karten", "cards"),
                  "was-fehlt": ("Symbole", "symbols")}[self.puzzle.type_id]
        seconds = f"{level.seconds:g}"
        return self.discovery_text(f"{level.count} {de} · {seconds.replace('.', ',')} s sichtbar",
                                   f"{level.count} {en} · visible for {seconds} s")

    def memory_meta(self):
        return f"{self.puzzle.difficulty.capitalize()} · Seed {self.puzzle.seed}"

    def render_memory_game(self):
        self.activity_controls = []
        self.memory_game = GAMES[self.puzzle.type_id](self.puzzle.seed, self.puzzle.type_id, self.puzzle.difficulty)
        self.memory_focus = None
        self.memory_tiles = {}
        self.memory_start = self.activity_button(self.discovery_text("Runde starten", "Start round"),
                                                 self.show_memory_round, WIDTH/2, 0, 190, height=46,
                                                 tags=("memory-start",))
        self.memory_again = self.activity_button(
            self.discovery_text("Neue Runde", "New round"),
            lambda: self.start_memory_game(self.puzzle.type_id, None), WIDTH/2, 0, 190, height=42,
            tags=("memory-again",))
        self.canvas.configure(cursor="hand2")
        self.canvas.bind("<Button-1>", self.click_memory_tile)
        for key, dx, dy in (("<Up>", 0, -1), ("<Down>", 0, 1), ("<Left>", -1, 0), ("<Right>", 1, 0)):
            self.canvas.bind(key, lambda event, x=dx, y=dy: self.move_memory_focus(x, y))
        for key in ("<Return>", "<KeyPress-space>"):
            self.canvas.bind(key, self.enter_memory_tile)
        self.paint_memory_game()

    def cancel_memory_job(self):
        if getattr(self, "memory_job", None) is not None:
            self.root.after_cancel(self.memory_job)
        self.memory_job = None

    def schedule_memory(self, delay, callback):
        self.cancel_memory_job()

        def run():
            self.memory_job = None
            callback()

        self.memory_job = self.root.after(delay, run)

    def show_memory_round(self):
        if self.busy or self.memory_game.stage != "ready":
            return
        self.memory_game.show()
        self.memory_until = monotonic()+self.memory_game.level.seconds
        self.canvas.focus_set()
        self.paint_memory_game()
        self.schedule_memory(TICK_MS, self.tick_memory_preview)

    def tick_memory_preview(self):
        if self.memory_game.stage != "show":
            return
        if monotonic() >= self.memory_until:
            self.memory_game.hide()
            self.paint_memory_game()
            return
        self.paint_memory_timer()
        self.schedule_memory(TICK_MS, self.tick_memory_preview)

    def paint_memory_timer(self):
        self.canvas.delete("memory-timer")
        if self.memory_game.stage == "show":
            left = max(0, self.memory_until-monotonic()) / self.memory_game.level.seconds
            self.canvas.create_rectangle(LEFT, 38, WIDTH-LEFT, 44, fill="#dfe8e1", outline="", tags="memory-timer")
            self.canvas.create_rectangle(LEFT, 38, LEFT+left*(WIDTH-2*LEFT), 44, fill="#27644c", outline="",
                                         tags="memory-timer")

    def click_memory_tile(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        for key, (left, top, size) in self.memory_tiles.items():
            if left <= x <= left+size and top <= y <= top+size:
                self.memory_focus = None
                self.choose_memory_tile(key)
                return

    def move_memory_focus(self, dx, dy):
        if not self.memory_tiles:
            return "break"
        if self.memory_focus not in self.memory_tiles:
            self.memory_focus = next(iter(self.memory_tiles))
        else:
            left, top, _ = self.memory_tiles[self.memory_focus]
            ahead = [(abs(x-left)+abs(y-top) + 2*abs((x-left)*dy+(y-top)*dx), key)
                     for key, (x, y, _) in self.memory_tiles.items() if (x-left)*dx+(y-top)*dy > 0]
            if ahead:
                self.memory_focus = min(ahead)[1]
        self.paint_memory_game()
        return "break"

    def enter_memory_tile(self, event):
        if self.memory_focus in self.memory_tiles:
            self.choose_memory_tile(self.memory_focus)
        return "break"

    def choose_memory_tile(self, key):
        game = self.memory_game
        if self.busy or game.finished:
            return
        area, value = key
        if area == "slot":
            changed = game.place(value)
        else:
            changed = game.choose(value)
        if not changed:
            return
        if game.stage != "show":
            self.cancel_memory_job()
        self.paint_memory_game()
        if self.puzzle.type_id == "memory" and game.mismatch:
            self.schedule_memory(MISMATCH_MS, self.close_memory_cards)

    def close_memory_cards(self):
        self.memory_game.close()
        self.paint_memory_game()

    def memory_tile(self, key, column, row, size, *, fill, top=TOP, columns=5, symbol=None, text=None, active=True,
                    outline="#6d8f80"):
        gap = 6
        left = (WIDTH-columns*size-(columns-1)*gap)/2 + column*(size+gap)
        top += row*(size+gap)
        focus = active and key == self.memory_focus
        self.canvas.create_rectangle(left, top, left+size, top+size, fill=fill, outline="#2471a6" if focus else outline,
                                     width=4 if focus else 1.5, tags=("memory-board", f"memory-tile:{key[0]}:{key[1]}"))
        x, y = left+size/2, top+size/2
        if symbol is not None:
            self.draw_memory_symbol(symbol, x, y, size*.8)
        if text is not None:
            self.canvas.create_text(x, y, text=text, fill=INK, font=("Helvetica", 22, "bold"), tags="memory-board")
        if active:
            self.memory_tiles[key] = left, top, size

    def draw_memory_symbol(self, symbol, x, y, size):
        _, palette, primitives = ICONS[symbol]
        scale = size/24
        for kind, points, accent in primitives:
            ink, fill = accent or palette
            coords = [value for px, py in native_symbol_points(kind, points)
                      for value in (x+scale*(px-12), y+scale*(py-12))]
            if kind == "line":
                self.canvas.create_line(*coords, fill=ink, width=SYMBOL_STROKE*scale, capstyle="round",
                                        joinstyle="round", tags=("memory-board", "memory-symbol"))
            else:
                self.canvas.create_polygon(*coords, fill=ink if kind == "dot" else fill,
                                           outline="" if kind == "dot" else ink, width=SYMBOL_STROKE*scale,
                                           joinstyle="round", tags=("memory-board", "memory-symbol"))

    def paint_memory_game(self):
        game = self.memory_game
        self.canvas.delete("memory-board")
        self.memory_tiles = {}
        paint = {"affentest": self.paint_chimp_test, "memory": self.paint_memory_pairs,
                 "was-fehlt": self.paint_missing_symbols}[self.puzzle.type_id]
        message, bottom = paint(game)
        if game.stage == "ready":
            message = self.memory_level_text()
        elif game.stage == "show" and self.puzzle.type_id != "affentest":
            message = self.discovery_text("Merke dir die Symbole.", "Remember the symbols.")
        color = ERROR if game.finished and not game.won else INK
        self.canvas.create_text(LEFT, 18, anchor="w", text=message, fill=color, width=WIDTH-2*LEFT,
                                font=("Helvetica", 13, "bold"), tags="memory-board")
        self.status.configure(text=message, foreground=color)
        self.paint_memory_timer()
        middle = (TOP+bottom)/2
        if self.puzzle.type_id == "was-fehlt":
            # Only the upper cards are on the board before the start.
            columns, size = self.missing_symbol_grid(game)
            middle = TOP-3 + (size+6)*(-(-len(game.shown)//columns))/2
        self.canvas.coords("memory-start", WIDTH/2, middle)
        self.canvas.itemconfigure("memory-start", state="normal" if game.stage == "ready" else "hidden")
        self.canvas.coords("memory-again", WIDTH/2, bottom+34)
        self.canvas.itemconfigure("memory-again", state="normal" if game.finished else "hidden")
        self.canvas.configure(scrollregion=(0, 0, WIDTH, bottom+62))
        if game.finished and game.won:
            self.show_success(status=message, explanation=message)

    def paint_chimp_test(self, game):
        size = 56
        numbers = {cell: number for number, cell in enumerate(game.cells)}
        for cell in range(ChimpTest.COLUMNS*ChimpTest.ROWS):
            row, column = divmod(cell, ChimpTest.COLUMNS)
            number = numbers.get(cell)
            if number is None or game.stage == "ready":
                self.memory_tile(("cell", cell), column, row, size, fill="#eef3ec", outline="#d5dfd5", active=False)
                continue
            done = number < game.found
            seen = game.stage == "show" or game.finished or done
            fill = WRONG if cell == game.wrong else RIGHT if done else OPEN if seen else COVERED
            self.memory_tile(("cell", cell), column, row, size, fill=fill, text=str(number+1) if seen else None,
                             active=not done and not game.finished)
        count = len(game.cells)
        if game.stage == "show":
            message = self.discovery_text("Merke dir die Zahlen.", "Remember the numbers.")
        elif not game.finished:
            message = self.discovery_text(f"Tippe die {game.found+1} an.", f"Tap number {game.found+1}.")
        elif game.won:
            message = self.discovery_text(f"Alle {count} Zahlen in der richtigen Reihenfolge!",
                                          f"All {count} numbers in the right order!")
        else:
            wrong = numbers[game.wrong]+1
            message = self.discovery_text(f"Das war die {wrong}. Gesucht war die {game.found+1}.",
                                          f"That was {wrong}. You needed {game.found+1}.")
        return message, TOP+ChimpTest.ROWS*(size+6)-6

    def paint_memory_pairs(self, game):
        columns = game.columns
        rows = len(game.cards)//columns
        size = {4: 68, 5: 68, 6: 58}[rows]
        for card, symbol in enumerate(game.cards):
            row, column = divmod(card, columns)
            matched = card in game.matched
            seen = matched or card in game.open or game.stage == "show"
            wrong = game.mismatch and card in game.open
            self.memory_tile(("card", card), column, row, size, columns=columns,
                             fill=RIGHT if matched else WRONG if wrong else OPEN if seen else COVERED,
                             symbol=symbol if seen else None, active=not matched)
        pairs, found = len(game.cards)//2, len(game.matched)//2
        text = self.discovery_text
        if game.finished:
            message = text(f"Alle {pairs} Paare mit {game.tries} Versuchen gefunden!",
                           f"Found all {pairs} pairs in {game.tries} tries!")
        else:
            message = text(f"{found} von {pairs} Paaren · Versuche: {game.tries}",
                           f"{found} of {pairs} pairs · Tries: {game.tries}")
        return message, TOP+rows*(size+6)-6

    @staticmethod
    def missing_symbol_grid(game):
        """Columns and tile size. Many symbols need smaller tiles to stay on one phone screen."""
        return (6, 48) if len(game.shown) > 10 else (5, 58)

    def paint_missing_symbols(self, game):
        columns, size = self.missing_symbol_grid(game)
        rows = -(-len(game.shown)//columns)
        asked = game.position_symbol
        revealed = game.stage in ("ready", "show") or game.finished
        placing = asked is not None
        original = revealed or placing
        for slot, symbol in enumerate(game.shown if original else game.remaining):
            row, column = divmod(slot, columns)
            hidden = game.stage == "ready" or placing and slot not in game.placed
            fill = COVERED if hidden else OPEN
            if game.finished and symbol in game.missing or slot in game.placed:
                fill = RIGHT
            if game.finished and len(game.found) == game.missing_count and slot == game.wrong:
                fill = WRONG
            self.memory_tile(("slot", slot), column, row, size, columns=columns, fill=fill, symbol=None if hidden else symbol,
                             active=placing and slot not in game.placed)
        top = TOP+rows*(size+6)+30
        # The choices always fit in rows of five.
        size, columns = 58, 5
        option_rows = len(game.options)//columns
        bottom = top+option_rows*(size+6)-6
        if placing:
            x = WIDTH/2
            self.canvas.create_text(x, top-13, text=self.discovery_text("Gesuchtes Symbol", "Symbol to place"), fill=INK,
                                    font=("Helvetica", 12), tags="memory-board")
            self.memory_tile(("asked", asked), 0, 0, 76, top=top, columns=1, fill=OPEN, symbol=asked, active=False)
        elif game.stage not in ("ready", "show"):
            self.canvas.create_text(LEFT, top-13, anchor="w", text=self.discovery_text("Zur Auswahl", "Choices"), fill=INK,
                                    font=("Helvetica", 12), tags="memory-board")
            for index, symbol in enumerate(game.options):
                row, column = divmod(index, columns)
                right = symbol in game.found or game.finished and symbol in game.missing
                wrong = len(game.found) < game.missing_count and symbol == game.wrong
                self.memory_tile(("option", symbol), column, row, size, top=top, symbol=symbol,
                                 fill=WRONG if wrong else RIGHT if right else OPEN,
                                 active=not game.finished and symbol not in game.found)
        two = game.missing_count == 2
        if placing:
            message = self.discovery_text("Wo stand dieses Symbol am Anfang?", "Where was this symbol at the start?")
        elif not game.finished:
            left = game.missing_count-len(game.found)
            message = (self.discovery_text("Welche zwei Symbole fehlen?", "Which two symbols are missing?") if left == 2 else
                       self.discovery_text("Welches zweite Symbol fehlt?", "Which second symbol is missing?") if two else
                       self.discovery_text("Welches Symbol fehlt?", "Which symbol is missing?"))
        elif game.won:
            message = (self.discovery_text("Symbole und Plätze richtig!", "Symbols and places correct!") if game.ask_positions
                       else self.discovery_text("Beide Symbole gefunden!", "You found both symbols!") if two
                       else self.discovery_text("Richtig, das hat gefehlt!", "Right, that was missing!"))
        elif len(game.found) == game.missing_count:
            message = self.discovery_text("Dort stand ein anderes Symbol.", "Another symbol was there.")
        else:
            message = self.discovery_text("Dieses Symbol war am Anfang nicht dabei.", "That symbol was not there at the start.")
        return message, bottom
