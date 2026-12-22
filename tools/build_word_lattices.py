"""Build the pool for Wortgeflecht. Its seeds draw from the stored order, so never reorder old entries."""
from collections import Counter
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from raetselkalender.word_games import lexicon
from raetselkalender.word_lattice import lattice_letters, lattices

COUNT, REPEATS = 600, 12
# The finished lattice shows all six words. These stay valid for hints, but no lattice uses them.
EXCLUDED = set("penis hoden busen luder idiot köter zicke loser tumor zeugs sekte".split())


def build():
    data = lexicon()
    words = [w for w in data.wordle if len(w) == 5 and w not in data.retired]
    rng = random.Random(20261222)
    uses, result, seen = Counter(), [], set()
    while len(result) < COUNT:
        usable = [w for w in words if uses[w] < REPEATS and w not in EXCLUDED]
        entry = next(lattices(usable, rng=rng), None)
        if entry is None:
            break
        if frozenset(entry) in seen:
            continue
        # With these letters the listed words must allow this lattice and its mirror image only.
        found = {frozenset((row[:3], row[3:])) for row in lattices(words, bag=Counter(lattice_letters(entry)))}
        if found != {frozenset((entry[:3], entry[3:]))}:
            continue
        uses.update(entry)
        seen.add(frozenset(entry))
        result.append(entry)
    path = ROOT / "raetselkalender" / "data" / "word_lattices.json"
    path.write_text("[\n" + ",\n".join(json.dumps(row, ensure_ascii=False) for row in result) + "\n]\n", encoding="utf-8")
    print(len(result), "lattices,", len(uses), "different words")


if __name__ == "__main__":
    build()
