"""Themed word paths with a final word in reading order."""
from functools import lru_cache
from importlib.resources import files
import json
import random

from .gruppen import theme_bank
from .puzzle import LogicalProofMissing, Puzzle
from .solver import Model
from .word_games import ALPHABET


@lru_cache(maxsize=1)
def vocabulary():
    # Keep the additions separate so earlier Gruppen and Wortring seeds stay stable.
    base = theme_bank("mittel")
    additions = files("raetselkalender").joinpath("data", "suchsel.json")
    result = {}
    for theme, (english, words) in json.loads(additions.read_text(encoding="utf-8")).items():
        terms = set(words) | {w.lower() for w in base.get(theme, ())}
        result[theme] = (english, tuple(sorted(w for w in terms if 4 <= len(w) <= 9 and set(w) <= set(ALPHABET))))
    return result


@lru_cache(maxsize=2)
def neighbors(n):
    return tuple(tuple(r*n+c for r in range(max(0, i//n-1), min(n, i//n+2))
                       for c in range(max(0, i%n-1), min(n, i%n+2)) if r*n+c != i)
                 for i in range(n*n))


def choose_words(rng, terms, n):
    # One word per initial. Every partial sum stores an example using only
    # already processed initials, including the final word in the size budget.
    pool = [w for w in terms if (4 <= len(w) <= 7 if n == 5 else 5 <= len(w) <= 9)]
    rng.shuffle(pool)
    groups = {}
    for word in pool:
        groups.setdefault(word[0], []).append(word)
    sums = {(0, 0): ()}
    for words in groups.values():
        for (count, total), chosen in list(sums.items()):
            for word in words:
                length = total + len(word)
                remaining = n - count - 1
                if remaining * (4 if n == 5 else 5) <= n*n-length <= remaining * (7 if n == 5 else 9):
                    sums.setdefault((count+1, length), (*chosen, word))
        if (n, n*n) in sums:
            chosen = list(sums[n, n*n])
            rng.shuffle(chosen)
            return chosen
    raise LogicalProofMissing("Keine passende Wortkombination.")


def layout(rng, words, n):
    # Reconnect an endpoint to an interior neighbor and reverse the cut-off
    # segment. This leaves a single self-avoiding walk covering the entire board.
    route = [r*n+(n-1-c if r%2 else c) for r in range(n) for c in range(n)]
    adjacent = neighbors(n)
    for attempt in range(160):
        for _ in range(n*n if not attempt else n):
            if rng.randrange(2):
                route.reverse()
            pivot = route.index(rng.choice(adjacent[route[-1]]))
            route[pivot+1:] = reversed(route[pivot+1:])
        rng.shuffle(words)
        tail = words[-1]
        gaps = [0]*n
        for _ in tail:
            gaps[rng.randrange(n)] += 1
        paths = []
        start = 0
        for word, gap in zip(words[:-1], gaps):
            start += gap
            path = route[start:start+len(word)]
            start += len(word)
            moves = [b-a for a, b in zip(path, path[1:])]
            turns = sum(a != b for a, b in zip(moves, moves[1:]))
            if turns < (1 if n == 5 else 2) or not any(abs(m) in (n-1, n+1) for m in moves):
                break
            paths.append(path)
        else:
            remaining = leftovers(n, paths)
            if len({i//n for i in remaining}) < 3 or len({i%n for i in remaining}) < 3:
                continue
            letters = [""]*(n*n)
            for path, word in zip(paths + [remaining], words, strict=True):
                for i, letter in zip(path, word, strict=True):
                    letters[i] = letter
            return "".join(letters), paths, remaining
    raise LogicalProofMissing("Kein geschlängeltes Suchfeld gefunden.")


def leftovers(n, paths):
    used = {i for path in paths for i in path}
    return [i for i in range(n*n) if i not in used]


def read(letters, path):
    return "".join(letters[i] for i in path)


def find_paths(letters, n, word):
    adjacent = neighbors(n)

    def visit(path):
        if len(path) == len(word):
            yield path
            return
        for i in adjacent[path[-1]]:
            if i not in path and letters[i] == word[len(path)]:
                yield from visit((*path, i))

    for i, letter in enumerate(letters):
        if letter == word[0]:
            yield from visit((i,))


def solve_board(view):
    """Enumerate compatible paths, including alternate routes through repeated letters."""
    letters, n = view["letters"], view["size"]
    terms = vocabulary()[view["theme"]][1]
    options = []
    for clue in view["clues"]:
        paths = []
        for word in terms:
            if len(word) == len(clue) and (word == clue or clue == word[0] + "·"*(len(word)-1)):
                paths.extend(find_paths(letters, n, word))
        options.append(paths)
    options.sort(key=len)
    solutions = []
    budget = 12000

    def visit(paths, used):
        nonlocal budget
        if len(paths) == len(options):
            final = read(letters, leftovers(n, paths))
            if final in terms and all(read(letters, path) != final for path in paths):
                solutions.append(paths)
            return
        for path in options[len(paths)]:
            budget -= 1
            if budget < 0 or len(solutions) > 128:
                raise LogicalProofMissing("Zu viele mögliche Wege im Suchsel.")
            if used.isdisjoint(path):
                visit((*paths, path), used.union(path))

    visit((), set())
    return solutions


class Suchsel(Puzzle):
    def compatible(self, found):
        taken = {tuple(path) for path in found}
        if len(taken) != len(found):
            return []
        return [paths for paths in self.routes if taken.issubset(paths)]

    def check(self, entries):
        if not isinstance(entries, dict):
            return "invalid", []
        paths, final = entries.get("found", []), entries.get("path", [])
        n = self.view["size"]
        if not isinstance(paths, list) or not isinstance(final, list) or not all(
                isinstance(p, list) and all(type(i) is int and 0 <= i < n*n for i in p)
                for p in paths + [final]):
            return "invalid", []
        cells = [i for path in paths + [final] for i in path]
        if len(set(cells)) != len(cells) or not self.compatible(paths):
            return "wrong", []
        if len(paths) < n-1:
            if any(b not in neighbors(n)[a] for a, b in zip(final, final[1:])):
                return "wrong", []
            return "incomplete", []
        rest = leftovers(n, paths)
        if final != rest[:len(final)]:
            return "wrong", []
        return ("correct" if final == rest else "incomplete"), []


def suchsel(seed, difficulty):
    rng = random.Random(seed)
    n = 5 if difficulty == "mittel" else 7
    theme = rng.choice(sorted(vocabulary()))
    english, terms = vocabulary()[theme]
    words = choose_words(rng, terms, n)
    letters, found, final = layout(rng, words, n)
    clues = sorted(w if n == 5 else w[0] + "·"*(len(w)-1) for w in words[:-1])
    view = dict(kind="activity", mode="suchsel", size=n, letters=letters, clues=clues,
                theme=theme, english=english, final_length=len(final))
    routes = solve_board(view)
    if not routes or any(read(letters, leftovers(n, paths)) != words[-1] for paths in routes):
        raise LogicalProofMissing("Das Lösungswort ist nicht eindeutig.")
    puzzle = Suchsel("suchsel", "Suchsel",
        "Finde die Wörter zum Thema. Auf Schwer siehst du nur Anfangsbuchstaben und Wortlängen. "
        "Tippe die Buchstaben an oder ziehe über benachbarte Felder, auch diagonal. Die Richtung darf jederzeit wechseln. "
        "Jedes Feld zählt einmal. Tippe auf das letzte Feld, um einen Schritt zurückzugehen. "
        "Wähle am Ende die übrigen Felder zeilenweise von links oben nach rechts unten. "
        "Sie ergeben ein weiteres Wort zum selben Thema.",
        Model({}, []), dict(found=found, path=final), {}, view, seed, difficulty,
        analysis=dict(unique=len(routes) == 1, final_word_unique=True, word_list_checked=True,
                      logical_solvable=False, route_count=len(routes)))
    puzzle.routes = routes
    return puzzle
