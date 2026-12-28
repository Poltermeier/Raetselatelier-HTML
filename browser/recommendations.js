// Suggests puzzle types from a few playful questions and from what was played so far.
// The answers only sort the suggestions. The catalog always shows every type.

/** What makes a type fun. `name` and `side` form the profile, `reason` stands on the cards. */
export const traits = {
    clues: { name: ["Spürnase", "Sleuth"], side: ["mit Spürsinn", "with a nose for clues"],
        reason: ["Spuren lesen", "Follow the clues"] },
    numbers: { name: ["Zahlengenie", "Number whiz"], side: ["mit Sinn für Ordnung", "with a sense of order"],
        reason: ["Ordnung schaffen", "Bring order"] },
    words: { name: ["Sprachtalent", "Wordsmith"], side: ["mit Wortwitz", "with a way with words"],
        reason: ["Mit Sprache spielen", "Play with words"] },
    visual: { name: ["Adlerauge", "Eagle eye"], side: ["mit scharfem Blick", "with a sharp eye"],
        reason: ["Genau hinsehen", "Look closely"] },
    paths: { name: ["Wegweiser", "Pathfinder"], side: ["mit Orientierungssinn", "with a sense of direction"],
        reason: ["Den Weg finden", "Find the way"] },
    tactics: { name: ["Schlauer Fuchs", "Sly fox"], side: ["mit Weitblick", "with foresight"],
        reason: ["Vorausdenken", "Think ahead"] },
    tinker: { name: ["Tüftelkopf", "Tinkerer"], side: ["mit Experimentierfreude", "with a taste for experiments"],
        reason: ["Herumtüfteln", "Tinker with it"] },
    memory: { name: ["Gedächtniswunder", "Memory ace"], side: ["mit Elefantengedächtnis", "with the memory of an elephant"],
        reason: ["Im Kopf behalten", "Keep it in mind"] },
};
const names = Object.keys(traits);

/** Scenes instead of categories. An answer counts towards traits, sets the time or sets the demand from 1 to 3. */
export const questions = [
    { id: "chest", text: ["Auf dem Dachboden steht eine verschlossene Truhe. Was machst du zuerst?",
        "You find a locked chest in the attic. What do you do first?"], answers: {
        note: { text: ["Den vergilbten Zettel daneben Wort für Wort lesen", "Read the faded note beside it, word by word"],
            traits: { words: 1, clues: .5 } },
        shake: { text: ["Drehen, drücken, rütteln, bis etwas klickt", "Turn it, press it, shake it until something clicks"],
            traits: { tinker: 1, visual: .4 } },
        dial: { text: ["Die Ziffern am Schloss auf ein System prüfen", "Look for a system in the digits on the lock"],
            traits: { numbers: 1, clues: .4 } },
        owner: { text: ["Überlegen, wer sie versteckt hat und warum", "Work out who hid it, and why"],
            traits: { clues: 1, tactics: .4 } },
    } },
    { id: "city", text: ["Fremde Stadt, Akku leer. Wie findest du zurück zum Hotel?",
        "A strange city and a dead phone. How do you get back to the hotel?"], answers: {
        corners: { text: ["Ich habe mir auf dem Hinweg jede Ecke gemerkt", "I memorized every corner on the way out"],
            traits: { memory: 1, visual: .5 } },
        napkin: { text: ["Ich zeichne mir die beste Route auf eine Serviette", "I sketch the best route on a napkin"],
            traits: { paths: 1, tactics: .4 } },
        wander: { text: ["Ich biege irgendwo ab und schaue, was passiert", "I turn a corner and see what happens"],
            traits: { tinker: 1, paths: .5 } },
        ask: { text: ["Ich frage drei Leute und vergleiche ihre Antworten", "I ask three people and compare their answers"],
            traits: { clues: 1, words: .4 } },
    } },
    { id: "evening", text: ["Welcher Moment am Spieleabend gehört dir?", "Which moment of game night is yours?"], answers: {
        plan: { text: ["Mein Plan von vor fünf Zügen geht auf", "The plan I made five moves ago works out"],
            traits: { tactics: 1, paths: .3 } },
        pattern: { text: ["Ich sehe, was alle anderen übersehen haben", "I spot what everyone else has missed"],
            traits: { visual: 1, clues: .3 } },
        tongue: { text: ["Mir fällt das Wort ein, das allen auf der Zunge liegt", "I find the word that is on the tip of every tongue"],
            traits: { words: 1, memory: .4 } },
        cards: { text: ["Ich weiß noch genau, welche Karte wo lag", "I still know exactly which card was where"],
            traits: { memory: 1, tactics: .4 } },
        score: { text: ["Am Ende geht die Rechnung bis auf den letzten Punkt auf", "In the end, everything adds up to the last point"],
            traits: { numbers: 1, tinker: .3 } },
    } },
    { id: "pause", text: ["Wie schmeckt deine perfekte Rätselpause?", "What does your perfect puzzle break taste like?"], answers: {
        espresso: { text: ["Wie ein Espresso. Kurz und hellwach", "Like an espresso. Short and wide awake"], minutes: [2, 5] },
        tea: { text: ["Wie eine Kanne Tee. In Ruhe, aber nicht ewig", "Like a pot of tea. Calm, but not endless"], minutes: [5, 15] },
        dinner: { text: ["Wie ein Fünf-Gänge-Menü. Der Abend ist lang", "Like a five-course dinner. The evening is long"], minutes: [20, 45] },
    } },
    { id: "stuck", text: ["Das Rätsel gibt einfach nicht nach. Was nun?", "The puzzle just won't give in. What now?"], answers: {
        rest: { text: ["Weglegen, durchatmen, etwas Leichteres nehmen", "Put it down, breathe, pick something easier"], demand: 1 },
        nudge: { text: ["Einen kleinen Schubs annehmen und weitermachen", "Accept a little nudge and carry on"], demand: 2 },
        never: { text: ["Jetzt erst recht. Verrate mir bloß nichts!", "Now more than ever. Don't tell me anything!"], demand: 3 },
    } },
];
const levels = { 1: "leicht", 2: "mittel", 3: "schwer" };

