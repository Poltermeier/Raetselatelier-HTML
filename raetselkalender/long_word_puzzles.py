"""Connected word paths and overlapping anagram clues."""
from collections import Counter, defaultdict
from functools import lru_cache
from importlib.resources import files
from itertools import combinations
import json
import random

from .puzzle import LogicalProofMissing
from .word_games import WordPuzzle, lexicon, make_word_puzzle, normalize_word


# Editorial exclusions concern displayed clues. Dictionary validation still uses
# the full vocabulary to detect competing answers.
CLUE_EXCLUSIONS = frozenset({
    "fotze", "fotzen", "hure", "huren", "kanake", "kanaken", "neger", "negern", "negers",
    "penner", "pennern", "rita", "schlampe", "schlampen", "schwuchtel", "schwuchteln",
    "thai", "zigeuner", "zigeunern", "zigeuners",
})


@lru_cache(maxsize=1)
def long_themes():
    base = lexicon().legacy_themes
    path = files("raetselkalender").joinpath("data", "long_word_themes.json")
    additions = json.loads(path.read_text(encoding="utf-8"))
    return {theme: base[theme] | set(additions.get(theme, ())) for theme in base}


@lru_cache(maxsize=1)
def long_vocabulary():
    # The legacy entries stay as competing readings, so existing boards keep their unique answer.
    return lexicon().legacy_words.union(lexicon().bee_words, *long_themes().values())


@lru_cache(maxsize=None)
def words_by_length(length):
    return tuple(sorted(word for word in long_vocabulary() if len(word) == length))


def snake_edges(rows, cols, diagonal_phase):
    edges = []
    for row in range(rows):
        for col in range(cols):
            here = row * cols + col
            if col + 1 < cols:
                edges.append((here, here + 1))
            if row + 1 < rows:
                edges.append((here, here + cols))
                if col + 1 < cols:
                    if (row + col + diagonal_phase) % 2:
                        edges.append((here + 1, here + cols))
                    else:
                        edges.append((here, here + cols + 1))
    return tuple(edges)


def neighbors_of(size, edges):
    neighbors = [[] for _ in range(size)]
    for left, right in edges:
        neighbors[left].append(right)
        neighbors[right].append(left)
    return neighbors


def random_snake_path(neighbors, length, rng):
    for _ in range(120):
        path = [rng.randrange(len(neighbors))]
        visited = set(path)
        while len(path) < length:
            choices = [cell for cell in neighbors[path[-1]] if cell not in visited]
            if not choices:
                break
            # Favor entering cells whose remaining exits might otherwise close.
            rng.shuffle(choices)
            cell = min(choices, key=lambda cell: sum(other not in visited for other in neighbors[cell]))
            path.append(cell)
            visited.add(cell)
        if len(path) == length:
            return tuple(path)
    return None


def legal_snake_path(neighbors, path):
    return (all(type(cell) is int and 0 <= cell < len(neighbors) for cell in path)
            and len(set(path)) == len(path)
            and all(right in neighbors[left] for left, right in zip(path, path[1:])))


def find_snake_path(letters, neighbors, word, prefix=()):
    if not legal_snake_path(neighbors, prefix) or not word.startswith("".join(letters[cell] for cell in prefix)):
        return None

    def search(path, used):
        if len(path) == len(word):
            return path
        next_letter = word[len(path)]
        choices = neighbors[path[-1]] if path else range(len(letters))
        for cell in choices:
            bit = 1 << cell
            if letters[cell] == next_letter and not used & bit:
                result = search(path + (cell,), used | bit)
                if result is not None:
                    return result
        return None

    return search(tuple(prefix), sum(1 << cell for cell in prefix))


def snake_readings(letters, edges, length):
    available = Counter(letters)
    neighbors = neighbors_of(len(letters), edges)
    for word in words_by_length(length):
        if not (Counter(word) - available):
            path = find_snake_path(letters, neighbors, word)
            if path is not None:
                yield word, path


def signature(word):
    return "".join(sorted(word))


@lru_cache(maxsize=2)
def familiar_anagrams(refined=False):
    # Keep clue words recognizable even though the full dictionary verifies answers.
    data = lexicon()
    if refined:
        vocabulary = data.bee_common_v4.union(data.wordle, *data.themes.values())
    else:
        vocabulary = data.bee_common.union(data.legacy_wordle, *data.legacy_themes.values())
    index = defaultdict(list)
    for word in sorted(vocabulary - CLUE_EXCLUSIONS):
        if 4 <= len(word) <= 10:
            index[signature(word)].append(word)
    return index


