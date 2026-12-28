"""Playwright smoke tests and layout regressions for the shipped browser runtime."""
import argparse
from base64 import b64encode
import json
import math
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
import re
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright
from tools.quality import GENERATORS, ROOT, inventory
from raetselkalender.abalone import COORDS as ABALONE_COORDS
from raetselkalender.memory_games import GAMES as MEMORY_GAMES
from raetselkalender.catalog import generate
from raetselkalender.planning import ARROWS, COMMANDS, LADDER, ROBOT, TIME, onward, word_graph
from raetselkalender.planning_ui import LABELS
from raetselkalender.checkpoint import pack_checkpoint
from raetselkalender.classic_puzzles import PROFESSIONS, SYMBOLS
from raetselkalender.klondike import FOUNDATIONS, STOCK, WASTE, deal, klondike_move
from raetselkalender.line_generators import ray_cells
from raetselkalender.long_word_puzzles import neighbors_of
from raetselkalender.pentomino import normalize_shape, transform_shape
from raetselkalender.rotate_rings import turn as turn_ring
from raetselkalender.word_games import display_word
from raetselkalender.meta_logic_ui import MOVE_LABELS, statement_text


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path
        if path not in ("/browser/worker.js", "/browser/interface.js"):
            try:
                return super().do_GET()
            except (BrokenPipeError, ConnectionResetError):
                return
        source = (ROOT / path[1:]).read_text(encoding="utf-8")
        if path.endswith("worker.js"):
            # This seed blocks the generator, including its event loop.
            source += """
            const dispatchQA = self.onmessage;
            self.onmessage = event => {
                if (event.data.kind === "generate" && JSON.parse(event.data.request)[0][1] === 8675309) {
                    for (;;) {}
                }
                dispatchQA(event);
            };
            """
        else:
            source += "\nwindow.qaWidget = el => widgets.get(Number(el.dataset.widget));\n"
        data = source.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/javascript; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def choose(page, kind, seed="42", level=None):
    if page.locator("#game-page").is_visible():
        page.locator("#back-to-catalog").click()
    page.locator(f'.puzzle-card[data-puzzle="{kind}"]').evaluate("(card) => card.click()")
    button = page.locator("#setup-start button")
    expect(button).to_be_enabled(timeout=40000)
    if level:
        page.locator("#setup-options").get_by_role("button", name=level, exact=True).click()
    if not page.locator("#setup-advanced").is_hidden():
        page.locator("#setup-advanced summary").click()
        page.locator("#setup-seed input").fill(seed)
    button.click()


def game_ready(page, kind):
    expect(page.locator(f'#game-page[data-puzzle="{kind}"]')).to_be_visible(timeout=35000)
    expect(page.locator(".tk-role-board .tk-canvas-surface")).to_be_visible()


def open_notepad(page):
    # Small screens keep the notepad in the menu.
    if page.viewport_size["width"] <= 640:
        page.locator(".game-menu:has(#game-more) > summary").click()
    page.locator("#game-notepad").click()


def grid_centers(page, size):
    """Screen position of each cell of a square board drawn on the canvas."""
    page.locator(".tk-role-board").scroll_into_view_if_needed()
    left, top, right, bottom = page.locator(".tk-role-board").evaluate("""el => {
        const origin = el.querySelector(".tk-canvas-surface").getBoundingClientRect();
        const squares = qaWidget(el).items.filter(item => item[1] === "rectangle").map(item => item[2].flat())
            .filter(([a, b, c, d]) => Math.abs((c - a) - (d - b)) < .01);
        const xs = squares.flatMap(([a, , c]) => [a, c]), ys = squares.flatMap(([, b, , d]) => [b, d]);
        return [origin.left + Math.min(...xs), origin.top + Math.min(...ys),
                origin.left + Math.max(...xs), origin.top + Math.max(...ys)];
    }""")

    def center(node):
        row, col = map(int, node.split(","))
        return left + (col+.5)*(right-left)/size, top + (row+.5)*(bottom-top)/size
    return center


def pull(page, places, steps=3):
    """Drag through the places, with real touch events on a phone."""
    if page.viewport_size["width"] >= 700:
        page.mouse.move(*places[0])
        page.mouse.down()
        for place in places[1:]:
            page.mouse.move(*place, steps=steps)
        page.mouse.up()
        return
    session = page.context.new_cdp_session(page)

    def send(kind, *points):
        session.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y} for x, y in points]})
    send("touchStart", places[0])
    for (x, y), (xx, yy) in zip(places, places[1:]):
        for i in range(1, steps+1):
            send("touchMove", (x+(xx-x)*i/steps, y+(yy-y)*i/steps))
    send("touchEnd")
    session.detach()


def draw_track(page, puzzle):
    """Drag along the whole track of a Gleisbau puzzle."""
    view = puzzle.view
    links = {}
    for edge, a, b in view["edges"]:
        if puzzle.solution[edge]:
            links.setdefault(a, []).append(b)
            links.setdefault(b, []).append(a)
    path = [view["start"]]
    while path[-1] != view["goal"]:
        path.append(next(node for node in links[path[-1]] if node not in path[-2:]))
    pull(page, list(map(grid_centers(page, view["rows"]), path)))


def straight_rays(page):
    """Pull every ray of Lichtstrahl out of its number, with a saved game in between."""
    puzzle = generate("lichtstrahl", 42, "mittel")
    choose(page, "lichtstrahl", level="Mittel")
    game_ready(page, "lichtstrahl")
    status = page.locator(".tk-role-status")
    rays = [(origin, ray[length-1], length) for origin, patterns in puzzle.view["patterns"].items()
            for ray, length in zip(ray_cells(origin, puzzle.view["labels"], 8), patterns[puzzle.solution[origin]]) if length]
    center = grid_centers(page, 8)
    free = 64-len(puzzle.view["labels"])
    origin, end, length = next(ray for ray in rays if ray[2] > 1)
    pull(page, [center(origin), center(end)])
    expect(status).to_contain_text(f"{length} von {free} ")
    pull(page, [center(end), center(origin)])
    expect(status).to_contain_text(f"0 von {free} ")
    half = len(rays)//2
    for origin, end, _ in rays[:half]:
        pull(page, [center(origin), center(end)])
    lit = sum(length for *_, length in rays[:half])
    expect(status).to_contain_text(f"{lit} von {free} ")
    page.reload()
    page.locator('[data-resume="lichtstrahl"]').click()
    game_ready(page, "lichtstrahl")
    expect(status).to_contain_text(f"{lit} von {free} ")
    center = grid_centers(page, 8)
    for origin, end, _ in rays[half:]:
        pull(page, [center(origin), center(end)])
    expect(page.locator(".tk-role-success")).to_be_visible()
    page.locator("#back-to-catalog").click()
    print("Browser: Lichtstrahl mit geraden Strahlen gelöst", flush=True)


def drag_lines(page):
    """Solve puzzles with drawn lines by dragging from place to place, without aiming at the links."""
    for kind, shift in (("slitherlink", 0), ("numberlink", .5)):
        choose(page, kind, level="Mittel")
        game_ready(page, kind)
        puzzle = generate(kind, 42, "mittel")
        view = puzzle.view
        center = grid_centers(page, view["rows"])
        step = center("0,1")[0]-center("0,0")[0]
        links = {}
        for edge, a, b in view["edges"]:
            if puzzle.solution[edge]:
                links.setdefault(a, []).append(b)
                links.setdefault(b, []).append(a)
        starts = view["labels"] if kind == "numberlink" else [min(links)]
        done = set()
        for start in starts:
            path = [start]
            while following := [node for node in links[path[-1]] if frozenset((path[-1], node)) not in done]:
                done.add(frozenset((path[-1], following[0])))
                path.append(following[0])
            if len(path) > 1:
                places = [(x+(shift-.5)*step+4, y+(shift-.5)*step-4) for x, y in (center(node) for node in path)]
                pull(page, places, steps=2)
        expect(page.locator(".tk-role-success")).to_be_visible()
        page.locator("#back-to-catalog").click()
    print("Browser: Linienrätsel durch Ziehen gelöst", flush=True)


def border_clue_boards(page):
    """Solve Hochhäuser with the digit keys and Laserlabor with clicks, each with a saved game in between."""
    touch = page.viewport_size["width"] < 700
    status, success = page.locator(".tk-role-status"), page.locator(".tk-role-success")

    def press(target):
        target.tap() if touch else target.click()

    def press_at(place):
        page.touchscreen.tap(*place) if touch else page.mouse.click(*place)

    choose(page, "hochhaeuser", level="Leicht")
    game_ready(page, "hochhaeuser")
    puzzle = generate("hochhaeuser", 42, "leicht")
    fields = page.locator(".tk-role-board input")
    expect(fields).to_have_count(16)
    cells = [f"{r},{c}" for r in range(4) for c in range(4)]

    def enter(chosen):
        for key in chosen:
            field = fields.nth(cells.index(key))
            press(field)
            press(page.locator(f'#number-pad [data-pad="{puzzle.solution[key]}"]'))
            expect(field).to_have_value(str(puzzle.solution[key]))

    enter(cells[:9])
    page.reload()
    page.locator('[data-resume="hochhaeuser"]').click()
    game_ready(page, "hochhaeuser")
    expect(fields.nth(8)).to_have_value(str(puzzle.solution[cells[8]]))
    press(page.locator("#game-tool-undo button"))
    expect(fields.nth(8)).to_have_value("")
    enter(cells[8:])
    expect(success).to_be_visible()
    page.locator("#back-to-catalog").click()

    choose(page, "laserlabor", level="Mittel")
    game_ready(page, "laserlabor")
    puzzle = generate("laserlabor", 42, "mittel")
    mirrors = [(key, value) for key, value in puzzle.solution.items() if value]
    page.locator(".tk-role-board").scroll_into_view_if_needed()
    expect(status).to_contain_text("0 von 4 Spiegeln gesetzt")

    def turn(key, lean):
        """Tap a cell once and wait until its mirror leans as expected, 1 for ╱ and 2 for ╲."""
        press_at(grid_centers(page, 4)(key))
        page.wait_for_function("""([tag, lean]) => {
            const line = qaWidget(document.querySelector(".tk-role-board")).items.find(item => item[3].tags?.includes(tag));
            if (!line) return false;
            const [a, b, c, d] = line[2].flat();
            return (c - a) * (b - d) > 0 === (lean === 1);
        }""", arg=[f"laser-mirror:{key}", lean])

    def place(key, value):
        for lean in range(1, value+1):
            turn(key, lean)

    for index, (key, value) in enumerate(mirrors[:2], 1):
        place(key, value)
        expect(status).to_contain_text(f"{index} von 4 Spiegeln")
    page.reload()
    page.locator('[data-resume="laserlabor"]').click()
    game_ready(page, "laserlabor")
    expect(status).to_contain_text("2 von 4 Spiegeln")
    place(*mirrors[2])
    key, value = mirrors[3]
    for lean in range(1, value+1):
        turn(key, lean)
        if lean < value:
            expect(status).to_contain_text("nicht am Ziel")
    expect(success).to_be_visible()
    page.locator("#back-to-catalog").click()
    for kind in ("hochhaeuser", "laserlabor"):
        expect(page.locator(f'[data-puzzle="{kind}"] .card-solved')).to_be_visible()
    print("Browser: Hochhäuser und Laserlabor gelöst", flush=True)


