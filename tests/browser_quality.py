"""Playwright smoke tests and layout regressions for the shipped browser runtime."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright
from tools.quality import GENERATORS, ROOT, inventory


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
    notes.click()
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
    notes.click()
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


def smoke(page):
    for kind in sorted(set(inventory()) - GENERATORS.keys()):
        choose(page, kind)
        game_ready(page, kind)
        expect(page.locator("#game-notepad")).to_be_enabled()
        if kind == "schach":
            page.locator("#game-notepad").click()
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
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            try:
                cancellation(page)
                lock_and_notepad(page)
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