def overlapping_sets(word, count, *, reveal_segment=False, refined=False):
    index = familiar_anagrams(refined)
    windows = []
    for start in range(len(word) - 3):
        for end in range(start + 4, min(start + 10, len(word)) + 1):
            segment = word[start:end]
            if len(segment) == len(word):
                continue
            choices = index.get(signature(segment), ())
            if choices:
                rearranged = [clue for clue in choices if clue != segment]
                if rearranged or reveal_segment:
                    windows.append((start, end, rearranged or choices, bool(rearranged)))
    for spans in combinations(windows, count):
        if spans[0][0] != 0 or spans[-1][1] != len(word):
            continue
        if sum(rearranged for _, _, _, rearranged in spans) < count - 1:
            continue
        if all(a < c < b < d for (a, b, _, _), (c, d, _, _) in zip(spans, spans[1:])):
            yield spans


def word_fits_intervals(word, clues):
    return all(signature(word[start:end]) == signature(clue) for start, end, clue in clues)


class LongWordPuzzle(WordPuzzle):
    def snake_path(self, word, prefix=()):
        view = self.view
        return find_snake_path(view["letters"], neighbors_of(len(view["letters"]), view["edges"]), word, prefix)

    def word_error(self, word):
        view = self.view
        if len(word) != view["length"]:
            return f"Das Wort braucht genau {view['length']} Buchstaben."
        snake = view["mode"] == "schlaengelwort"
        if not snake and not word_fits_intervals(word, view["clues"]):
            return "Die Buchstaben passen noch nicht in alle Bereiche."
        if word not in long_vocabulary():
            return "Dieses Wort steht nicht im deutschen Spielwortschatz."
        if snake and self.snake_path(word) is None:
            return "Dafür gibt es keinen durchgehenden Weg im Gitter."
        return ""

    def check(self, entries):
        word = entries.get("word")
        if not isinstance(word, str):
            return "incomplete", []
        word = normalize_word(word)
        if self.word_error(word):
            return "wrong", []
        if "path" in entries and self.type_id == "schlaengelwort":
            path = entries["path"]
            if not isinstance(path, (tuple, list)) or not legal_snake_path(
                    neighbors_of(len(self.view["letters"]), self.view["edges"]), path):
                return "invalid", []
            if "".join(self.view["letters"][cell] for cell in path) != word:
                return "wrong", []
        return "correct", []

    def export(self, include_solution=False):
        data = super().export(include_solution)
        if include_solution:
            data["solution"].update(self.solution)
        return data


def classic_snake_layout(hard, candidates, rng):
    rows, cols = (4, 5) if hard else (4, 4)
    edges = snake_edges(rows, cols, rng.randrange(2))
    neighbors = neighbors_of(rows * cols, edges)
    for _ in range(50):
        theme, word = rng.choice(candidates)
        path = random_snake_path(neighbors, len(word), rng)
        if path is None:
            continue
        letters = rng.choices("aeinnrstulmogkhcdp", k=rows * cols)
        for cell, letter in zip(path, word, strict=True):
            letters[cell] = letter
        yield theme, word, path, dict(rows=rows, cols=cols, letters=tuple(letters), edges=edges)