def klondike_table(page):
    """Win a game by dragging in the columns and tapping cards away, with a saved game in between."""
    touch = page.viewport_size["width"] < 700
    status, success = page.locator(".tk-role-status"), page.locator(".tk-role-success")
    choose(page, "klondike", level="Mittel")
    game_ready(page, "klondike")
    puzzle = generate("klondike", 42, "mittel")
    moves = list(puzzle.solution.values())
    positions = [deal(puzzle.view["deck"])]
    for move in moves:
        positions.append(klondike_move(positions[-1], move, 1))

    def place(name):
        """Upper edge of a card or an empty place. That part stays visible below the next card."""
        return page.locator(".tk-role-board").evaluate("""(el, name) => {
            const origin = el.querySelector(".tk-canvas-surface").getBoundingClientRect();
            const [a, b, c] = qaWidget(el).items.filter(([, kind, , item]) => kind === "rectangle"
                && item.tags?.includes(name)).at(-1)[2].flat();
            return [origin.left + (a + c) / 2, origin.top + b + 7];
        }""", name)

    def press(name):
        page.touchscreen.tap(*place(name)) if touch else page.mouse.click(*place(name))

    def moved(count):
        """Wait for the table to show the same number of open cards everywhere."""
        now = positions[count]
        page.wait_for_function("""([title, columns]) => {
            const items = qaWidget(document.querySelector(".tk-role-board")).items.map(([, , , item]) => item);
            const tags = items.flatMap(item => item.tags || []);
            return items.some(item => item.text?.includes(title)) && columns.every((amount, i) =>
                Math.max(...tags.filter(tag => tag.startsWith(`klondike-place:${i}:`)).map(tag => tag.split(":")[2])) === amount);
        }""", arg=[f"Stapel {len(now.stock)} · Offen {len(now.waste)} · Abgelegt {sum(now.foundations)} ",
                   [len(cards) for cards in now.columns]])

    def play(index):
        source, target, amount = moves[index]
        if source == STOCK:
            press(f"klondike-back:{STOCK}" if positions[index].stock else f"klondike-place:{STOCK}:1")
        elif target >= FOUNDATIONS:
            press(f"klondike-place:{source}:1")
            press(f"klondike-place:{source}:1")
        else:
            goal = 1 if positions[index].columns[target] else 0
            pull(page, [place(f"klondike-place:{source}:{amount}"), place(f"klondike-place:{target}:{goal}")])
        moved(index+1)

    page.locator(".tk-role-board").scroll_into_view_if_needed()
    half = next(i for i, move in enumerate(moves) if i > 24 and move[1] < WASTE)
    for index in range(half):
        play(index)
    page.reload()
    page.locator('[data-resume="klondike"]').click()
    game_ready(page, "klondike")
    moved(half)
    page.locator(".tk-role-board").scroll_into_view_if_needed()
    undo = page.locator("#game-tool-undo button")
    undo.tap() if touch else undo.click()
    moved(half-1)
    finish = page.locator(".tk-role-board button").filter(has_text="Rest ablegen")
    for index in range(half-1, len(moves)):
        if finish.is_visible():
            break
        play(index)
    finish.tap() if touch else finish.click()
    expect(success).to_be_visible()
    expect(status).not_to_contain_text("geht es nicht weiter")
    page.locator("#back-to-catalog").click()
    expect(page.locator('[data-puzzle="klondike"] .card-solved')).to_be_visible()
    print(f"Browser: Klondike mit {index} Zügen gewonnen", flush=True)


def track_and_lattice(page):
    """Play both types from the catalog to the end, with hints, undo, redo, notepad and statistics."""
    touch = page.viewport_size["width"] < 700
    status, message = page.locator(".tk-role-status"), page.locator(".tk-role-hint-message")

    def press(target):
        target.tap() if touch else target.click()

    choose(page, "gleisbau", level="Mittel")
    game_ready(page, "gleisbau")
    hint = page.locator("#game-tool-hint button")
    for stage in ("Tipp 1 von 2", "Tipp 2 von 2"):
        press(hint)
        expect(message).to_contain_text(stage)
    # The open hint must not move the board away from the finger.
    draw_track(page, generate("gleisbau", 42, "mittel"))
    expect(page.locator(".tk-role-success")).to_be_visible()

    choose(page, "wortgeflecht", level="Mittel")
    game_ready(page, "wortgeflecht")
    open_notepad(page)
    page.locator("#notepad-text").fill("Wortideen")
    page.locator("#notepad-close").click()
    puzzle = generate("wortgeflecht", 42, "mittel")
    target = [display_word(letter) for letter in puzzle.target]
    tiles = page.locator(".tk-role-lattice-letter button")
    expect(tiles).to_have_count(len(target))

    def next_swap(now):
        index = next(i for i in range(len(now)) if now[i] != target[i])
        fits = [i for i in range(len(now)) if now[i] == target[index] and now[i] != target[i]]
        return index, next((i for i in fits if target[i] == now[index]), fits[0])

    start = tiles.all_inner_texts()
    index, other = next_swap(start)
    source, goal = tiles.nth(other).bounding_box(), tiles.nth(index).bounding_box()
    page.mouse.move(source["x"]+20, source["y"]+20)
    page.mouse.down()
    page.mouse.move(goal["x"]+20, goal["y"]+20, steps=6)
    page.mouse.up()
    expect(tiles.nth(index)).to_have_text(target[index])
    press(page.locator("#game-tool-undo button"))
    expect(tiles).to_have_text(start)
    press(page.locator("#game-tool-redo button"))
    expect(tiles.nth(index)).to_have_text(target[index])
    page.reload()
    page.locator('[data-resume="wortgeflecht"]').click()
    game_ready(page, "wortgeflecht")
    expect(tiles.nth(index)).to_have_text(target[index])
    page.locator("#game-more").evaluate("(panel) => { panel.parentElement.open = true; }")
    page.locator(".tk-role-game-reset button").click()
    page.locator("#message-ok").click()
    expect(tiles).to_have_text(start)
    while (now := tiles.all_inner_texts()) != target:
        index, other = next_swap(now)
        press(tiles.nth(other))
        press(tiles.nth(index))
        expect(tiles.nth(index)).to_have_text(target[index])
    expect(page.locator(".tk-role-success")).to_be_visible()
    expect(page.locator("#notepad-text")).to_have_value("")
    page.locator("#back-to-catalog").click()
    for kind in ("gleisbau", "wortgeflecht"):
        expect(page.locator(f'[data-puzzle="{kind}"] .card-solved')).to_be_visible()
    page.locator("#statistics-toggle").click()
    expect(page.locator("#stats-types")).to_contain_text("2 /")
    page.locator("#statistics-close").click()
    print("Browser: Gleisbau und Wortgeflecht gelöst", flush=True)


def toolbar_icons(page):
    """Measure the drawn pixels. The icons are pseudo-elements without their own boxes."""
    page.set_viewport_size({"width": 360, "height": 850})
    choose(page, "sudoku", level="Mittel")
    game_ready(page, "sudoku")
    for selector in ("#game-tool-undo button", "#game-tool-redo button", "#game-tool-notes button",
                     ".game-menu:has(#game-help) > summary", ".game-menu:has(#game-more) > summary"):
        image = b64encode(page.locator(selector).screenshot(animations="disabled")).decode()
        x, y = page.evaluate("""async data => {
            const image = new Image();
            image.src = "data:image/png;base64," + data;
            await image.decode();
            const canvas = new OffscreenCanvas(image.width, image.height), draw = canvas.getContext("2d");
            draw.drawImage(image, 0, 0);
            const pixels = draw.getImageData(0, 0, image.width, image.height).data;
            const at = (x, y) => pixels[4 * (y * image.width + x)];
            const base = at(8, 8), xs = [], ys = [];
            // Leave out the button border.
            for (let y = 5; y < image.height - 5; y++) for (let x = 5; x < image.width - 5; x++)
                if (Math.abs(at(x, y) - base) > 30) { xs.push(x); ys.push(y); }
            const offset = (values, size) => (Math.min(...values) + Math.max(...values) + 1 - size) / 2;
            return [offset(xs, image.width), offset(ys, image.height)];
        }""", image)
        print(f"Symbol {selector}: {x:+.1f} / {y:+.1f} px", flush=True)
        assert abs(x) <= 1.5 and abs(y) <= 1.5, (selector, x, y)


def two_state_boards(page):
    """Click both boards, wait before reporting a last symbol, and solve one by keyboard."""
    for kind, first, symbols in (("binaersystem", 0, "01"), ("kaesekaestchen", 1, "OX")):
        choose(page, kind, seed="5", level="Mittel")
        game_ready(page, kind)
        puzzle = generate(kind, 5, "mittel")
        board = page.locator(".tk-role-board")
        error, success = page.locator(".tk-role-error"), page.locator(".tk-role-success")

        def click(key, times):
            surface = board.locator(".tk-canvas-surface")
            for _ in range(times):
                x, y = rect_center(canvas_items(board, f"two-state-cell:{key}")[0], surface.bounding_box())
                page.mouse.click(x, y)

        clicks = lambda value: 1 if value == first else 2
        if kind == "binaersystem":
            assert board.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        # Finish on a cell that needs a second click.
        cells = sorted(puzzle.editable, key=lambda key: clicks(puzzle.solution[key]))
        for key in cells[:-1]:
            click(key, clicks(puzzle.solution[key]))
        status = page.locator(".tk-role-status")
        expect(status).to_contain_text(f"{len(cells)-1} von {len(cells)}")
        if puzzle.analysis["unique"]:
            click(cells[-1], 1)
            expect(status).to_contain_text("Letzte Eingabe")
            page.wait_for_timeout(500)
            expect(page.locator("#game-page")).not_to_contain_text("noch 1 Fehler vorhanden")
            click(cells[-1], 1)
        else:
            click(cells[-1], 2)
        expect(success).to_be_visible()
    print("Browser: Binärsystem und Käsekästchen per Klick gelöst", flush=True)


def memory_games(page):
    """Play the memory games by tapping: every ending, plus one round by keyboard."""
    board, status = page.locator(".tk-role-board"), page.locator(".tk-role-status")
    success = page.locator(".tk-role-success")

    def tap(area, value):
        x, y = rect_center(canvas_items(board, f"memory-tile:{area}:{value}")[0],
                           board.locator(".tk-canvas-surface").bounding_box())
        page.mouse.click(x, y)

    def start(kind, level):
        choose(page, kind, seed="5", level=level.capitalize())
        game_ready(page, kind)
        expect(status).to_contain_text("sichtbar")
        board.get_by_role("button", name="Runde starten").click()
        game = MEMORY_GAMES[kind](5, kind, level)
        expect(status).to_contain_text("Merke dir")
        page.wait_for_timeout(200)
        lowest = max(item[3] for item in canvas_items(board, "memory-board") if len(item) == 4)
        box = board.locator(".tk-canvas-surface").bounding_box()
        assert box["y"] >= -1 and box["y"] + lowest <= page.viewport_size["height"], (kind, box, lowest)
        assert board.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        return game

    def covered(text, game):
        expect(status).to_contain_text(text, timeout=1000*game.level.seconds + 4000)

    for level in ("leicht", "experte"):
        game = start("affentest", level)
        if level == "experte":
            covered("Tippe die 1", game)
        for cell in game.cells:
            tap("cell", cell)
        expect(success).to_be_visible()

    game = start("affentest", "mittel")
    covered("Tippe die 1", game)
    tap("cell", game.cells[1])
    expect(status).to_contain_text("Das war die 2. Gesucht war die 1.")
    expect(success).to_be_hidden()
    board.get_by_role("button", name="Neue Runde").click()
    expect(status).to_contain_text("sichtbar")

    game = start("memory", "leicht")
    covered("0 von 6", game)
    places = [[i for i, card in enumerate(game.cards) if card == symbol] for symbol in dict.fromkeys(game.cards)]
    tap("card", places[0][0])
    tap("card", places[1][0])
    expect(status).to_contain_text("Versuche: 1")
    assert canvas_items(board, "memory-symbol")
    page.wait_for_timeout(1400)
    assert not canvas_items(board, "memory-symbol")
    for pair in places:
        for card in pair:
            tap("card", card)
    expect(success).to_contain_text("Alle 6 Paare mit 7 Versuchen gefunden!")

    for level in ("mittel", "schwer", "experte"):
        game = start("was-fehlt", level)
        covered("fehl", game)
        for symbol in game.missing:
            tap("option", symbol)
        if level == "experte":
            for symbol in game.missing:
                expect(status).to_contain_text("Wo stand dieses Symbol")
                tap("slot", game.shown.index(symbol))
        expect(success).to_be_visible()

    game = start("was-fehlt", "leicht")
    covered("fehlt", game)
    wrong = next(symbol for symbol in game.options if symbol not in game.missing)
    if page.evaluate("matchMedia('(pointer: fine)').matches"):
        board.focus()
        for _ in range(1 + game.options.index(wrong)):
            page.keyboard.press("ArrowRight")
        page.keyboard.press("Enter")
    else:
        tap("option", wrong)
    expect(status).to_contain_text("war am Anfang nicht dabei")
    expect(success).to_be_hidden()
    print("Browser: Affentest, Memory und Was fehlt? gespielt", flush=True)


