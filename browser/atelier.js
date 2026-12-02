import puzzles from "./catalog-data.js?v=3";
import { preview } from "./previews.js?v=3";
import { categories, changeLanguage, copy, locale, pick, translate } from "./language.js?v=10";
import { englishRules } from "./game-rules.js?v=10";
import { openSettings, refreshLanguage, selectPuzzle, startEngine } from "./interface.js?v=54";
import { practiceFor, renderPracticeDiagram } from "./tutorial-examples.js?v=7";
import { recordPuzzleSolved, renderStatistics, startPuzzleStatistics, updatePlayClock, useAssistance } from "./statistics.js?v=7";


const $ = (id) => document.getElementById(id);
const byId = new Map(puzzles.map((puzzle) => [puzzle.id, puzzle]));
const featured = ["ermittlungsakte", "spiegellabyrinth", "mini-sudoku", "bild-nonogramm", "wortspur", "vier-gewinnt-klassisch"];
const timeOptions = { any: "anyTime", short: "short", medium: "medium", long: "longTime" };
const search = $("puzzle-search");
const setup = $("puzzle-setup");
const tutorialDialog = $("tutorial-dialog");
const game = $("game-page");
const catalog = $("catalog");
const boardWidgets = new Map();
const settingsLanguages = new Set();
let category = "all";
let matches = [];
let chosen;
let current;
let generationPending = false;
let engineRequested = false;
let engineIsReady = false;
let selectionRequested = null;
let lesson;
let catalogScroll = 0;

const images = new IntersectionObserver((entries) => {
    for (const { target, isIntersecting } of entries) {
        if (!isIntersecting) continue;
        images.unobserve(target);
        renderPreview(target, byId.get(target.dataset.preview));
    }
}, { rootMargin: "260px" });

function renderPreview(target, puzzle) {
    target.replaceChildren(preview(puzzle, locale()));
}

function folded(value) {
    return value.toLowerCase().replace(/ß/g, "ss").normalize("NFD").replace(/\p{Diacritic}/gu, "");
}

function estimate(puzzle) {
    return `${puzzle.minutes.join("–")} ${pick(["Min.", "min"])}`;
}

function durationMatches([min, max], duration) {
    if (duration === "short") return min <= 10;
    if (duration === "medium") return min < 25 && max > 10;
    if (duration === "long") return max >= 25;
    return true;
}

function renderFilters() {
    const buttons = Object.entries(categories).map(([id, name]) => {
        const button = document.createElement("button");
        button.type = "button";
        button.dataset.category = id;
        button.textContent = pick(name);
        button.setAttribute("aria-pressed", String(category === id));
        return button;
    });
    $("puzzle-categories").replaceChildren(...buttons);
    const time = $("puzzle-time"), value = time.value || "any";
    time.replaceChildren(...Object.entries(timeOptions).map(([id, label]) => new Option(copy(label), id)));
    time.value = value;
}

function renderCatalog() {
    const terms = folded(search.value.trim()).split(/\s+/).filter(Boolean);
    const sorted = Intl.Collator(locale(), { sensitivity: "base" });
    matches = puzzles.filter((puzzle) => {
        const names = [puzzle.id.replaceAll("-", " "), ...puzzle.title, puzzle.aliases,
                       ...puzzle.tags.flatMap((tag) => categories[tag])];
        return (category === "all" || puzzle.tags.includes(category)) &&
            durationMatches(puzzle.minutes, $("puzzle-time").value) &&
            terms.every((term) => folded(names.join(" ")).includes(term));
    }).sort((a, b) => {
        if (category === "all" && !terms.length && $("puzzle-time").value === "any") {
            const rank = (p) => featured.includes(p.id) ? featured.indexOf(p.id) : featured.length;
            if (rank(a) !== rank(b)) return rank(a) - rank(b);
        }
        return sorted.compare(pick(a.title), pick(b.title));
    });

    $("catalog-count").textContent = pick([
        `${puzzles.length} Rätsel und Denkspiele für deine nächste Pause.`,
        `${puzzles.length} puzzles and games for your next break.`,
    ]);
    $("result-count").textContent = pick([
        `${matches.length} Rätsel`,
        `${matches.length} ${matches.length === 1 ? "puzzle" : "puzzles"}`,
    ]);
    $("no-puzzles").hidden = matches.length > 0;
    images.disconnect();
    const cards = matches.map((puzzle) => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "puzzle-card";
        button.dataset.puzzle = puzzle.id;
        button.setAttribute("aria-haspopup", "dialog");
        const art = document.createElement("span");
        art.className = "puzzle-art";
        art.dataset.preview = puzzle.id;
        const body = document.createElement("span");
        body.className = "card-body";
        const title = document.createElement("span");
        title.className = "card-title";
        title.textContent = pick(puzzle.title);
        const meta = document.createElement("span");
        meta.className = "card-meta";
        const tags = document.createElement("span");
        tags.className = "card-tags";
        tags.textContent = puzzle.tags.filter((tag) => tag !== "long").slice(0, 2).map((tag) => pick(categories[tag])).join(" · ");
        const time = document.createElement("span");
        time.className = "card-time";
        time.textContent = estimate(puzzle);
        meta.append(tags, time);
        body.append(title, meta);
        button.append(art, body);
        images.observe(art);
        return button;
    });
    $("puzzle-cards").replaceChildren(...cards);
}

