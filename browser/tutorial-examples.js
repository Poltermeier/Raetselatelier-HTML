import { copy, pick } from "./language.js?v=340dd95f";

// Small positions tailored to the rule being practiced. Only the marked
// alternatives are interactive; the position is independent of the live game.
const miniPuzzles = {
    labyrinth: {
        prompt: ["Gehe vom Start zum Stern. Tippe auf begehbare Nachbarfelder.",
                 "Go from the start to the star. Tap neighboring cells with open passages."],
        why: ["Der offene Gang führt zuerst nach rechts und dann nach unten.",
              "The open passage goes right, then down."],
        render: classicMazePractice,
    },
    teilbarkeit: {
        prompt: ["Ergänze das markierte Gebiet um die zwei fehlenden Symbole.",
                 "Add the two missing symbols to the marked region."],
        why: ["Kreuz und Stern schließen seitlich an das Gebiet an. Damit kommt jedes Symbol einmal vor.",
              "The cross and star share a side with the region, which now has one of each symbol."],
        render: symbolRegionPractice,
    },
    schlaengelwort: {
        prompt: ["Lege BAUM. Folge den Linien und benutze alle vier Felder.",
                 "Spell BAUM (tree) by following the lines and using all four tiles."],
        why: ["Gehe von B diagonal zu A, von A nach oben zu U und von U diagonal zu M.",
              "Go diagonally from B to A, up to U, then diagonally to M."],
        render: snakeWordPractice,
    },
    "woerter-im-wort": {
        prompt: ["Finde ein Wort aus sechs Buchstaben. Die beiden Hinweise geben die Buchstaben für die markierten Bereiche.",
                 "Find a six-letter German word. The clues give the letters for the marked ranges."],
        why: ["GART enthält T, R, A, G. In ARTEN stecken dieselben Buchstaben wie in RATEN.",
              "GART contains T, R, A, G. ARTEN has the same letters as RATEN."],
        render: overlappingWordPractice,
    },
    regelmutation: {
        prompt: ["Setze die Figur zuerst auf den Diagonalpfeil. Ziehe danach zum Stern.",
                 "Move the pawn onto the diagonal arrow first, then reach the star."],
        why: ["Der Diagonalpfeil schaltet den direkten Zug zum Stern frei.",
              "The diagonal arrow unlocks the direct move to the star."],
        render: mutationPractice,
    },
    "unzuverlaessiger-solver": {
        prompt: ["Prüfe die drei Folgerungen. Tippe auf die erste, die aus den Vorgaben nicht zwingend folgt.",
                 "Check the three inferences. Select the first one that does not necessarily follow from the givens."],
        why: ["Ein Objekt kann zu C und D gehören, solange es nicht in B liegt. Die Vorgaben schließen diese Belegung nicht aus.",
              "An object can be in C and D as long as it is outside B. The givens allow that counterexample."],
        render: solverPractice,
    },
    stromnetz: {
        prompt: ["Verteile fünf Einheiten von Q über A und B. X braucht drei, Y zwei. Jeder Verteiler gibt genau weiter, was er erhält.",
                 "Route five units from Q through A and B. X needs three and Y needs two. Each junction sends on exactly what it receives."],
        why: ["X braucht beide Zuleitungen voll ausgelastet. Y hat nur eine Zuleitung, also muss A insgesamt vier Einheiten weitergeben.",
              "X needs both incoming lines at capacity. Y has only one incoming line, so A must pass on four units in all."],
        render: flowPractice,
    },
    ermittlungsakte: {
        prompt: ["Ordne die drei Personen zu. Begründe jede Zuordnung mit einer bereits freigeschalteten Spur.",
                 "Classify the three people. Use an unlocked clue to justify each decision."],
        why: ["Jede bewiesene Zuordnung schaltet eine neue Spur frei. Die letzte Spur kann man erst auswerten, wenn Emils Rolle feststeht.",
              "Each proven classification unlocks a clue. The final clue can only be used once Emil’s role is known."],
        render: casePractice,
    },
    quoridor: {
        prompt: ["Erreiche mit der blauen Figur die obere Kante. Die rote Übungsfigur bleibt stehen. Über sie darfst du springen, wenn das Feld dahinter frei ist. Der dicke Strich ist eine Mauer.",
                 "Reach the top edge with the blue pawn. The red practice pawn stays still. You can jump it if the square beyond is free. The thick line is a wall."],
        why: ["Eine Mauer blockiert nur den Übergang zwischen zwei Feldern. Ein Sprung über die benachbarte Figur kann zwei Schritte ersetzen.",
              "A wall blocks the crossing between two squares. Jumping an adjacent pawn can replace two steps."],
        render: quoridorPractice,
    },
    schaltmatrix: {
        prompt: ["Schalte alle Lampen aus. Jeder Klick kippt das Feld und seine direkten Nachbarn. Derselbe Schalter wirkt zweimal wie kein Schalter.",
                 "Turn every light off. Each click toggles the chosen square and its direct neighbors. Two presses cancel out."],
        why: ["Für jede anfangs leuchtende Lampe brauchst du eine ungerade Anzahl an Änderungen. Bereits dunkle Lampen brauchen eine gerade Anzahl.",
              "An initially lit lamp needs an odd number of changes. Lamps that started dark need an even number."],
        render: switchPractice,
    },
    "rotate-rings": {
        prompt: ["Löse alle Ringe. B und C hängen in den Mulden von A. Die Stange zwischen B und C lässt keine Lücke an ihren Enden vorbei.",
                 "Free every ring. B and C hang in the sockets of A. The rod between B and C lets no gap past its ends."],
        why: ["Liegt eine Lücke in der Mulde, gleitet der Ring heraus. Fällt C weg, fällt auch die Stange, und B kann seine Lücke auf dem kurzen Weg zur Mulde drehen. Mit leeren Mulden gleitet A zuletzt von selbst heraus.",
              "Once a gap sits in the socket, that ring slides out. When C is gone, the rod drops too, and B can turn its gap the short way to the socket. With empty sockets, A finally slides out on its own."],
        render: ringsPractice,
    },
};