def remembered_rules(page):
    """The rules start open until the player closes them, separately for each puzzle type."""
    rules, toggle = page.locator("#game-rules-text"), page.locator("#game-details-toggle")

    def start(kind, visible):
        choose(page, kind)
        game_ready(page, kind)
        expect(rules).to_be_visible(visible=visible)
        expect(toggle).to_have_attribute("aria-pressed", str(visible).lower())

    start("affentest", True)
    start("affentest", True)
    toggle.click()
    expect(rules).to_be_hidden()
    start("affentest", False)
    start("sudoku", True)
    toggle.click()
    page.reload()
    start("affentest", False)
    toggle.click()
    expect(rules).to_be_visible()
    start("sudoku", False)
    page.reload()
    start("affentest", True)
    start("sudoku", False)
    # A resumed puzzle follows the same choice.
    cell = page.locator(".tk-role-board input:not([readonly]):not(:disabled)").first
    cell.fill("1")
    page.locator("#back-to-catalog").click()
    page.locator('[data-resume="sudoku"]').click()
    game_ready(page, "sudoku")
    expect(rules).to_be_hidden()
    page.evaluate("localStorage.setItem('simons-raetselatelier.collapsed-rules', '7')")
    page.reload()
    start("sudoku", True)
    print("Browser: Regeln je Rätseltyp gemerkt", flush=True)


def abalone_game(page):
    """Play two moves by tapping and check that the engine answers on every level."""
    board, status = page.locator(".tk-role-board"), page.locator(".tk-role-status")

    def tap(q, r):
        x, y = rect_center(canvas_items(board, f"abalone-cell:{ABALONE_COORDS.index((q, r))}")[0],
                           board.locator(".tk-canvas-surface").bounding_box())
        page.mouse.click(x, y)

    for level in ("Leicht", "Mittel", "Schwer", "Experte"):
        choose(page, "abalone", seed="5", level=level)
        game_ready(page, "abalone")
        expect(status).to_have_text("Du bist am Zug.")
        board.evaluate("el => el.scrollIntoView({ block: 'start' })")
        assert board.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        tap(0, 2)
        expect(status).to_contain_text("Pfeil")
        # The ends of a row take the marble in between. The whole row then moves up.
        tap(-2, 4)
        page.wait_for_timeout(200)
        assert len(canvas_items(board, "abalone-target")) == 1
        tap(1, 1)
        expect(status).to_have_text("Die Engine denkt …")
        expect(status).to_have_text("Du bist am Zug.", timeout=15000)
    print("Browser: Abalone auf vier Stufen angespielt", flush=True)


def catalog_tools(page, url):
    """Search, filters, several saved games, number keys, assumption, share link and daily puzzle."""
    cards = page.locator(".puzzle-card")
    search = page.locator("#puzzle-search")
    for text, kind in (("Minensucher", "minesweeper"), ("Kenken", "denk-denk"), ("Masyu", "abknicker"),
                       ("Brücken", "pontifex-hashikake"), ("Lights Out", "schaltmatrix"), ("Sudoko", "sudoku"),
                       ("Zebra", "einsteinraetsel"), ("Slitterlink", "slitherlink")):
        search.fill(text)
        expect(page.locator(f'.puzzle-card[data-puzzle="{kind}"]')).to_have_count(1)
    search.fill("xqzv")
    expect(cards).to_have_count(0)
    search.fill("")
    expect(page.locator("#puzzle-categories button")).to_have_count(10)
    page.locator('[data-category="long"]').tap()
    expect(cards).to_have_count(14)
    page.locator('[data-category="memory"]').tap()
    expect(cards).to_have_count(5)
    for title in ("Affentest", "Memory", "Was fehlt?", "Farbfolge", "Farbfolge extrem"):
        expect(cards.filter(has_text=re.compile(re.escape(title), re.I)).first).to_be_visible()
    page.locator('[data-category="versus"]').tap()
    expect(cards.filter(has_text="Reversi")).to_have_count(1)
    expect(cards.filter(has_text=re.compile("Farbfolge|Symbolduell|Best move"))).to_have_count(0)
    page.locator('[data-category="all"]').tap()
    size = page.viewport_size
    for width in (320, 360, 700, 900, 1100, 1440):
        page.set_viewport_size({"width": width, "height": 850})
        assert page.evaluate("""() => [...document.querySelectorAll("#only-new, #puzzle-categories button")]
            .every(button => button.scrollWidth <= button.clientWidth)
            && document.documentElement.scrollWidth <= innerWidth"""), f"Filter ragen bei {width} px hinaus"
    page.set_viewport_size(size)

    choose(page, "mini-sudoku", seed="5", level="Mittel")
    game_ready(page, "mini-sudoku")
    puzzle = generate("mini-sudoku", 5, "mittel")
    cell = page.locator(".tk-role-board input:not([disabled])").first
    cell.tap()
    expect(cell).to_have_attribute("inputmode", "none")
    value = str(next(value for key, value in puzzle.solution.items() if key not in puzzle.givens))
    page.locator(f'#number-pad [data-pad="{value}"]').tap()
    expect(cell).to_have_value(value)

    choose(page, "sudoku", seed="5", level="Mittel")
    game_ready(page, "sudoku")
    cells = page.locator(".tk-role-board input:not([disabled])")
    first, second = cells.nth(0), cells.nth(1)
    menu = page.locator(".game-menu:has(#game-more) > summary")
    key = page.locator('#number-pad [data-pad="7"]')
    first.tap()
    key.tap()
    expect(first).to_have_value("7")
    menu.tap()
    page.locator(".tk-role-game-branch button").tap()
    second.tap()
    page.locator('#number-pad [data-pad="9"]').tap()
    expect(second).to_have_value("9")
    menu.tap()
    page.locator(".tk-role-game-branch button").tap()
    expect(second).to_have_value("")
    expect(first).to_have_value("7")
    given = page.locator(".tk-role-board input[disabled]").count()
    menu.tap()
    page.locator("#game-share").tap()
    dialog = page.locator("#message-dialog")
    expect(dialog).to_contain_text("#raetsel=sudoku")
    link = re.search(r"#raetsel=\S+", dialog.inner_text())[0]
    page.locator("#message-ok").tap()

    page.locator("#back-to-catalog").tap()
    expect(page.locator("[data-resume]")).to_have_count(2)
    page.locator("#only-new").tap()
    expect(page.locator('.puzzle-card[data-puzzle="sudoku"]')).to_have_count(0)
    page.reload()
    page.locator('[data-resume="mini-sudoku"]').tap()
    game_ready(page, "mini-sudoku")
    expect(cell).to_have_value(value)
    # Closed rules stay closed when the puzzle opens again, and the board starts in the upper third.
    expect(page.locator("#game-rules-text")).to_be_visible()
    page.locator("#game-details-toggle").tap()
    page.locator("#back-to-catalog").tap()
    page.locator('[data-resume="mini-sudoku"]').tap()
    game_ready(page, "mini-sudoku")
    expect(page.locator("#game-rules-text")).to_be_hidden()
    assert page.locator(".tk-role-board").bounding_box()["y"] < 260

    page.goto(url + link)
    launch = page.locator("#launch-dialog")
    expect(launch).to_contain_text("Klassisches Sudoku")
    page.locator("#launch-start").tap()
    game_ready(page, "sudoku")
    expect(page.locator(".tk-role-board input[disabled]")).to_have_count(given)
    page.locator("#back-to-catalog").tap()
    page.goto(url + "#raetsel=unbekannt&stufe=mittel&seed=1")
    expect(dialog).to_contain_text("passt zu keinem Rätsel")
    page.locator("#message-ok").tap()

    page.locator("#daily-puzzle").tap()
    page.evaluate("""() => {
        while (!document.querySelector("#daily-previous").disabled) document.querySelector("#daily-previous").click();
    }""")
    day = page.locator('[data-day="2026-12-01"]')
    day.tap()
    expect(launch).to_contain_text("Gleisbau")
    page.locator("#launch-start").tap()
    game_ready(page, "gleisbau")
    draw_track(page, generate("gleisbau", 20261201, "mittel"))
    expect(page.locator(".tk-role-success")).to_be_visible()
    page.locator("#back-to-catalog").tap()
    page.locator("#daily-puzzle").tap()
    page.evaluate("""() => {
        while (!document.querySelector("#daily-previous").disabled) document.querySelector("#daily-previous").click();
    }""")
    expect(day).to_have_class("day-solved")
    launch.locator(".dialog-close").tap()
    for kind in ("superhirn", "wortspur"):
        choose(page, kind)
        game_ready(page, kind)
        page.locator(".game-menu:has(#game-more) > summary").tap()
        expect(page.locator("#game-share")).to_be_visible()
        expect(page.locator(".tk-role-game-branch")).to_be_hidden()
    print("Browser: Suche, Spielstände, Zifferntasten, Annahme, Teilen und Tagesrätsel geprüft", flush=True)


def lock_and_notepad(page):
    choose(page, "kombinationsschloss", seed="0", level="Mittel")
    game_ready(page, "kombinationsschloss")
    code = page.get_by_label("Dein vierstelliger Code", exact=True)
    expect(code).to_have_attribute("inputmode", "numeric")
    for partial_code in ("0", "02", "025"):
        code.fill(partial_code)
        expect(page.locator(".tk-role-status")).to_contain_text(f"{len(partial_code)} von 4")
        expect(page.locator("#message-dialog")).to_be_hidden()

    notes = page.locator("#game-notepad")
    open_notepad(page)
    notebook = page.locator("#notepad-dialog")
    field = page.locator("#notepad-text")
    field.fill("0 steht an erster Stelle")
    drawing = page.locator("#notepad-drawing")
    drawing.click(position={"x": 40, "y": 45})
    undo = page.locator("#notepad-undo")
    expect(undo).to_be_enabled()
    undo.click()
    expect(undo).to_be_disabled()
    drawing.click(position={"x": 60, "y": 65})
    page.locator("#notepad-close").click()
    expect(notebook).to_be_hidden()
    open_notepad(page)
    expect(field).to_have_value("0 steht an erster Stelle")
    expect(undo).to_be_enabled()
    page.locator("#notepad-close").click()

    code.fill("0258")
    expect(page.locator(".tk-role-success")).to_be_visible()
    expect(notes).to_be_disabled()
    expect(field).to_have_value("")
    expect(undo).to_be_disabled()
    assert not drawing.evaluate("canvas => canvas.getContext('2d').getImageData(0,0,canvas.width,canvas.height).data.some(Boolean)")
    print("Browser: führende Null, Zahlenprüfung und Notizblock-Lebenszyklus geprüft", flush=True)


