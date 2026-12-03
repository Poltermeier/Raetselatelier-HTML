"use strict";

const timers = new Map();
let python;
let dispatch;
let preferences = "{}";
let reducedMotion = false;
let booted = false;

globalThis.atelierEmit = (json) => postMessage({ type: "operations", json });
globalThis.atelierTimer = (id, delay) => {
    timers.set(id, setTimeout(() => {
        timers.delete(id);
        deliver({ kind: "timer", id });
    }, delay));
};
globalThis.atelierCancelTimer = (id) => {
    clearTimeout(timers.get(id));
    timers.delete(id);
};
globalThis.atelierPreferences = () => preferences;
globalThis.atelierReducedMotion = () => reducedMotion;
globalThis.atelierSave = (json) => {
    preferences = json;
    postMessage({ type: "preferences", json });
    return true;
};
globalThis.atelierSound = (volume, frequency, duration) => postMessage({ type: "sound", volume, frequency, duration });

function deliver(event) {
    try {
        dispatch(JSON.stringify(event));
    } catch (error) {
        console.error(error);
        postMessage({ type: "runtime-error", message: String(error) });
    }
}

class Stockfish {
    constructor() {
        this.name = "Stockfish 19 Lite";
        this.worker = new Worker("../runtime/stockfish/stockfish-19-lite-single.js");
        this.pending = null;
        this.rows = new Map();
        this.worker.onmessage = ({ data }) => this.receive(String(data));
        this.worker.onerror = (event) => {
            event.preventDefault();
            this.pending?.reject(new Error(event.message || "Stockfish konnte nicht gestartet werden."));
        };
        this.ready = this.waitFor("uciok", ["uci"]).then(() => this.waitFor("readyok", [
            "setoption name Hash value 32", "setoption name MultiPV value 2", "isready"
        ]));
    }

    waitFor(prefix, commands) {
        return new Promise((resolve, reject) => {
            const timeout = setTimeout(() => {
                this.pending = null;
                reject(new Error("Stockfish hat das Zeitlimit überschritten."));
            }, 20000);
            this.pending = {
                prefix,
                resolve: (line) => {
                    clearTimeout(timeout);
                    this.pending = null;
                    resolve(line);
                },
                reject: (error) => {
                    clearTimeout(timeout);
                    this.pending = null;
                    reject(error);
                }
            };
            for (const command of commands) this.worker.postMessage(command);
        });
    }

    receive(line) {
        if (line.startsWith("info depth ")) {
            const depth = Number(line.match(/\bdepth (\d+)/)?.[1]);
            const rank = Number(line.match(/\bmultipv (\d+)/)?.[1]);
            const score = line.match(/\bscore (cp|mate) (-?\d+)/);
            const moves = line.match(/\bpv (.+)$/)?.[1]?.trim().split(/\s+/);
            if (depth && rank && score && moves?.length && !/\b(?:lowerbound|upperbound)\b/.test(line)) {
                if (!this.rows.has(depth)) this.rows.set(depth, new Map());
                this.rows.get(depth).set(rank, { score: { [score[1]]: Number(score[2]) }, moves });
            }
        }
        if (this.pending && line.startsWith(this.pending.prefix)) this.pending.resolve(line);
    }

    async analyze(fen, nodes) {
        this.rows.clear();
        await this.waitFor("bestmove", [
            "setoption name Clear Hash", "position fen " + fen, "go nodes " + nodes
        ]);
        const depth = Math.max(0, ...[...this.rows].filter(([, pair]) => pair.has(1) && pair.has(2)).map(([depth]) => depth));
        if (!depth) return "";
        const best = this.rows.get(depth).get(1);
        const runner = this.rows.get(depth).get(2);
        return JSON.stringify({
            nodes_limit: nodes,
            depth,
            best_move: best.moves[0],
            runner_up_move: runner.moves[0],
            best: best.score,
            runner_up: runner.score,
            pv: best.moves.slice(0, 12),
            runner_pv: runner.moves.slice(0, 8)
        });
    }

