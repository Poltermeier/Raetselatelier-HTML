"""Generate machine-readable quality reports, with a hard timeout per seed."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import os
from multiprocessing import get_context
from pathlib import Path
from random import Random
import statistics
import signal
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from raetselkalender.catalog import CATALOG, generate, puzzle_levels
from raetselkalender.chess_engine import CHESS_GENERATION_BUDGET, CHESS_SEARCH_BUDGET
from raetselkalender.freecell import free_move, initial_state
from raetselkalender.klondike import deal, klondike_move, won
from raetselkalender.hearts import HeartsMatch
from raetselkalender.mahjong import blockers, mahjong_move
from raetselkalender.new_puzzles import rotate_block
from raetselkalender.paired_maze import MAZE_TITLES, generate_maze
from raetselkalender.placement_puzzles import valid_chess_placement


FAST = {"wettlogik", "regelmutation", "widerspruchsmechanik", "unzuverlaessiger-solver", "zahlenfolge", "zahlenlabyrinth", "gemeinsamer-teiler", "fehlende-zahl",
        "farbenkarte", "rekonstruktion", "musterwiedererkennung", "schlaengelwort", "suchsel", "woerter-im-wort", "wortgeflecht"}
MEDIUM = {"mini-sudoku", "distance", "twiddle", "rotate-rings", "friedman-zahlen", "schaltmatrix", "gruppen", "gleisbau"}
# These interactive games don't use a catalog generator. Browser smoke tests
# start every one of them through the catalog, with their actual UI settings.
GENERATORS = {p.id: puzzle_levels(p.id) for p in CATALOG if p.generator}
GENERATORS.update(dict.fromkeys(MAZE_TITLES, ("mittel", "schwer")))


def inventory():
    return [line.split("|", 1)[0] for line in (ROOT / "browser/catalog-source.txt").read_text(
        encoding="utf-8").splitlines() if line and not line.startswith("#")]


def generator_version():
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    digest = hashlib.sha256()
    for path in sorted((ROOT / "raetselkalender").rglob("*")):
        if path.suffix in {".py", ".json", ".png"}:
            digest.update(path.relative_to(ROOT).as_posix().encode() + b"\0" + path.read_bytes())
    return {"commit": revision, "source_sha256": digest.hexdigest()}


def validate(puzzle):
    kind = puzzle.type_id
    v = puzzle.view
    if kind in MAZE_TITLES:
        maze = v["maze"]
        state = maze.start
        for move in puzzle.solution.values():
            trace = maze.trace(state, move)
            if not trace or maze.result(state):
                return False
            state = trace[-1]
        return maze.result(state) == "won"
    if kind == "twiddle":
        board = v["initial"]
        for move in puzzle.solution.values():
            board = rotate_block(board, v["size"], v["block"], move)
        return board == v["target"]
    if kind == "friedman-zahlen":
        return puzzle.check_expression(puzzle.result)[0] == "correct"
    if kind == "schachaufstellung":
        return valid_chess_placement(v["size"], v["clues"], puzzle.solution)
    if kind == "freecell":
        state = initial_state(v["columns"])
        for move in puzzle.solution.values():
            state = free_move(state, move)
            if state is None:
                return False
        return sum(state.foundations) == 52
    if kind == "klondike":
        state = deal(v["deck"])
        for move in puzzle.solution.values():
            state = klondike_move(state, move, v["draw"])
            if state is None:
                return False
        return won(state)
    if kind == "mahjong":
        geometry = blockers(v["tiles"])
        mask = (1 << len(v["tiles"])) - 1
        for pair in puzzle.solution.values():
            mask = mahjong_move(mask, pair, v["faces"], geometry)
            if mask is None:
                return False
        return mask == 0
    if kind == "buchstabenwerkstatt":
        return puzzle.is_solved(puzzle.answer_words) and not any(map(puzzle.word_error, puzzle.answer_words))
    if kind == "hearts":
        match = HeartsMatch(puzzle.seed, puzzle.difficulty)
        if match.stage == "pass":
            match.exchange([hand[:3] for hand in match.hands])
        for _ in range(52):
            match.play(min(match.observation(match.turn).legal()))
        return match.stage == "between" and len({card for _, card in match.history}) == 52
    return puzzle.check(puzzle.solution)[0] == "correct"


def work(channel):
    if os.name == "posix":
        os.setsid()
    while True:
        kind, level, seed = channel.recv()
        started = time.monotonic()
        generator = generate_maze if kind in MAZE_TITLES else generate
        try:
            puzzle = generator(kind, seed, level, on_attempt=lambda n, candidate: channel.send(("attempt", (n, candidate))))
            generation_seconds = time.monotonic() - started
            if not validate(puzzle):
                raise ValueError("Die gespeicherte Lösung hat die Prüfung nicht bestanden.")
            row = {"status": "ok", "attempts": puzzle.analysis["generation_attempts"],
                   "candidate_seed": puzzle.analysis.get("generation_seed", seed),
                   "seconds": round(generation_seconds, 6)}
            for key in ("difficulty_metrics", "difficulty_metrics_status"):
                if key in puzzle.analysis:
                    row[key] = puzzle.analysis[key]
        except Exception as error:
            row = {"status": "error", "cause": f"{type(error).__name__}: {error}",
                   "traceback": traceback.format_exc(), "seconds": round(time.monotonic() - started, 6)}
        channel.send(("result", row))


class Runner:
    def __init__(self, timeout):
        self.timeout = timeout
        self.process = None

    def close(self):
        if self.process is not None:
            self.channel.close()
            if os.name == "posix":
                try:
                    os.killpg(self.process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    self.process.terminate()
            else:
                self.process.terminate()
            self.process.join(1)
            if self.process.is_alive():
                self.process.kill()
                self.process.join()
            self.process.close()
            self.process = None

    def run(self, kind, level, seed):
        timeout = self.timeout
        if timeout is None:
            timeout = CHESS_GENERATION_BUDGET + CHESS_SEARCH_BUDGET + 5 if kind == "schachraetsel" else 20
        if self.process is None:
            ctx = get_context("spawn")
            self.channel, child = ctx.Pipe()
            self.process = ctx.Process(target=work, args=(child,), daemon=True)
            self.process.start()
            child.close()
        started = time.monotonic()
        row = dict(type=kind, difficulty=level, seed=seed, attempts=0, candidate_seed=None)
        try:
            self.channel.send((kind, level, seed))
            while self.channel.poll(max(0, timeout - (time.monotonic() - started))):
                label, data = self.channel.recv()
                if label == "attempt":
                    row["attempts"], row["candidate_seed"] = data
                else:
                    return row | data
                if time.monotonic() - started >= timeout:
                    break
            failure = {"status": "timeout", "cause": f"Zeitlimit von {timeout:g} s pro Seed erreicht"}
        except (BrokenPipeError, EOFError, OSError) as error:
            failure = {"status": "error", "cause": f"Generatorprozess beendet: {type(error).__name__}"}
        self.close()
        return row | failure | {"seconds": round(time.monotonic() - started, 6)}


def seeds(profile, kind, level, count):
    if profile == "benchmark":
        return [42] * (count or 3)
    limit = count or (2 if profile == "commit" else 1000 if kind in FAST else 300 if kind in MEDIUM else 100)
    rng = Random(f"qa:{kind}:{level}")
    return [42, *rng.sample(range(43, 2**48), limit-1)]


def run(args):
    ids = inventory()
    tasks = [(kind, level) for kind in ids if kind in GENERATORS and (not args.type or kind in args.type)
             and kind not in (args.skip or ())
             for level in GENERATORS[kind] if not args.level or level == args.level]
    missing = {p.id: p.unavailable_reason for p in CATALOG if not p.available}
    runner = Runner(args.timeout)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    metadata = dict(version=generator_version(), profile=args.profile, created=datetime.now(timezone.utc).isoformat(),
                    inventory=ids, browser_only=[i for i in ids if i not in GENERATORS],
                    shard=args.shard, shards=args.shards)
    failures = 0
    try:
        # Keep each row on disk so a cancelled shard still has useful diagnostics.
        with args.output.open("w", encoding="utf-8") as output:
            print(json.dumps(metadata, ensure_ascii=False), file=output, flush=True)
            for kind, level in tasks[args.shard::args.shards]:
                if kind in missing:
                    rows = [dict(type=kind, difficulty=level, status="unavailable", cause=missing[kind],
                                 attempts=0, seed=None, seconds=0)]
                else:
                    rows = (runner.run(kind, level, seed) for seed in seeds(args.profile, kind, level, args.samples))
                for row in rows:
                    print(json.dumps(row, ensure_ascii=False), file=output, flush=True)
                    if row["status"] != "ok":
                        failures += 1
                        message = f'{kind} / {level} / {row["seed"]}: {row["cause"]}'
                        print(message, file=sys.stderr)
                        if os.environ.get("GITHUB_ACTIONS") == "true" and failures <= 20:
                            escaped = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
                            print(f"::error title=Rätselqualität::{escaped}", flush=True)
    finally:
        runner.close()
    return int(bool(failures))


def read_reports(directory):
    reports = []
    for path in sorted(directory.rglob("*.jsonl")):
        with path.open(encoding="utf-8") as stream:
            meta = json.loads(next(stream))
            reports.append((meta, [json.loads(line) for line in stream]))
    return reports


def summarize(args):
    reports = read_reports(args.input)
    if not reports:
        raise SystemExit("Keine Qualitätsberichte gefunden.")
    meta = reports[0][0]
    groups = defaultdict(list)
    for _, rows in reports:
        for row in rows:
            groups[row["type"], row["difficulty"]].append(row)
    baseline = defaultdict(list)
    if args.baseline and args.baseline.is_dir():
        for _, rows in read_reports(args.baseline):
            for row in rows:
                if row["status"] == "ok":
                    baseline[row["type"], row["difficulty"]].append(row["seconds"])
    version = meta["version"]
    lines = ["# Qualität des Rätselkatalogs", "",
             f'Generatorversion `{version["commit"]}` · Quellcode SHA-256 `{version["source_sha256"]}`',
             f'Shard-Berichte vorhanden · {sum(other["shards"] == meta["shards"] for other, _ in reports)}/{meta["shards"]}', "",
             "| Rätseltyp | Stufe | OK | Fehler | Timeout | Nicht verfügbar | Median (s) | Max. Versuche |",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    failures = []
    regressions = []
    for key, rows in groups.items():
        kind, level = key
        counts = Counter(row["status"] for row in rows)
        times = [r["seconds"] for r in rows if r["status"] == "ok"]
        median = statistics.median(times) if times else None
        cell = f"{median:.3f}" if median is not None else "–"
        lines.append(f"| {kind} | {level} | {counts['ok']} | {counts['error']} | {counts['timeout']} | "
                     f"{counts['unavailable']} | {cell} | {max(r['attempts'] for r in rows)} |")
        for r in rows:
            if r["status"] != "ok":
                cause = " ".join(r["cause"].splitlines())
                failures.append(f'- **{kind} / {level}** · Seed `{r["seed"]}` · Kandidat `{r.get("candidate_seed")}` '
                                f'· Versuche {r["attempts"]} · {cause}')
        if median is not None and baseline[key]:
            before = statistics.median(baseline[key])
            if median > before * 1.30 and median - before > .10:
                regressions.append(f"- {kind} / {level} · {before:.3f} s → {median:.3f} s")
    lines += ["", "## Browser-Stichproben für Spiele", "", ", ".join(meta["browser_only"]),
              "", "## Auffälligkeiten", "", *(failures[:100] or ["Keine in den vorliegenden Berichten."])]
    if len(failures) > 100:
        lines.append(f"Weitere {len(failures)-100} Auffälligkeiten stehen im JSONL-Artefakt.")
    if baseline:
        lines += ["", "## Benchmark-Abweichungen", "", *(regressions or ["Keine über 30 % und 0,10 s."])]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines)+"\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    measure = sub.add_parser("run")
    measure.add_argument("--profile", choices=("commit", "nightly", "benchmark"), required=True)
    measure.add_argument("--type", action="append", choices=GENERATORS)
    measure.add_argument("--skip", action="append", choices=GENERATORS)
    measure.add_argument("--level", choices=("leicht", "mittel", "schwer", "experte", "profi"))
    measure.add_argument("--samples", type=int)
    measure.add_argument("--shard", type=int, default=0)
    measure.add_argument("--shards", type=int, default=1)
    measure.add_argument("--timeout", type=float, help="Override the hard per-seed timeout in seconds.")
    measure.add_argument("--output", type=Path, required=True)
    report = sub.add_parser("summary")
    report.add_argument("--input", type=Path, required=True)
    report.add_argument("--output", type=Path, required=True)
    report.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    if args.command == "summary":
        summarize(args)
        return 0
    if (not 0 <= args.shard < args.shards or args.samples is not None and args.samples < 1
            or args.timeout is not None and args.timeout <= 0):
        measure.error("Ungültige Stichprobengröße, Shard-Nummer oder Zeitgrenze.")
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