def pinned_notes_and_simulation(page):
    page.set_viewport_size({"width": 1440, "height": 900})
    choose(page, "kombinationsschloss", seed="0", level="Mittel")
    game_ready(page, "kombinationsschloss")
    notes = page.locator("#game-notepad")
    notes.click()
    field = page.locator("#notepad-text")
    field.fill("Notiz bleibt beim Anheften erhalten")
    page.locator("#notepad-drawing").click(position={"x": 40, "y": 45})
    page.locator("#notepad-pin").click()
    dock = page.locator("#notepad-dock")
    expect(dock).to_be_visible()
    expect(page.locator("#notepad-dialog")).to_be_hidden()
    assert dock.bounding_box()["x"] > page.locator("#atelier").bounding_box()["x"]
    code = page.get_by_label("Dein vierstelliger Code", exact=True)
    code.fill("02")
    expect(field).to_have_value("Notiz bleibt beim Anheften erhalten")
    expect(page.locator("#notepad-undo")).to_be_enabled()
    page.set_viewport_size({"width": 390, "height": 850})
    expect(page.locator("#notepad-dialog")).to_be_visible()
    expect(field).to_have_value("Notiz bleibt beim Anheften erhalten")
    expect(page.locator("#notepad-undo")).to_be_enabled()
    page.locator("#notepad-close").click()
    code.fill("0258")
    expect(field).to_have_value("")

    page.locator("#back-to-catalog").click()
    page.locator('.puzzle-card[data-puzzle="wettlogik"]').evaluate("(card) => card.click()")
    expect(page.locator("#setup-title")).to_have_text("Entscheidungslogik")
    expect(page.locator("#setup-start button")).to_be_enabled(timeout=40000)
    page.locator("#setup-options").get_by_role("button", name="Leicht", exact=True).click()
    page.get_by_role("combobox", name="Szenario").select_option(label="Busfahrplan")
    page.locator("#setup-start button").click()
    game_ready(page, "wettlogik")
    simulation = page.locator("#decision-simulation")
    expect(simulation).to_be_hidden()
    page.get_by_role("button", name="70 %", exact=True).click()
    expect(simulation).to_be_visible()
    simulation.get_by_role("combobox").select_option("100")
    simulation.get_by_role("button", name="Experiment simulieren").click()
    expect(simulation.get_by_role("status")).to_contain_text("von 100 Ankünften")
    page.locator("#back-to-catalog").click()
    page.locator('.puzzle-card[data-puzzle="wettlogik"]').evaluate("(card) => card.click()")
    expect(page.locator("#setup-start button")).to_be_enabled(timeout=40000)
    page.get_by_role("combobox", name="Szenario").select_option(label="Kartenziehen")
    page.locator("#setup-start button").click()
    game_ready(page, "wettlogik")
    page.get_by_role("button", name="Annehmen", exact=True).click()
    expect(simulation).to_be_visible()
    slider = simulation.get_by_role("slider")
    slider.fill("1")
    simulation.get_by_role("combobox").select_option("100")
    simulation.get_by_role("button", name="Experiment simulieren").click()
    expect(simulation.get_by_role("status")).to_contain_text("100 Erfolge")
    print("Browser: Notizblock angedockt und zwei Szenarien simuliert", flush=True)


def meta_logic_games(page):
    page.set_viewport_size({"width": 390, "height": 850})
    board = page.locator(".tk-role-board")
    kind = "regelmutation"
    choose(page, kind, level="Mittel")
    game_ready(page, kind)
    puzzle = generate(kind, 42, "mittel")
    route = puzzle.solution["commands"]
    expect(board.get_by_role("button", name="Oben", exact=True)).to_have_text("↑")
    diagonal = board.get_by_role("button", name="Oben rechts", exact=True)
    expect(diagonal).to_have_text("↗")
    expect(diagonal).to_have_css("--direction-angle", "45deg")
    page.wait_for_function("""() => {
        const el = document.querySelector('.tk-role-board');
        const tags = qaWidget(el).items.flatMap(item => item[3].tags ?? []);
        return tags.includes('mutation-player') && [0, 1, 2].every(i => tags.includes('mutation-legend-icon-' + i));
    }""")
    for index, command in enumerate(route):
        move = board.get_by_role("button", name=MOVE_LABELS[command][0], exact=True)
        if index == 0:
            move.focus()
            move.press("Enter")
            page.locator("#game-tool-undo button").click()
        move.click()
    expect(page.locator(".tk-role-success")).to_be_visible()

    kind = "widerspruchsmechanik"
    choose(page, kind, level="Mittel")
    game_ready(page, kind)
    puzzle = generate(kind, 42, "mittel")
    for row, (original, corrected) in enumerate(zip(puzzle.view["right"], puzzle.solution["right"], strict=True), 1):
        for _ in range(abs(corrected - original)):
            plus = corrected > original
            action = "erhöhen" if plus else "verringern"
            adjust = board.get_by_role("button", name=f"Zeile {row}: Ergebnis um 1 {action}", exact=True)
            expect(adjust).to_have_text("+1" if plus else "−1")
            adjust.click()
    board.get_by_role("button", name="Reparatur prüfen").click()
    expect(page.locator(".tk-role-success")).to_be_visible()

    kind = "unzuverlaessiger-solver"
    for level, label, count in (("mittel", "Mittel", 6), ("schwer", "Schwer", 8)):
        choose(page, kind, level=label)
        game_ready(page, kind)
        puzzle = generate(kind, 42, level)
        choices = board.get_by_role("button", name=re.compile(r"^\d+\. "))
        expect(choices).to_have_count(count)
        if level == "mittel":
            choices.first.click()
            board.get_by_role("button", name="Antwort prüfen").click()
            expect(page.locator(".tk-role-success")).to_be_hidden()
        index = puzzle.solution["index"]
        statement = statement_text(puzzle.view["chain"][index])[0]
        board.get_by_role("button", name=f"{index+1}. {statement}", exact=True).click()
        if level == "schwer":
            for row, mask in enumerate(puzzle.solution["objects"], 1):
                for group, letter in enumerate("ABCDE"):
                    if mask & (1 << group):
                        board.get_by_role("button", name=f"{letter}{row} –", exact=True).click()
        board.get_by_role("button", name="Antwort prüfen").click()
        expect(page.locator(".tk-role-success")).to_be_visible()
    print("Browser: drei neue Rätseltypen gelöst", flush=True)


def suchsel_game(page):
    kind = "suchsel"
    page.set_viewport_size({"width": 360, "height": 850})
    choose(page, kind, level="Mittel")
    game_ready(page, kind)
    tiles = page.locator(".tk-role-suchsel-letter button")
    marked = page.locator("button[data-suchsel]")
    expect(tiles).to_have_count(25)
    puzzle = generate(kind, 42, "mittel")
    paths = puzzle.solution["found"]
    tiles.first.tap()
    tiles.nth(6).tap()
    expect(page.locator(".tk-role-status")).to_contain_text("links oder rechts")
    expect(marked).to_have_count(1)
    tiles.nth(1).tap()
    expect(marked).to_have_count(2)
    page.get_by_role("button", name="Auswahl löschen", exact=True).tap()
    expect(marked).to_have_count(0)
    start = tiles.nth(paths[0][0])
    start.press("Enter")
    expect(marked).to_have_count(1)
    page.get_by_role("button", name="Tipp", exact=True).click()
    expect(page.locator(".tk-role-hint-message")).to_contain_text("Buchstaben")
    page.get_by_role("button", name="Tipp vertiefen", exact=True).click()
    expect(page.locator(".tk-role-hint-message")).to_contain_text("Spalte")
    page.get_by_role("button", name="Tipp schließen", exact=True).click()
    page.locator("#game-tool-undo button").tap()
    expect(marked).to_have_count(0)
    start.tap()
    page.locator("#game-more").evaluate("(panel) => { panel.parentElement.open = true; }")
    page.locator(".tk-role-game-reset button").click()
    page.locator("#message-ok").click()
    expect(marked).to_have_count(0)
    surface = page.locator(".tk-role-board .tk-canvas-surface")
    surface.evaluate("el => el.scrollIntoView({block:'center'})")
    cdp = page.context.new_cdp_session(page)
    for j, i in enumerate(paths[0]):
        box = tiles.nth(i).bounding_box()
        point = {axis: box[axis] + box[dim]/2 for axis, dim in (("x", "width"), ("y", "height"))}
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove" if j else "touchStart", "touchPoints": [point]})
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    expect(start).to_be_disabled()
    page.reload()
    page.locator("[data-resume]").first.click()
    game_ready(page, kind)
    expect(marked).to_have_count(len(paths[0]))
    open_notepad(page)
    page.locator("#notepad-text").fill("Berufe")
    page.locator("#notepad-close").click()
    for path in paths[1:]:
        for i in path:
            tiles.nth(i).tap()
    final = puzzle.solution["path"]
    tiles.nth(final[-1]).tap()
    expect(marked).to_have_count(25-len(final))
    for i in final:
        tiles.nth(i).tap()
    expect(page.locator(".tk-role-success")).to_be_visible()
    expect(page.locator("#notepad-text")).to_have_value("")
    print("Browser: Suchsel mit Wischgeste, Tipps, Rückgängig, Neustart und Fortsetzen gelöst", flush=True)


def long_word_games(page):
    page.set_viewport_size({"width": 360, "height": 850})
    mode = "schlaengelwort"
    choose(page, mode, level="Mittel")
    game_ready(page, mode)
    puzzle = generate(mode, 42, "mittel")
    view = puzzle.view
    path = puzzle.solution["path"]
    board = page.locator(".tk-role-board")
    entry = board.get_by_label("Wort eingeben", exact=True)

    def tile(index):
        row, col = view["cells"][index]
        letter = display_word(view["letters"][index])
        return board.get_by_role("button", name=f"{letter}, Zeile {row+1}, Spalte {col+1}", exact=True)

    expect(page.locator("#game-rules-text")).to_contain_text("jedes Feld genau einmal")
    expect(board.get_by_role("button", name=re.compile(r", Zeile \d+, Spalte \d+$"))).to_have_count(len(path))
    tile(path[0]).focus()
    tile(path[0]).press("Enter")
    blocked = next(index for index in range(len(view["letters"]))
                   if index != path[0] and index not in neighbors_of(len(view["letters"]), view["edges"])[path[0]])
    tile(blocked).click()
    expect(page.locator(".tk-role-status")).to_contain_text("durch eine Linie")
    expect(entry).to_have_value(display_word(view["letters"][path[0]]))
    page.locator("#game-tool-undo button").click()
    expect(entry).to_have_value("")
    for index in path:
        tile(index).click()
    board.get_by_role("button", name="Wort prüfen", exact=True).click()
    expect(page.locator(".tk-role-success")).to_be_visible()

    mode = "woerter-im-wort"
    choose(page, mode, level="Mittel")
    game_ready(page, mode)
    puzzle = generate(mode, 42, "mittel")
    page.wait_for_function("""length => {
        const el = document.querySelector('.tk-role-board');
        const texts = qaWidget(el).items.filter(item => item[1] === 'text').map(item => item[3].text);
        return texts.includes(String(length)) && !texts.some(text => text.includes('Buchstaben') || text.includes('Thema:'));
    }""", arg=puzzle.view["length"])
    first_note = board.get_by_label("Buchstabennotiz für Feld 1", exact=True)
    last_note = board.get_by_label(f"Buchstabennotiz für Feld {puzzle.view['length']}", exact=True)
    first_note.click()
    first_note.fill("ÄR")
    expect(first_note).to_have_value("ÄR")
    last_note.fill("EL")
    page.locator("#game-tool-undo button").click()
    expect(last_note).to_have_value("")
    page.reload()
    page.locator("[data-resume]").first.click()
    game_ready(page, mode)
    expect(first_note).to_have_value("ÄR")
    entry = board.get_by_label("Wort eingeben", exact=True)
    expect(entry).to_have_value("")
    entry.fill(display_word(puzzle.solution["word"]))
    entry.press("Enter")
    expect(page.locator(".tk-role-success")).to_be_visible()

    page.set_viewport_size({"width": 1440, "height": 900})
    page.locator("#language-toggle").click()
    choose(page, mode, level="Hard")
    game_ready(page, mode)
    puzzle = generate(mode, 42, "schwer")
    expect(board.get_by_label("Letter notes for tile 1", exact=True)).to_be_visible()
    entry = board.get_by_label("Enter a word", exact=True)
    entry.fill("A" * puzzle.view["length"])
    entry.press("Enter")
    expect(page.locator(".tk-role-status")).to_contain_text("do not fit all the ranges")
    entry.fill(display_word(puzzle.solution["word"]))
    entry.press("Enter")
    expect(page.locator(".tk-role-success")).to_be_visible()
    page.locator("#language-toggle").click()
    print("Browser: beide neuen Wortspiele gelöst", flush=True)


