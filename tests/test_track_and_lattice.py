from collections import Counter
from itertools import combinations
import unittest

from raetselkalender.catalog import generate
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint
from raetselkalender.route_generators import grid_edges
from raetselkalender.solver import deduce
from raetselkalender.track_puzzle import TrackPuzzle, track_model
from raetselkalender.word_games import lexicon
from raetselkalender.word_lattice import CELLS, SETTINGS, lattice_feedback, pool, read_words, swaps_needed

LEVELS = ("mittel", "schwer")


class TrackTests(unittest.TestCase):
    def test_seeds_repeat_and_follow_the_published_rules(self):
        for level, size in zip(LEVELS, (6, 8)):
            for seed in range(6):
                with self.subTest(level=level, seed=seed):
                    puzzle = generate("gleisbau", seed, level)
                    again = generate("gleisbau", seed, level)
                    self.assertEqual((puzzle.view, puzzle.solution, puzzle.givens), (again.view, again.solution, again.givens))
                    self.assertTrue(puzzle.analysis["unique"] and puzzle.analysis["logical_solvable"])
                    view = puzzle.view
                    self.assertEqual((view["rows"], view["cols"]), (size, size))
                    # Follow the track without the solver.
                    links = {}
                    for key, a, b in view["edges"]:
                        if puzzle.solution[key]:
                            links.setdefault(a, set()).add(b)
                            links.setdefault(b, set()).add(a)
                    path, previous = [view["start"]], None
                    while path[-1] != view["goal"]:
                        following, = links[path[-1]] - {previous}
                        previous = path[-1]
                        path.append(following)
                    self.assertEqual(len(path), len(set(path)))
                    self.assertEqual(set(path), set(links))
                    cells = [tuple(map(int, node.split(","))) for node in path]
                    self.assertEqual([sum(r == i for r, _ in cells) for i in range(size)], view["row_hints"])
                    self.assertEqual([sum(c == i for _, c in cells) for i in range(size)], view["col_hints"])
                    self.assertEqual(puzzle.check(puzzle.solution)[0], "correct")

    def test_only_hard_needs_the_isolation_rule(self):
        for level in LEVELS:
            for seed in range(6):
                with self.subTest(level=level, seed=seed):
                    puzzle = generate("gleisbau", seed, level)
                    v = puzzle.view
                    simple = track_model(v["edges"], v["rows"], v["start"], v["goal"], v["row_hints"], v["col_hints"], reach=False)
                    self.assertEqual(deduce(simple, puzzle.givens, trace=False).solved, level == "mittel")

    def test_a_separate_loop_is_wrong_even_if_all_numbers_fit(self):
        size, edges = 6, grid_edges(6, 6)
        path = [f"{r},0" for r in range(size)]
        ring = ["1,3", "1,4", "2,4", "2,3"]
        used = {frozenset(pair) for pair in [*zip(path, path[1:]), *zip(ring, ring[1:] + ring[:1])]}
        entries = {key: int(frozenset((a, b)) in used) for key, a, b in edges}
        cells = [tuple(map(int, node.split(","))) for node in path + ring]
        rows, cols = ([sum(cell[axis] == i for cell in cells) for i in range(size)] for axis in (0, 1))
        puzzle = TrackPuzzle("gleisbau", "", "", track_model(edges, size, path[0], path[-1], rows, cols), {}, {},
                             dict(kind="routes", mode="gleisbau", rows=size, cols=size, edges=edges, start=path[0], goal=path[-1],
                                  row_hints=rows, col_hints=cols), 0, "mittel")
        self.assertEqual(puzzle.check(entries)[0], "wrong")

    def test_incomplete_and_foreign_entries(self):
        puzzle = generate("gleisbau", 1, "mittel")
        entries = {key: puzzle.solution[key] for key in puzzle.editable}
        self.assertEqual(puzzle.check(entries)[0], "correct")
        key = next(key for key in entries if entries[key])
        self.assertEqual(puzzle.check(entries | {key: 0})[0], "wrong")
        self.assertEqual(puzzle.check(entries | {"E999": 1})[0], "invalid")
        del entries[key]
        self.assertEqual(puzzle.check(entries)[0], "incomplete")


