// Options stay null, so the generator uses its current version.
// The date alone selects type, level and seed, so everyone gets the same puzzle.
// Changing this list or its order changes past days. Append new types only together with a new start date.
const types = `sudoku gleisbau wortgeflecht slitherlink nonogramm shikaku binaersystem kakuro-sudoku numberlink wortspur
    aquarium killer-sudoku camping pontifex-hashikake suguru minesweeper kropki-sudoku suchsel hitori mini-sudoku
    country-road battleships denk-denk spiral-galaxien hidato tatami fillomino windrose formen-sudoku abknicker
    strassen ripple-effect kistenguck bienensudoku lichtstrahl katzensuche magisches-quadrat schachaufstellung crossie
    osternest-sudoku balkenwaage`.split(/\s+/);
export const firstDay = "2026-12-01";
const storageKey = "simons-raetselatelier.daily";

const dayNumber = (date) => Math.round(Date.parse(date + "T00:00:00Z") / 86_400_000);
export const dateOf = (number) => new Date(number * 86_400_000).toISOString().slice(0, 10);

export function today(now = new Date()) {
    const part = (value) => String(value).padStart(2, "0");
    return `${now.getFullYear()}-${part(now.getMonth() + 1)}-${part(now.getDate())}`;
}

export function dailyPuzzle(date) {
    const number = dayNumber(date);
    const weekday = new Date(number * 86_400_000).getUTCDay();
    return [types[number % types.length], weekday === 0 || weekday === 6 ? "schwer" : "mittel", date.replaceAll("-", ""), null];
}

export function isPlayable(date) {
    return date >= firstDay && date <= today();
}

let session = [];
export function solvedDays() {
    try {
        const saved = JSON.parse(localStorage.getItem(storageKey));
        if (Array.isArray(saved)) session = saved.filter((day) => /^\d{4}-\d\d-\d\d$/.test(day));
    } catch { /* Keep the days of this tab. */ }
    return new Set(session);
}

export function recordDay(date) {
    session = [...solvedDays().add(date)].sort();
    try { localStorage.setItem(storageKey, JSON.stringify(session)); } catch { /* Optional storage. */ }
}

/** Consecutive solved days up to today. An open puzzle today does not end the row. */
export function streak(days = solvedDays()) {
    let number = dayNumber(today());
    if (!days.has(dateOf(number))) number--;
    let count = 0;
    while (days.has(dateOf(number - count))) count++;
    return count;
}