export function miniPuzzleFor(id) {
    return miniPuzzles[id];
}

function exerciseButton(label, action) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = label;
    button.addEventListener("click", action);
    return button;
}

function classicMazePractice(target, state, active, grade) {
    const grid = document.createElement("div");
    grid.className = "practice-diagram";
    grid.style.setProperty("--columns", 2);
    state.classicMaze ??= 0;
    for (const [i, mark] of ["S", "·", "·", "★"].entries()) {
        const button = exerciseButton(mark, () => {
            if (state.classicMaze === 0 && i === 1) {
                state.classicMaze = 1;
                classicMazePractice(target, state, active, grade);
                target.querySelector('[data-goal]')?.focus();
            } else if (state.classicMaze === 1 && i === 3) {
                state.classicMaze = 3;
                grade(true);
            } else grade(false);
        });
        if (i === 0) button.style.borderBottom = "4px solid currentColor";
        if (i === 2) button.style.borderRight = "4px solid currentColor";
        if (i === 3) button.dataset.goal = "";
        button.disabled = !active || state.classicMaze === i;
        button.classList.toggle("practice-answer", state.classicMaze === i);
        grid.append(button);
    }
    target.replaceChildren(grid);
}

function symbolRegionPractice(target, state, active, grade) {
    const grid = document.createElement("div");
    grid.className = "practice-diagram";
    grid.style.setProperty("--columns", 3);
    state.regionSymbols ??= [];
    const symbols = [["◉", "#1c63a1"], ["▲", "#a44908"], ["◇", "#91236e"],
        ["▦", "#127346"], ["✚", "#ab302d"], ["★", "#785704"]];
    for (const [i, kind] of [0, 1, 2, 3, null, 4, 5, 2, 0].entries()) {
        const [symbol, color] = symbols[kind] ?? [];
        const tile = symbol ? exerciseButton(symbol, () => {
            if (i !== 5 && i !== 6) return grade(false);
            state.regionSymbols.push(i);
            if (state.regionSymbols.length === 2) grade(true);
            else symbolRegionPractice(target, state, active, grade);
        }) : document.createElement("span");
        if (symbol) {
            const selected = i < 4 || state.regionSymbols.includes(i);
            tile.style.color = color;
            tile.disabled = !active || selected;
            tile.classList.toggle("practice-answer", selected);
        } else tile.classList.add("practice-fixed");
        grid.append(tile);
    }
    target.replaceChildren(grid);
}