def rotate_rings_and_old_checkpoint(page):
    choose(page, "rotate-rings", seed="42", level="Mittel")
    game_ready(page, "rotate-rings")
    puzzle = generate("rotate-rings", 42, "mittel")
    page.locator("#game-help").evaluate("(panel) => { panel.parentElement.open = true; }")
    page.get_by_role("button", name="Tipp", exact=True).click()
    expect(page.get_by_text("Tipp 1 von 2")).to_contain_text("kann als Nächstes frei werden")
    page.get_by_role("button", name="Tipp vertiefen", exact=True).click()
    expect(page.get_by_text("Tipp 2 von 2")).to_contain_text("gleitet Ring")
    page.get_by_role("button", name="Tipp schließen", exact=True).click()
    # Hold the mouse on a ring and drag it a quarter turn round: two single turns, one undo step.
    view = puzzle.view
    present = [True] * len(view["rings"])

    def keeps_every_ring(index):
        first = turn_ring(view, view["initial"], present, index, 1)
        return first and all(first[1]) and all(turn_ring(view, *first, index, 1)[1])

    ring = next(i for i in range(len(present)) if view["rings"][i]["kind"] == "normal" and keeps_every_ring(i))
    surface = page.locator(".tk-role-board .tk-canvas-surface")
    surface.scroll_into_view_if_needed()
    # Wait until the board stops moving after the hint closed, so the drag stays on the ring.
    box = None
    while box != (box := surface.bounding_box()):
        page.wait_for_timeout(150)
    # The board backdrop spans x 8 to 404 and starts at y 4; the adapter zooms its coordinates.
    x1, y1, x2, _ = canvas_items(page.locator(".tk-role-board"), "rings-backdrop")[0]
    scale = (x2 - x1) / 396
    spot = view["rings"][ring]
    center = box["x"] + x1 + (spot["x"] - 8)*scale, box["y"] + y1 + (spot["y"] - 4)*scale
    reach = view["radius"]*scale
    page.mouse.move(center[0], center[1] - reach)
    page.mouse.down()
    for degrees in range(10, 100, 10):
        angle = math.radians(90 - degrees)
        page.mouse.move(center[0] + reach*math.cos(angle), center[1] - reach*math.sin(angle))
    page.mouse.up()
    expect(page.locator(".tk-role-status")).to_contain_text("2 Drehungen")
    page.get_by_role("button", name="Rückgängig").click()
    expect(page.locator(".tk-role-status")).not_to_contain_text("2 Drehungen")
    names = [ring["name"] for ring in puzzle.view["rings"]]
    status = page.locator(".tk-role-status")
    page.locator(".tk-role-board").focus()
    for number, (ring, direction) in enumerate(puzzle.solution.values(), 1):
        # Choose the ring with the arrow keys, waiting for each answer of the engine.
        while (text := status.inner_text()) != f"Ring {names[ring]} gewählt · ↑ dreht im Uhrzeigersinn, ↓ dagegen":
            page.keyboard.press("ArrowRight")
            expect(status).not_to_have_text(text)
        page.keyboard.press("ArrowUp" if direction > 0 else "ArrowDown")
        expect(status).to_contain_text(
            f"{number} {'Drehung' if number == 1 else 'Drehungen'}" if number < len(puzzle.solution) else "Richtig")
    expect(page.locator(".tk-role-success")).to_be_visible()
    # A Gruppen checkpoint from before the revised theme catalog.
    old = json.loads(pack_checkpoint(generate("gruppen", 5, "mittel"), {}, [], {}))
    del old[4]["gruppen_version"]
    page.evaluate("""(snapshot) => localStorage.setItem("simons-raetselatelier.checkpoint",
        JSON.stringify({id: "gruppen", difficulty: "mittel", snapshot}))""", json.dumps(old))
    page.reload()
    page.locator('[data-resume="gruppen"]').click()
    expect(page.locator("#resume-feedback")).to_contain_text("nicht mehr", timeout=40000)
    page.locator("#resume-restart").click()
    expect(page.locator("#setup-start button")).to_be_enabled(timeout=40000)
    page.locator("#puzzle-setup .dialog-close").click()
    expect(page.locator('[data-resume="gruppen"]')).to_have_count(0)
    print("Browser: Rotate Rings gelöst, alter Gruppen-Spielstand gemeldet", flush=True)


def canvas_items(board, tag):
    return board.evaluate("(el, tag) => qaWidget(el).items.filter(item => item[3].tags?.includes(tag)).map(item => item[2])", tag)


def tutorial_catalog(page):
    # A separate context keeps the tutorial cookie and settings out of play tests.
    check = (ROOT / "tests/tutorials.js").read_text(encoding="utf-8")
    page.locator('.puzzle-card[data-puzzle="sudoku"]').tap()
    page.locator("#setup-tutorial").tap()
    advance = page.locator("#tutorial-next")
    advance.tap()
    pad = page.locator(".lesson-keys")
    for _ in range(2):
        pad.get_by_text("7", exact=True).tap()
    expect(pad.locator(".lesson-hint")).to_have_text("3")
    page.keyboard.press("3")
    expect(pad.locator(".lesson-hint")).to_have_count(0)
    expect(advance).to_be_disabled()
    pad.get_by_text("7", exact=True).tap()
    expect(advance).to_be_enabled()
    page.locator("#tutorial-reset").tap()
    advance.tap()
    expect(page.locator(".lesson-grid .lesson-changed")).to_have_count(0)
    page.locator("#tutorial-skip").tap()
    page.locator('[data-close="puzzle-setup"]').tap()
    count = page.evaluate(check)
    page.set_viewport_size({"width": 1440, "height": 900})
    page.locator("#language-toggle").click()
    page.locator("#theme-toggle").click()
    assert page.evaluate(check) == count
    print(f"Browser: {count} Tutorials auf Deutsch und Englisch abgeschlossen", flush=True)


def catalog_order(page):
    cards = page.locator("#puzzle-cards .card-title")
    favorites = page.locator("#favorite-puzzles .personal-entry strong")
    personal = page.locator("#catalog-personal")

    def alphabetical(entries, minimum):
        assert entries.evaluate_all("""(items, minimum) => {
            const names = items.map(item => item.textContent);
            const compare = new Intl.Collator(document.documentElement.lang, { sensitivity: "base" }).compare;
            return names.length >= minimum && names.every((name, i) => !i || compare(names[i-1], name) <= 0);
        }""", minimum)

    expect(page.get_by_text("Neu im Atelier", exact=True)).to_have_count(0)
    expect(personal).to_be_hidden()
    alphabetical(cards, len(inventory()))
    search = page.locator("#puzzle-search")
    search.fill("sudoku")
    alphabetical(cards, 2)
    search.fill("")
    for kind in ("wortspur", "abknicker"):
        page.locator(f'#puzzle-cards [data-favorite="{kind}"]').click()
    expect(personal).to_be_visible()
    alphabetical(favorites, 2)
    page.locator("#language-toggle").click()
    alphabetical(cards, len(inventory()))
    alphabetical(favorites, 2)
    page.locator("#language-toggle").click()
    for kind in ("wortspur", "abknicker"):
        page.locator(f'#favorite-puzzles [data-favorite="{kind}"]').click()
    expect(personal).to_be_hidden()


def suggestions_for_every_answer(page):
    """Every combination of answers gives ten types, and two or three need something that no answer pointed to."""
    problems = page.evaluate("""async () => {
        const url = name => new URL(performance.getEntriesByType("resource").map(entry => entry.name)
            .find(entry => entry.includes(`/browser/${name}.js`)));
        const { recommend, readProfile, questions, strengths, startLevel } = await import(url("recommendations"));
        const puzzles = (await import(url("catalog-data"))).default, problems = [];
        let combinations = [{}];
        for (const { id, answers } of questions) {
            combinations = combinations.flatMap(before => [before, ...Object.keys(answers).map(answer => ({ ...before, [id]: answer }))]);
        }
        combinations.forEach((answers, index) => {
            const profile = readProfile({ answers }), options = { round: index };
            const picks = recommend(puzzles, profile, options), ids = picks.map(({ puzzle }) => puzzle.id);
            const own = new Set(questions.flatMap(({ id, answers: known }) => Object.keys(known[answers[id]]?.traits || {})));
            const outside = picks.filter(({ discovery }) => discovery);
            const fine = ids.length === 10 && new Set(ids).size === 10
                && (own.size ? outside.length >= 2 && outside.length <= 3 : !outside.length)
                && picks.every(({ puzzle, trait, discovery }) => puzzle.traits.includes(trait) && (!own.size || own.has(trait) === !discovery))
                && strengths(profile).length === Math.min(2, own.size)
                && ids.join() === recommend(puzzles, profile, options).map(({ puzzle }) => puzzle.id).join();
            if (!fine) problems.push([answers, ids]);
        });
        // Many word puzzles bring words into the suggestions of a player whose answers never pointed there.
        const thinker = readProfile({ answers: { chest: "owner" } });
        const words = new Map(puzzles.filter(({ traits }) => traits[0] === "words").map(({ id }) => [id, 5]));
        const count = weights => recommend(puzzles, thinker, { weights }).filter(({ trait, discovery }) => trait === "words" && !discovery).length;
        if (count(new Map()) || count(words) < 2) problems.push("history");
        if (readProfile("x") || readProfile({ interests: ["logic"] }) || !readProfile({ interests: [], hidden: true }).hidden
            || Object.keys(readProfile({ answers: { chest: "toString", constructor: "x" } }).answers).length) problems.push("profile");
        if (startLevel(thinker) !== null) problems.push("level");
        return problems;
    }""")
    assert not problems, problems[:3]


