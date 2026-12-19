"""Seeded German word puzzles using the bundled open-licensed lexicon."""
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
import json
import random
import unicodedata

from .puzzle import Puzzle
from .solver import Model

LONG_WORD_MODES = ("schlaengelwort", "woerter-im-wort")
WORD_MODES = ("wortspur", "buchstabenwerkstatt", "wortring", *LONG_WORD_MODES)
# Types that redraw retired entries from version 2 of the word data on.
WORD_VERSIONED_TYPES = frozenset({"wortspur", "wortring"})
ALPHABET = "abcdefghijklmnopqrstuvwxyzäöüß"
BITS = {letter: 1 << i for i, letter in enumerate(ALPHABET)}


@dataclass(frozen=True)
class Lexicon:
    words: frozenset[str]
    themes: dict[str, frozenset[str]]
    wordle: tuple[str, ...]
    bee_words: frozenset[str]
    bee_common: frozenset[str]
    bee_words_v3: frozenset[str]
    bee_common_v3: frozenset[str]
    bee_words_v4: frozenset[str]
    bee_common_v4: frozenset[str]
    # Entries retired by tools/word_editorial.py. Older generator versions
    # still draw from the legacy lists so saved seeds keep their boards.
    legacy_words: frozenset[str]
    legacy_themes: dict[str, frozenset[str]]
    legacy_wordle: tuple[str, ...]
    retired: frozenset[str]


def normalize_word(text):
    return unicodedata.normalize("NFC", text.strip()).lower()


def display_word(word):
    return word.replace("ß", "ẞ").upper()


