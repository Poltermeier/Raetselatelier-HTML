"""Wortgeflecht: swap letters until six crossing German words are complete."""
from collections import Counter, defaultdict
from functools import lru_cache
from importlib.resources import files
import json
import random

from .puzzle import Puzzle
from .solver import Model, Table, deduce
from .word_games import lexicon, word_feedback

TITLE = "Wortgeflecht"
# Letters sit on a 5 × 5 grid. The four cells with two odd coordinates are holes.
CELLS = tuple((r, c) for r in range(5) for c in range(5) if not (r % 2 and c % 2))
INDEX = {position: i for i, position in enumerate(CELLS)}
LINES = (tuple(tuple(INDEX[r, c] for c in range(5)) for r in (0, 2, 4))
         + tuple(tuple(INDEX[r, c] for r in range(5)) for c in (0, 2, 4)))
CROSSINGS = frozenset(i for i, (r, c) in enumerate(CELLS) if r % 2 == c % 2 == 0)
# Swaps needed, spare swaps and how many letters start in the wrong place.
SETTINGS = {"mittel": (8, 5, (12, 15)), "schwer": (10, 3, (15, 18))}


def lattice_letters(words):
    letters = [""] * len(CELLS)
    for line, word in zip(LINES, words):
        for index, letter in zip(line, word):
            if letters[index] not in ("", letter):
                raise ValueError("Die Wörter kreuzen sich nicht passend")
            letters[index] = letter
    return letters


def read_words(letters):
    return ["".join(letters[i] for i in line) for line in LINES]


@lru_cache(maxsize=1)
def pool():
    path = files("raetselkalender").joinpath("data", "word_lattices.json")
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def answer_words():
    """Words that a hint may consider. The stored lattices stay part of the list."""
    return frozenset(w for w in lexicon().wordle if len(w) == 5).union(*(set(row) for row in pool()))


@lru_cache(maxsize=1)
def accepted_words():
    return answer_words() | {w for w in lexicon().words if len(w) == 5}


def lattices(words, *, bag=None, rng=None):
    """Enumerate lattices of six different words, optionally from a fixed set of letters."""
    order = (0, 3, 4, 5, 1, 2)
    if bag is not None:
        words = [w for w in words if not Counter(w) - bag]
    index = defaultdict(list)
    for word in words:
        for mask in (0, 1, 7):
            index[mask, tuple(word[2*i] for i in range(3) if mask >> i & 1)].append(word)
    chosen = {}

    def extend(depth):
        if depth == 6:
            yield tuple(chosen[i] for i in range(6))
            return
        line = order[depth]
        if depth == 0:
            options = index[0, ()]
        elif line >= 3:
            options = index[1, (chosen[0][2*(line-3)],)]
        else:
            options = index[7, tuple(chosen[i][2*line] for i in (3, 4, 5))]
        options = [w for w in options if w not in chosen.values()]
        if rng is not None:
            rng.shuffle(options)
        for word in options:
            chosen[line] = word
            if bag is None or fits():
                yield from extend(depth+1)
            del chosen[line]

    def fits():
        used = {index: letter for line, word in chosen.items() for index, letter in zip(LINES[line], word)}
        return not Counter(used.values()) - bag

    yield from extend(0)


def swaps_needed(letters, target):
    """Exact minimum: misplaced letters minus the largest number of closed exchange cycles."""
    links = Counter((have, want) for have, want in zip(letters, target) if have != want)
    total = links.total()

    @lru_cache(maxsize=None)
    def cycles(state):
        remaining = Counter(dict(state))
        # A direct exchange of two letters is always part of an optimal plan.
        for (a, b), count in state:
            if remaining[b, a]:
                remaining[a, b] -= 1
                remaining[b, a] -= 1
                return 1 + cycles(tuple(sorted((+remaining).items())))
        if not state:
            return 0
        (start, first), _ = state[0]
        best = 0

        def walk(node, seen):
            nonlocal best
            if node == start:
                best = max(best, 1 + cycles(tuple(sorted((+remaining).items()))))
                return
            for a, b in list(remaining):
                if a == node and remaining[a, b] and (b == start or b not in seen):
                    remaining[a, b] -= 1
                    walk(b, seen | {b})
                    remaining[a, b] += 1

        remaining[start, first] -= 1
        walk(first, {first})
        return best

    return total - cycles(tuple(sorted(links.items())))