def personal_suggestions(page):
    """Answer the scenes of the first visit, then change, hide and skip them. The catalog stays complete."""
    form, section, start = (page.locator(name) for name in ("#interest-questions", "#recommended-section", "#recommend-start"))
    suggestions = page.locator("#recommended-puzzles .recommended-card")
    following, skip, back = (page.locator(f"#interest-{name}") for name in ("next", "skip", "back"))
    catalog, count = page.locator("#puzzle-cards .puzzle-card"), len(inventory())
    level = page.locator(".tk-role-setup-difficulty-options button[aria-pressed='true']")

    def press(target):
        target.tap() if page.viewport_size["width"] < 700 else target.click()

    def answer(value, step=None):
        press(form.locator(f"input[value='{value}']"))
        if step:
            expect(form).to_contain_text(f"Frage {step} von 5")

    def shown_level(kind, expected):
        page.locator(f'#puzzle-cards [data-puzzle="{kind}"]').evaluate("card => card.click()")
        expect(page.locator("#setup-start button")).to_be_enabled(timeout=40000)
        expect(level).to_have_text(expected)

    def close_setup():
        page.locator("[data-close='puzzle-setup']").click()

    suggestions_for_every_answer(page)
    expect(form).to_be_visible()
    expect(section).to_be_hidden()
    expect(start).to_be_hidden()
    expect(catalog).to_have_count(count)
    expect(form).to_contain_text("verschlossene Truhe")
    expect(following).to_have_text("Ohne Antwort weiter")
    # One tap answers and moves on. The way back keeps the answer, and the language changes without losing it.
    answer("shake", step=2)
    press(back)
    expect(form.locator("input[value='shake']")).to_be_checked()
    page.locator("#language-toggle").click()
    expect(form.locator("input[value='shake']")).to_be_checked()
    expect(following).to_have_text("Next")
    page.locator("#language-toggle").click()
    # A second press takes the answer back and stays here.
    answer("shake")
    expect(following).to_have_text("Ohne Antwort weiter")
    answer("owner", step=2)
    # With the keyboard, Space chooses and Enter moves on.
    expect(form.locator("input[value='corners']")).to_be_focused()
    page.keyboard.press("Space")
    page.keyboard.press("Tab")
    page.keyboard.press("Space")
    expect(form.locator("input[value='corners']")).not_to_be_checked()
    expect(form.locator("input[value='napkin']")).to_be_checked()
    expect(form).to_contain_text("Frage 2 von 5")
    page.keyboard.press("Enter")
    expect(form).to_contain_text("Frage 3 von 5")
    answer("plan", step=4)
    answer("tea", step=5)
    answer("rest")

    expect(form).to_be_hidden()
    expect(section).to_contain_text("Dein Rätselprofil: Schlauer Fuchs mit Orientierungssinn")
    expect(suggestions).to_have_count(10)
    expect(page.locator(".recommended-card[data-discovery]")).to_have_count(2)
    expect(catalog).to_have_count(count)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "Die Vorschläge verbreitern die Seite"
    names = suggestions.evaluate_all("cards => cards.map(card => card.dataset.recommended)")

    # The first level follows the answer, also after a type without this level, until the player picks another one.
    shown_level("gleisbau", "Mittel")
    close_setup()
    shown_level("sudoku", "Leicht")
    page.locator("#setup-options").get_by_role("button", name="Schwer", exact=True).click()
    close_setup()
    shown_level("killer-sudoku", "Schwer")
    close_setup()
    suggestions.first.click()
    expect(page.locator("#puzzle-setup")).to_be_visible()
    expect(page.locator("#setup-start button")).to_be_enabled(timeout=40000)
    close_setup()

    page.reload()
    expect(suggestions).to_have_count(10)
    assert suggestions.evaluate_all("cards => cards.map(card => card.dataset.recommended)") == names
    # Results stay close to the search field.
    page.locator("#puzzle-search").fill("sudoku")
    expect(section).to_be_hidden()
    page.locator("#puzzle-search").fill("")
    expect(section).to_be_visible()

    # Cancel right after a tap: the questions must not come back.
    press(page.locator("#recommended-edit"))
    expect(form.locator("input[value='owner']")).to_be_checked()
    form.locator("input[value='dial']").evaluate("input => { input.click(); document.getElementById('interest-skip').click(); }")
    page.wait_for_timeout(400)
    expect(form).to_be_hidden()
    expect(section).to_contain_text("Schlauer Fuchs mit Orientierungssinn")
    # Take back every answer.
    press(page.locator("#recommended-edit"))
    for value in ("owner", "napkin", "plan", "tea", "rest"):
        answer(value)
        press(following)
    expect(section).to_contain_text("Eine bunte Mischung")
    expect(suggestions).to_have_count(10)
    expect(page.locator(".recommended-card[data-discovery]")).to_have_count(0)
    press(page.locator("#recommended-edit"))
    press(page.locator("#interest-hide"))
    expect(section).to_be_hidden()
    page.reload()
    expect(start).to_be_visible()
    expect(form).to_be_hidden()
    press(start)
    expect(form).to_be_visible()

    # A new visitor skips everything, then all but the first scene.
    for answered in (False, True):
        page.evaluate("localStorage.clear()")
        page.reload()
        expect(skip).to_have_text("Alle überspringen")
        if answered:
            answer("note", step=2)
            expect(skip).to_have_text("Rest überspringen")
        press(skip)
        expect(form).to_be_hidden()
        expect(suggestions).to_have_count(10 if answered else 0)
        expect(start).to_be_hidden() if answered else expect(start).to_be_visible()
    # Someone who already played is not asked, but can find the questions.
    page.evaluate("""() => {
        localStorage.clear();
        localStorage.setItem("simons-raetselatelier.statistics.v1", JSON.stringify({ plays: { sudoku: 2 }, solved: {}, milliseconds: 9 }));
    }""")
    page.reload()
    expect(start).to_be_visible()
    expect(form).to_be_hidden()
    print("Browser: Rätselprofil erstellt, geändert, ausgeblendet und übersprungen", flush=True)


def ones_and_twos(page):
    kind = "lauter-einser-und-zweier"
    card = page.locator(f'.puzzle-card[data-puzzle^="{kind}"]')
    expect(card).to_have_count(1)
    for size in (5, 6):
        card.evaluate("(card) => card.click()")
        start = page.locator("#setup-start button")
        expect(start).to_be_enabled(timeout=40000)
        selector = page.locator(".tk-role-setup-ones select")
        if size == 5:
            expect(selector).to_have_value("5 × 5")
        else:
            selector.select_option(label="6 × 6")
        suffix = "-6x6" if size == 6 else ""
        expect(page.locator("#setup-preview img")).to_have_attribute("src", re.compile(kind + suffix + r"\.webp"))
        page.locator("#setup-options").get_by_role("button", name="Mittel", exact=True).click()
        page.locator("#setup-advanced summary").click()
        page.locator("#setup-seed input").fill("42")
        start.click()
        game_ready(page, kind)
        puzzle = generate(kind, 42, "mittel", size=size)
        for key in puzzle.editable:
            row, col = map(int, key.split(","))
            page.get_by_label(f"Zeile {row+1}, Spalte {col+1}", exact=True).fill(str(puzzle.solution[key]))
        expect(page.locator(".tk-role-success")).to_be_visible()
        page.locator("#back-to-catalog").click()


def sudoku_and_feedback(page):
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    page.locator(".feedback-banner .copy-email").click()
    expect(page.locator(".feedback-banner [role=status]")).to_have_text("Adresse kopiert")
    assert page.evaluate("navigator.clipboard.readText()") == "poltermeier2@gmail.com"
    page.evaluate("navigator.clipboard.writeText('')")
    choose(page, "sudoku", level="Leicht")
    game_ready(page, "sudoku")
    page.get_by_text("Mehr", exact=True).click()
    page.get_by_role("button", name="Feedback", exact=True).click()
    page.locator("#feedback-dialog .copy-email").click()
    expect(page.locator("#feedback-dialog [role=status]")).to_have_text("Adresse kopiert")
    assert page.evaluate("navigator.clipboard.readText()") == "poltermeier2@gmail.com"
    page.locator("#feedback-dialog .dialog-close").click()
    puzzle = generate("sudoku", 42, "leicht")
    for i, key in enumerate(puzzle.editable):
        row, col = map(int, key.split(","))
        field = page.get_by_label(f"Zeile {row+1}, Spalte {col+1}", exact=True)
        field.fill(str(puzzle.solution[key]))
        if i == 0:
            page.get_by_text("Hilfe", exact=True).click()
            page.locator('#game-help [data-copy="tutorial"]').click()
            page.locator("#tutorial-next").click()
            page.keyboard.press("3")
            page.keyboard.press("7")
            page.locator("#tutorial-next").click()
            page.locator("#tutorial-next").click()
            expect(field).to_have_value(str(puzzle.solution[key]))
    expect(page.locator(".tk-role-success")).to_be_visible()
    page.locator("#back-to-catalog").click()


def appearance(page, url):
    page.emulate_media(color_scheme="dark")
    page.goto(url)
    root = page.locator("html")
    toggle = page.locator("#theme-toggle")
    # Light stays the default even if the system prefers dark.
    expect(toggle).to_have_attribute("aria-label", "Darstellung: Hell")
    expect(root).to_have_attribute("data-theme", "light")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    expect(page.locator(".theme-light")).to_be_visible()
    toggle.press("Enter")
    expect(toggle).to_have_attribute("aria-label", "Darstellung: Dunkel")
    expect(page.locator(".theme-dark")).to_be_visible()
    page.reload()
    expect(root).to_have_attribute("data-theme", "dark")
    toggle.click()
    expect(toggle).to_have_attribute("aria-label", "Darstellung: Automatisch")
    expect(root).to_have_attribute("data-theme", "dark")
    page.emulate_media(color_scheme="light")
    expect(root).to_have_attribute("data-theme", "light")
    page.reload()
    page.emulate_media(color_scheme="dark")
    expect(root).to_have_attribute("data-theme", "dark")
    toggle.click()
    expect(root).to_have_attribute("data-theme", "light")

    page.set_viewport_size({"width": 1440, "height": 950})
    choose(page, "bild-nonogramm", level="Mittel")
    game_ready(page, "bild-nonogramm")
    board = page.locator(".tk-role-board")
    surface = board.locator(".tk-canvas-surface")
    expect(board).to_have_css("background-color", "rgb(255, 254, 249)")
    cell_lightness = """() => {
        const el = document.querySelector('.tk-role-board');
        const drawing = qaWidget(el);
        const [left, top, right, bottom] = drawing.items
            .find(item => item[1] === 'rectangle' && item[3].tags?.includes('cell:1,1'))[2];
        const ratio = Math.min(devicePixelRatio, 3);
        return surfaceBrightness(drawing.surface, (left + right) * ratio / 2, (top + bottom) * ratio / 2);
        function surfaceBrightness(canvas, x, y) {
            return canvas.getContext('2d').getImageData(x, y, 1, 1).data[0];
        }
    }"""
    page.wait_for_function(f"() => ({cell_lightness})() > 200")
    puzzle = generate("bild-nonogramm", 42, "mittel")
    mark = next(key for key, value in puzzle.solution.items() if value and key != "1,1")
    x, y = rect_center(canvas_items(board, f"cell:{mark}")[0], surface.bounding_box())
    page.mouse.click(x, y)
    status = page.locator(".tk-role-status")
    expect(status).to_contain_text("1 von ")
    page.locator("#game-notepad").click()
    page.locator("#notepad-text").fill("Meine Notiz")
    page.locator("#notepad-drawing").click(position={"x": 40, "y": 45})
    page.locator("#notepad-pin").click()
    toggle.click()
    expect(board).to_have_css("background-color", "rgb(26, 37, 32)")
    page.wait_for_function(f"() => ({cell_lightness})() < 70")
    expect(status).to_contain_text("1 von ")
    expect(page.locator("#notepad-text")).to_have_value("Meine Notiz")
    expect(page.locator("#notepad-undo")).to_be_enabled()
    assert surface.is_visible()
    page.locator("#language-toggle").click()
    expect(toggle).to_have_attribute("aria-label", "Appearance: Dark")
    print("Browser: Dunkelmodus, Neuladen, Canvas und Notizblock geprüft", flush=True)