function snakeWordPractice(target, state, active, grade) {
    const diagram = document.createElement("div");
    diagram.className = "practice-diagram";
    diagram.style.setProperty("--columns", 3);
    state.snakeWordPath ??= [];
    const marks = ["B", "─", "U", "│", "╳", "│", "M", "─", "A"];
    const answer = [0, 8, 2, 6];
    for (const [index, mark] of marks.entries()) {
        const letter = /^[A-Z]$/.test(mark);
        const tile = letter ? exerciseButton(mark, () => {
            if (index !== answer[state.snakeWordPath.length]) {
                grade(false);
                return;
            }
            state.snakeWordPath.push(index);
            if (state.snakeWordPath.length === answer.length) grade(true);
            else {
                snakeWordPractice(target, state, active, grade);
                target.querySelector('[data-next]')?.focus();
            }
        }) : document.createElement("span");
        tile.textContent = mark;
        if (letter) {
            tile.disabled = !active || state.snakeWordPath.includes(index);
            tile.classList.toggle("practice-answer", state.snakeWordPath.includes(index));
            if (index === answer[state.snakeWordPath.length]) tile.dataset.next = "";
        }
        diagram.append(tile);
    }
    target.replaceChildren(diagram);
}

function overlappingWordPractice(target, state, active, grade) {
    const panel = document.createElement("div");
    panel.className = "mini-case";
    for (const clue of ["1–4 · TRAG", "2–6 · RATEN"]) {
        const row = document.createElement("div");
        row.textContent = clue;
        panel.append(row);
    }
    const form = document.createElement("form");
    form.className = "tutorial-answer";
    const field = document.createElement("input");
    field.type = "text";
    field.maxLength = 6;
    field.value = state.overlapWord ?? "";
    field.setAttribute("aria-label", pick(["Sechs Buchstaben", "Six letters"]));
    const check = document.createElement("button");
    check.type = "submit";
    check.textContent = copy("check");
    field.disabled = check.disabled = !active;
    form.addEventListener("submit", (event) => {
        event.preventDefault();
        state.overlapWord = field.value.trim().toUpperCase();
        const solved = state.overlapWord === "GARTEN";
        grade(solved);
        if (!solved) target.querySelector("input")?.focus();
    });
    form.append(field, check);
    panel.append(form);
    target.replaceChildren(panel);
}

function mutationPractice(target, state, active, grade) {
    const grid = document.createElement("div");
    grid.className = "practice-diagram";
    grid.style.setProperty("--columns", 3);
    const position = state.mutationPosition ?? 0;
    for (const [index, mark] of ["", "↗", "■", "■", "■", "★"].entries()) {
        const move = index === 1 || index === 5;
        const tile = move ? exerciseButton(mark, () => {
            if (index === 1) {
                state.mutationPosition = index;
                mutationPractice(target, state, active, grade);
                target.querySelector('[data-goal]')?.focus();
            } else if (position === 1) {
                state.mutationPosition = index;
                grade(true);
            } else {
                grade(false);
            }
        }) : document.createElement("span");
        tile.textContent = position === index ? "♟" : mark;
        tile.classList.toggle("practice-fixed", mark === "■");
        tile.classList.toggle("practice-answer", position === index);
        if (move) {
            tile.disabled = !active || (index === 1 && position === 1);
            tile.setAttribute("aria-label", index === 1 ? pick(["Diagonalpfeil", "Diagonal arrow"]) : pick(["Stern", "Star"]));
            if (index === 5) tile.dataset.goal = "";
        }
        grid.append(tile);
    }
    target.replaceChildren(grid);
}

