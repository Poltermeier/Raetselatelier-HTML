"""Rules of the three memory games. Every round follows from its seed and level."""
from random import Random
from typing import NamedTuple

from .symbol_duel import SYMBOL_COUNT

MEMORY_TITLES = {
    "affentest": ("Affentest", "Chimp Test"),
    "memory": ("Memory", "Memory"),
    "was-fehlt": ("Was fehlt?", "What's Missing?"),
}


class Level(NamedTuple):
    count: int  # numbers, cards or symbols
    seconds: float


LEVELS = {
    "affentest": {"leicht": Level(5, 6), "mittel": Level(7, 5), "schwer": Level(8, 4.5), "experte": Level(10, 4)},
    "memory": {"leicht": Level(12, 8), "mittel": Level(16, 7), "schwer": Level(20, 6), "experte": Level(30, 5)},
    "was-fehlt": {"leicht": Level(5, 6), "mittel": Level(7, 5.5), "schwer": Level(9, 5), "experte": Level(10, 4.5)},
}


class MemoryGame:
    """A round starts covered, shows everything once and then waits for answers."""

    def __init__(self, seed, kind, difficulty):
        self.level = LEVELS[kind][difficulty]
        self.stage = "ready"
        self.won = False
        self.deal(Random(f"{kind}:{difficulty}:{seed}"), difficulty)

    @property
    def finished(self):
        return self.stage == "over"

    def show(self):
        if self.stage == "ready":
            self.stage = "show"

    def hide(self):
        if self.stage == "show":
            self.stage = "answer"

    def finish(self, won):
        self.stage, self.won = "over", won


class ChimpTest(MemoryGame):
    COLUMNS, ROWS = 5, 6

    def deal(self, rng, difficulty):
        self.cells = tuple(rng.sample(range(self.COLUMNS*self.ROWS), self.level.count))
        self.found = 0
        self.wrong = None

    def choose(self, cell):
        """Tap a covered tile. The first number may also be tapped while all are visible."""
        if cell not in self.cells[self.found:]:
            return False
        right = cell == self.cells[self.found]
        if self.stage == "show" and right:
            self.hide()
        if self.stage != "answer":
            return False
        if right:
            self.found += 1
            if self.found == len(self.cells):
                self.finish(True)
        else:
            self.wrong = cell
            self.finish(False)
        return True


class MemoryPairs(MemoryGame):
    def deal(self, rng, difficulty):
        self.cards = rng.sample(range(SYMBOL_COUNT), self.level.count//2) * 2
        rng.shuffle(self.cards)
        self.columns = {12: 3, 16: 4, 20: 4, 30: 5}[self.level.count]
        self.open = []
        self.matched = set()
        self.tries = 0

    @property
    def mismatch(self):
        return len(self.open) == 2

    def close(self):
        if self.mismatch:
            self.open = []

    def choose(self, card):
        if self.stage != "answer" or card in self.matched or card in self.open and not self.mismatch:
            return False
        self.close()
        self.open.append(card)
        if len(self.open) == 2:
            self.tries += 1
            first, second = self.open
            if self.cards[first] == self.cards[second]:
                self.matched.update(self.open)
                self.open = []
                if len(self.matched) == len(self.cards):
                    self.finish(True)
        return True


class MissingSymbols(MemoryGame):
    def deal(self, rng, difficulty):
        hard = difficulty in ("schwer", "experte")
        self.missing_count = 2 if hard else 1
        option_count = 10 if hard else 5
        drawn = rng.sample(range(SYMBOL_COUNT), self.level.count + option_count - self.missing_count)
        self.shown, strangers = drawn[:self.level.count], drawn[self.level.count:]
        self.missing = tuple(rng.sample(self.shown, self.missing_count))
        self.remaining = [symbol for symbol in self.shown if symbol not in self.missing]
        if difficulty != "leicht":
            original = list(self.remaining)
            while self.remaining == original:
                rng.shuffle(self.remaining)
        self.options = [*self.missing, *strangers]
        rng.shuffle(self.options)
        self.ask_positions = difficulty == "experte"
        self.found = []
        self.placed = {}
        self.wrong = None

    @property
    def position_symbol(self):
        """The symbol whose former place is asked for, once all missing symbols are found."""
        if self.stage == "answer" and self.ask_positions and len(self.found) == self.missing_count:
            return self.found[len(self.placed)]
        return None

    def choose(self, symbol):
        if (self.stage != "answer" or self.position_symbol is not None
                or symbol not in self.options or symbol in self.found):
            return False
        if symbol not in self.missing:
            self.wrong = symbol
            self.finish(False)
            return True
        self.found.append(symbol)
        if len(self.found) == self.missing_count and not self.ask_positions:
            self.finish(True)
        return True

    def place(self, slot):
        symbol = self.position_symbol
        if symbol is None or not 0 <= slot < len(self.shown) or slot in self.placed:
            return False
        if self.shown[slot] != symbol:
            self.wrong = slot
            self.finish(False)
            return True
        self.placed[slot] = symbol
        if len(self.placed) == self.missing_count:
            self.finish(True)
        return True


GAMES = {"affentest": ChimpTest, "memory": MemoryPairs, "was-fehlt": MissingSymbols}
