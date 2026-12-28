import { mergeSizeStatistics } from "./puzzle-ids.js?v=a0908d58";
import { locale, pick } from "./language.js?v=9d0e004b";

const storageKey = "simons-raetselatelier.statistics.v1";
const idleLimit = 120_000;
const game = document.getElementById("game-page");
const dialog = document.getElementById("statistics-dialog");
let cached = { plays: {}, solved: {}, milliseconds: 0 };
let attempt = null;
let pending = 0;
let lastCheck = performance.now();
let lastAction = lastCheck;
let counting = false;

function readStatistics() {
    try {
        const saved = JSON.parse(localStorage.getItem(storageKey));
        if (saved?.plays && saved?.solved && Number.isFinite(saved.milliseconds)) {
            mergeSizeStatistics(saved);
            cached = saved;
        }
    } catch { /* Play remains available when storage is disabled. */ }
    return cached;
}

function saveStatistics(change) {
    const data = readStatistics();
    change(data);
    try { localStorage.setItem(storageKey, JSON.stringify(data)); } catch { /* Keep this tab's progress. */ }
}

/** Puzzle types that were started and solved at least once. */
export function typeProgress() {
    const { plays, solved } = readStatistics();
    return {
        played: new Set(Object.keys(plays).filter((id) => plays[id] > 0)),
        solved: new Set(Object.values(solved).map(({ id }) => id)),
    };
}

/** How often each type was played, up to 5. A solved puzzle counts fully, an unfinished one half. */
export function playWeights() {
    const { plays, solved } = readStatistics();
    const finished = {};
    for (const { id } of Object.values(solved)) finished[id] = (finished[id] || 0) + 1;
    return new Map(Object.entries(plays).filter(([, count]) => count > 0).map(([id, count]) => {
        const done = Math.min(count, finished[id] || 0);
        return [id, Math.min(5, done + (count - done) / 2)];
    }));
}

export function updatePlayClock({ action = false, save = false } = {}) {
    const now = performance.now();
    if (counting) {
        const elapsed = Math.max(0, Math.min(now, lastAction + idleLimit) - lastCheck);
        pending += elapsed;
        if (attempt) attempt.played += elapsed;
    }
    if (action) lastAction = now;
    lastCheck = now;
    counting = Boolean(attempt && !attempt.completed) && !game.hidden && !document.hidden &&
        !document.querySelector("dialog[open], .tk-role-settings:not([hidden])");
    if (save && pending >= 1) {
        saveStatistics((data) => { data.milliseconds += pending; });
        pending = 0;
    }
}

export function startPuzzleStatistics(id, key, checkpoint) {
    updatePlayClock({ save: true });
    attempt = { id, key, assisted: Boolean(checkpoint?.assisted), played: checkpoint?.played || 0 };
    if (!checkpoint) saveStatistics(({ plays }) => { plays[id] = (plays[id] || 0) + 1; });
}

export function currentPlayProgress() {
    updatePlayClock();
    return attempt && { played: Math.round(attempt.played), assisted: attempt.assisted };
}

export function useAssistance(key) {
    if (attempt?.key === key) attempt.assisted = true;
}

export function recordPuzzleSolved(key) {
    if (attempt?.key !== key || attempt.completed) return;
    attempt.completed = true;
    updatePlayClock({ save: true });
    saveStatistics(({ solved }) => {
        if (!Object.hasOwn(solved, key)) solved[key] = { id: attempt.id, assisted: attempt.assisted };
    });
}

function formatTime(milliseconds, formatter) {
    const seconds = Math.floor(milliseconds / 1000);
    if (seconds < 60) return formatter.format(seconds) + " s";
    const minutes = Math.floor(seconds/60);
    return minutes < 60 ? formatter.format(minutes) + " min" :
        `${formatter.format(Math.floor(minutes/60))} h ${minutes%60} min`;
}

export function renderStatistics(puzzles) {
    updatePlayClock({ save: true });
    const data = readStatistics();
    const ids = new Map(puzzles.map((puzzle) => [puzzle.id, puzzle]));
    const solved = Object.values(data.solved).filter(({ id }) => ids.has(id));
    const plays = Object.entries(data.plays).filter(([id, count]) => ids.has(id) && count > 0);
    plays.sort(([a, first], [b, second]) => second-first || pick(ids.get(a).title).localeCompare(pick(ids.get(b).title), locale()));
    const number = new Intl.NumberFormat(locale());
    const integer = number.format;
    const percent = new Intl.NumberFormat(locale(), { style: "percent", maximumFractionDigits: 0 });
    const values = {
        solved: integer(solved.length),
        types: `${integer(new Set(solved.map(({ id }) => id)).size)} / ${integer(puzzles.length)}`,
        tried: `${integer(plays.length)} / ${integer(puzzles.length)}`,
        unaided: solved.length ? percent.format(solved.filter(({ assisted }) => !assisted).length / solved.length) : "—",
        time: formatTime(data.milliseconds, number),
    };
    for (const [id, value] of Object.entries(values)) document.getElementById("stats-" + id).textContent = value;
    const items = plays.slice(0, 5).map(([id, count]) => {
        const item = document.createElement("li");
        const label = document.createElement("div");
        const title = document.createElement("strong");
        title.textContent = pick(ids.get(id).title);
        const value = document.createElement("span");
        value.textContent = integer(count);
        label.append(title, value);
        const bar = document.createElement("div");
        bar.className = "stats-bar";
        bar.setAttribute("aria-hidden", "true");
        bar.style.setProperty("--played", `${100*count/plays[0][1]}%`);
        item.append(label, bar);
        return item;
    });
    document.getElementById("stats-ranking").replaceChildren(...items);
    document.getElementById("stats-empty").hidden = items.length > 0;
}

document.getElementById("statistics-close").addEventListener("click", () => dialog.close());
dialog.addEventListener("close", () => updatePlayClock({ action: true }));
document.addEventListener("visibilitychange", () => updatePlayClock({ save: true, action: !document.hidden }));
window.addEventListener("pagehide", () => updatePlayClock({ save: true }));
for (const name of ["pointerdown", "keydown"]) {
    document.addEventListener(name, () => updatePlayClock({ action: true }), { passive: true });
}
setInterval(() => updatePlayClock({ save: true }), 10_000);
