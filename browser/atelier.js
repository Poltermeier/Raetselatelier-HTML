import { currentPuzzleId, onesId } from "./puzzle-ids.js";
import { renderSimulation, setSimulation } from "./decision-simulation.js?v=18";
import { notepad } from "./notepad.js?v=19";
import puzzles from "./catalog-data.js?v=20";
import { preview } from "./previews.js?v=20";
import { categories, changeLanguage, copy, locale, pick, translate } from "./language.js?v=34";
import { englishRules } from "./game-rules.js?v=37";
import { cancelGeneration, openSettings, refreshLanguage, resumePuzzle, selectPuzzle, startEngine } from "./interface.js?v=86";
import { miniPuzzleFor, practiceFor, renderPracticeDiagram } from "./tutorial-examples.js?v=33";
import { currentPlayProgress, recordPuzzleSolved, renderStatistics, startPuzzleStatistics, updatePlayClock, useAssistance } from "./statistics.js?v=31";


const $ = (id) => document.getElementById(id);
const byId = new Map(puzzles.map((puzzle) => [puzzle.id, puzzle]));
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
const settingsPrefix = "simons-raetselatelier.";

function stored(key, fallback) {
    try { return JSON.parse(localStorage.getItem(settingsPrefix + key)) ?? fallback; }
    catch { return fallback; }
}

function store(key, value) {
    try { localStorage.setItem(settingsPrefix + key, JSON.stringify(value)); }
    catch { /* The current session still works. */ }
}

const favoriteIds = stored("favorites", []);
const favorites = new Set(Array.isArray(favoriteIds) ? favoriteIds.map(currentPuzzleId).filter((id) => byId.has(id)) : []);
let checkpoint = stored("checkpoint", null);
if (checkpoint?.id) checkpoint.id = currentPuzzleId(checkpoint.id);
if (!byId.has(checkpoint?.id) || typeof checkpoint.snapshot !== "string") checkpoint = null;
let restoring = false;
game.dataset.pinToolbar = String(stored("pin-toolbar", false) === true);

const images = new IntersectionObserver((entries) => {
    for (const { target, isIntersecting } of entries) {
        if (!isIntersecting) continue;
        images.unobserve(target);
        renderPreview(target, byId.get(target.dataset.preview));
    }
}, { rootMargin: "260px" });

function renderPreview(target, puzzle) {
    const large = target.id === "setup-preview" && puzzle.id === onesId &&
        document.querySelector(".tk-role-setup-ones select")?.value === "6 × 6";
    target.replaceChildren(preview(large ? { ...puzzle, id: onesId + "-6x6" } : puzzle, locale()));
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

function sortByTitle(entries) {
    const collator = new Intl.Collator(locale(), { sensitivity: "base" });
    return entries.sort((a, b) => collator.compare(pick(a.title), pick(b.title)));
}

function renderCatalog() {
    const terms = folded(search.value.trim()).split(/\s+/).filter(Boolean);
    const duration = $("puzzle-time").value;
    matches = sortByTitle(puzzles.filter((puzzle) => {
        const names = [puzzle.id.replaceAll("-", " "), ...puzzle.title, puzzle.aliases,
                       ...puzzle.tags.flatMap((tag) => categories[tag])];
        return (category === "all" || puzzle.tags.includes(category)) &&
            durationMatches(puzzle.minutes, duration) &&
            terms.every((term) => folded(names.join(" ")).includes(term));
    }));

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
        return withFavorite(button, puzzle);
    });
    $("puzzle-cards").replaceChildren(...cards);
}

function favoriteLabel(button, puzzle) {
    const active = favorites.has(puzzle.id);
    button.textContent = active ? "♥" : "♡";
    button.setAttribute("aria-pressed", String(active));
    button.setAttribute("aria-label", `${copy(active ? "unfavorite" : "favorite")} · ${pick(puzzle.title)}`);
}

function withFavorite(entry, puzzle) {
    const card = document.createElement("div");
    card.className = "catalog-card";
    const favorite = document.createElement("button");
    favorite.className = "favorite-toggle";
    favorite.type = "button";
    favorite.dataset.favorite = puzzle.id;
    favoriteLabel(favorite, puzzle);
    favorite.addEventListener("click", () => {
        if (favorites.has(puzzle.id)) favorites.delete(puzzle.id);
        else favorites.add(puzzle.id);
        store("favorites", [...favorites]);
        renderPersonal();
        for (const button of catalog.querySelectorAll(`[data-favorite="${puzzle.id}"]`)) favoriteLabel(button, puzzle);
        if (!favorite.isConnected) catalog.querySelector(`[data-favorite="${puzzle.id}"]`)?.focus();
    });
    card.append(entry, favorite);
    return card;
}