function solverPractice(target, state, active, grade) {
    const panel = document.createElement("div");
    panel.className = "mini-case";
    const givens = [["Alle A sind B.", "All A are B."], ["Einige A sind D.", "Some A are D."],
                    ["Kein B ist C.", "No B are C."]];
    for (const statement of givens) {
        const line = document.createElement("div");
        line.textContent = pick(statement);
        panel.append(line);
    }
    const inferences = [["Einige B sind D.", "Some B are D."], ["Kein D ist C.", "No D are C."],
                        ["Kein A ist C.", "No A are C."]];
    const counterexamples = [
        ["Ein C, das auch B ist.", "A C that is also a B."],
        ["Ein D, das auch A ist.", "A D that is also an A."],
        ["Ein C, das auch D, aber weder A noch B ist.", "A C that is also D but neither A nor B."],
    ];
    if (state.foundError) {
        const task = document.createElement("p");
        task.textContent = pick(["Widerlege „Kein D ist C“. Welches zusätzliche Objekt wäre erlaubt und widerlegt die Aussage?",
                                 "Disprove “No D are C”. Which extra object is allowed and disproves it?"]);
        panel.append(task);
    }
    const choices = state.foundError ? counterexamples : inferences;
    for (const [index, statement] of choices.entries()) {
        const line = document.createElement("div");
        const button = exerciseButton(`${index+1}. ${pick(statement)}`, () => {
            if (state.foundError) {
                state.solverChoice = index;
                grade(index === 2);
            } else {
                state.foundError = index === 1;
                grade(state.foundError ? null : false);
            }
        });
        button.disabled = !active;
        button.classList.toggle("accent", state.solverChoice === index && index === 2);
        line.append(button);
        panel.append(line);
    }
    target.replaceChildren(panel);
}

function flowPractice(target, state, active, grade) {
    const lines = [["Q", "A", 4], ["Q", "B", 2], ["A", "X", 2], ["A", "Y", 2], ["B", "X", 1]];
    state.flows ??= lines.map(() => 0);
    const panel = document.createElement("div");
    panel.className = "mini-flow";
    for (const [index, [from, to, capacity]] of lines.entries()) {
        const label = document.createElement("label");
        label.textContent = `${from} → ${to}`;
        const select = document.createElement("select");
        for (let amount = 0; amount <= capacity; amount++) select.add(new Option(`${amount} / ${capacity}`, amount));
        select.value = state.flows[index];
        select.disabled = !active;
        select.addEventListener("change", () => { state.flows[index] = Number(select.value); });
        label.append(select);
        panel.append(label);
    }
    const check = exerciseButton(copy("check"), () => {
        const balance = { Q: 0, A: 0, B: 0, X: 0, Y: 0 };
        lines.forEach(([from, to], i) => { balance[from] += state.flows[i]; balance[to] -= state.flows[i]; });
        grade(balance.Q === 5 && balance.A === 0 && balance.B === 0 && balance.X === -3 && balance.Y === -2);
    });
    check.disabled = !active;
    panel.append(check);
    target.replaceChildren(panel);
}

function casePractice(target, state, active, grade) {
    const names = ["Nora", "Emil", "Mina"];
    const roles = [false, true, false];
    const clues = [
        ["In A1 sitzt eine unschuldige Person.", "The person in A1 is innocent."],
        ["Direkt rechts von Nora sitzt eine schuldige Person.", "The person immediately to Nora’s right is guilty."],
        ["Von Emil und Mina ist genau eine Person schuldig.", "Exactly one of Emil and Mina is guilty."],
    ];
    state.caseEntries ??= 0;
    const panel = document.createElement("div");
    panel.className = "mini-case";
    const clue = document.createElement("p");
    clue.textContent = pick(clues[Math.min(state.caseEntries, 2)]);
    panel.append(clue);
    for (const [index, name] of names.entries()) {
        const row = document.createElement("div");
        row.textContent = `${String.fromCharCode(65+index)}1 · ${name} `;
        for (const role of [false, true]) {
            const label = role ? pick(["Schuldig", "Guilty"]) : pick(["Unschuldig", "Innocent"]);
            const button = exerciseButton(label, () => {
                if (index !== state.caseEntries || role !== roles[index]) {
                    grade(false);
                    return;
                }
                state.caseEntries++;
                if (state.caseEntries === names.length) grade(true);
                else {
                    casePractice(target, state, true, grade);
                    target.querySelector("button:enabled")?.focus();
                }
            });
            button.setAttribute("aria-label", `${name} · ${label}`);
            button.disabled = !active || index < state.caseEntries;
            button.classList.toggle("accent", index < state.caseEntries && role === roles[index]);
            row.append(button);
        }
        panel.append(row);
    }
    target.replaceChildren(panel);
}

