import json
import unittest

from raetselkalender.catalog import CATALOG, generate
from raetselkalender.checkpoint import pack_checkpoint, unpack_checkpoint


class OnesTwosTests(unittest.TestCase):
    kind = "lauter-einser-und-zweier"

    def test_sizes(self):
        self.assertEqual([item.id for item in CATALOG if item.id.startswith(self.kind)], [self.kind])
        self.assertEqual(generate(self.kind, 42).view["size"], 5)
        with self.assertRaises(ValueError):
            generate(self.kind, 42, size=7)

    def test_checkpoints(self):
        for size in (5, 6):
            for difficulty in ("mittel", "schwer"):
                puzzle = generate(self.kind, 42, difficulty, size=size)
                self.assertEqual(puzzle.view["size"], size)
                saved = json.loads(pack_checkpoint(puzzle, {}, [], {}))
                self.assertEqual(saved[4]["size"], size)
                for legacy in (False, True):
                    if legacy:
                        saved[1] = f"{self.kind}-{size}x{size}"
                        saved[4] = {}
                    key, seed, level, options, _ = unpack_checkpoint(json.dumps(saved))
                    restored = generate(key, seed, level, **options)
                    self.assertEqual(puzzle.export(True), restored.export(True))