function fillPersonalEntry(button, puzzle, label, details = "") {
    const copyBlock = document.createElement("span");
    if (label) {
        const eyebrow = document.createElement("small");
        eyebrow.textContent = label;
        copyBlock.append(eyebrow);
    }
    const title = document.createElement("strong");
    title.textContent = pick(puzzle.title);
    copyBlock.append(title);
    if (details) {
        const subtitle = document.createElement("small");
        subtitle.textContent = details;
        copyBlock.append(subtitle);
    }
    button.replaceChildren(preview(puzzle, locale()), copyBlock);
}

function personalPuzzle(puzzle) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "personal-entry";
    fillPersonalEntry(button, puzzle);
    button.addEventListener("click", () => choosePuzzle(puzzle));
    return button;
}

function renderPersonal() {
    const resume = $("resume-puzzle");
    const live = current && !current.completed;
    const puzzle = live ? current.puzzle : byId.get(checkpoint?.id);
    $("catalog-personal").hidden = !puzzle && !favorites.size;
    resume.hidden = !puzzle;
    if (puzzle) {
        const difficulty = (live ? current.difficulty : checkpoint.difficulty) || "";
        const played = live ? currentPlayProgress()?.played : checkpoint.played;
        const minutes = Math.floor((played || 0) / 60000);
        const details = [translate(difficulty.charAt(0).toUpperCase()+difficulty.slice(1)),
                         minutes > 0 ? pick([`${minutes} Min. gespielt`, `${minutes} min played`]) : ""].filter(Boolean).join(" · ");
        fillPersonalEntry(resume, puzzle, copy("resume"), details);
    }
    $("favorites-section").hidden = !favorites.size;
    const entries = sortByTitle([...favorites].map((id) => byId.get(id)));
    $("favorite-puzzles").replaceChildren(...entries.map((entry) => withFavorite(personalPuzzle(entry), entry)));
}

function updateThemeToggle() {
    const dark = document.documentElement.dataset.theme === "dark";
    const button = $("theme-toggle");
    button.setAttribute("aria-label", pick(["Dunkelmodus", "Dark mode"]));
    button.setAttribute("aria-pressed", String(dark));
    button.title = dark ? pick(["Zum hellen Modus wechseln", "Switch to light mode"])
        : pick(["Zum dunklen Modus wechseln", "Switch to dark mode"]);
}

$("theme-toggle").addEventListener("click", () => {
    const theme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = theme;
    document.querySelector('meta[name="theme-color"]').content = theme === "dark" ? "#141c18" : "#f6f3eb";
    try { localStorage.setItem("simons-raetselatelier.theme", theme); } catch { /* Optional storage. */ }
    updateThemeToggle();
    document.dispatchEvent(new Event("atelier:theme"));
});

const feedbackDialog = $("feedback-dialog");
feedbackDialog.append(document.querySelector(".feedback-contact").cloneNode(true));
feedbackDialog.querySelector(".dialog-close").onclick = () => feedbackDialog.close();
for (const button of document.querySelectorAll(".copy-email")) {
    const address = button.querySelector("strong");
    const status = button.nextElementSibling;
    button.addEventListener("click", async () => {
        try {
            await navigator.clipboard.writeText(address.textContent);
            status.textContent = copy("emailCopied");
        } catch {
            const selection = window.getSelection();
            selection.selectAllChildren(address);
            status.textContent = copy("emailManual");
        }
    });
}

function applyLocale() {
    for (const status of document.querySelectorAll(".feedback-contact [role=status]")) status.textContent = "";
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
    updateThemeToggle();
    renderFilters();
    renderCatalog();
    renderPersonal();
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
    renderSimulation();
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
        return new Set((entry?.slice(tutorialCookie.length + 1) || "").split(",").map(currentPuzzleId).filter((id) => byId.has(id)));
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
    if (generationPending || restoring || !puzzle) return;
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
    // The global random action draws from the entire catalog, even during a search.
    const pool = puzzles.filter((puzzle) => puzzle !== previous);
    choosePuzzle(pool[Math.floor(Math.random() * pool.length)], { random: true });
}

