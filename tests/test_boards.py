import ast
from pathlib import Path
import unittest

from raetselkalender import boards
from raetselkalender.catalog import CATALOG, generate

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("render", "change", "paint", "solution", "reset", "meta", "capture", "restore", "signature", "settle")


class BoardTests(unittest.TestCase):
    def test_every_method_exists_once_in_the_window(self):
        methods = {}
        for path in (ROOT / "raetselkalender").glob("*.py"):
            for node in ast.parse(path.read_text(encoding="utf-8")).body:
                if isinstance(node, ast.ClassDef) and (node.name.endswith("UI") or path.stem == "gui"):
                    for item in node.body:
                        if isinstance(item, ast.FunctionDef):
                            methods.setdefault(item.name, []).append(path.name)
        for name, board in {**boards.BOARDS, **boards.TYPE_BOARDS}.items():
            for field in FIELDS:
                method = getattr(board, field)
                if method is not None:
                    with self.subTest(board=name, field=field):
                        self.assertEqual(len(methods.get(method, ())), 1, method)

    def test_undo_state_has_both_directions(self):
        for name, board in {**boards.BOARDS, **boards.TYPE_BOARDS}.items():
            with self.subTest(board=name):
                self.assertEqual(board.capture is None, board.restore is None)

    def test_special_types_are_in_the_catalog(self):
        self.assertLessEqual(boards.TYPE_BOARDS.keys(), {item.id for item in CATALOG})

    def test_number_grids_use_the_shared_entries(self):
        board = boards.board_for(generate("sudoku", 1, "leicht"))
        self.assertEqual((board.render, board.change, board.paint), ("render_grid", "check_entries", None))


if __name__ == "__main__":
    unittest.main()
