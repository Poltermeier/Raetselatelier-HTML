"""Regression coverage for the network board's canvas layout."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from raetselkalender.catalog import generate
from raetselkalender.network_puzzles import TOPOLOGY_FAMILIES
from raetselkalender.spatial_ui import SpatialUI
from raetselkalender.word_ui import WordGamesUI


def browser_canvas():
    path = Path(__file__).resolve().parents[1] / "browser" / "tkinter.py"
    spec = spec_from_file_location("topology_test_tk", path)
    tk = module_from_spec(spec)
    with patch.dict(sys.modules, {"js": SimpleNamespace(
            atelierEmit=lambda *_: None, atelierTimer=lambda *_: None, atelierCancelTimer=lambda *_: None)}):
        spec.loader.exec_module(tk)
    return tk


class TopologyLayoutTests(unittest.TestCase):
    def test_clues_clear_every_button_row_and_fit_in_scroll_region(self):
        tk = browser_canvas()

        class Board(SpatialUI):
            word_text = WordGamesUI.word_text
            paint_activity = SpatialUI.paint_network

            def activity_button(self, text, command, x, y, width, *, tags, height, style):
                button = tk.Button(self.canvas, text=text, command=command, style=style)
                self.canvas.create_window(x, y, window=button, width=width, height=height, tags=tags)
                return button

        for family in TOPOLOGY_FAMILIES:
            for difficulty in ("mittel", "schwer"):
                with self.subTest(family=family, difficulty=difficulty):
                    ui = Board()
                    ui.canvas = tk.Canvas(tk.Tk())
                    ui.puzzle = generate("netzwerktopologie", 42, difficulty, family=family)
                    ui.puzzle.view["clues"].append(
                        "Dieser lange Hinweis muss über mehrere Zeilen umgebrochen werden. " * 4)
                    ui.showing_solution = False
                    ui.activity_state = {"placed": {}}
                    ui.render_spatial_activity()
                    items = list(ui.canvas.items.values())
                    controls = [item for item, kind, _, _ in items if kind == "window"]
                    clues = [item for item, kind, _, options in items
                             if kind == "text" and options["text"].startswith("• ")]
                    self.assertGreaterEqual(len(controls), 6)
                    self.assertGreater(ui.canvas.bbox(*clues)[1], ui.canvas.bbox(*controls)[3])
                    boxes = sorted((ui.canvas.bbox(item) for item in clues), key=lambda box: box[1])
                    for first, second in zip(boxes, boxes[1:]):
                        self.assertGreater(second[1], first[3])
                    self.assertGreater(ui.canvas.bbox(*clues)[3] - ui.canvas.bbox(*clues)[1], 70)
                    self.assertGreater(ui.canvas.cget("scrollregion")[3], ui.canvas.bbox(*clues)[3])