function applyLocale() {
    document.title = pick(["Simon’s Rätselatelier", "Simon’s Puzzle Studio"]);
    for (const el of document.querySelectorAll("[data-copy]")) {
        el.textContent = copy(el.dataset.copy);
    }
    for (const el of document.querySelectorAll("[data-label]")) {
        el.setAttribute("aria-label", copy(el.dataset.label));
    }
    search.placeholder = copy("search");
    $("language-code").textContent = locale() === "en" ? "DE" : "EN";
    $("language-toggle").lang = locale() === "en" ? "de" : "en";
    $("language-toggle").setAttribute("aria-label", pick(["Switch to English", "Auf Deutsch umstellen"]));
    renderFilters();
    renderCatalog();
    refreshLanguage();
    for (const label of settingsLanguages) {
        if (label.isConnected) {
            label.querySelector("span").textContent = copy("language");
            label.querySelector("select").value = locale();
        } else settingsLanguages.delete(label);
    }
    if (chosen) {
        updateSetupTitle();
        renderPreview($("setup-preview"), chosen);
    }
    if (lesson) renderLesson();
    if ($("statistics-dialog").open) renderStatistics(puzzles);
    if (current) updateGameDetails();
    renderPreview($("catalog-art"), byId.get("pontifex-hashikake"));
}

function setLanguage(value) {
    changeLanguage(value);
    applyLocale();
}

function addLanguageSettings(dialog) {
    const label = document.createElement("label");
    label.className = "settings-language";
    const caption = document.createElement("span");
    caption.textContent = copy("language");
    const options = document.createElement("select");
    options.append(new Option("Deutsch", "de"), new Option("English", "en"));
    options.value = locale();
    options.addEventListener("change", () => setLanguage(options.value));
    label.append(caption, options);
    dialog.querySelector(".tk-toplevel-heading").after(label);
    settingsLanguages.add(label);
}

const tutorialCookie = "atelier_tutorials";
const cookiePath = new URL("./", window.location.href).pathname;
function seenTutorials() {
    try {
        const entry = document.cookie.split("; ").find((cookie) => cookie.startsWith(tutorialCookie + "="));
        return new Set((entry?.slice(tutorialCookie.length + 1) || "").split(",").filter((id) => byId.has(id)));
    } catch {
        return new Set();
    }
}
const seen = seenTutorials();

function rememberTutorial(puzzle) {
    if (seen.has(puzzle.id)) return;
    seen.add(puzzle.id);
    const secure = location.protocol === "https:" ? "; Secure" : "";
    try {
        document.cookie = `${tutorialCookie}=${[...seen].join(",")}; Path=${cookiePath}; Max-Age=31536000; SameSite=Lax${secure}`;
    } catch { /* The in-memory record still applies for this visit. */ }
    updateTutorialOffer();
}

function updateTutorialOffer() {
    $("tutorial-offer").hidden = !chosen || seen.has(chosen.id);
}

function updateSetupTitle() {
    $("setup-title").textContent = pick(chosen.title);
    $("setup-estimate").textContent = `${copy("time")} · ${estimate(chosen)}`;
    updateTutorialOffer();
}

