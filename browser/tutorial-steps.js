import { pick } from "./language.js?v=6b602bd5";
import { gapLessons } from "./tutorial-gaps.js?v=99452346";
import { moveLessons } from "./tutorial-moves.js?v=f825ff47";

// Each exercise has its own tiny board. Reconstruct it from completed steps so
// a language change, retry or review never mutates the running puzzle.
function parseBoard(layout) {
    const rows = layout.split("/").map(row => row.split(" "));
    if (rows.some(row => row.length !== rows[0].length)) throw Error("Uneven tutorial grid: " + layout);
    return { columns: rows[0].length, cells: rows.flat() };
}

function gaps([layout, keys, de, en, whyDe, whyEn]) {
    const { columns, cells } = parseBoard(layout);
    const steps = [];
    const prompts = [de.split("|"), en.split("|")];
    cells.forEach((value, i) => {
        if (!value.startsWith("?")) return;
        const answer = value.slice(1);
        cells[i] = "□";
        steps.push({ index: i, answer, changes: { [i]: answer }, prompt: prompts.map(p => p[steps.length]) });
    });
    return { columns, cells, steps, keys: keys.split(" "), why: [whyDe, whyEn] };
}

function moves([layout, turns, whyDe, whyEn, keys]) {
    const steps = turns.map(([answer, changes, de, en]) => ({ answer, changes, prompt: [de, en] }));
    return { ...parseBoard(layout), steps, keys: keys?.split(" "), why: [whyDe, whyEn] };
}

export function stepsFor(id) {
    if (Object.hasOwn(gapLessons, id)) return gaps(gapLessons[id]);
    if (Object.hasOwn(moveLessons, id)) return moves(moveLessons[id]);
}

function element(tag, className, text) {
    const node = document.createElement(tag);
    node.className = className;
    node.textContent = text;
    return node;
}

const commands = {
    wall: ["Wenn Wand voraus", "If wall ahead"],
    left: ["Nach links drehen", "Turn left"],
    right: ["Nach rechts drehen", "Turn right"],
    go: ["1 Feld vorwärts", "Move one tile"],
};

export function renderSteps(target, exercise, state, grade) {
    const { columns, cells, steps, keys } = exercise;
    const pos = state.pos ?? 0;
    const step = steps[pos];
    const values = cells.slice();
    for (const previous of steps.slice(0, pos)) Object.assign(values, previous.changes);
    const panel = element("div", "lesson-board", "");
    if (step && keys) panel.addEventListener("keydown", event => {
        if (event.ctrlKey || event.altKey || event.metaKey || event.repeat) return;
        const arrow = { ArrowRight: "→", ArrowLeft: "←", ArrowDown: "↓", ArrowUp: "↑" };
        const key = arrow[event.key] ?? event.key.toUpperCase();
        if (keys.includes(key)) {
            event.preventDefault();
            panel.querySelectorAll(".lesson-keys button")[keys.indexOf(key)].click();
        }
    });
    const grid = element("div", "lesson-grid", "");
    grid.style.setProperty("--columns", columns);
    const turn = Math.min(pos+1, steps.length);
    if (cells.length > columns && columns <= 5) grid.classList.add("lesson-compact");
    panel.append(element("strong", "lesson-count", pick([
        `Zug ${turn} von ${steps.length}`, `Move ${turn} of ${steps.length}`
    ])), grid);
    function control(value, label) {
        const button = element("button", "lesson-action", label);
        button.type = "button";
        button.disabled = !step;
        if (step && state.misses >= 2 && value === step.answer) {
            button.classList.add("lesson-hint");
            button.setAttribute("aria-description", pick(["Hinweis für diesen Zug", "Hint for this move"]));
        }
        button.addEventListener("click", () => {
            if (value !== step.answer) {
                state.misses = (state.misses || 0) + 1;
                grade(false);
            } else {
                state.pos = pos + 1;
                state.misses = 0;
                grade(state.pos === steps.length ? true : null);
            }
        });
        return button;
    }
    values.forEach((value, i) => {
        const blank = value === "·";
        const clickable = !keys && value !== "■" && value !== "_";
        const tile = clickable ? control(i, blank ? "·" : value) : element("span", "", blank ? "" : value);
        if (clickable) {
            const row = Math.floor(i/columns)+1, col = i%columns+1;
            tile.setAttribute("aria-label", pick([`Zeile ${row}, Spalte ${col}`, `Row ${row}, column ${col}`]) + (blank ? "" : " · " + value));
        }
        if (value === "_") {
            tile.classList.add("lesson-void");
            tile.setAttribute("aria-hidden", "true");
        }
        if (value === "■") tile.classList.add("lesson-wall");
        if (value === "F1" || value === "F2") tile.classList.add("lesson-" + value);
        if (i === step?.index) tile.classList.add("lesson-hole");
        if (value !== cells[i]) tile.classList.add("lesson-changed");
        grid.append(tile);
    });
    if (commands[keys?.[0]] && pos) {
        const program = steps.slice(0, pos).map(move => pick(commands[move.answer]));
        panel.append(element("div", "lesson-code", program.join(" → ")));
    }
    if (step && keys) {
        const pad = element("div", "lesson-keys", "");
        if (commands[keys[0]]) pad.classList.add("lesson-commands");
        for (const key of keys) {
            const button = control(key, commands[key] ? pick(commands[key]) : key);
            button.dataset.key = key;
            pad.append(button);
        }
        panel.append(pad);
    }
    target.replaceChildren(panel);
}