def lattice_feedback(letters, target):
    """Green, yellow or neutral. A crossing turns yellow if either of its words needs the letter."""
    result = ["absent"] * len(CELLS)
    for line in LINES:
        marks = word_feedback([letters[i] for i in line], [target[i] for i in line])
        for index, mark in zip(line, marks):
            if mark == "exact" or mark == "present" and result[index] == "absent":
                result[index] = mark
    return result


class LatticePuzzle(Puzzle):
    @property
    def target(self):
        return self.solution["letters"]

    def check(self, state):
        letters = state.get("letters")
        if (not isinstance(letters, list) or len(letters) != len(CELLS)
                or Counter(letters) != Counter(self.view["letters"])):
            return "invalid", []
        # Another lattice made of known words is just as valid as the stored one.
        words = read_words(letters)
        solved = letters == self.target or len(set(words)) == 6 and set(words) <= accepted_words()
        return ("correct" if solved else "wrong"), []

    def line_candidates(self, letters):
        """All words per line that agree with the letters and the visible colors."""
        shown = lattice_feedback(letters, self.target)
        bag = Counter(letters)
        candidates = []
        for line in LINES:
            current = [letters[i] for i in line]
            options = []
            for word in sorted(answer_words()):
                if Counter(word) - bag:
                    continue
                for index, mark in zip(line, word_feedback(current, word)):
                    seen = shown[index]
                    if (seen == "exact") != (mark == "exact"):
                        break
                    if mark != seen and (index not in CROSSINGS or mark == "present"):
                        break
                else:
                    options.append(word)
            candidates.append(options)
        return candidates

    def next_letter(self, letters):
        """Return a line, its word count, a cell and whether the crossings were needed."""
        candidates = self.line_candidates(letters)
        shown = lattice_feedback(letters, self.target)
        order = sorted((i for i, line in enumerate(LINES) if any(shown[k] != "exact" for k in line)),
                       key=lambda i: (len(candidates[i]), i))
        for i in order:
            for position, index in enumerate(LINES[i]):
                if shown[index] != "exact" and len({word[position] for word in candidates[i]}) == 1:
                    return i, len(candidates[i]), index, "line"
        codes = {letter: n for n, letter in enumerate(sorted(set(letters)))}
        model = Model({str(i): set(codes.values()) for i in range(len(CELLS))},
                      [Table(tuple(map(str, line)), tuple(tuple(codes[x] for x in word) for word in options))
                       for line, options in zip(LINES, candidates)])
        domains = deduce(model, trace=False).domains
        for i in order:
            for index in LINES[i]:
                if shown[index] != "exact" and len(domains[str(index)]) == 1:
                    return i, len(candidates[i]), index, "crossing"
        i = order[0]
        index = next(k for k in LINES[i] if shown[k] != "exact")
        return i, len(candidates[i]), index, "letters"


def wortgeflecht(seed, difficulty):
    rng = random.Random(f"{seed}/{difficulty}")
    needed, reserve, misplaced = SETTINGS[difficulty]
    rows = pool()
    words = rows[rng.randrange(len(rows))]
    if rng.randrange(2):
        words = words[3:] + words[:3]
    target = lattice_letters(words)
    while True:
        letters = target.copy()
        cells = rng.sample(range(len(CELLS)), rng.randint(*misplaced))
        mixed = [letters[i] for i in cells]
        rng.shuffle(mixed)
        for index, letter in zip(cells, mixed):
            letters[index] = letter
        if swaps_needed(letters, target) == needed:
            break
    puzzle = LatticePuzzle(
        "wortgeflecht", TITLE,
        "Sechs deutsche Wörter mit je fünf Buchstaben kreuzen sich. Einige Buchstaben sind vertauscht. Grün steht "
        "richtig. Gelb gehört an eine andere Stelle desselben Wortes. Ziehe einen Buchstaben auf einen anderen oder "
        f"tippe beide nacheinander an, um sie zu tauschen. Du hast {needed+reserve} Züge. {needed} genügen.",
        Model({}, []), {"letters": target}, {},
        dict(kind="activity", mode="wortgeflecht", letters=letters, swaps=needed+reserve, needed=needed),
        seed, difficulty)
    puzzle.analysis.update(unique=False, logical_solvable=False, solution_verified=True,
                           difficulty_note=f"{needed} Züge sind mindestens nötig.")
    return puzzle