function choosePuzzle(puzzle, { random = false } = {}) {
    if (generationPending || !puzzle) return;
    if (game.hidden) catalogScroll = window.scrollY;
    chosen = puzzle;
    selectionRequested = puzzle.id;
    updateSetupTitle();
    renderPreview($("setup-preview"), puzzle);
    $("setup-advanced").open = false;
    $("setup-controls").hidden = true;
    $("setup-start").hidden = true;
    $("setup-random").hidden = !random;
    if (!setup.open) setup.showModal();
    if (!engineRequested && !engineIsReady) {
        engineRequested = true;
        $("startup").hidden = false;
        $("startup").querySelector("p").textContent = copy("engineLoading");
    }
    if (engineIsReady) {
        $("startup").hidden = true;
        selectPuzzle(puzzle.id, true);
    } else {
        startEngine().then((ready) => {
            engineIsReady = ready;
            if (ready && setup.open && selectionRequested === puzzle.id) selectPuzzle(puzzle.id, true);
        });
    }
}

function randomPuzzle() {
    const previous = setup.open ? chosen : current?.puzzle;
    const matching = matches.filter((puzzle) => puzzle !== previous);
    const pool = matching.length ? matching : puzzles.filter((puzzle) => puzzle !== previous);
    choosePuzzle(pool[Math.floor(Math.random() * pool.length)], { random: true });
}

function showCatalog() {
    if (game.hidden) return;
    game.hidden = true;
    catalog.hidden = false;
    updatePlayClock({ save: true });
    $("resume-puzzle").hidden = !current;
    window.scrollTo(0, catalogScroll);
    if (current) document.querySelector(`[data-puzzle="${current.puzzle.id}"]`)?.focus({ preventScroll: true });
}

function showGame() {
    for (const menu of document.querySelectorAll(".game-menu")) menu.open = false;
    catalog.hidden = true;
    game.dataset.puzzle = current.puzzle.id;
    game.hidden = false;
    updatePlayClock({ action: true });
    window.scrollTo(0, 0);
    game.querySelector(".tk-role-title")?.focus({ preventScroll: true });
}

function slot(widget, target) {
    widget.slot = target;
    target.append(widget.element);
}

function makeMenu(label, id) {
    const menu = document.createElement("details");
    menu.className = "game-menu";
    const summary = document.createElement("summary");
    summary.dataset.copy = label;
    summary.textContent = copy(label);
    const content = document.createElement("div");
    content.className = "game-menu-content";
    content.id = id;
    menu.append(summary, content);
    menu.addEventListener("toggle", () => {
        if (!menu.open) return;
        for (const other of menu.parentElement.querySelectorAll(".game-menu[open]")) {
            if (other !== menu) other.open = false;
        }
    });
    return menu;
}

function makeGameToolbar(main) {
    const toolbar = document.createElement("div");
    toolbar.className = "game-toolbar";
    for (const id of ["hint", "undo", "notes"]) {
        const container = document.createElement("div");
        container.id = "game-tool-" + id;
        toolbar.append(container);
    }
    const help = makeMenu("help", "game-help");
    const more = makeMenu("more", "game-more");
    const helpContent = help.lastElementChild;
    const tutorial = document.createElement("button");
    tutorial.type = "button";
    tutorial.dataset.copy = "tutorial";
    tutorial.textContent = copy("tutorial");
    tutorial.addEventListener("click", () => {
        help.open = false;
        if (current) startLesson(current.puzzle);
    });
    helpContent.append(tutorial);

    const technical = document.createElement("details");
    const technicalTitle = document.createElement("summary");
    technicalTitle.dataset.copy = "technical";
    technicalTitle.textContent = copy("technical");
    const technicalText = document.createElement("p");
    technicalText.id = "game-tech-text";
    technicalText.className = "game-tech";
    technical.append(technicalTitle, technicalText);
    more.lastElementChild.append(technical);
    toolbar.append(help, more);
    main.querySelector(".tk-role-board-holder").before(toolbar);
    toolbar.addEventListener("click", (event) => {
        if (event.target.closest(".tk-button")) {
            const menu = event.target.closest(".game-menu");
            if (menu) menu.open = false;
        }
    });
}

