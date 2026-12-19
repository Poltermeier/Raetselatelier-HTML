import unittest
import json

from raetselkalender.catalog import generate
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint
from raetselkalender.word_games import lexicon, normalize_word, ring_candidates, ring_readings, word_feedback


class GermanWordGames(unittest.TestCase):
    def test_duplicate_feedback_reserves_correct_positions(self):
        self.assertEqual(
            word_feedback("tasse", "tanne"),
            ("exact", "exact", "absent", "absent", "exact"),
        )
        self.assertEqual(word_feedback("aab", "baa"), ("present", "exact", "present"))
        self.assertEqual(normalize_word("  GROẞE ÄHRE  "), "große ähre")

    def test_wordle_has_valid_targets_and_attempt_limits_without_a_hint(self):
        data = lexicon()
        for difficulty, length, attempts in (("mittel", 5, 6), ("schwer", 6, 5)):
            puzzle = generate("wordle", 42, difficulty)
            answer = puzzle.answer_words[0]
            self.assertEqual(puzzle.title, "Wordle")
            self.assertEqual(len(answer), length)
            self.assertEqual(puzzle.view["attempts"], attempts)
            self.assertNotIn("theme", puzzle.view)
            self.assertIn(answer, data.words)
            self.assertIn(answer, data.wordle)
            self.assertEqual(puzzle.word_error(answer), "")
            self.assertTrue(puzzle.is_solved([answer]))
            self.assertNotIn("solution", puzzle.export())

    def test_wordle_accepts_inflections_and_draws_from_a_broader_target_list(self):
        data = lexicon()
        for difficulty, guess in (("mittel", "bäume"), ("schwer", "tische")):
            puzzle = generate("wordle", 42, difficulty)
            self.assertEqual(puzzle.word_error(guess), "")
            self.assertNotIn(guess, data.wordle)
            targets = [word for word in data.wordle if len(word) == len(guess)]
            self.assertGreater(len(targets), 500)
        self.assertGreater(len(data.words), 50_000)
        self.assertNotIn("delhi", data.wordle)

    def test_workshop_requires_dictionary_letters_and_distinct_words(self):
        for difficulty in ("mittel", "schwer"):
            for seed in (0, 1, 42, 31415, 65535):
                puzzle = generate("spelling-bee", seed, difficulty)
                view = puzzle.view
                self.assertEqual(puzzle.title, "Spelling Bee")
                self.assertEqual(len(set(view["letters"])), 9)
                self.assertEqual(view["goal"], 8 if difficulty == "mittel" else 12)
                self.assertGreaterEqual(len(puzzle.answer_words), view["goal"] + 8)
                self.assertGreaterEqual(len(lexicon().bee_common_v3.intersection(puzzle.answer_words)), view["goal"])
                self.assertTrue(set(puzzle.answer_words) <= lexicon().bee_words_v3)
                self.assertTrue(all(not puzzle.word_error(word) for word in puzzle.answer_words))
                self.assertTrue(all(len(word) == len(set(word)) for word in puzzle.answer_words))
                repeated = view["required"] * view["minimum"]
                self.assertIn("höchstens einmal", puzzle.word_error(repeated))
                self.assertTrue(puzzle.word_error("zzz"))
                self.assertFalse(puzzle.is_solved([puzzle.answer_words[0]] * view["goal"]))
                self.assertTrue(puzzle.is_solved(list(puzzle.answer_words[:view["goal"]])))

    def test_spelling_bee_filters_reported_entries_and_keeps_german_forms(self):
        data = lexicon()
        rejected = {"fight", "shift", "shit", "site", "thing", "fite", "hein", "niet",
                    "disc", "ichs", "inch", "isch", "ische", "nice", "schen", "schi",
                    "schneid", "sech", "siech"}
        self.assertTrue(rejected.isdisjoint(data.bee_words_v3))
        self.assertTrue({"geist", "gift", "giften", "hing", "hängt", "niest",
                         "sein", "seit", "siegt", "sieht", "teig", "tief", "deich",
                         "dich", "nische", "schien", "jüdische", "jüdischen"} <= data.bee_words_v3)

    def test_spelling_bee_checkpoint_retains_its_word_list(self):
        for version in (2, 3, 4):
            puzzle = generate("spelling-bee", 42, "mittel", bee_version=version)
            checkpoint = json.loads(pack_checkpoint(puzzle, {}, [], {}))
            if version == 2:
                del checkpoint[4]["bee_version"]
            key, seed, level, options, _ = unpack_checkpoint(json.dumps(checkpoint))
            restored = generate(key, seed, level, **options)
            self.assertEqual(restored.view, puzzle.view)
            self.assertEqual(restored.answer_words, puzzle.answer_words)

    def test_editorial_cleanup_removes_non_german_entries_and_keeps_german_words(self):
        data = lexicon()
        removed = {"mußte", "bißchen", "board", "tokyo", "yeah", "aufm", "morgendstern", "zehntkampf"}
        for vocabulary in (data.words, set(data.wordle), data.bee_words_v4, *data.themes.values()):
            self.assertTrue(removed.isdisjoint(vocabulary))
        self.assertTrue({"neger", "bitch", "ficken", "sorry"}.isdisjoint(data.wordle))
        self.assertTrue({"bitch", "beat", "nehm", "schäm", "mußte", "fotze"}.isdisjoint(data.bee_words_v4))
        self.assertTrue({"musste", "bisschen", "kiwi", "ballett", "laptop", "schön", "gehen"} <= data.words)
        self.assertIn("morgenstern", data.themes["Weltraum und Astronomie"])
        self.assertIn("zehnkampf", data.themes["Sport und Bewegung"])
        # Retired entries remain available for the generator versions that published them.
        self.assertIn("mußte", data.bee_words_v3)
        self.assertIn("board", data.legacy_wordle)
        self.assertIn("morgendstern", data.legacy_themes["Weltraum und Astronomie"])

    def test_editorial_lists_reproduce_the_published_source_lists(self):
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
        from word_editorial import DATA, legacy, refine
        stored = json.loads(DATA.read_text(encoding="utf-8"))
        self.assertEqual(refine(legacy(stored)), stored)

    def test_word_version_redraws_retired_words_and_old_checkpoints_keep_theirs(self):
        data = lexicon()
        changed = 0
        for key in ("wordle", "wortring"):
            for seed in range(150):
                current = generate(key, seed, "mittel")
                original = generate(key, seed, "mittel", word_version=1)
                self.assertNotIn(current.answer_words[0], data.retired)
                self.assertEqual(current.view["word_version"], 2)
                self.assertNotIn("word_version", original.view)
                changed += current.answer_words != original.answer_words
                checkpoint = json.loads(pack_checkpoint(original, {}, [], {}))
                del checkpoint[4]["word_version"]
                key_, seed_, level, options, _ = unpack_checkpoint(json.dumps(checkpoint))
                self.assertEqual(generate(key_, seed_, level, **options).answer_words, original.answer_words)
        self.assertLess(changed, 30)
        legacy = generate("wordle", 49, "mittel", word_version=1)
        self.assertEqual(legacy.word_error(legacy.answer_words[0]), "")

    def test_ring_replays_every_position_in_either_direction(self):
        themes = lexicon().themes
        seen = set()
        for seed in range(20):
            for difficulty in ("mittel", "schwer"):
                puzzle = generate("wortring", seed, difficulty)
                letters = puzzle.view["letters"]
                if difficulty == "schwer":
                    self.assertTrue(11 <= len(letters) <= 16)
                directions = puzzle.ring_direction
                indexes = [(puzzle.ring_start + directions * i) % len(letters) for i in range(len(letters))]
                expected = "".join(letters[i] for i in indexes)
                self.assertEqual(len(set(indexes)), len(letters))
                self.assertEqual(puzzle.answer_words, (expected,))
                self.assertEqual(ring_readings(letters).intersection(themes[puzzle.view["theme"]]), {expected})
                self.assertEqual(puzzle.word_error(expected), "")
                self.assertTrue(puzzle.word_error(expected + expected[0]))
                other = next(word for word in ring_readings(letters) if word != expected)
                self.assertTrue(puzzle.word_error(other))
                self.assertNotIn("Startfeld", puzzle.export())
                self.assertEqual(puzzle.export(True)["solution"]["Startfeld"], puzzle.ring_start + 1)
                seen.add(directions)
        self.assertEqual(seen, {-1, 1})
        self.assertEqual(max(len(word) for _, word in ring_candidates("schwer")), 16)

    def test_ring_has_new_topics_and_words_in_both_difficulties(self):
        middle = ring_candidates("mittel")
        hard = ring_candidates("schwer")
        self.assertIn(("Weltraum und Astronomie", "planet"), middle)
        self.assertIn(("Schule und Unterricht", "taschenrechner"), hard)
        self.assertGreater(len(middle), 800)
        self.assertGreater(len(hard), 500)