const regular = 8;
const discoveries = 2;
// No trait fills more places than this, so that the list stays varied.
const mostPlaces = 4;
// After this many points from play, the history counts as much as the answers.
const fullHistory = 30;

/** Keep only known answers, so that old or damaged settings cannot break the page. */
export function readProfile(value) {
    if (!value || typeof value !== "object") return null;
    // The first version asked for categories. Only the wish to hide the suggestions still applies.
    if (!value.answers || typeof value.answers !== "object") return value.hidden === true ? { answers: {}, hidden: true } : null;
    return {
        answers: Object.fromEntries(questions.filter(({ id, answers }) => Object.hasOwn(value.answers, id)
            && Object.hasOwn(answers, value.answers[id])).map(({ id }) => [id, value.answers[id]])),
        hidden: value.hidden === true,
    };
}

/** Points per trait, the wanted minutes and the wanted demand. */
function wishes({ answers }) {
    const result = { points: Object.fromEntries(names.map((name) => [name, 0])), total: 0, minutes: null, demand: null };
    for (const question of questions) {
        const answer = question.answers[answers[question.id]];
        if (!answer) continue;
        for (const [name, value] of Object.entries(answer.traits || {})) {
            result.points[name] += value;
            result.total += value;
        }
        result.minutes ??= answer.minutes ?? null;
        result.demand ??= answer.demand ?? null;
    }
    return result;
}

/** Level that a puzzle offers first. */
export const startLevel = (profile) => levels[wishes(profile).demand] ?? null;

/** The two strongest traits of the answers, or an empty list. */
export function strengths(profile) {
    const { points } = wishes(profile);
    return names.filter((name) => points[name] > 0).sort((a, b) => points[b] - points[a]).slice(0, 2);
}

/** Number from 0 to 1 that depends only on the text. */
function chance(text) {
    let hash = 2166136261;
    for (const char of text) hash = Math.imul(hash ^ char.codePointAt(0), 16777619);
    hash = Math.imul(hash ^ hash >>> 15, 2246822507);
    return ((hash ^ hash >>> 13) >>> 0) / 2 ** 32;
}

