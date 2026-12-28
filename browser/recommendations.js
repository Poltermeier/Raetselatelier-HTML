// Suggests puzzle types from three voluntary answers and from what was played so far.
// The answers only sort the suggestions. The catalog always shows every type.
export const questions = {
    interests: {
        logic: ["Logik", "Logic"],
        numbers: ["Zahlen", "Numbers"],
        words: ["Wörter", "Words"],
        visual: ["Visuelle Rätsel", "Visual puzzles"],
        memory: ["Gedächtnis", "Memory"],
        any: ["Querbeet", "A bit of everything"],
    },
    time: {
        short: ["2–5 Minuten", "2–5 minutes"],
        medium: ["5–15 Minuten", "5–15 minutes"],
        long: ["Längere Denkspiele", "Longer games"],
    },
    level: {
        relaxed: ["Entspannt", "Relaxed"],
        challenging: ["Herausfordernd", "Challenging"],
        demanding: ["Richtig anspruchsvoll", "Really demanding"],
    },
};
/** Level that a puzzle offers first after each answer. */
export const startLevels = { relaxed: "leicht", challenging: "mittel", demanding: "schwer" };

const interests = Object.keys(questions.interests).filter((id) => id !== "any");
const ranges = { short: [2, 5], medium: [5, 15], long: [20, 45] };
const regular = 8;
const smallest = 8;
const discoveries = 2;
// After this many points from play, the history counts as much as the answers.
const fullHistory = 30;

/** Keep only known answers, so that old or damaged settings cannot break the page. */
export function readProfile(value) {
    if (!value || typeof value !== "object") return null;
    const chosen = Array.isArray(value.interests) ? value.interests : [];
    return {
        interests: chosen.includes("any") ? ["any"] : interests.filter((id) => chosen.includes(id)),
        time: Object.hasOwn(questions.time, value.time) ? value.time : null,
        level: Object.hasOwn(questions.level, value.level) ? value.level : null,
        hidden: value.hidden === true,
    };
}

/** Number from 0 to 1 that depends only on the text. */
function chance(text) {
    let hash = 2166136261;
    for (const char of text) hash = Math.imul(hash ^ char.codePointAt(0), 16777619);
    hash = Math.imul(hash ^ hash >>> 15, 2246822507);
    return ((hash ^ hash >>> 13) >>> 0) / 2 ** 32;
}

/** Share of the usual duration that lies within the wanted time. */
function timeFit([min, max], time) {
    if (!time) return 0;
    const [from, to] = ranges[time];
    return Math.max(0, Math.min(max, to) - Math.max(min, from)) / (max - min);
}

function levelFit(demand, level) {
    if (!level) return 0;
    return 1 - Math.abs(demand - 1 - Object.keys(questions.level).indexOf(level)) / 2;
}

/**
 * About ten entries { puzzle, interest, discovery }. Two of them lie outside the chosen interests.
 * `weights` maps played types to 0–5, `favorites` holds types that are already at hand.
 * The same `round` gives the same suggestions.
 */
export function recommend(puzzles, profile, { weights = new Map(), favorites = new Set(), round = 0 } = {}) {
    const chosen = profile.interests.filter((id) => id !== "any");
    // All interests together, or none, mean that nothing lies outside.
    const stated = chosen.length && chosen.length < interests.length ? chosen : interests;
    const history = Object.fromEntries(interests.map((id) => [id, 0]));
    let points = 0;
    for (const puzzle of puzzles) {
        const weight = (weights.get(puzzle.id) || 0) + (favorites.has(puzzle.id) ? 3 : 0);
        points += weight;
        for (const id of puzzle.interests) history[id] += weight / puzzle.interests.length;
    }
    const trust = Math.min(1, points / fullHistory) / 2;
    const share = Object.fromEntries(interests.map((id) => [id,
        (1 - trust) * (stated.includes(id) ? 1 / stated.length : 0) + (points ? trust * history[id] / points : 0)]));

    const open = new Set(puzzles.filter((puzzle) => !favorites.has(puzzle.id)));
    const picked = [];
    const isSudoku = (puzzle) => puzzle.id.includes("sudoku");
    const score = (puzzle, interest) => 2 * timeFit(puzzle.minutes, profile.time) + 2 * levelFit(puzzle.demand, profile.level)
        + (puzzle.interests[0] === interest ? .4 : 0) - .12 * (weights.get(puzzle.id) || 0) + .8 * chance(`${round} ${puzzle.id}`)
        // A mix of different boards.
        - .3 * picked.filter((entry) => entry.puzzle.tags[0] === puzzle.tags[0]).length
        - (isSudoku(puzzle) ? picked.filter((entry) => isSudoku(entry.puzzle)).length : 0);
    const take = (interest, fits, discovery = false) => {
        let best = null, value = -Infinity;
        for (const puzzle of open) {
            if (!fits(puzzle)) continue;
            const result = score(puzzle, interest);
            if (result > value) [best, value] = [puzzle, result];
        }
        if (!best) return false;
        open.delete(best);
        picked.push({ puzzle: best, interest, discovery });
        return true;
    };

    // Each interest gets as many places as its share of the answers and of the history.
    const places = Object.fromEntries(interests.map((id) => [id, 0]));
    const available = new Set(interests.filter((id) => share[id] > 0));
    const everything = stated === interests;
    while (picked.length < regular + (everything ? discoveries : 0) && available.size) {
        const next = [...available].reduce((a, b) => share[b] / (places[b] + 1) > share[a] / (places[a] + 1) ? b : a);
        if (take(next, (puzzle) => puzzle.interests.includes(next))) places[next]++;
        else available.delete(next);
    }
    if (everything) return picked;

    const outside = interests.filter((id) => !stated.includes(id));
    const strange = (puzzle) => !puzzle.interests.some((id) => stated.includes(id));
    const offers = [];
    const wanted = Math.max(discoveries, smallest - picked.length);
    // Start with interests that were played least, and take a different one each time.
    outside.sort((a, b) => history[a] - history[b] || chance(`${round} ${a}`) - chance(`${round} ${b}`));
    for (let step = 0; offers.length < wanted && step < wanted + outside.length; step++) {
        const interest = outside[step % outside.length];
        if (take(interest, (puzzle) => strange(puzzle) && puzzle.interests[0] === interest, true)) offers.push(picked.pop());
    }
    // Spread them, so that one shows up early in a sideways list.
    offers.forEach((offer, index) => picked.splice(Math.min(picked.length, 2 + 4 * index), 0, offer));
    return picked;
}
