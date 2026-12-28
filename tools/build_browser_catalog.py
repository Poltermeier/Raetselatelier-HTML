"""Build the static homepage catalog without starting the browser's Python engine."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from version_assets import digest
from raetselkalender.abalone_ui import ABALONE_TITLES
from raetselkalender.catalog import BY_ID, CATALOG
from raetselkalender.memory_games import MEMORY_TITLES
from raetselkalender.paired_maze import MAZE_TITLES
from raetselkalender.popout_ui import FOUR_TITLES
from raetselkalender.sequence_ui import SEQUENCE_TITLES
from raetselkalender.strategy_games import TITLES as STRATEGY_TITLES

# Other common names, including the English and Japanese ones. The search also matches these.
ALIASES = {
    "abalone": "Kugeln schieben marbles", "abknicker": "Masyu Perlen Rundweg", "affentest": "Chip Test Schimpanse Gedächtnis memory",
    "amazons": "Game of Amazonas Amazonenspiel",
    "aquarium": "Wasser Becken", "battleships": "Schiffe versenken Flotte Solitaire Battleship",
    "bild-nonogramm": "Picross Hanjie Griddler Logimage", "binaersystem": "Binairo Takuzu Binoxxo Tohu wa Vohu",
    "buchstabenwerkstatt": "Buchstabenbiene", "camping": "Zeltlager Zelte und Bäume Tents",
    "denk-denk": "Kenken Calcudoku Mathdoku", "einsteinraetsel": "Zebrarätsel Zebra Logikrätsel Logical",
    "farbenkarte": "Vier Farben Map", "farbfolge": "Simon Senso Gedächtnis memory",
    "farbfolge-extrem": "Simon Extreme Senso Gedächtnis memory", "formen-sudoku": "Jigsaw Chaos Sudoku",
    "freecell": "Kartenspiel Patience Solitär cards", "gemeinsamer-teiler": "ggT gcd Mathematik math",
    "gleisbau": "Train Tracks Eisenbahn Schienen Zug", "gruppen": "Connections Verbindungen",
    "hearts": "Herzeln Kartenspiel cards", "hidato": "Zahlenschlange Rikudo",
    "hochhaeuser": "Skyscrapers Wolkenkratzer Türme Skyline Towers",
    "kaesekaestchen": "Käse", "kakuro-sudoku": "Kreuzsummen", "killer-sudoku": "Summen Sudoku Sumdoku",
    "klondike": "Solitär Patience Kartenspiel cards Solitaire Windows",
    "kryptogramm": "Geheimschrift Verschlüsselung", "laserlabor": "Spiegel Strahlen Mirrors Beams Laser Optik", "leo-laternenmann": "Lampen Laternen",
    "luegnerdorf": "Ritter und Knappen Knights Knaves", "mahjong": "Shanghai",
    "memory": "Paare finden Gedächtnis Pairs Concentration",
    "minesweeper": "Minensucher Minenräumer Minen Mines", "nonogramm": "Picross Hanjie Griddler",
    "numberlink": "Flow Free Arukone", "pentomino-puzzle": "Tetris Katamino", "pipes": "Rohre Wasserleitung Net",
    "pontifex-hashikake": "Brücken Bridges Hashi Inseln", "reversi": "Othello", "row-shift": "Schiebepuzzle",
    "schach": "Chess", "schachraetsel": "Schachaufgabe Matt Taktik", "schaltmatrix": "Lights Out Lichter aus Lampen",
    "shikaku": "Rechtecke", "slitherlink": "Rundweg Zaun Fences Loop", "solitaer": "Steckhalma Solitaire",
    "streichholzraetsel": "Matches Hölzer", "suchsel": "Wortsuche Buchstabensalat Wordsearch",
    "superhirn": "Codeknacker", "symbol-duel": "Dobble Spot it", "tatami": "Matten",
    "twiddle": "Drehpuzzle", "vier-gewinnt": "Connect Four 4 gewinnt", "vier-gewinnt-klassisch": "Connect Four 4 gewinnt",
    "vier-zahlen-ein-ziel": "24 Spiel Countdown", "water-sort": "Farben sortieren Reagenzgläser",
    "was-fehlt": "Kim-Spiel Gedächtnis memory",
    "wortgeflecht": "Waffle Waffel Buchstaben tauschen", "wortleiter": "Doublets", "wortspur": "Wörtle Wortraten",
    "zahlenaussage": "Zahlenaussagelogik",
}


# What a type asks for. The answers of a visitor count towards the same traits in browser/recommendations.js.
TRAITS = {"clues", "numbers", "words", "visual", "paths", "tactics", "tinker", "memory"}


def build():
    long_games = {
        "hearts": "Hearts", "schach": "Schach", "symbol-duel": "Symbolduell",
        **FOUR_TITLES, **SEQUENCE_TITLES, **MAZE_TITLES, **STRATEGY_TITLES, **ABALONE_TITLES,
        **{key: names[0] for key, names in MEMORY_TITLES.items()},
    }
    titles = {puzzle.id: puzzle.title for puzzle in CATALOG if puzzle.generator is not None}
    titles.update(long_games)
    rows = {}
    source = ROOT / "browser" / "catalog-source.txt"
    for line in source.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        id_, title, tags, minutes, traits, demand, *lesson = line.split("|")
        if id_ in rows:
            raise ValueError(f"Duplicate browser catalog entry: {id_}")
        if not set(traits.split(",")) <= TRAITS or demand not in ("1", "2", "3"):
            raise ValueError(f"Unknown trait or demand for the recommendations: {id_}")
        rows[id_] = {
            "id": id_,
            "title": [titles[id_], title],
            "tags": list(dict.fromkeys(tags.split(",") + (["long"] if id_ in long_games and tags != "memory" else []))),
            "minutes": list(map(int, minutes.split("–"))),
            "traits": traits.split(","),
            "demand": int(demand),
            **dict(zip(("rules", "question", "correct", "other"), zip(lesson[::2], lesson[1::2]), strict=True)),
        }
        if (ROOT / "browser" / "preview-assets" / f"{id_}.en.webp").is_file():
            rows[id_]["enPreview"] = True
        images = [path for path in (ROOT / "browser" / "preview-assets" / f"{id_}{suffix}.webp" for suffix in ("", ".en"))
                  if path.is_file()]
        rows[id_]["preview"] = digest(*(path.read_bytes() for path in images))
        search = [key for key, puzzle in BY_ID.items() if puzzle.id == id_ and key != id_]
        if id_ in ALIASES:
            search.append(ALIASES[id_])
        if search:
            rows[id_]["aliases"] = " ".join(search)
    if ALIASES.keys() - rows.keys():
        raise ValueError(f"Aliases for unknown puzzles: {sorted(ALIASES.keys() - rows.keys())}")
    if titles.keys() != rows.keys():
        raise ValueError(f"Missing browser metadata: {sorted(titles.keys() - rows.keys())}")
    entries = [json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in rows.values()]
    data = ",\n    ".join(entries)
    (ROOT / "browser" / "catalog-data.js").write_text(
        f"// Generated by tools/build_browser_catalog.py.\nexport default [\n    {data}\n];\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    build()