function updateGameDetails() {
    const { puzzle, meta, rules, kind } = current;
    $("game-tech-text").textContent = translate(meta);
    $("game-rules-text").textContent = locale() === "en" ? englishRules(puzzle, rules) : rules || puzzle.rules[0];
    $("game-tool-undo").hidden = ["chess-match", "popout", "strategy-game", "symbol-duel", "sequence", "maze-game", "hearts"].includes(kind);
    // Keep unavailable actions out of menus while leaving their native commands intact.
    for (const name of ["game-solution", "game-reset", "game-export"]) {
        const widget = boardWidgets.get(name);
        if (widget) widget.element.hidden = widget.input.disabled;
    }
}

document.addEventListener("atelier:role", ({ detail: { widget, name } }) => {
    if (name === "board-holder") makeGameToolbar(widget.parent.element);
    if (name === "title") widget.element.tabIndex = -1;
    if (name === "rules") widget.element.id = "game-rules-text";
    if (name === "settings") addLanguageSettings(widget.element);
    if (name === "restart-random") widget.onClick = randomPuzzle;
    if (name === "restart-same") widget.onClick = () => choosePuzzle(current?.puzzle);
    if (name.startsWith("setup-")) {
        let target = $("setup-options");
        if (name.startsWith("setup-seed")) target = $("setup-seed");
        if (name === "setup-start") target = $("setup-start");
        slot(widget, target);
    }
    if (name.startsWith("game-")) {
        const key = name.slice("game-".length);
        const destination = $("game-tool-" + key) || $(["review", "solution"].includes(key) ? "game-help" : "game-more");
        slot(widget, destination);
        boardWidgets.set(name, widget);
    }
});

document.addEventListener("atelier:selected", ({ detail: id }) => {
    if (!setup.open || selectionRequested !== id) return;
    $("setup-controls").hidden = false;
    $("setup-start").hidden = false;
    $("setup-advanced").hidden = id === "schach";
});
document.addEventListener("atelier:generation", ({ detail: busy }) => {
    generationPending = busy;
    $("setup-loading").hidden = !busy;
    setup.querySelector(".dialog-close").disabled = busy;
    $("setup-tutorial").disabled = busy;
    $("setup-random").disabled = busy;
});
document.addEventListener("atelier:puzzle", ({ detail: [id, difficulty, kind, meta, rules, key] }) => {
    const puzzle = byId.get(id);
    if (!puzzle) return;
    current = { puzzle, difficulty, kind, meta, rules };
    startPuzzleStatistics(id, key);
    rememberTutorial(puzzle);
    updateGameDetails();
    if (setup.open) setup.close();
    showGame();
});

document.addEventListener("atelier:assistance", ({ detail }) => useAssistance(detail));
document.addEventListener("atelier:solved", ({ detail }) => recordPuzzleSolved(detail));
$("statistics-toggle").addEventListener("click", () => {
    $("statistics-dialog").showModal();
    renderStatistics(puzzles);
});
setup.addEventListener("close", () => updatePlayClock({ action: true }));

function startLesson(puzzle) {
    lesson = { puzzle, step: 0, solved: false, wrong: false, bridges: 0, filled: new Set(), answer: "" };
    renderLesson();
    tutorialDialog.showModal();
    updatePlayClock({ save: true });
}

function finishLesson() {
    if (!lesson) return;
    rememberTutorial(lesson.puzzle);
    lesson = null;
    tutorialDialog.close();
    updatePlayClock({ action: true });
}

function renderBridgeExercise(target) {
    const area = document.createElement("div");
    area.className = "tutorial-bridges";
    const edge = document.createElement("button");
    edge.type = "button";
    edge.className = "tutorial-edge";
    edge.dataset.bridges = lesson.bridges;
    edge.disabled = lesson.step === 2;
    edge.setAttribute("aria-label", copy("bridgeTap"));
    edge.addEventListener("click", () => {
        lesson.bridges = (lesson.bridges + 1) % 3;
        lesson.solved = lesson.bridges === 2;
        renderLesson();
        $("tutorial-art").querySelector("button")?.focus();
    });
    for (let i = 0; i < 2; i++) {
        const island = document.createElement("span");
        island.className = "tutorial-island";
        island.textContent = "2";
        area.append(island);
    }
    area.append(edge);
    target.replaceChildren(area);
}