function showCatalog() {
    if (game.hidden) return;
    game.hidden = true;
    catalog.hidden = false;
    updatePlayClock({ save: true });
    if (checkpoint && current && !current.completed) {
        checkpoint = { ...checkpoint, ...currentPlayProgress() };
        store("checkpoint", checkpoint);
    }
    renderPersonal();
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
    const metrics = document.createElement("dl");
    metrics.id = "game-difficulty-metrics";
    technical.append(technicalTitle, technicalText, metrics);
    const pin = document.createElement("button");
    pin.type = "button";
    pin.className = "mobile-pin-toolbar";
    pin.dataset.copy = "pinToolbar";
    pin.textContent = copy("pinToolbar");
    pin.setAttribute("aria-pressed", game.dataset.pinToolbar);
    pin.addEventListener("click", () => {
        const enabled = game.dataset.pinToolbar !== "true";
        game.dataset.pinToolbar = String(enabled);
        pin.setAttribute("aria-pressed", String(enabled));
        store("pin-toolbar", enabled);
    });
    const feedback = document.createElement("button");
    feedback.type = "button";
    feedback.dataset.copy = "feedback";
    feedback.textContent = copy("feedback");
    feedback.setAttribute("aria-haspopup", "dialog");
    feedback.addEventListener("click", () => {
        more.open = false;
        more.querySelector("summary").focus();
        feedbackDialog.querySelector("[role=status]").textContent = "";
        feedbackDialog.showModal();
    });
    more.lastElementChild.append(pin, feedback);
    more.lastElementChild.append(technical);
    const details = document.createElement("button");
    details.id = "game-details-toggle";
    details.type = "button";
    details.setAttribute("aria-controls", "game-title game-rules-text");
    details.setAttribute("aria-pressed", "true");
    const info = document.createElement("span");
    info.className = "game-details-icon";
    info.setAttribute("aria-hidden", "true");
    info.textContent = "i";
    const detailsText = document.createElement("span");
    detailsText.dataset.copy = "puzzleDetails";
    detailsText.textContent = copy("puzzleDetails");
    details.append(info, detailsText);
    details.addEventListener("click", () => setGameDetailsVisible(game.dataset.detailsHidden === "true"));
    const notes = document.createElement("button");
    notes.id = "game-notepad";
    notes.type = "button";
    notes.dataset.copy = "notepad";
    notes.textContent = copy("notepad");
    notes.setAttribute("aria-haspopup", "dialog");
    notes.addEventListener("click", notepad.open);
    toolbar.append(help, details, notes, more);
    main.querySelector(".tk-role-board-holder").before(toolbar);
    toolbar.addEventListener("click", (event) => {
        if (event.target.closest(".tk-button")) {
            const menu = event.target.closest(".game-menu");
            if (menu) menu.open = false;
        }
    });
}

function gameDetailsToggleLabel() {
    const button = $("game-details-toggle");
    button.setAttribute("aria-label", copy("puzzleDetails"));
    button.title = copy(game.dataset.detailsHidden === "true" ? "showPuzzleDetails" : "hidePuzzleDetails");
}

function setGameDetailsVisible(visible) {
    if (!visible) {
        const height = ["game-title", "game-rules-text"].reduce((total, id) => {
            const element = $(id);
            const style = getComputedStyle(element);
            return total + element.getBoundingClientRect().height + (parseFloat(style.marginTop) || 0) + (parseFloat(style.marginBottom) || 0);
        }, 0);
        game.style.setProperty("--puzzle-details-space", `${Math.ceil(height)}px`);
    } else {
        game.style.removeProperty("--puzzle-details-space");
    }
    game.dataset.detailsHidden = String(!visible);
    $("game-details-toggle").setAttribute("aria-pressed", String(visible));
    gameDetailsToggleLabel();
}

