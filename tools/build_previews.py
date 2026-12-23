"""Capture representative playable boards. Requires Playwright, Chromium and Pillow."""

from argparse import ArgumentParser
import asyncio
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from threading import Thread

from PIL import Image, ImageChops
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT))
from preview_diagrams import DIAGRAMS, PAPER, SEED, render_diagram

SOLVED = {"gleisbau", "laserlabor", "nonogramm", "bild-nonogramm", "breite-plus-hoehe"}
# Remove controls outside the board from these captures. Fractions apply after
# trimming the empty border at the fixed capture viewport.
CROP = {
    "spiegellabyrinth": (0, .38, 1, 1),
    "minotaurus-labyrinth": (0, .34, 1, 1),
    "nonogramm": (0, 0, 1, .9),
    "streichholzraetsel": (0, .42, 1, 1),
    "sets": (0, .09, 1, .92),
    "klondike": (0, .1, 1, 1),
    "twiddle": (0, 0, 1, .76),
    "rotate-rings": (0, 0, 1, .84),
}
LARGE_BOARD = """
#game-page { max-width: 1250px; }
#atelier .tk-role-board { height: 920px !important; border: 0 !important; }
#atelier .tk-role-board :focus { outline: none !important; }
"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def artwork(buffer, type_id, destination):
    board = Image.open(BytesIO(buffer)).convert("RGB")
    difference = ImageChops.difference(board, Image.new("RGB", board.size, PAPER))
    bounds = difference.convert("L").point(lambda value: 255 if value > 16 else 0).getbbox()
    if not bounds:
        raise ValueError("The canvas is empty")
    board = board.crop(bounds)
    if min(board.size) < 53:
        raise ValueError(f"Only {board.size} board pixels were drawn")
    if type_id in CROP:
        left, top, right, bottom = CROP[type_id]
        width, height = board.size
        board = board.crop((round(left*width), round(top*height), round(right*width), round(bottom*height)))
    save(board, destination)


def save(board, destination):
    board.thumbnail((710, 480), Image.Resampling.LANCZOS)
    board.save(destination, "WEBP", quality=89, method=5)


async def capture(page, type_id, output, language):
    suffix = ".en" if language == "en" else ""
    destination = output / f"{type_id}{suffix}.webp"
    if type_id in DIAGRAMS:
        if language == "de":
            save(render_diagram(type_id), destination)
        return
    if await page.locator("#game-page").is_visible():
        await page.locator("#back-to-catalog").click()
    await page.locator(f'.puzzle-card[data-puzzle="{type_id}"]').evaluate("(card) => card.click()")
    await page.locator("#setup-start button").wait_for(state="visible", timeout=25000)
    if not await page.locator("#setup-advanced").is_hidden():
        await page.locator("#setup-advanced summary").click()
        await page.locator("#setup-seed input").fill(str(SEED))
    await page.locator("#setup-start button").click()
    await page.locator(f'#game-page[data-puzzle="{type_id}"]').wait_for(state="visible", timeout=32000)
    board = page.locator(".tk-role-board")
    await board.locator(".tk-canvas-content[style]").wait_for(timeout=7000)
    if type_id in ("affentest", "memory", "was-fehlt"):
        await board.locator("button").first.click()
    if type_id in SOLVED:
        await page.locator("#game-help").evaluate("(panel) => { panel.parentElement.open = true; }")
        await page.locator(".tk-role-game-solution button").click()
    if type_id == "wortspur":
        entry = board.locator(".tk-role-word-trail-entry input")
        for guess in ("STERN", "RATEN"):
            await entry.fill(guess)
            await entry.press("Enter")
    if type_id == "vier-gewinnt":
        await board.focus()
        await board.press("ArrowDown")
        status = "Your turn." if language == "en" else "Du bist am Zug."
        await page.wait_for_function(
            "(text) => document.querySelector('.tk-role-status').textContent === text", arg=status,
        )
    await page.evaluate("document.activeElement?.blur()")
    await page.wait_for_timeout(225 if type_id != "schachraetsel" else 600)
    buffer = await board.screenshot(animations="disabled", timeout=15000)
    artwork(buffer, type_id, destination)
    if language == "en":
        german = output / f"{type_id}.webp"
        if german.is_file() and german.read_bytes() == destination.read_bytes():
            destination.unlink()


async def build(url, output, requested, executable, language):
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(executable_path=executable)
        probe = await browser.new_page()
        await probe.goto(url)
        ids = await probe.locator(".puzzle-card").evaluate_all("(cards) => cards.map((card) => card.dataset.puzzle)")
        await probe.close()
        if requested:
            unknown = set(requested) - set(ids)
            if unknown:
                raise ValueError(f"Unknown puzzles: {sorted(unknown)}")
            ids = requested
        queue = asyncio.Queue()
        for type_id in ids:
            queue.put_nowait(type_id)
        failures = []

        async def run():
            page = await browser.new_page(viewport={"width": 1260, "height": 1250}, device_scale_factor=1, reduced_motion="reduce")
            await page.goto(url)
            if language == "en":
                await page.locator("#language-toggle").click()
            await page.add_style_tag(content=LARGE_BOARD)
            while not queue.empty():
                type_id = queue.get_nowait()
                try:
                    await capture(page, type_id, output, language)
                    print(type_id, flush=True)
                except Exception as error:
                    failures.append(type_id)
                    print(f"{type_id}: {str(error).splitlines()[0]}", flush=True)
                    await page.reload()
                    await page.add_style_tag(content=LARGE_BOARD)
            await page.close()

        await asyncio.gather(*(run() for _ in range(min(4, len(ids)))))
        await browser.close()
        if failures:
            raise SystemExit(f"Could not capture: {', '.join(failures)}")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="*")
    parser.add_argument("--output", type=Path, default=ROOT / "browser" / "preview-assets")
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    parser.add_argument("--language", choices=("de", "en"), default="de")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=ROOT)) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        asyncio.run(build(f"http://127.0.0.1:{server.server_port}/", args.output, args.ids, args.chromium, args.language))