function renderPaintExercise(target) {
    const row = document.createElement("div");
    row.className = "tutorial-paint";
    const clue = document.createElement("strong");
    clue.textContent = "5";
    row.append(clue);
    for (let index = 0; index < 5; index++) {
        const cell = document.createElement("button");
        cell.type = "button";
        cell.setAttribute("aria-label", `${copy("practiceCell")} ${index + 1}`);
        cell.setAttribute("aria-pressed", String(lesson.filled.has(index)));
        cell.disabled = lesson.step === 2;
        cell.addEventListener("click", () => {
            if (lesson.filled.has(index)) lesson.filled.delete(index);
            else lesson.filled.add(index);
            lesson.solved = lesson.filled.size === 5;
            renderLesson();
            target.querySelectorAll("button")[index]?.focus();
        });
        row.append(cell);
    }
    target.replaceChildren(row);
}

function renderMiniSudokuExercise(target) {
    const board = document.createElement("div");
    board.className = "tutorial-mini";
    for (const digit of [6, 3, 4, lesson.solved ? "7" : "?"]) {
        const cell = document.createElement("span");
        cell.textContent = digit;
        board.append(cell);
    }
    const sum = document.createElement("strong");
    sum.textContent = "20";
    board.append(sum);
    target.replaceChildren(board);
}

function addMiniSudokuInput(target) {
    const form = document.createElement("form");
    form.className = "tutorial-answer";
    const answer = document.createElement("input");
    answer.type = "text";
    answer.inputMode = "numeric";
    answer.maxLength = 1;
    answer.value = lesson.answer;
    answer.setAttribute("aria-label", pick(["Fehlende Zahl", "Missing number"]));
    const check = document.createElement("button");
    check.type = "submit";
    check.textContent = copy("check");
    answer.disabled = check.disabled = lesson.solved;
    form.append(answer, check);
    form.addEventListener("submit", (event) => {
        event.preventDefault();
        lesson.answer = answer.value.trim();
        lesson.solved = lesson.answer === "7";
        lesson.wrong = !lesson.solved;
        renderLesson();
        (lesson.solved ? $("tutorial-next") : target.querySelector("input")).focus();
    });
    target.append(form);
}

function gradePractice(correct) {
    lesson.solved = correct;
    lesson.wrong = !correct;
    renderLesson();
    const next = $("tutorial-next");
    const retry = $("tutorial-interaction").firstElementChild || $("tutorial-art").querySelector("button");
    (correct ? next : retry)?.focus();
}

function renderLesson() {
    const { puzzle, step, solved, wrong, bridges } = lesson;
    const exercise = practiceFor(puzzle.id);
    $("tutorial-title").textContent = `${copy("tutorialTitle")} · ${pick(puzzle.title)}`;
    $("tutorial-progress").textContent = pick([`Schritt ${step + 1} von 3`, `Step ${step + 1} of 3`]);
    const art = $("tutorial-art");
    const isBridge = puzzle.id === "pontifex-hashikake" && step > 0;
    const isPaint = puzzle.id === "bild-nonogramm" && step > 0;
    const isMini = puzzle.id === "mini-sudoku" && step > 0;
    if (isBridge) renderBridgeExercise(art);
    else if (isPaint) renderPaintExercise(art);
    else if (isMini) renderMiniSudokuExercise(art);
    else if (step > 0 && exercise?.rows) renderPracticeDiagram(art, exercise, solved, step === 1, gradePractice);
    else renderPreview(art, puzzle);

    const examplePrompt = exercise?.prompt ? pick(exercise.prompt) : pick(puzzle.question);
    $("tutorial-instruction").textContent = step === 0 ? pick(puzzle.rules) : step === 2 ?
        (exercise?.why ? pick(exercise.why) : copy("tutorialReady")) :
        isBridge ? copy("bridgeGoal") : isPaint ? copy("paintFive") : examplePrompt;
    const feedback = $("tutorial-feedback");
    feedback.dataset.result = wrong ? "retry" : solved ? "success" : "";
    feedback.textContent = step !== 1 ? "" : isBridge ?
        bridges === 2 ? copy("bridgeDone") : bridges === 1 ? copy("bridgeOne") : "" :
        (solved ? copy("correct") : wrong ? copy("tryAgain") : "");

    const interaction = $("tutorial-interaction");
    interaction.className = "tutorial-options";
    interaction.replaceChildren();
    if (step === 1 && isMini) addMiniSudokuInput(interaction);
    if (step === 1 && !isBridge && !isPaint && !isMini && !exercise?.targets) {
        const choices = exercise?.choices || [puzzle.correct, puzzle.other];
        const indices = puzzle.id.length % 2 ? [0, 1] : [1, 0];
        for (const index of indices) {
            const option = document.createElement("button");
            option.type = "button";
            option.textContent = pick(choices[index]);
            option.classList.toggle("accent", solved && index === 0);
            option.disabled = solved;
            option.addEventListener("click", () => gradePractice(index === 0));
            interaction.append(option);
        }
    }
    $("tutorial-next").disabled = step === 1 && !solved;
    $("tutorial-next").textContent = copy(step === 2 ? "done" : "next");
}