@lru_cache(maxsize=1)
def lexicon():
    path = files("raetselkalender").joinpath("data", "german_words.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    retired = data["retired"]
    themes = {theme: frozenset(words) for theme, words in data["themes"].items()}
    legacy_themes = {theme: (words - set(retired["themes_added"].get(theme, ())))
                     | set(retired["themes"].get(theme, ())) for theme, words in themes.items()}
    words = frozenset(data["words"])
    return Lexicon(
        words=words,
        themes=themes,
        wordle=tuple(data["wordle"]),
        bee_words=frozenset(data["bee_words"]),
        bee_common=frozenset(data["bee_common"]),
        bee_words_v3=frozenset(data["bee_words_v4"]).union(retired["bee_words_v3"]),
        bee_common_v3=frozenset(data["bee_common_v4"]).union(retired["bee_common_v3"]),
        bee_words_v4=frozenset(data["bee_words_v4"]),
        bee_common_v4=frozenset(data["bee_common_v4"]),
        legacy_words=(words - set(retired["words_added"])) | set(retired["words"]),
        legacy_themes=legacy_themes,
        legacy_wordle=tuple(sorted({*data["wordle"], *retired["wordle"]})),
        retired=frozenset(retired["words"]).union(retired["wordle"], retired["bee_words_v3"],
                                                  *retired["themes"].values()),
    )


def bee_vocabulary(version):
    data = lexicon()
    return {2: (data.bee_words, data.bee_common), 3: (data.bee_words_v3, data.bee_common_v3),
            4: (data.bee_words_v4, data.bee_common_v4)}[version]


def letter_mask(word):
    return sum(BITS[letter] for letter in set(word))


@lru_cache(maxsize=3)
def workshop_lexicon(version):
    vocabulary = bee_vocabulary(version)[0]
    indexed = tuple((word, letter_mask(word)) for word in sorted(vocabulary))
    vowels = letter_mask("aeiouäöü")
    masks = tuple(sorted({mask for word, mask in indexed
                          if len(word) == 9 and (mask & vowels).bit_count() >= 2}))
    return indexed, masks


def word_feedback(guess, target):
    """Reserve exact matches before counting misplaced repeated letters."""
    remaining = Counter(answer for proposed, answer in zip(guess, target) if proposed != answer)
    result = []
    for proposed, answer in zip(guess, target):
        if proposed == answer:
            result.append("exact")
        elif remaining[proposed]:
            result.append("present")
            remaining[proposed] -= 1
        else:
            result.append("absent")
    return tuple(result)


def ring_readings(letters):
    count = len(letters)
    return {''.join(letters[(start + step * i) % count] for i in range(count))
            for start in range(count) for step in (-1, 1)}


@lru_cache(maxsize=2)
def ring_candidates(difficulty):
    lower, upper = (4, 10) if difficulty == "mittel" else (11, 16)
    return tuple((theme, word) for theme, words in lexicon().legacy_themes.items() for word in sorted(words)
                 if lower <= len(word) <= upper and ring_readings(word).intersection(words) == {word})


def seeded_choice(rng, candidates, word_version, key=lambda item: item):
    """Draw like version 1 and redraw retired entries, so other seeds keep their word."""
    choice = rng.choice(candidates)
    if word_version >= 2:
        while key(choice) in lexicon().retired:
            choice = rng.choice(candidates)
    return choice


class WordPuzzle(Puzzle):
    def word_error(self, word):
        view = self.view
        mode = view["mode"]
        if mode == "buchstabenwerkstatt":
            maximum = len(view["letters"])
            if not view["minimum"] <= len(word) <= maximum:
                return f"Das Wort braucht zwischen {view['minimum']} und {maximum} Buchstaben."
            if not set(word) <= set(view["letters"]):
                return "Verwende nur die angezeigten Buchstaben."
            if len(set(word)) != len(word):
                return "Verwende jeden Buchstaben im Wort höchstens einmal."
            if view["required"] not in word:
                return f"{display_word(view['required'])} muss im Wort vorkommen."
            if word not in self.answer_words:
                return "Dieses Wort steht nicht im deutschen Spielwortschatz."
        elif len(word) != view["length"]:
            return f"Das Wort braucht genau {view['length']} Buchstaben."
        elif mode == "wortspur":
            if word not in lexicon().words and word != self.answer_words[0]:
                return "Dieses Wort steht nicht im deutschen Spielwortschatz."
        elif word != self.answer_words[0]:
            if word not in ring_readings(view["letters"]):
                return "Lies den ganzen Ring in einer Richtung, ohne einen Buchstaben zu überspringen."
            return "Diese Lesart passt nicht zum Thema."
        return ""

    def is_solved(self, words):
        if self.view["mode"] == "buchstabenwerkstatt":
            return len(set(words)) >= self.view["goal"]
        return bool(words and words[-1] == self.answer_words[0])

    def export(self, include_solution=False):
        data = super().export(include_solution)
        if include_solution:
            data["solution"] = {"Wörter": list(self.answer_words)}
            if self.view["mode"] == "wortring":
                data["solution"].update(Startfeld=self.ring_start + 1, Richtung=self.ring_direction)
        return data


def make_word_puzzle(mode, title, rules, seed, difficulty, answers, *, puzzle_type=WordPuzzle, **view):
    puzzle = puzzle_type(mode, title, rules, Model({}, []), {}, {},
                        dict(kind="activity", mode=mode, **view), seed, difficulty,
                        analysis=dict(unique=mode != "buchstabenwerkstatt", logical_solvable=False, word_list_checked=True))
    puzzle.answer_words = tuple(answers)
    return puzzle


def wortspur(seed, difficulty, *, word_version=2):
    rng = random.Random(seed)
    length, attempts = (5, 6) if difficulty == "mittel" else (6, 5)
    word = seeded_choice(rng, [word for word in lexicon().legacy_wordle if len(word) == length], word_version)
    versioned = {"word_version": word_version} if word_version != 1 else {}
    return make_word_puzzle("wortspur", "Wordle",
        f"Errate das deutsche Wort mit {length} Buchstaben in {attempts} Versuchen. "
        "Zu jedem Buchstaben erfährst du, ob er richtig steht, an anderer Stelle vorkommt oder fehlt. "
        "Ä, Ö, Ü und ß zählen als eigene Buchstaben.",
        seed, difficulty, (word,), length=length, attempts=attempts, **versioned)


def buchstabenwerkstatt(seed, difficulty, *, bee_version=4):
    rng = random.Random(seed)
    minimum, goal = (4, 8) if difficulty == "mittel" else (5, 12)
    indexed, masks = workshop_lexicon(bee_version)
    common = bee_vocabulary(bee_version)[1]
    for mask in rng.sample(masks, len(masks)):
        answers = tuple(word for word, bits in indexed if len(word) >= minimum and bits & mask == bits)
        familiar = Counter(letter for word in answers if word in common for letter in word)
        letters = [letter for letter in ALPHABET if BITS[letter] & mask]
        required = [letter for letter in letters if familiar[letter] >= goal
                    and sum(letter in word for word in answers) >= goal + 8]
        if required:
            mandatory = rng.choice(required)
            rng.shuffle(letters)
            puzzle = make_word_puzzle("buchstabenwerkstatt", "Spelling Bee",
                f"Finde {goal} verschiedene deutsche Wörter mit mindestens {minimum} Buchstaben. "
                "Verwende die neun angezeigten Buchstaben. Der Pflichtbuchstabe in der Mitte gehört in jedes Wort. "
                "Jeder Buchstabe darf pro Wort höchstens einmal vorkommen.",
                seed, difficulty, (word for word in answers if mandatory in word),
                letters=letters, required=mandatory, minimum=minimum, goal=goal)
            if bee_version != 2:
                puzzle.view["bee_version"] = bee_version
            return puzzle
    raise ValueError("Für diesen Seed konnte keine ausreichend ergiebige Buchstabenauswahl erzeugt werden.")


def wortring(seed, difficulty, *, word_version=2):
    rng = random.Random(seed)
    theme, word = seeded_choice(rng, ring_candidates(difficulty), word_version, key=lambda item: item[1])
    count = len(word)
    start = rng.randrange(count)
    direction = rng.choice((1, -1))
    letters = [""] * count
    for i, letter in enumerate(word):
        letters[(start + i * direction) % count] = letter
    puzzle = make_word_puzzle("wortring", "Wortring",
        "Der Hinweis nennt das Thema des gesuchten Wortes. Beginne bei einem beliebigen Buchstaben. "
        "Lies den Ring im oder gegen den Uhrzeigersinn und verwende jedes Feld genau einmal. "
        "Tippe das Wort ein oder wähle die Buchstaben nacheinander im Ring.",
        seed, difficulty, (word,), theme=theme, length=count, letters=letters)
    if word_version != 1:
        puzzle.view["word_version"] = word_version
    puzzle.ring_start = start
    puzzle.ring_direction = direction
    return puzzle