def full_snake_layout(hard, candidates, rng):
    rows, cols = (4, 5) if hard else (4, 4)
    corners = ((0, 0), (0, cols - 1), (rows - 1, 0), (rows - 1, cols - 1))
    for _ in range(120):
        theme, word = rng.choice(candidates)
        omitted = set(rng.sample(corners, rows * cols - len(word)))
        cells = tuple((r, c) for r in range(rows) for c in range(cols) if (r, c) not in omitted)
        straight, diagonal = [], []
        for (a, (r, c)), (b, (s, d)) in combinations(enumerate(cells), 2):
            dr, dc = abs(r - s), abs(c - d)
            if max(dr, dc) == 1:
                (diagonal if dr and dc else straight).append((a, b))
        neighbors = neighbors_of(len(cells), straight + diagonal)
        path = random_snake_path(neighbors, len(cells), rng)
        if path is None:
            continue
        segments = [(cells[a], cells[b]) for a, b in zip(path, path[1:])]
        steps = [(s - r, d - c) for (r, c), (s, d) in segments]
        diagonal_squares = [(min(r, s), min(c, d)) for (r, c), (s, d) in segments if r != s and c != d]
        crossings = len(diagonal_squares) - len(set(diagonal_squares))
        turns = sum(first != second for first, second in zip(steps, steps[1:]))
        if len(diagonal_squares) < (8 if hard else 5) or crossings < (2 if hard else 1) or turns < (11 if hard else 8):
            continue
        route = {tuple(sorted((a, b))) for a, b in zip(path, path[1:])}
        edges = straight + [edge for edge in diagonal if edge in route or rng.random() < (.8 if hard else .65)]
        letters = [""] * len(cells)
        for cell, letter in zip(path, word, strict=True):
            letters[cell] = letter
        yield theme, word, path, dict(rows=rows, cols=cols, cells=cells, letters=tuple(letters), edges=tuple(edges))


def schlaengelwort(seed, difficulty, *, snake_version=2):
    rng = random.Random(seed)
    hard = difficulty == "schwer"
    minimum, maximum = (17, 20) if hard else (13, 16)
    candidates = [(theme, word) for theme, words in long_themes().items() for word in sorted(words)
                  if minimum <= len(word) <= maximum]
    legacy = snake_version == 1
    layouts = (classic_snake_layout if legacy else full_snake_layout)(hard, candidates, rng)
    rule = ("Folge den gezeichneten Linien und nutze jedes Feld höchstens einmal. Einige Felder dürfen übrig bleiben."
            if legacy else "Folge den gezeichneten Linien und nutze jedes Feld genau einmal. Kreuzungen ohne Buchstaben sind keine Abzweigung.")
    for theme, word, path, layout in layouts:
        if any(other != word for other, _ in snake_readings(layout["letters"], layout["edges"], len(word))):
            continue
        if not legacy:
            layout["snake_version"] = snake_version
        puzzle = make_word_puzzle("schlaengelwort", "Schlängelwort",
            f"Finde ein deutsches Wort zum Thema. {rule} Wähle die Buchstaben im Gitter oder tippe das Wort ein.",
            seed, difficulty, (word,), puzzle_type=LongWordPuzzle, length=len(word), theme=theme, **layout)
        puzzle.solution = dict(word=word, path=path)
        return puzzle
    raise LogicalProofMissing("Kein eindeutiges Schlängelwort gefunden.")


def woerter_im_wort(seed, difficulty, *, intervals_version=3):
    rng = random.Random(seed)
    hard = difficulty == "schwer"
    minimum, maximum, count = (12, 16, 4) if hard else (10, 12, 3)
    candidates = [(theme, word) for theme, words in long_themes().items() for word in sorted(words)
                  if minimum <= len(word) <= maximum]
    refined = intervals_version >= 3
    for _, word in rng.sample(candidates, len(candidates)):
        if refined and word in lexicon().retired:
            continue
        layouts = list(overlapping_sets(word, count, reveal_segment=intervals_version == 1, refined=refined))
        rng.shuffle(layouts)
        for spans in layouts:
            clues = []
            for start, end, choices, _ in spans:
                available = sorted(set(choices) - {clue for _, _, clue in clues})
                if not available:
                    break
                clues.append((start, end, rng.choice(available)))
            if len(clues) != count:
                continue
            if any(other != word and word_fits_intervals(other, clues) for other in words_by_length(len(word))):
                continue
            puzzle = make_word_puzzle("woerter-im-wort", "Wörter im Wort",
                "Finde das deutsche Wort. Jeder markierte Bereich enthält genau die Buchstaben des dazugehörigen "
                "Hinweises, in beliebiger Reihenfolge. Überlappende Felder zählen für beide Bereiche. "
                "Tippe ein Kästchen an, um mögliche Buchstaben zu notieren.",
                seed, difficulty, (word,), puzzle_type=LongWordPuzzle, length=len(word),
                clues=tuple(clues), intervals_version=intervals_version)
            puzzle.solution = dict(word=word)
            return puzzle
    raise LogicalProofMissing("Kein eindeutiges Wort mit überlappenden Bereichen gefunden.")