$("puzzle-categories").addEventListener("click", (event) => {
    const filter = event.target.closest("[data-category]");
    if (!filter) return;
    category = filter.dataset.category;
    for (const button of filter.parentElement.children) button.setAttribute("aria-pressed", String(button === filter));
    renderCatalog();
});
$("puzzle-time").addEventListener("change", renderCatalog);
search.addEventListener("input", renderCatalog);
search.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && matches.length) choosePuzzle(matches[0]);
});
$("puzzle-cards").addEventListener("click", (event) => {
    const card = event.target.closest("[data-puzzle]");
    if (card) choosePuzzle(byId.get(card.dataset.puzzle));
});
for (const id of ["random-puzzle", "another-random", "setup-random"]) {
    $(id).addEventListener("click", randomPuzzle);
}
$("clear-filters").addEventListener("click", () => {
    category = "all";
    search.value = "";
    $("puzzle-time").value = "any";
    renderFilters();
    renderCatalog();
    search.focus();
});
$("back-to-catalog").addEventListener("click", showCatalog);
$("resume-puzzle").addEventListener("click", showGame);
$("home-link").addEventListener("click", (event) => {
    event.preventDefault();
    showCatalog();
});
$("another-puzzle").addEventListener("click", () => choosePuzzle(current?.puzzle));
$("language-toggle").addEventListener("click", () => setLanguage(locale() === "de" ? "en" : "de"));
$("settings-toggle").addEventListener("click", async () => {
    $("settings-toggle").disabled = true;
    const ready = await startEngine();
    $("settings-toggle").disabled = false;
    if (ready) {
        engineIsReady = true;
        openSettings();
    } else {
        $("message-title").textContent = copy("settings");
        $("message-text").textContent = $("startup").querySelector("p").textContent;
        $("message-cancel").hidden = true;
        $("message-ok").textContent = "OK";
        $("message-dialog").showModal();
    }
});
setup.addEventListener("cancel", (event) => {
    if (generationPending) event.preventDefault();
});
document.querySelector("[data-close='puzzle-setup']").addEventListener("click", () => setup.close());
$("setup-tutorial").addEventListener("click", () => {
    if (chosen) startLesson(chosen);
});
tutorialDialog.addEventListener("cancel", (event) => { event.preventDefault(); finishLesson(); });
$("tutorial-close").addEventListener("click", finishLesson);
$("tutorial-skip").addEventListener("click", finishLesson);
$("tutorial-reset").addEventListener("click", () => {
    Object.assign(lesson, { step: 0, solved: false, wrong: false, bridges: 0, filled: new Set(), answer: "" });
    renderLesson();
});
$("tutorial-next").addEventListener("click", () => {
    if (lesson.step === 2) finishLesson();
    else {
        lesson.step++;
        renderLesson();
        const first = $("tutorial-interaction").querySelector("input, button") || $("tutorial-art").querySelector("button:not(:disabled)");
        (first || $("tutorial-next")).focus();
    }
});
document.addEventListener("pointerdown", (event) => {
    for (const menu of document.querySelectorAll(".game-menu[open]")) {
        if (!menu.contains(event.target)) menu.open = false;
    }
});
document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || document.querySelector("dialog[open]")) return;
    const menu = document.querySelector(".game-menu[open]");
    if (menu) {
        event.stopPropagation();
        menu.open = false;
        menu.querySelector("summary").focus();
    }
}, true);

changeLanguage(locale());
applyLocale();