def rect_center(rect, box=None):
    left, top, right, bottom = rect
    return ((left + right) / 2 + (box["x"] if box else 0),
            (top + bottom) / 2 + (box["y"] if box else 0))


def classic_games(page):
    page.set_viewport_size({"width": 360, "height": 850})
    board = page.locator(".tk-role-board")
    surface = board.locator(".tk-canvas-surface")
    undo = page.locator("#game-tool-undo button")
    success = page.locator(".tk-role-success")

    def center(index, size, left, top, pitch):
        box = surface.bounding_box()
        row, col = divmod(index, size)
        # The adapter applies canvas zoom to the drawing coordinates.
        x1, _, x2, _ = canvas_items(board, "activity-board")[0]
        scale = (x2-x1) / (330 if left == 17 else 58)
        return (box["x"] + scale*(left+(col+.5)*pitch), box["y"] + scale*(top+(row+.5)*pitch))

    choose(page, "labyrinth", level="Mittel")
    game_ready(page, "labyrinth")
    expect(board.get_by_label("Oben", exact=True)).to_be_visible()
    surface.scroll_into_view_if_needed()
    puzzle = generate("labyrinth", 42, "mittel")
    path, size = puzzle.solution["path"], puzzle.view["size"]
    cdp = page.context.new_cdp_session(page)

    def draw(end):
        for i, index in enumerate(path[:4]):
            x, y = center(index, size, 17, 15, 330/size)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove" if i else "touchStart",
                                                   "touchPoints": [{"x": x, "y": y}]})
        cdp.send("Input.dispatchTouchEvent", {"type": end, "touchPoints": []})

    draw("touchCancel")
    expect(undo).to_be_disabled()
    draw("touchEnd")
    expect(undo).to_be_enabled()
    page.reload()
    page.locator("[data-resume]").first.click()
    game_ready(page, "labyrinth")
    surface.scroll_into_view_if_needed()
    for index in path[4:]:
        page.touchscreen.tap(*center(index, size, 17, 15, 330/size))
    expect(success).to_be_visible()

    choose(page, "handwerklich-begabt", level="Mittel")
    game_ready(page, "handwerklich-begabt")
    puzzle = generate("handwerklich-begabt", 42, "mittel")
    answer = puzzle.solution["answer"]
    row, col = divmod(answer, puzzle.view["cols"])
    profession = PROFESSIONS[puzzle.view["board"][answer]][1]
    expect(board.locator(".tk-canvas-windows button")).to_have_count(63)
    board.get_by_label(f"{profession}, Zeile {row+1}, Spalte {col+1}", exact=True).tap()
    expect(success).to_be_visible()

    choose(page, "teilbarkeit", level="Mittel")
    game_ready(page, "teilbarkeit")
    puzzle = generate("teilbarkeit", 42, "mittel")
    shapes = board.evaluate("el => qaWidget(el).items.map(item => [item[3].text, item[3].fill])")
    for symbol, color in SYMBOLS:
        assert shapes.count([symbol, color]) == 4
    for region in range(4):
        board.get_by_role("button", name=f"Gebiet {region+1}", exact=True).tap()
        surface.scroll_into_view_if_needed()
        for key, value in puzzle.solution.items():
            if value == region and key not in puzzle.view["locked"]:
                page.touchscreen.tap(*center(int(key), 5, 34, 12, 59))
    expect(success).to_be_visible()

    page.set_viewport_size({"width": 1440, "height": 1000})
    page.locator("#language-toggle").click()
    choose(page, "handwerklich-begabt", level="Hard")
    game_ready(page, "handwerklich-begabt")
    puzzle = generate("handwerklich-begabt", 42, "schwer")
    answer = puzzle.solution["answer"]
    row, col = divmod(answer, puzzle.view["cols"])
    profession = PROFESSIONS[puzzle.view["board"][answer]][2]
    expect(board.locator(".tk-canvas-windows button")).to_have_count(120)
    board.get_by_label(f"{profession}, row {row+1}, column {col+1}", exact=True).click()
    expect(success).to_be_visible()

    choose(page, "labyrinth", level="Hard")
    game_ready(page, "labyrinth")
    puzzle = generate("labyrinth", 42, "schwer")
    path = puzzle.solution["path"]
    size = puzzle.view["size"]
    arrows = {-size: "ArrowUp", size: "ArrowDown", -1: "ArrowLeft", 1: "ArrowRight"}
    board.focus()
    for cell, following in zip(path, path[1:]):
        board.press(arrows[following-cell])
    expect(success).to_be_visible()

    choose(page, "rechenchaos", level="Hard")
    game_ready(page, "rechenchaos")
    puzzle = generate("rechenchaos", 42, "schwer")
    for key, value in puzzle.solution.items():
        entry = board.get_by_label(f"Result {int(key)+1}", exact=True)
        expect(entry).to_have_attribute("inputmode", "numeric")
        entry.fill(str(value))
    expect(success).to_be_visible()

    page.locator("#language-toggle").click()
    choose(page, "magisches-quadrat", level="Mittel")
    game_ready(page, "magisches-quadrat")
    puzzle = generate("magisches-quadrat", 42, "mittel")
    for key in puzzle.editable:
        row, col = map(int, key.split(","))
        board.get_by_label(f"Zeile {row+1}, Spalte {col+1}", exact=True).fill(str(puzzle.solution[key]))
    expect(success).to_be_visible()


def picture_nonogram_auto_cross(page):
    choose(page, "bild-nonogramm", level="Mittel")
    game_ready(page, "bild-nonogramm")
    board = page.locator(".tk-role-board")
    surface = board.locator(".tk-canvas-surface")
    surface.scroll_into_view_if_needed()
    puzzle = generate("bild-nonogramm", 42, "mittel")
    rows, cols = (puzzle.view[f"{axis}_hints"] for axis in ("row", "col"))
    assert len(rows) == len(cols) == 15
    row, target = next((r, f"{r},{c}") for r, rh in enumerate(rows) if rh for c, ch in enumerate(cols)
                       if ch and not puzzle.solution[f"{r},{c}"])
    for c in range(len(cols)):
        key = f"{row},{c}"
        if puzzle.solution[key]:
            x, y = rect_center(canvas_items(board, f"cell:{key}")[0], surface.bounding_box())
            page.mouse.click(x, y)
    tag = f"nonogram-cross:{target}"
    has_cross = "tag => qaWidget(document.querySelector('.tk-role-board')).items.some(item => item[3].tags?.includes(tag))"
    page.wait_for_function(has_cross, arg=tag)
    page.locator("#game-tool-undo button").click()
    page.wait_for_function(f"tag => !({has_cross})(tag)", arg=tag)
    print("Browser: fünf neue Rätsel gelöst, Motiv-Nonogramm mit automatischem Kreuz und Rückgängig geprüft", flush=True)


def picture_nonogram_lives(page):
    kind = "bild-nonogramm"
    choose(page, kind, seed="0", level="Mittel")
    game_ready(page, kind)
    board = page.locator(".tk-role-board")
    surface = board.locator(".tk-canvas-surface")
    counter = page.locator(".tk-role-nonogram-lives")
    hearts = page.locator(".tk-role-nonogram-heart")
    expect(hearts).to_have_text(["♥", "♥", "♥"])
    puzzle = generate(kind, 0, "mittel")
    blanks = [key for key, value in puzzle.solution.items() if not value][:3]
    surface.scroll_into_view_if_needed()
    for left, key in zip((2, 1, 0), blanks):
        x, y = rect_center(canvas_items(board, f"cell:{key}")[0], surface.bounding_box())
        page.mouse.click(x, y)
        expect(hearts).to_have_text(["♥"]*left + ["♡"]*(3-left))
        expect(counter).to_contain_text(f"{left} von 3 Leben" if left else "0 Leben")
    expect(page.locator(".tk-role-status")).to_contain_text("Keine Leben mehr")