function updateGameDetails() {
    gameDetailsToggleLabel();
    const { puzzle, meta, rules, kind } = current;
    $("game-tech-text").textContent = translate(meta);
    const metricsList = $("game-difficulty-metrics");
    metricsList.replaceChildren();
    if (current.metrics) {
        const m = current.metrics;
        const labels = {
            peer_elimination: ["Ausschluss durch feste Werte", "Peer elimination"],
            hidden_single: ["Einzige Position", "Hidden single"],
            local_constraint: ["Lokale Rätselregel", "Local puzzle rule"],
            hall_pairs: ["Kandidatenpaare", "Candidate pairs"],
        };
        const steps = m.forced_moves_available;
        const range = steps.length ? `${Math.min(...steps)}–${Math.max(...steps)}` : "0";
        const single = steps.filter(count => count === 1).length;
        const availability = pick([`${range} · ${single} von ${steps.length} Runden mit nur einem Schritt`,
            `${range} · ${single} of ${steps.length} rounds with only one move`]);
        const density = m.information_density === null ? "–" :
            new Intl.NumberFormat(locale(), { style: "percent", maximumFractionDigits: 1 }).format(m.information_density);
        const rows = [
            [["Schwierigste Technik", "Hardest technique"], m.hardest_technique ? pick(labels[m.hardest_technique]) : "–"],
            [["Tiefe der Schlusskette", "Deduction depth"], m.deduction_depth],
            [["Verfügbare nächste Schritte je Runde", "Available next moves per round"], availability],
            [["Engpässe", "Bottlenecks"], m.bottleneck_count],
            [["Schritte im Lösungsweg", "Proof steps"], m.proof_length],
            [["Vorgaben im Verhältnis zu offenen Feldern", "Givens relative to open fields"], density],
        ];
        for (const [label, value] of rows) {
            const term = document.createElement("dt");
            const description = document.createElement("dd");
            term.textContent = pick(label);
            description.textContent = String(value);
            metricsList.append(term, description);
        }
    }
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
    if (name === "title") {
        widget.element.id = "game-title";
        widget.element.tabIndex = -1;
    }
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

$("setup-options").addEventListener("change", (event) => {
    if (chosen?.id === onesId && event.target.closest(".tk-role-setup-ones")) {
        renderPreview($("setup-preview"), chosen);
    }
});
document.addEventListener("atelier:selected", ({ detail: id }) => {
    if (!setup.open || selectionRequested !== id) return;
    if (id === onesId) renderPreview($("setup-preview"), chosen);
    $("setup-controls").hidden = false;
    $("setup-start").hidden = false;
    $("setup-advanced").hidden = id === "schach";
});
document.addEventListener("atelier:generation", ({ detail: busy }) => {
    generationPending = busy;
    $("setup-loading").hidden = !busy;
    $("setup-loading-cancel").hidden = true;
    $("resume-feedback-cancel").hidden = true;
    setup.querySelector(".dialog-close").disabled = busy;
    $("setup-tutorial").disabled = busy;
    $("setup-random").disabled = busy;
});
document.addEventListener("atelier:generation-cancellable", () => {
    $("setup-loading-cancel").hidden = !setup.open;
    $("resume-feedback-cancel").hidden = !restoring;
});
document.addEventListener("atelier:puzzle", ({ detail: [id, difficulty, kind, meta, rules, key, restored, metrics] }) => {
    const puzzle = byId.get(id);
    if (!puzzle) return;
    const previous = restored ? checkpoint : null;
    notepad.start(key, restored);
    setSimulation(null);
    current = { puzzle, difficulty, kind, meta, rules, key, metrics, completed: false };
    startPuzzleStatistics(id, key, previous);
    if (!restored) {
        checkpoint = null;
        store("checkpoint", null);
    }
    restoring = false;
    $("resume-puzzle").disabled = false;
    $("resume-feedback").hidden = true;
    $("resume-restart").hidden = true;
    rememberTutorial(puzzle);
    setGameDetailsVisible(true);
    updateGameDetails();
    if (setup.open) setup.close();
    showGame();
});

document.addEventListener("atelier:decision-simulation", ({ detail }) => setSimulation(detail));

document.addEventListener("atelier:assistance", ({ detail }) => {
    useAssistance(detail);
    if (checkpoint && current?.key === detail) {
        checkpoint = { ...checkpoint, ...currentPlayProgress() };
        store("checkpoint", checkpoint);
    }
});
document.addEventListener("atelier:progress", ({ detail: [id, difficulty, snapshot] }) => {
    if (current?.puzzle.id !== id || current.completed) return;
    checkpoint = { id, difficulty, snapshot, ...currentPlayProgress() };
    store("checkpoint", checkpoint);
});
document.addEventListener("atelier:resume-failed", ({ detail }) => {
    restoring = false;
    const incompatible = detail === "incompatible";
    $("resume-puzzle").disabled = false;
    $("resume-feedback").hidden = false;
    $("resume-feedback").textContent = incompatible ? copy("resumeIncompatible") : translate(detail);
    $("resume-restart").hidden = !incompatible;
});
$("resume-restart").addEventListener("click", () => {
    const puzzle = byId.get(checkpoint?.id);
    checkpoint = null;
    store("checkpoint", null);
    $("resume-restart").hidden = true;
    $("resume-feedback").hidden = true;
    renderPersonal();
    if (puzzle) choosePuzzle(puzzle);
});
document.addEventListener("atelier:solved", ({ detail }) => {
    recordPuzzleSolved(detail);
    if (current?.key === detail) {
        notepad.finish(detail);
        current.completed = true;
        checkpoint = null;
        store("checkpoint", null);
    }
});
document.addEventListener("atelier:notepad-finished", ({ detail }) => notepad.finish(detail));
document.addEventListener("atelier:notepad-reset", ({ detail }) => notepad.start(detail));
$("notepad-dialog").addEventListener("close", () => updatePlayClock({ action: true }));
$("statistics-toggle").addEventListener("click", () => {
    $("statistics-dialog").showModal();
    renderStatistics(puzzles);
});
setup.addEventListener("close", () => updatePlayClock({ action: true }));

function newLesson(puzzle) {
    return { puzzle, step: 0, solved: false, wrong: false, bridges: 0, filled: new Set(), answer: "",
             mini: {}, choiceOrder: Math.random() < 0.5 ? [0, 1] : [1, 0] };
}

function startLesson(puzzle) {
    lesson = newLesson(puzzle);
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
    const retry = $("tutorial-interaction").firstElementChild || $("tutorial-art").querySelector("button:enabled, select:enabled");
    (correct ? next : retry)?.focus();
}

function renderLesson() {
    const { puzzle, step, solved, wrong, bridges } = lesson;
    const exercise = practiceFor(puzzle.id);
    const miniPuzzle = miniPuzzleFor(puzzle.id);
    const guided = Boolean(exercise?.targets ||
        ["pontifex-hashikake", "bild-nonogramm", "mini-sudoku"].includes(puzzle.id));
    $("tutorial-title").textContent = `${copy("tutorialTitle")} · ${pick(puzzle.title)}`;
    const format = copy(miniPuzzle ? "tutorialMini" : guided ? "tutorialGuided" : "tutorialQuestion");
    $("tutorial-progress").textContent = `${format} · ${pick([`Schritt ${step + 1} von 3`, `Step ${step + 1} of 3`])}`;
    const art = $("tutorial-art");
    art.classList.toggle("tutorial-mini-board", Boolean(miniPuzzle && step > 0));
    const isBridge = puzzle.id === "pontifex-hashikake" && step > 0;
    const isPaint = puzzle.id === "bild-nonogramm" && step > 0;
    const isMini = puzzle.id === "mini-sudoku" && step > 0;
    if (miniPuzzle && step > 0) miniPuzzle.render(art, lesson.mini, step === 1 && !solved, gradePractice);
    else if (isBridge) renderBridgeExercise(art);
    else if (isPaint) renderPaintExercise(art);
    else if (isMini) renderMiniSudokuExercise(art);
    else if (step > 0 && exercise?.rows) renderPracticeDiagram(art, exercise, solved, step === 1, gradePractice);
    else renderPreview(art, puzzle);

    const example = miniPuzzle || exercise;
    const examplePrompt = example?.prompt ? pick(example.prompt) : pick(puzzle.question);
    $("tutorial-instruction").textContent = step === 0 ? pick(puzzle.rules) : step === 2 ?
        (example?.why ? pick(example.why) : copy("tutorialReady")) :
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
    if (step === 1 && !miniPuzzle && !isBridge && !isPaint && !isMini && !exercise?.targets) {
        const choices = exercise?.choices || [puzzle.correct, puzzle.other];
        for (const index of lesson.choiceOrder) {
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
$("resume-puzzle").addEventListener("click", async () => {
    if (current && !current.completed) {
        showGame();
        return;
    }
    if (!checkpoint || restoring) return;
    restoring = true;
    $("resume-puzzle").disabled = true;
    $("resume-restart").hidden = true;
    $("resume-feedback").hidden = false;
    $("resume-feedback").textContent = copy("generating");
    engineIsReady = await startEngine();
    if (engineIsReady) resumePuzzle(checkpoint.snapshot);
    else document.dispatchEvent(new CustomEvent("atelier:resume-failed", {
        detail: "Der Spielstand konnte nicht geladen werden.",
    }));
});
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
for (const id of ["setup-loading-cancel", "resume-feedback-cancel"]) {
    $(id).addEventListener("click", cancelGeneration);
}
setup.addEventListener("cancel", (event) => {
    if (generationPending) {
        event.preventDefault();
        cancelGeneration();
    }
});
document.querySelector("[data-close='puzzle-setup']").addEventListener("click", () => setup.close());
$("setup-tutorial").addEventListener("click", () => {
    if (chosen) startLesson(chosen);
});
tutorialDialog.addEventListener("cancel", (event) => { event.preventDefault(); finishLesson(); });
$("tutorial-close").addEventListener("click", finishLesson);
$("tutorial-skip").addEventListener("click", finishLesson);
$("tutorial-reset").addEventListener("click", () => {
    lesson = newLesson(lesson.puzzle);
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