/** Share of the usual duration that lies within the wanted time. */
function timeFit([min, max], wanted) {
    return wanted ? Math.max(0, Math.min(max, wanted[1]) - Math.max(min, wanted[0])) / (max - min) : 0;
}

/**
 * Ten entries { puzzle, trait, discovery }. Two of them need something that no answer pointed to.
 * `weights` maps played types to 0–5, `favorites` holds types that are already at hand.
 * The same `round` gives the same suggestions.
 */
export function recommend(puzzles, profile, { weights = new Map(), favorites = new Set(), round = 0 } = {}) {
    const { points, total, minutes, demand } = wishes(profile);
    const history = Object.fromEntries(names.map((name) => [name, 0]));
    let played = 0;
    for (const puzzle of puzzles) {
        const weight = (weights.get(puzzle.id) || 0) + (favorites.has(puzzle.id) ? 3 : 0);
        played += weight;
        // The second trait of a type counts half as much as the first.
        puzzle.traits.forEach((name, index) => { history[name] += weight * (puzzle.traits.length === 1 ? 1 : index ? 1/3 : 2/3); });
    }
    const trust = Math.min(1, played / fullHistory) / 2;
    const share = Object.fromEntries(names.map((name) => [name,
        (1 - trust) * (total ? points[name] / total : 1 / names.length) + (played ? trust * history[name] / played : 0)]));
    const strongest = Math.max(...Object.values(share));

    const open = new Set(puzzles.filter((puzzle) => !favorites.has(puzzle.id)));
    const picked = [];
    const isSudoku = (puzzle) => puzzle.id.includes("sudoku");
    const affinity = ({ traits: own }) => own.reduce((sum, name, index) => sum + share[name] / strongest / (index + 1), 0);
    const score = (puzzle) => 2 * timeFit(puzzle.minutes, minutes) + (demand ? 2 - Math.abs(puzzle.demand - demand) : 0)
        - .12 * (weights.get(puzzle.id) || 0) + .8 * chance(`${round} ${puzzle.id}`)
        // A mix of different boards.
        - .3 * picked.filter((entry) => entry.puzzle.tags[0] === puzzle.tags[0]).length
        - (isSudoku(puzzle) ? picked.filter((entry) => isSudoku(entry.puzzle)).length : 0);
    const best = (fits, value) => {
        let result = null, highest = -Infinity;
        for (const puzzle of open) {
            if (!fits(puzzle)) continue;
            const current = value(puzzle);
            if (current > highest) [result, highest] = [puzzle, current];
        }
        open.delete(result);
        return result;
    };

    // Each trait gets as many places as its share of the answers and of the history.
    const places = Object.fromEntries(names.map((name) => [name, 0]));
    const available = new Set(names.filter((name) => share[name] > 0));
    const wanted = regular + (total ? 0 : discoveries);
    while (picked.length < wanted && available.size) {
        const trait = [...available].reduce((a, b) => share[b] / (places[b] + 1) > share[a] / (places[a] + 1) ? b : a);
        const puzzle = places[trait] < mostPlaces && best(({ traits: own }) => own.includes(trait),
            (entry) => score(entry) + affinity(entry) + (entry.traits[0] === trait ? .8 : 0));
        if (puzzle) {
            picked.push({ puzzle, trait, discovery: false });
            places[trait]++;
        } else available.delete(trait);
    }
    // Without a leaning, nothing lies outside.
    if (!total) return picked;

    const offers = [];
    const outside = names.filter((name) => !points[name])
        .sort((a, b) => history[a] - history[b] || chance(`${round} ${a}`) - chance(`${round} ${b}`));
    // Fill up to ten. Start with traits that were played least, and take a different one each time.
    for (let step = 0; picked.length + offers.length < regular + discoveries && step < 4 * outside.length; step++) {
        const trait = outside[step % outside.length];
        const puzzle = best(({ traits: own }) => own[0] === trait, (entry) => score(entry) - 3 * affinity(entry));
        if (puzzle) offers.push({ puzzle, trait, discovery: true });
    }
    // Spread them, so that one shows up early in a sideways list.
    offers.forEach((offer, index) => picked.splice(Math.min(picked.length, 2 + 4 * index), 0, offer));
    return picked;
}