def pentomino_touch(page, output):
    kind = "pentomino-puzzle"
    choose(page, kind, level="Mittel")
    game_ready(page, kind)
    board = page.locator(".tk-role-board")
    page.wait_for_function("""() => {
        const el = document.querySelector('.tk-role-board');
        const w = qaWidget(el);
        const tagged = tag => w.items.filter(item => item[3].tags?.includes(tag));
        const cards = tagged('pentomino-palette');
        const cells = tagged('pentomino-cell');
        return cards.length === 12 && cells.length && cards[0][2][1] > cells.at(-1)[2][3]
            && el.scrollWidth <= el.clientWidth + 1 && el.scrollHeight <= el.clientHeight + 1
            && w.scrollControls.toolbar.hidden;
    }""")
    board.scroll_into_view_if_needed()
    box = board.locator(".tk-canvas-surface").bounding_box()
    x, y, *_ = canvas_items(board, "pentomino-palette")[0]
    start = box["x"] + x + 3, box["y"] + y + 3
    destination = rect_center(canvas_items(board, "pentomino-cell")[23], box)
    session = page.context.new_cdp_session(page)
    status = page.locator(".tk-role-status")
    rotate = board.get_by_role("button", name="Drehen (R)", exact=True)
    put_back = board.get_by_role("button", name="Zurücklegen", exact=True)

    def touch(kind, point=None):
        points = [] if point is None else [{"x": point[0], "y": point[1]}]
        session.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})

    touch("touchStart", start)
    touch("touchMove", destination)
    expect(rotate).to_be_enabled()
    touch("touchCancel")
    expect(rotate).to_be_disabled()
    assert not canvas_items(board, "pentomino-piece")

    touch("touchStart", start)
    touch("touchMove", destination)
    touch("touchEnd")
    expect(status).to_contain_text("1 von 12")
    footprint = canvas_items(board, "pentomino-piece")
    page.touchscreen.tap(*rect_center(footprint[len(footprint) // 2], box))
    expect(status).to_contain_text("1 von 12")
    rotate.tap()
    page.wait_for_function("""before => {
        const cells = qaWidget(document.querySelector('.tk-role-board')).items
            .filter(item => item[3].tags?.includes('pentomino-piece')).map(item => item[2]);
        return cells.length === before.length && JSON.stringify(cells) !== JSON.stringify(before);
    }""", arg=footprint)
    expect(status).to_contain_text("1 von 12")
    rotated = canvas_items(board, "pentomino-piece")
    box = board.locator(".tk-canvas-surface").bounding_box()
    page.touchscreen.tap(*rect_center(rotated[0], box))
    for cell in footprint:
        if cell not in rotated:
            page.touchscreen.tap(*rect_center(cell, box))
    put_back.tap()
    expect(status).to_contain_text("0 von 12")
    page.locator("#game-tool-undo button").tap()
    expect(status).to_contain_text("1 von 12")
    assert canvas_items(board, "pentomino-piece") == rotated, "Retapping moved the rotated piece"
    board.screenshot(path=str(output / "pentomino-360-touch.png"), animations="disabled")
    page.reload()
    page.locator("[data-resume]").first.click()
    game_ready(page, kind)
    expect(status).to_contain_text("1 von 12")
    page.set_viewport_size({"width": 768, "height": 850})
    page.wait_for_function("""() => {
        const el = document.querySelector('.tk-role-board');
        const w = qaWidget(el);
        const card = w.items.find(item => item[3].tags?.includes('pentomino-palette'));
        const cells = w.items.filter(item => item[3].tags?.includes('pentomino-cell'));
        return card && cells.length && card[2][0] > cells.at(-1)[2][2]
            && el.scrollWidth <= el.clientWidth + 1 && el.scrollHeight <= el.clientHeight + 1
            && w.scrollControls.toolbar.hidden;
    }""")
    print("Browser: Pentomino mit Touch verschoben, abgebrochen, am Drehpunkt gedreht und fortgesetzt", flush=True)


def pentomino_desktop(page):
    page.set_viewport_size({"width": 1440, "height": 1000})
    page.locator("#language-toggle").click()
    kind = "pentomino-puzzle"
    choose(page, kind, level="Medium")
    game_ready(page, kind)
    board = page.locator(".tk-role-board")
    expect(board.get_by_role("button", name="Rotate (R)", exact=True)).to_be_disabled()
    expect(board.get_by_role("button", name="Flip (M)", exact=True)).to_be_disabled()
    board.scroll_into_view_if_needed()
    box = board.locator(".tk-canvas-surface").bounding_box()
    cells = canvas_items(board, "pentomino-cell")
    cards = canvas_items(board, "pentomino-palette")
    assert len(cards) == 12 and cards[0][0] > cells[-1][2]
    puzzle = generate(kind, 42, "mittel")
    status = page.locator(".tk-role-status")
    for count, (name, original) in enumerate(puzzle.view["shapes"].items(), 1):
        shape_cells = puzzle.options[name][puzzle.solution[name]]
        shape = normalize_shape(tuple(divmod(cell, puzzle.view["cols"]) for cell in shape_cells))
        turns, mirror = next((turn, flip) for turn in range(4) for flip in (False, True)
                             if transform_shape(original, turn, flip) == shape)
        card = canvas_items(board, f"pentomino-card:{name}")[0]
        page.mouse.click(*rect_center(card, box))
        expect(board.get_by_role("button", name="Rotate (R)", exact=True)).to_be_enabled()
        if mirror:
            page.keyboard.press("m")
        for _ in range(turns):
            page.keyboard.press("r")
        # Wait for the selected orientation before grabbing its first square.
        if mirror or turns:
            page.wait_for_function("""([name, shape]) => {
                const tiles = qaWidget(document.querySelector('.tk-role-board')).items
                    .filter(item => item[3].tags?.includes('pentomino-tile:' + name)).map(item => item[2]);
                const left = Math.min(...tiles.map(tile => tile[0]));
                const top = Math.min(...tiles.map(tile => tile[1]));
                const size = tiles[0][2] - tiles[0][0];
                return tiles.every(([x,y], i) => Math.round((y-top)/size) === shape[i][0] &&
                    Math.round((x-left)/size) === shape[i][1]);
            }""", arg=[name, shape])
        first = canvas_items(board, f"pentomino-tile:{name}")[0]
        page.mouse.move(*rect_center(first, box))
        page.mouse.down()
        page.mouse.move(*rect_center(cells[shape_cells[0]], box), steps=3)
        page.mouse.up()
        if count < 12:
            expect(status).to_contain_text(f"{count} of 12")
    expect(page.locator(".tk-role-success")).to_be_visible()
    page.locator("#language-toggle").click()
    print("Browser: Pentomino auf Englisch mit Maus und Tastatur vollständig gelöst", flush=True)


def planning_games(page):
    board = page.locator(".tk-role-board")
    for kind in (ROBOT, TIME, LADDER):
        choose(page, kind, level="Mittel")
        game_ready(page, kind)
        puzzle = generate(kind, 42, "mittel")
        moves = puzzle.solution["path"]
        if kind == ROBOT:
            expect(board.get_by_text("Paket aufnehmen", exact=True)).to_have_count(0)
            board.get_by_role("button", name="Wiederhole", exact=True).click()
            count = board.get_by_label("Wiederholungen in Zeile 1")
            count.select_option(label="7×")
            board.get_by_role("button", name="Umdrehen (180°)").click()
            expect(count).to_have_value("7×")
            for _ in range(2):
                board.get_by_role("button", name="Löschen").click()
            expect(count).to_have_count(0)
            board.get_by_role("button", name="Wenn Wand voraus").click()
            board.get_by_role("button", name="Testen").click()
            expect(page.locator(".tk-role-status")).to_contain_text("direkt nach")
            board.get_by_role("button", name="Löschen").click()
            for token in moves:
                name = LABELS[COMMANDS.index(token)][0]
                board.get_by_role("button", name=name, exact=True).click()
            board.get_by_role("button", name="Testen").click()
        elif kind == TIME:
            board.focus()
            for move in moves:
                page.keyboard.press("Space" if move == "·" else
                                    "Arrow" + ("Up", "Right", "Down", "Left")[ARROWS.index(move)])
        else:
            field = board.get_by_label("Nächstes Wort", exact=True)
            field.fill("WIESE")
            field.press("Enter")
            expect(page.locator(".tk-role-status")).to_contain_text("Sackgasse")
            first = next(w for w in word_graph()[puzzle.view["start"]]
                         if w != moves[0] and onward(puzzle.view, [w]))
            for word in [first, *onward(puzzle.view, [first])]:
                field.fill(word)
                field.press("Enter")
                expect(field).to_have_value("")
        expect(page.locator(".tk-role-success")).to_be_visible(timeout=10000)
        print(f"Browser: {kind} gelöst", flush=True)


def smoke(page):
    for kind in sorted(set(inventory()) - GENERATORS.keys()):
        choose(page, kind)
        game_ready(page, kind)
        expect(page.locator("#game-notepad")).to_be_enabled()
        if kind == "schach":
            open_notepad(page)
            page.locator("#notepad-text").fill("Partienotiz")
            page.locator("#notepad-close").click()
            page.get_by_role("button", name="Aufgeben", exact=True).click()
            page.locator("#message-ok").click()
            expect(page.locator("#game-notepad")).to_be_disabled()
            expect(page.locator("#notepad-text")).to_have_value("")
        print(f"Browser: {kind}", flush=True)


def layouts(page, output):
    for width in (360, 1440):
        page.set_viewport_size({"width": width, "height": 850})
        for kind in ("netzwerktopologie", "stromnetz", "ermittlungsakte", "wettlogik"):
            choose(page, kind)
            game_ready(page, kind)
            page.wait_for_function(
                """() => document.documentElement.scrollWidth <= innerWidth &&
                document.querySelector('.tk-role-board').clientWidth > 200""")
            if kind == "netzwerktopologie":
                page.wait_for_function("""() => {
                    const el = document.querySelector('.tk-role-board');
                    const items = window.qaWidget(el).items;
                    const clues = items.find(i=>i[3].tags?.includes("topology-clues"));
                    const buttons = items.filter(i=>i[3].tags?.includes("topology-control"));
                    return clues && buttons.length &&
                        clues[2][1] > Math.max(...buttons.map(i=>i[2][1]+i[3].height/2));
                }""")
            if kind == "stromnetz":
                page.wait_for_function("""() => {
                    const el = document.querySelector('.tk-role-board');
                    const items = window.qaWidget(el).items;
                    const nodes = items.filter(i => i[3].tags?.includes("power-node"));
                    const buttons = items.filter(i => i[3].tags?.some(tag => tag.startsWith("spatial-control:")));
                    return nodes.length && buttons.length && buttons.every(([, , [x,y], size]) =>
                        nodes.every(([, , [left, top, right, bottom]]) =>
                            x+size.width/2 <= left || x-size.width/2 >= right ||
                            y+size.height/2 <= top || y-size.height/2 >= bottom));
                }""")
            page.screenshot(path=str(output / f"{kind}-{width}.png"), animations="disabled")
            print(f"Layout: {kind} / {width}px", flush=True)


def cancellation(page):
    choose(page, "zahlenfolge", seed="8675309")
    cancel = page.locator("#setup-loading-cancel")
    expect(cancel).to_be_visible()
    cancel.click()
    expect(cancel).to_be_hidden(timeout=3000)
    expect(page.locator("#setup-start button")).to_be_enabled(timeout=3000)

    page.locator("#setup-seed input").fill("8675309")
    page.locator("#setup-start button").click()
    expect(cancel).to_be_visible()
    expect(page.locator("#message-dialog")).to_be_visible(timeout=24000)
    expect(page.locator("#message-dialog")).to_contain_text("20 Sekunden")
    page.locator("#message-ok").click()
    page.locator("#setup-seed input").fill("42")
    page.locator("#setup-start button").click()
    game_ready(page, "zahlenfolge")
    page.locator("#another-puzzle").click()
    expect(page.locator("#setup-start button")).to_be_enabled()
    page.locator("#setup-advanced summary").click()
    page.locator("#setup-seed input").fill("8675309")
    page.locator("#setup-start button").click()
    expect(cancel).to_be_visible()
    cancel.click()
    expect(cancel).to_be_hidden(timeout=3000)
    page.locator("#puzzle-setup .dialog-close").click()
    game_ready(page, "zahlenfolge")
    print("Browser: harter Abbruch, Zeitlimit und Neustart geprüft", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("quality-output/browser"))
    parser.add_argument("--executable", default=os.environ.get("CHROMIUM"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=ROOT)) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=args.executable)
            page = browser.new_page(viewport={"width": 390, "height": 850}, reduced_motion="reduce")
            url = f"http://127.0.0.1:{server.server_port}/"
            page.goto(url)
            try:
                catalog_order(page)
                lesson_page = browser.new_page(viewport={"width": 360, "height": 820}, has_touch=True)
                try:
                    lesson_page.goto(url)
                    tutorial_catalog(lesson_page)
                finally:
                    lesson_page.close()
                sudoku_and_feedback(page)
                ones_and_twos(page)
                theme_page = browser.new_page(viewport={"width": 320, "height": 820})
                try:
                    appearance(theme_page, url)
                finally:
                    theme_page.close()
                touch_page = browser.new_page(viewport={"width": 360, "height": 850}, has_touch=True, is_mobile=True)
                try:
                    touch_page.goto(url)
                    pentomino_touch(touch_page, args.output)
                    classic_games(touch_page)
                    picture_nonogram_auto_cross(touch_page)
                    picture_nonogram_lives(touch_page)
                    suchsel_game(touch_page)
                finally:
                    touch_page.close()
                for size, touch in (((360, 850), True), ((1440, 900), False)):
                    context = browser.new_context(viewport={"width": size[0], "height": size[1]}, has_touch=touch,
                                                  is_mobile=touch, reduced_motion="reduce")
                    try:
                        fresh = context.new_page()
                        fresh.goto(url)
                        track_and_lattice(fresh)
                        memory_games(fresh)
                        straight_rays(fresh)
                        drag_lines(fresh)
                        border_clue_boards(fresh)
                        klondike_table(fresh)
                        abalone_game(fresh)
                        remembered_rules(fresh)
                    finally:
                        context.close()
                    context = browser.new_context(viewport={"width": size[0], "height": size[1]}, has_touch=touch,
                                                  is_mobile=touch, reduced_motion="reduce")
                    try:
                        visitor = context.new_page()
                        visitor.goto(url)
                        personal_suggestions(visitor)
                    finally:
                        context.close()
                context = browser.new_context(viewport={"width": 360, "height": 850}, has_touch=True, is_mobile=True,
                                              reduced_motion="reduce")
                try:
                    fresh = context.new_page()
                    fresh.goto(url)
                    catalog_tools(fresh, url)
                finally:
                    context.close()
                toolbar_icons(page)
                two_state_boards(page)
                pentomino_desktop(page)
                page.set_viewport_size({"width": 390, "height": 850})
                cancellation(page)
                lock_and_notepad(page)
                pinned_notes_and_simulation(page)
                meta_logic_games(page)
                long_word_games(page)
                rotate_rings_and_old_checkpoint(page)
                planning_games(page)
                smoke(page)
                choose(page, "schachraetsel")
                game_ready(page, "schachraetsel")
                layouts(page, args.output)
            except Exception:
                page.screenshot(path=str(args.output / "failure.png"), animations="disabled")
                raise
            finally:
                browser.close()


if __name__ == "__main__":
    main()