    async play(position, elo, milliseconds) {
        const line = await this.waitFor("bestmove", [
            "setoption name MultiPV value 1", "setoption name UCI_LimitStrength value true",
            "setoption name UCI_Elo value " + elo, "position " + position, "go movetime " + milliseconds
        ]);
        return line.split(/\s+/)[1];
    }

    async evaluate(position, nodes, played) {
        this.rows.clear();
        await this.waitFor("bestmove", [
            "setoption name MultiPV value 1", "setoption name UCI_LimitStrength value false",
            "setoption name Clear Hash", "position " + position,
            "go nodes " + nodes + (played ? " searchmoves " + played : "")
        ]);
        const depth = Math.max(0, ...[...this.rows].filter(([, pair]) => pair.has(1)).map(([depth]) => depth));
        if (!depth) throw new Error("Stockfish hat keine Bewertung geliefert.");
        const row = this.rows.get(depth).get(1);
        return JSON.stringify({ score: row.score, moves: row.moves.slice(0, 6) });
    }

    close() {
        this.pending?.reject(new Error("Stockfish wurde beendet."));
        this.worker.terminate();
    }
}
globalThis.atelierChess = () => new Stockfish();

const generatorURL = self.location.href;
let generator, pendingGeneration, generatorRuntime;

function finishGeneration(result, terminate = false) {
    if (!pendingGeneration) return;
    if (terminate) {
        generator?.terminate();
        generator = null;
    }
    const { resolve, timer } = pendingGeneration;
    pendingGeneration = null;
    clearTimeout(timer);
    resolve(JSON.stringify(result));
}

globalThis.atelierGenerate = (request) => new Promise((resolve) => {
    if (pendingGeneration) {
        resolve(JSON.stringify({ error: "Eine Generierung läuft bereits." }));
        return;
    }
    pendingGeneration = {
        resolve,
        timer: setTimeout(() => finishGeneration({ error: "Die Generierung wurde nach 20 Sekunden abgebrochen." }, true), 20000)
    };
    try {
        if (!generator) {
            const worker = new Worker(generatorURL);
            generator = worker;
            worker.onmessage = ({ data }) => {
                if (generator === worker) finishGeneration(data);
            };
            worker.onerror = () => {
                if (generator === worker) finishGeneration({ error: "Der Generator konnte nicht geladen werden." }, true);
            };
        }
        generator.postMessage({ kind: "generate", request });
    } catch (error) {
        finishGeneration({ error: String(error) }, true);
    }
});

async function loadRuntime() {
    importScripts("../runtime/pyodide/pyodide.js");
    python = await loadPyodide({ indexURL: "../runtime/pyodide/" });
    const archive = await fetch("../runtime/atelier.zip" + self.location.search);
    if (!archive.ok) throw new Error("Der Rätselkatalog konnte nicht geladen werden.");
    python.unpackArchive(await archive.arrayBuffer(), "zip", { extractDir: "/atelier" });
    python.runPython('import sys; sys.path.insert(0, "/atelier")');
}

async function generatePuzzle(request) {
    try {
        generatorRuntime ??= loadRuntime().then(() => python.runPython(
            "from app import generate_payload; generate_payload"));
        const generate = await generatorRuntime;
        postMessage(JSON.parse(await generate(request)));
    } catch (error) {
        generatorRuntime = null;
        postMessage({ error: String(error) });
    }
}

async function start() {
    await loadRuntime();
    await python.runPythonAsync(`
from app import start
from tkinter import wire_dispatch
app = start()
`);
    dispatch = python.globals.get("wire_dispatch");
    booted = true;
    postMessage({ type: "ready" });
}

onmessage = ({ data }) => {
    if (data.kind === "generate") {
        generatePuzzle(data.request);
    } else if (data.kind === "cancel-generation") {
        finishGeneration({ cancelled: true }, true);
    } else if (data.kind === "start") {
        preferences = data.preferences;
        reducedMotion = Boolean(data.reducedMotion);
        start().catch((error) => {
            console.error(error);
            postMessage({ type: "startup-error", message: String(error) });
        });
    } else if (booted) {
        deliver(data);
    }
};