class LatticeTests(unittest.TestCase):
    def test_every_stored_lattice_crosses_and_uses_known_words(self):
        known = set(lexicon().wordle)
        rows = pool()
        self.assertEqual(len({frozenset(row) for row in rows}), len(rows))
        for words in rows:
            self.assertEqual(len(set(words)), 6)
            self.assertLessEqual(set(words), known)
            for row in range(3):
                for col in range(3):
                    self.assertEqual(words[row][2*col], words[3+col][2*row])

    def test_seeds_repeat_and_have_the_promised_minimum(self):
        for level in LEVELS:
            needed, reserve, _ = SETTINGS[level]
            for seed in range(20):
                with self.subTest(level=level, seed=seed):
                    puzzle = generate("wortgeflecht", seed, level)
                    self.assertEqual(puzzle.view, generate("wortgeflecht", seed, level).view)
                    self.assertEqual(swaps_needed(puzzle.view["letters"], puzzle.target), needed)
                    self.assertEqual(puzzle.view["swaps"], needed + reserve)
                    self.assertEqual(puzzle.check(puzzle.solution)[0], "correct")

    def test_minimum_matches_a_complete_search(self):
        def search(letters, target):
            seen, front, steps = {letters}, [letters], 0
            while target not in seen:
                steps += 1
                following = []
                for state in front:
                    for i, j in combinations(range(len(state)), 2):
                        swapped = list(state)
                        swapped[i], swapped[j] = swapped[j], swapped[i]
                        if (new := tuple(swapped)) not in seen:
                            seen.add(new)
                            following.append(new)
                front = following
            return steps

        for start, target in (("ABAB", "BABA"), ("ABCA", "CAAB"), ("AABBC", "BCAAB"), ("ABCDE", "BCDEA"), ("AABBCC", "BCCAAB")):
            with self.subTest(start=start):
                self.assertEqual(swaps_needed(list(start), list(target)), search(tuple(start), tuple(target)))

    def test_another_valid_lattice_counts_and_a_similar_one_does_not(self):
        puzzle = generate("wortgeflecht", 3, "mittel")
        place = {cell: i for i, cell in enumerate(CELLS)}
        mirrored = [puzzle.target[place[c, r]] for r, c in CELLS]
        self.assertNotEqual(mirrored, puzzle.target)
        self.assertEqual(puzzle.check({"letters": mirrored})[0], "correct")
        i, j = next((i, j) for i, j in combinations(range(len(CELLS)), 2) if mirrored[i] != mirrored[j])
        mirrored[i], mirrored[j] = mirrored[j], mirrored[i]
        self.assertEqual(puzzle.check({"letters": mirrored})[0], "wrong")
        self.assertEqual(puzzle.check({"letters": ["x"] * len(CELLS)})[0], "invalid")

    def test_yellow_never_promises_more_letters_than_the_word_has(self):
        puzzle = generate("wortgeflecht", 5, "schwer")
        letters = puzzle.view["letters"]
        for i, mark in enumerate(lattice_feedback(letters, puzzle.target)):
            self.assertEqual(mark == "exact", letters[i] == puzzle.target[i])
        self.assertEqual(Counter(letters), Counter(puzzle.target))
        self.assertEqual(len(read_words(letters)), 6)


class CheckpointTests(unittest.TestCase):
    def test_progress_survives_a_round_trip(self):
        track = generate("gleisbau", 7, "schwer")
        lattice = generate("wortgeflecht", 7, "schwer")
        for puzzle, state in ((track, {track.editable[0]: 1}), (lattice, {"letters": lattice.target, "swaps": 3})):
            with self.subTest(kind=puzzle.type_id):
                key, seed, level, options, progress = unpack_checkpoint(pack_checkpoint(puzzle, state, [], {}))
                self.assertEqual(progress[0], state)
                self.assertEqual(generate(key, seed, level, **options).view, puzzle.view)