function quoridorPractice(target, state, active, grade) {
    const size = 5, opponent = 12;
    state.pawn ??= 22;
    const panel = document.createElement("div");
    panel.className = "mini-grid mini-quoridor";
    panel.style.setProperty("--columns", size);
    const wall = (a, b) => Math.min(a,b) === 6 && Math.max(a,b) === 11;
    const playable = new Set();
    const [r, c] = [Math.floor(state.pawn/size), state.pawn%size];
    for (const [dr, dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
        const rr = r+dr, cc = c+dc, near = rr*size+cc;
        if (rr<0 || rr>=size || cc<0 || cc>=size || wall(state.pawn,near)) continue;
        if (near !== opponent) playable.add(near);
        else if (rr+dr>=0 && rr+dr<size && cc+dc>=0 && cc+dc<size && !wall(near,near+dr*size+dc)) {
            playable.add(near+dr*size+dc);
        } else {
            for (const side of [-1,1]) {
                const corners = [rr+side*dc, cc+side*dr];
                const diagonal = corners[0]*size+corners[1];
                if (corners.every((value) => value>=0 && value<size) && !wall(near,diagonal)) playable.add(diagonal);
            }
        }
    }
    for (let index = 0; index < size*size; index++) {
        const button = exerciseButton(index === opponent ? "●" : index === state.pawn ? "◆" : index<size ? "·" : " ", () => {
            state.pawn = index;
            if (index < size) grade(true);
            else {
                quoridorPractice(target, state, true, grade);
                target.querySelector("button:enabled")?.focus();
            }
        });
        button.setAttribute("aria-label", `${copy("practiceCell")} ${Math.floor(index/size)+1}, ${index%size+1}${index===state.pawn ? " · ◆" : ""}`);
        button.classList.toggle("accent", index === state.pawn);
        button.classList.toggle("mini-opponent", index === opponent);
        button.classList.toggle("mini-wall", index === 6);
        button.disabled = !active || !playable.has(index);
        panel.append(button);
    }
    target.replaceChildren(panel);
}

function ringsPractice(target, state, active, grade) {
    // Eight positions, counted counterclockwise from the right. B and C run through sockets on A
    // and come out with their gaps on 4 (B) and 2 (C). A rod lies between B and C and rests on
    // B at 5 and on C at 1: no gap may turn onto these ends until B or C is gone.
    const slots = 8, names = ["A", "B", "C"], radius = 22;
    const centers = [[64, 50], [134, 50], [64, 120]];
    state.rings ??= [0, 6, 4];
    state.present ??= [true, true, true];
    const rod = () => state.present[1] && state.present[2];
    const settle = () => {
        if (state.present[1] && state.rings[1] === 4) state.present[1] = false;
        if (state.present[2] && state.rings[2] === 2) state.present[2] = false;
        if (!state.present[1] && !state.present[2]) state.present[0] = false;
    };
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 200 170");
    svg.setAttribute("width", "200");
    svg.setAttribute("height", "170");
    svg.setAttribute("role", "img");
    svg.style.justifySelf = "center";
    const left = state.present.filter(Boolean).length;
    svg.setAttribute("aria-label", pick([`${left} von 3 Ringen hängen noch`, `${left} of 3 rings still attached`]));
    const element = (name, attributes) => {
        const node = document.createElementNS(svg.namespaceURI, name);
        Object.entries(attributes).forEach(([key, value]) => node.setAttribute(key, value));
        return node;
    };
    svg.append(element("rect", {x: 2, y: 2, width: 196, height: 166, rx: 10, fill: "#f7f0e3"}));
    const colors = ["#ff8a14", "#2f7bff", "#9b4dea"];
    const stubs = [[[86, 50], [112, 50]], [[64, 72], [64, 98]]];
    stubs.forEach(([from, to], index) => {
        if (state.present[0] && state.present[index + 1]) {
            svg.append(element("line", {x1: from[0], y1: from[1], x2: to[0], y2: to[1], stroke: colors[0], "stroke-width": 5}));
        }
    });
    colors.forEach((color, ring) => {
        if (!state.present[ring]) return;
        const [cx, cy] = centers[ring];
        if (ring === 0) {
            svg.append(element("circle", {cx, cy, r: radius + 4, fill: color}));
            svg.append(element("circle", {cx, cy, r: 10, fill: "#fffdf7"}));
        } else {
            const gap = state.rings[ring] * Math.PI / 4, half = .47;
            const point = (angle) => `${cx + radius * Math.cos(angle)} ${cy - radius * Math.sin(angle)}`;
            svg.append(element("path", {d: `M ${point(gap + half)} A ${radius} ${radius} 0 1 0 ${point(gap - half)}`,
                fill: "none", stroke: color, "stroke-width": 9, "stroke-linecap": "round"}));
        }
        const label = element("text", {x: cx, y: cy + 5, "text-anchor": "middle", "font-size": 14, "font-weight": 700, fill: "#233a32"});
        label.textContent = names[ring];
        svg.append(label);
    });
    stubs.forEach(([, to], index) => {
        if (state.present[0] && state.present[index + 1]) {
            const [x, y] = to;
            svg.append(element("rect", {x: x - 7, y: y - 7, width: 14, height: 14, rx: 4, fill: colors[0], stroke: "#233a32", "stroke-opacity": .35}));
        }
    });
    if (rod()) {
        svg.append(element("line", {x1: 119, y1: 61, x2: 71, y2: 109, stroke: "#5d6977", "stroke-width": 10, "stroke-linecap": "round"}));
        svg.append(element("line", {x1: 119, y1: 61, x2: 71, y2: 109, stroke: "#8f9cab", "stroke-width": 6, "stroke-linecap": "round"}));
        svg.append(element("rect", {x: 87, y: 77, width: 16, height: 16, rx: 4, fill: "#fbf8f1", stroke: "#c9c2b3",
            transform: "rotate(45 95 85)"}));
    }
    const buttons = document.createElement("div");
    [1, 2].forEach((ring) => [[-1, "↺"], [1, "↻"]].forEach(([direction, glyph]) => {
        const name = names[ring];
        const button = exerciseButton(`${name} ${glyph}`, () => {
            const next = (state.rings[ring] - direction + slots) % slots;
            const stop = ring === 1 ? 5 : 1;
            if (rod() && next === stop) {
                state.note = pick([`Die Stange hält die Lücke von ${name} auf. Dreh andersherum oder löse zuerst den anderen Ring.`,
                    `The rod stops ${name}'s gap. Turn the other way or free the other ring first.`]);
            } else {
                state.note = "";
                state.rings[ring] = next;
                settle();
            }
            if (!state.present.some(Boolean)) grade(true);
            else {
                ringsPractice(target, state, true, grade);
                target.querySelectorAll("button")[(ring - 1) * 2 + (direction > 0)].focus();
            }
        });
        button.disabled = !active || !state.present[ring];
        button.setAttribute("aria-label", pick([`Ring ${name} ${direction > 0 ? "im Uhrzeigersinn" : "gegen den Uhrzeigersinn"} drehen`,
            `Turn ring ${name} ${direction > 0 ? "clockwise" : "counterclockwise"}`]));
        buttons.append(button);
    }));
    const note = document.createElement("p");
    note.setAttribute("role", "status");
    note.textContent = state.note || "";
    const panel = document.createElement("div");
    panel.className = "mini-case";
    panel.append(svg, buttons, note);
    target.replaceChildren(panel);
}

function switchPractice(target, state, active, grade) {
    const masks = Array.from({length: 9}, (_, index) => {
        const r = Math.floor(index/3), c = index%3;
        return Array.from({length: 9}, (_, i) => Math.abs(r-Math.floor(i/3))+Math.abs(c-i%3) <= 1 ? 1<<i : 0)
            .reduce((mask, bit) => mask | bit, 0);
    });
    state.lights ??= masks[0] ^ masks[4] ^ masks[8];
    const panel = document.createElement("div");
    panel.className = "mini-grid";
    panel.style.setProperty("--columns", 3);
    masks.forEach((mask, i) => {
        const lit = Boolean(state.lights & (1<<i));
        const cell = exerciseButton(lit ? "●" : "○", () => {
            state.lights ^= mask;
            if (!state.lights) grade(true);
            else {
                switchPractice(target, state, true, grade);
                target.querySelectorAll("button")[i].focus();
            }
        });
        cell.className = lit ? "mini-lit" : "";
        cell.disabled = !active;
        cell.setAttribute("aria-pressed", String(lit));
        cell.setAttribute("aria-label", `${copy("practiceCell")} ${i+1}`);
        panel.append(cell);
    });
    target.replaceChildren(panel);
}
