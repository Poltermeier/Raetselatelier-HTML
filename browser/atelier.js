import { currentPuzzleId, onesId } from "./puzzle-ids.js?v=a0908d58";
import { renderSimulation, setSimulation } from "./decision-simulation.js?v=752c6264";
import { notepad } from "./notepad.js?v=7a1c843f";
import puzzles from "./catalog-data.js?v=995e2739";
import { preview } from "./previews.js?v=ab9936b5";
import { categories, changeLanguage, copy, locale, pick, translate } from "./language.js?v=cfef4fb5";
import { englishRules } from "./game-rules.js?v=94d041aa";
import { cancelGeneration, openSettings, openShared, refreshLanguage, resumePuzzle, selectPuzzle, startEngine } from "./interface.js?v=6a1a8e6b";
import { miniPuzzleFor } from "./tutorial-examples.js?v=6a73f944";
import { renderSteps, stepsFor } from "./tutorial-steps.js?v=b0b599a3";
import { questions, readProfile, recommend, startLevels } from "./recommendations.js?v=62e73828";
import { currentPlayProgress, playWeights, recordPuzzleSolved, renderStatistics, startPuzzleStatistics, typeProgress, updatePlayClock, useAssistance } from "./statistics.js?v=7c393de4";
import { dailyPuzzle, dateOf, firstDay, isPlayable, recordDay, solvedDays, streak, today } from "./daily.js?v=6bbb8554";
import { savegames } from "./savegames.js?v=4690c408";
import { searchPuzzles } from "./search.js?v=a2286f7d";
import { readShareLink, shareUrl } from "./share.js?v=62c68fec";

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
let onlyNew = false;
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
savegames.load(byId);
let restoring = null;
let launch = null;
let profile = readProfile(stored("interests", null));
let recommended = [];
// Questions that are open right now: { step, editing, draft }. New visitors see them on the page, without a dialog.
let survey = profile || typeProgress().played.size || savegames.list().length || favorites.size ? null : newSurvey();
// The answer about difficulty sets the first level until the player picks another one.
let suggestLevel = true;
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
    time.setAttribute("aria-label", copy("time"));
    $("only-new").setAttribute("aria-pressed", String(onlyNew));
}

function filtersActive() {
    return category !== "all" || onlyNew || $("puzzle-time").value !== "any" || search.value.trim() !== "";
}

function sortByTitle(entries) {
    const collator = new Intl.Collator(locale(), { sensitivity: "base" });
    return entries.sort((a, b) => collator.compare(pick(a.title), pick(b.title)));
}

function renderCatalog() {
    const duration = $("puzzle-time").value;
    const progress = typeProgress();
    const entries = puzzles.filter((puzzle) => (category === "all" || puzzle.tags.includes(category)) &&
        durationMatches(puzzle.minutes, duration) && (!onlyNew || !progress.played.has(puzzle.id)));
    matches = sortByTitle(searchPuzzles(entries.map((puzzle) => [puzzle, [
        puzzle.id.replaceAll("-", " "), ...puzzle.title, puzzle.aliases, ...puzzle.tags.flatMap((tag) => categories[tag]),
    ].join(" ")]), search.value));
    $("random-label").textContent = filtersActive() && matches.length ?
        pick([`Zufall aus ${matches.length} Rätseln`, `Random from ${matches.length} puzzles`]) : copy("random");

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
        if (progress.solved.has(puzzle.id)) {
            const mark = document.createElement("span");
            mark.className = "card-solved";
            mark.setAttribute("role", "img");
            mark.setAttribute("aria-label", copy("solvedBefore"));
            mark.title = copy("solvedBefore");
            mark.textContent = "✓";
            title.append(" ", mark);
        }
        const meta = document.createElement("span");
        meta.className = "card-meta";
        const tags = document.createElement("span");
        tags.className = "card-tags";
        tags.textContent = puzzle.tags.filter((tag, index) => tag !== "long" || index === 0).map((tag) => pick(categories[tag])).join(" · ");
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
    button.addEventListener("click", () => {
        if (button.dataset.resume) resumeGame(puzzle.id);
        else choosePuzzle(puzzle);
    });
    return button;
}

function resumeEntry({ id, difficulty = "", played = 0, daily }) {
    const puzzle = byId.get(id);
    const button = personalPuzzle(puzzle);
    const minutes = Math.floor(played / 60000);
    const details = [daily ? copy("daily") : "", translate(difficulty.charAt(0).toUpperCase() + difficulty.slice(1)),
        minutes > 0 ? pick([`${minutes} Min. gespielt`, `${minutes} min played`]) : ""].filter(Boolean).join(" · ");
    fillPersonalEntry(button, puzzle, "", details);
    button.dataset.resume = id;
    return button;
}

function renderPersonal() {
    const live = current && !current.completed && { id: current.puzzle.id, difficulty: current.difficulty, daily: current.daily,
        played: currentPlayProgress()?.played };
    const games = savegames.list().filter(({ id }) => id !== live?.id);
    if (live) games.unshift(live);
    $("catalog-personal").hidden = !games.length && !favorites.size;
    $("resume-section").hidden = !games.length;
    $("resume-puzzles").replaceChildren(...games.map(resumeEntry));
    $("favorites-section").hidden = !favorites.size;
    const entries = sortByTitle([...favorites].map((id) => byId.get(id)));
    $("favorite-puzzles").replaceChildren(...entries.map((entry) => withFavorite(personalPuzzle(entry), entry)));
}

function newSurvey() {
    const { interests = [], time = null, level = null } = profile || {};
    return { step: 0, editing: Boolean(profile), draft: { interests: [...interests], time, level } };
}

const surveySteps = [["interests", "interestQuestion"], ["time", "timeQuestion"], ["level", "levelQuestion"]];

function questionField([name, title], draft) {
    const several = name === "interests";
    const field = document.createElement("fieldset");
    const legend = document.createElement("legend");
    legend.textContent = copy(title);
    if (several) {
        const note = document.createElement("small");
        note.textContent = copy("interestSeveral");
        legend.append(" ", note);
    }
    const options = document.createElement("div");
    options.className = "interest-options";
    for (const [value, label] of Object.entries(questions[name])) {
        const choice = document.createElement("label");
        const input = document.createElement("input");
        input.type = "checkbox";
        input.name = name;
        input.value = value;
        input.checked = several ? draft.interests.includes(value) : draft[name] === value;
        input.addEventListener("change", () => {
            if (several) {
                // "A bit of everything" stands on its own.
                const others = value === "any" ? [] : draft.interests.filter((id) => id !== value && id !== "any");
                draft.interests = input.checked ? [...others, value] : others;
            } else draft[name] = input.checked ? value : null;
            for (const other of options.querySelectorAll("input")) {
                other.checked = several ? draft.interests.includes(other.value) : draft[name] === other.value;
            }
            updateSurveyActions();
        });
        const text = document.createElement("span");
        text.textContent = pick(label);
        choice.append(input, text);
        options.append(choice);
    }
    field.append(legend, options);
    return field;
}

function updateSurveyActions() {
    const { step, editing, draft } = survey;
    const answer = draft[surveySteps[step][0]];
    const last = editing || step === surveySteps.length - 1;
    $("interest-next").textContent = copy(last ? "interestShow" : answer?.length ? "next" : "interestNoAnswer");
}

/** The questions, the suggestions, or only a small button that opens the questions. */
function renderRecommendations() {
    const searching = search.value.trim() !== "";
    const visible = !survey && profile && !profile.hidden;
    $("interest-questions").hidden = !survey || searching;
    $("recommended-section").hidden = !visible || searching;
    $("recommend-start").hidden = Boolean(survey || visible);
    if (survey) {
        const { step, editing, draft } = survey;
        const steps = editing ? surveySteps : [surveySteps[step]];
        const change = editing && !profile.hidden;
        $("interest-title").textContent = copy(change ? "recommendEdit" : "interestTitle");
        $("interest-intro").textContent = change ? copy("interestEditIntro") : step ?
            pick([`Frage ${step + 1} von 3`, `Question ${step + 1} of 3`]) : copy("interestIntro");
        $("interest-fields").replaceChildren(...steps.map((entry) => questionField(entry, draft)));
        $("interest-skip").textContent = copy(editing ? "cancel" : "skip");
        $("interest-back").hidden = editing || step === 0;
        $("interest-hide").hidden = !change;
        updateSurveyActions();
    }
    if (visible) {
        const answers = [...profile.interests.map((id) => questions.interests[id]), questions.time[profile.time],
            questions.level[profile.level]].filter(Boolean);
        $("recommended-basis").textContent = answers.length ? answers.map(pick).join(" · ") : copy("recommendMix");
        $("recommended-puzzles").replaceChildren(...recommended.map(recommendedCard));
    }
}

function recommendedCard({ puzzle, interest, discovery }) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "recommended-card";
    button.dataset.recommended = puzzle.id;
    button.setAttribute("aria-haspopup", "dialog");
    const art = document.createElement("span");
    art.className = "recommended-art";
    art.append(preview(puzzle, locale()));
    const body = document.createElement("span");
    body.className = "recommended-body";
    const reason = document.createElement("small");
    reason.textContent = discovery ? copy("recommendNew") : pick(questions.interests[interest]);
    if (discovery) button.dataset.discovery = "";
    const title = document.createElement("strong");
    title.textContent = pick(puzzle.title);
    const time = document.createElement("small");
    time.textContent = estimate(puzzle);
    body.append(reason, title, time);
    button.append(art, body);
    button.addEventListener("click", () => choosePuzzle(puzzle));
    return withFavorite(button, puzzle);
}

/** Pick new suggestions. They change with the answers and once a week, never while someone is looking at them. */
function updateRecommendations() {
    recommended = profile && !profile.hidden ? recommend(puzzles, profile, {
        weights: playWeights(), favorites, round: Math.floor(Date.now() / 604_800_000),
    }) : [];
}

function saveProfile(value) {
    profile = readProfile(value);
    store("interests", profile);
    suggestLevel = true;
    survey = null;
    updateRecommendations();
    renderRecommendations();
}

/** Keep the place on the page and move the focus to what replaced the pressed button. */
function showRecommendations(target) {
    const heading = target ?? $(survey ? "interest-title" : profile && !profile.hidden ? "recommended-title" : "recommend-start");
    heading.focus({ preventScroll: true });
    heading.scrollIntoView({ block: "nearest" });
}

function moveSurvey(step) {
    survey.step = step;
    renderRecommendations();
    showRecommendations($("interest-fields").querySelector("input"));
}

$("interest-questions").addEventListener("submit", (event) => {
    event.preventDefault();
    if (!survey.editing && survey.step < surveySteps.length - 1) moveSurvey(survey.step + 1);
    else {
        saveProfile(survey.draft);
        showRecommendations();
    }
});
$("interest-back").addEventListener("click", () => moveSurvey(survey.step - 1));
$("interest-skip").addEventListener("click", () => {
    const { editing, draft } = survey;
    if (editing) {
        survey = null;
        renderRecommendations();
    // Answers given so far still count. Without any, only the small button stays.
    } else saveProfile({ ...draft, hidden: !draft.interests.length && !draft.time && !draft.level });
    showRecommendations();
});
$("interest-hide").addEventListener("click", () => {
    saveProfile({ ...profile, hidden: true });
    showRecommendations();
});
for (const id of ["recommended-edit", "recommend-start"]) {
    $(id).addEventListener("click", () => {
        survey = newSurvey();
        renderRecommendations();
        showRecommendations();
    });
}

const themes = { light: ["Hell", "Light"], dark: ["Dunkel", "Dark"], auto: ["Automatisch", "Automatic"] };
const darkScheme = matchMedia("(prefers-color-scheme: dark)");

function applyTheme(choice) {
    const theme = choice === "auto" ? (darkScheme.matches ? "dark" : "light") : choice;
    const root = document.documentElement;
    root.dataset.themeChoice = choice;
    if (root.dataset.theme !== theme) {
        root.dataset.theme = theme;
        document.querySelector('meta[name="theme-color"]').content = theme === "dark" ? "#141c18" : "#f6f3eb";
        document.dispatchEvent(new Event("atelier:theme"));
    }
    updateThemeToggle();
}

darkScheme.addEventListener("change", () => {
    if (document.documentElement.dataset.themeChoice === "auto") applyTheme("auto");
});

function nextTheme() {
    const names = Object.keys(themes);
    return names[(names.indexOf(document.documentElement.dataset.themeChoice) + 1) % names.length];
}

function updateThemeToggle() {
    const choice = document.documentElement.dataset.themeChoice;
    const button = $("theme-toggle");
    button.setAttribute("aria-label", `${copy("appearance")}: ${pick(themes[choice])}`);
    button.title = `${copy("appearance")}: ${pick(themes[choice])} · ${copy("next")}: ${pick(themes[nextTheme()])}`;
}

$("theme-toggle").addEventListener("click", () => {
    const choice = nextTheme();
    try { localStorage.setItem("simons-raetselatelier.theme", choice); } catch { /* Optional storage. */ }
    applyTheme(choice);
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
    renderRecommendations();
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
    if (launchDialog.open) renderLaunch();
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
        selectPuzzle(puzzle.id, true, startLevel());
    } else {
        startEngine().then((ready) => {
            engineIsReady = ready;
            if (ready && setup.open && selectionRequested === puzzle.id) selectPuzzle(puzzle.id, true, startLevel());
        });
    }
}

function startLevel() {
    return suggestLevel && profile && !profile.hidden && startLevels[profile.level] || null;
}

function randomPuzzle() {
    const previous = setup.open ? chosen : current?.puzzle;
    // Active filters limit the draw. Without matches it falls back to the whole catalog.
    const source = matches.length ? matches : puzzles;
    const others = source.filter((puzzle) => puzzle !== previous);
    const pool = others.length ? others : source;
    choosePuzzle(pool[Math.floor(Math.random() * pool.length)], { random: true });
}

function showCatalog() {
    if (game.hidden) return;
    game.hidden = true;
    catalog.hidden = false;
    updatePlayClock({ save: true });
    if (current && !current.completed) savegames.update(current.puzzle.id, currentPlayProgress());
    renderPersonal();
    renderCatalog();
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
    for (const id of ["hint", "undo", "redo", "notes"]) {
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

    const share = document.createElement("button");
    share.type = "button";
    share.id = "game-share";
    share.dataset.copy = "share";
    share.textContent = copy("share");
    share.addEventListener("click", () => {
        more.open = false;
        sharePuzzle();
    });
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
    more.lastElementChild.append(share, pin, feedback);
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
    details.addEventListener("click", () => {
        const visible = game.dataset.detailsHidden === "true";
        setGameDetailsVisible(visible);
        rememberCollapsedRules(current.puzzle.id, !visible);
    });
    const notes = document.createElement("button");
    notes.id = "game-notepad";
    notes.type = "button";
    notes.dataset.copy = "notepad";
    notes.textContent = copy("notepad");
    notes.setAttribute("aria-haspopup", "dialog");
    notes.addEventListener("click", () => {
        more.open = false;
        notepad.open();
    });
    toolbar.append(help, details, notes, more);
    const narrow = matchMedia("(max-width: 640px)");
    const placeNotes = () => narrow.matches ? more.lastElementChild.prepend(notes) : more.before(notes);
    narrow.addEventListener("change", placeNotes);
    placeNotes();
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

/** Puzzle types whose rules the player closed last. All others start with their rules open. */
const collapsedIds = stored("collapsed-rules", []);
const collapsedRules = new Set(Array.isArray(collapsedIds) ? collapsedIds.map(currentPuzzleId).filter((id) => byId.has(id)) : []);

function rememberCollapsedRules(id, collapsed) {
    if (collapsed) collapsedRules.add(id);
    else collapsedRules.delete(id);
    store("collapsed-rules", [...collapsedRules]);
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
    $("game-share").hidden = !current.share;
    const history = !["chess-match", "popout", "strategy-game", "symbol-duel", "sequence", "maze-game", "memory-game", "abalone", "hearts"].includes(kind);
    $("game-tool-undo").hidden = $("game-tool-redo").hidden = !history;
    updateBranchButtons();
    // Keep unavailable actions out of menus while leaving their native commands intact.
    for (const name of ["game-solution", "game-reset", "game-export"]) {
        const widget = boardWidgets.get(name);
        if (widget) widget.element.hidden = widget.input.disabled;
    }
}

function updateBranchButtons() {
    for (const name of ["game-branch", "game-branch-keep"]) {
        const widget = boardWidgets.get(name);
        if (widget) widget.element.hidden = widget.input.disabled;
    }
}
// The assumption starts or ends while the menu is closed, so refresh its entries when it opens.
document.addEventListener("toggle", (event) => {
    if (event.target.classList?.contains("game-menu") && event.target.open) updateBranchButtons();
}, true);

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

$("setup-options").addEventListener("click", (event) => {
    if (event.target.closest(".tk-role-setup-difficulty-options button")) suggestLevel = false;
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
    $("launch-start").disabled = $("launch-tutorial").disabled = busy ;
    launchDialog.querySelector(".dialog-close").disabled = busy;
    $("launch-loading").hidden = !busy;
    $("launch-cancel").hidden = true;
    for (const day of $("daily-days").querySelectorAll("button")) day.disabled = busy || !isPlayable(day.dataset.day);
});
document.addEventListener("atelier:generation-cancellable", () => {
    $("setup-loading-cancel").hidden = !setup.open;
    $("resume-feedback-cancel").hidden = !restoring;
    $("launch-cancel").hidden = !launchDialog.open;
});
document.addEventListener("atelier:puzzle", ({ detail: [id, difficulty, kind, meta, rules, key, restored, metrics, share] }) => {
    const puzzle = byId.get(id);
    if (!puzzle) return;
    const previous = restored ? savegames.get(id) : null;
    const daily = restored ? previous?.daily : launch?.started ? launch.daily : undefined;
    notepad.start(key, restored);
    setSimulation(null);
    current = { puzzle, difficulty, kind, meta, rules, key, metrics, share, daily, completed: false };
    startPuzzleStatistics(id, key, previous);
    if (!restored) savegames.drop(id);
    restoring = null;
    $("resume-feedback").hidden = true;
    $("resume-restart").hidden = true;
    rememberTutorial(puzzle);
    setGameDetailsVisible(true);
    updateGameDetails();
    if (setup.open) setup.close();
    if (launchDialog.open) launchDialog.close();
    showGame();
    if (collapsedRules.has(id)) {
        // The page is visible now, so the height of the rules can be measured for the board.
        setGameDetailsVisible(false);
        // Small screens start with the plain board height, which fits on one screen.
        if (matchMedia("(max-width: 640px)").matches) game.style.removeProperty("--puzzle-details-space");
    }
});

document.addEventListener("atelier:decision-simulation", ({ detail }) => setSimulation(detail));

document.addEventListener("atelier:assistance", ({ detail }) => {
    useAssistance(detail);
    if (current?.key === detail) savegames.update(current.puzzle.id, currentPlayProgress());
});
document.addEventListener("atelier:progress", ({ detail: [id, difficulty, snapshot] }) => {
    if (current?.puzzle.id !== id || current.completed) return;
    savegames.put({ id, difficulty, snapshot, daily: current.daily, ...currentPlayProgress() });
});
let incompatibleId = null;
document.addEventListener("atelier:resume-failed", ({ detail }) => {
    const incompatible = detail === "incompatible";
    incompatibleId = incompatible ? restoring : null;
    restoring = null;
    $("resume-feedback").hidden = false;
    $("resume-feedback").textContent = incompatible ? copy("resumeIncompatible") : translate(detail);
    $("resume-restart").hidden = !incompatible;
});
$("resume-restart").addEventListener("click", () => {
    const puzzle = byId.get(incompatibleId);
    savegames.drop(incompatibleId);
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
        savegames.drop(current.puzzle.id);
        if (current.daily) recordDay(current.daily);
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
    return { puzzle, step: 0, solved: false, wrong: false, bridges: 0, exercise: stepsFor(puzzle.id),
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

function gradePractice(correct) {
    lesson.solved = correct === true;
    lesson.wrong = correct === false;
    renderLesson();
    const next = $("tutorial-next");
    const retry = $("tutorial-interaction").firstElementChild || $("tutorial-art").querySelector(".lesson-hint") ||
        $("tutorial-art").querySelector("button:enabled, select:enabled");
    (correct ? next : retry)?.focus();
}

function renderLesson() {
    const { puzzle, step, solved, wrong, bridges } = lesson;
    const exercise = lesson.exercise;
    const miniPuzzle = miniPuzzleFor(puzzle.id);
    const guided = exercise || puzzle.id === "pontifex-hashikake";
    $("tutorial-title").textContent = `${copy("tutorialTitle")} · ${pick(puzzle.title)}`;
    const stages = [["Spielidee", "Game idea"], ["Ausprobieren", "Try it"], ["Lösungsweg", "How it works"]];
    const format = exercise ? pick(stages[step]) :
        copy(miniPuzzle ? "tutorialMini" : guided ? "tutorialGuided" : "tutorialQuestion");
    $("tutorial-progress").textContent = `${format} · ${pick([`Schritt ${step + 1} von 3`, `Step ${step + 1} of 3`])}`;
    const art = $("tutorial-art");
    art.classList.toggle("tutorial-mini-board", Boolean((miniPuzzle || exercise) && step > 0));
    const isBridge = puzzle.id === "pontifex-hashikake" && step > 0;
    if (step === 0) renderPreview(art, puzzle);
    else if (exercise) renderSteps(art, exercise, lesson.mini, gradePractice);
    else if (miniPuzzle) miniPuzzle.render(art, lesson.mini, step === 1 && !solved, gradePractice);
    else if (isBridge) renderBridgeExercise(art);
    else renderPreview(art, puzzle);

    const example = miniPuzzle || exercise;
    const prompt = lesson.mini.foundError ?
        ["Prüfe, welche Mengen sich überschneiden dürfen.", "Check which sets are allowed to overlap."] :
        exercise?.steps[lesson.mini.pos ?? 0]?.prompt || miniPuzzle?.prompt || puzzle.question;
    $("tutorial-instruction").textContent = step === 0 ? pick(puzzle.rules) : step === 2 ?
        (isBridge ? pick(["Zwei Brücken erfüllen beide Inselzahlen. Für weitere Brücken bleibt keine freie Verbindung.",
            "Two bridges satisfy both islands. Neither island needs another connection."]) :
            example?.why ? pick(example.why) : copy("tutorialReady")) :
        isBridge ? copy("bridgeGoal") : exercise && solved ?
            pick(["Geschafft! Sieh dir die Lösung an und gehe weiter.", "Solved! Review the result and continue."]) : pick(prompt);
    const feedback = $("tutorial-feedback");
    feedback.dataset.result = wrong ? "retry" : solved ? "success" : "";
    feedback.textContent = step !== 1 ? "" : isBridge ?
        bridges === 2 ? copy("bridgeDone") : bridges === 1 ? copy("bridgeOne") : "" :
        solved ? copy("correct") : wrong && lesson.mini.misses >= 2 ?
            pick(["Versuche die markierte Taste.", "Try the highlighted button."]) :
            wrong ? copy("tryAgain") : "";

    const interaction = $("tutorial-interaction");
    interaction.className = "tutorial-options";
    interaction.replaceChildren();
    if (step === 1 && !miniPuzzle && !guided) {
        const choices = [puzzle.correct, puzzle.other];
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
$("only-new").addEventListener("click", () => {
    onlyNew = !onlyNew;
    renderFilters();
    renderCatalog();
});
search.addEventListener("input", () => {
    renderCatalog();
    renderRecommendations();
});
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
    onlyNew = false;
    search.value = "";
    $("puzzle-time").value = "any";
    renderFilters();
    renderCatalog();
    renderRecommendations();
    search.focus();
});
$("back-to-catalog").addEventListener("click", showCatalog);
async function resumeGame(id) {
    if (current && !current.completed && current.puzzle.id === id) {
        showGame();
        return;
    }
    const saved = savegames.get(id);
    if (restoring || generationPending) return;
    restoring = id;
    $("resume-restart").hidden = true;
    $("resume-feedback").hidden = false;
    $("resume-feedback").textContent = copy("generating");
    engineIsReady = await startEngine();
    if (engineIsReady && saved) resumePuzzle(saved.snapshot);
    else document.dispatchEvent(new CustomEvent("atelier:resume-failed", {
        detail: saved ? "Der Spielstand konnte nicht geladen werden." : "incompatible",
    }));
}

const launchDialog = $("launch-dialog");
let calendarMonth = today().slice(0, 7);

function capitalized(level) {
    return translate(level.charAt(0).toUpperCase() + level.slice(1));
}

function renderLaunch() {
    const { link: [id, level], daily } = launch;
    const puzzle = byId.get(id);
    $("launch-title").textContent = daily ? copy("daily") : copy("sharedPuzzle");
    $("launch-puzzle").textContent = pick(puzzle.title);
    const date = daily && new Intl.DateTimeFormat(locale(), { dateStyle: "long", timeZone: "UTC" }).format(new Date(daily));
    $("launch-details").textContent = [date, capitalized(level), estimate(puzzle),
        daily && solvedDays().has(daily) ? copy("daySolved") : ""].filter(Boolean).join(" · ");
    renderPreview($("launch-preview"), puzzle);
    $("daily-calendar").hidden = !daily;
    if (daily) renderCalendar();
}

function renderCalendar() {
    const [year, month] = calendarMonth.split("-").map(Number);
    const first = Date.UTC(year, month - 1, 1);
    const days = new Date(Date.UTC(year, month, 0)).getUTCDate();
    const solved = solvedDays();
    const long = new Intl.DateTimeFormat(locale(), { dateStyle: "long", timeZone: "UTC" });
    $("daily-month").textContent = new Intl.DateTimeFormat(locale(), { month: "long", year: "numeric", timeZone: "UTC" }).format(first);
    $("daily-previous").disabled = calendarMonth <= firstDay.slice(0, 7);
    $("daily-next").disabled = calendarMonth >= today().slice(0, 7);
    const weekdays = Array.from({ length: 7 }, (_, i) => {
        const name = document.createElement("span");
        // 5 January 1970 was a Monday.
        name.textContent = new Intl.DateTimeFormat(locale(), { weekday: "short", timeZone: "UTC" }).format((4 + i) * 86_400_000);
        return name;
    });
    const buttons = Array.from({ length: days }, (_, i) => {
        const date = dateOf(Math.round(first / 86_400_000) + i);
        const button = document.createElement("button");
        button.type = "button";
        button.dataset.day = date;
        button.textContent = i + 1;
        button.disabled = generationPending || !isPlayable(date);
        button.classList.toggle("day-solved", solved.has(date));
        button.setAttribute("aria-pressed", String(date === launch.daily));
        if (date === today()) button.setAttribute("aria-current", "date");
        button.setAttribute("aria-label", long.format(new Date(date)) + (solved.has(date) ? `, ${copy("daySolved")}` : ""));
        if (!i) button.style.gridColumnStart = (new Date(first).getUTCDay() + 6) % 7 + 1;
        return button;
    });
    $("daily-days").replaceChildren(...weekdays, ...buttons);
    const count = streak(solved);
    $("daily-streak").textContent = count > 1 ? pick([`${count} Tage in Folge gelöst`, `${count} days in a row`]) :
        pick([`${solved.size} Tagesrätsel gelöst`,
            `${solved.size} daily ${solved.size === 1 ? "puzzle" : "puzzles"} solved`]);
}

function openLaunch(next) {
    if (generationPending || restoring) return;
    launch = next;
    $("launch-feedback").textContent = "";
    $("launch-loading").hidden = $("launch-cancel").hidden = true;
    $("launch-start").disabled = $("launch-tutorial").disabled = false;
    renderLaunch();
    if (!launchDialog.open) launchDialog.showModal();
    updatePlayClock({ save: true });
}

function openDaily(date = today()) {
    calendarMonth = date.slice(0, 7);
    openLaunch({ link: dailyPuzzle(date), daily: date });
}

$("daily-puzzle").addEventListener("click", () => openDaily());
$("daily-days").addEventListener("click", (event) => {
    const day = event.target.closest("[data-day]")?.dataset.day;
    if (!day) return;
    openDaily(day);
    $("daily-days").querySelector(`[data-day="${day}"]`).focus();
});
for (const [id, step] of [["daily-previous", -1], ["daily-next", 1]]) {
    $(id).addEventListener("click", () => {
        const [year, month] = calendarMonth.split("-").map(Number);
        calendarMonth = new Date(Date.UTC(year, month - 1 + step, 1)).toISOString().slice(0, 7);
        renderCalendar();
    });
}
$("launch-start").addEventListener("click", async () => {
    const request = launch;
    if (game.hidden) catalogScroll = window.scrollY;
    request.started = true;
    $("launch-start").disabled = $("launch-tutorial").disabled = true;
    $("launch-loading").hidden = false;
    $("launch-loading").textContent = copy(engineIsReady ? "generating" : "engineLoading");
    engineIsReady = await startEngine();
    // The dialog may be closed or show another day by now.
    if (launch !== request || !launchDialog.open) return;
    $("launch-loading").textContent = copy("generating");
    if (engineIsReady) openShared(request.link);
    else document.dispatchEvent(new CustomEvent("atelier:shared-failed", { detail: "" }));
});
$("launch-tutorial").addEventListener("click", () => startLesson(byId.get(launch.link[0])));
$("launch-cancel").addEventListener("click", cancelGeneration);
launchDialog.addEventListener("cancel", (event) => {
    if (generationPending) {
        event.preventDefault();
        cancelGeneration();
    }
});
launchDialog.addEventListener("close", () => {
    launch = null;
    updatePlayClock({ action: true });
});
launchDialog.querySelector(".dialog-close").addEventListener("click", () => launchDialog.close());
document.addEventListener("atelier:shared-failed", ({ detail }) => {
    if (launch) launch.started = false;
    $("launch-loading").hidden = true;
    $("launch-start").disabled = $("launch-tutorial").disabled = false;
    $("launch-feedback").textContent = detail ? translate(detail) : copy("linkFailed");
});

function showMessage(title, text) {
    $("message-title").textContent = title;
    $("message-text").textContent = text;
    $("message-cancel").hidden = true;
    $("message-ok").textContent = "OK";
    $("message-dialog").showModal();
}

async function sharePuzzle() {
    const url = shareUrl(current.share);
    const title = `${pick(current.puzzle.title)} · ${capitalized(current.difficulty)}`;
    if (navigator.share && matchMedia("(pointer: coarse)").matches) {
        try {
            await navigator.share({ title, url });
            return;
        } catch (error) {
            if (error.name === "AbortError") return;
        }
    }
    try {
        await navigator.clipboard.writeText(url);
        showMessage(copy("linkCopied"), `${copy("linkHelp")}\n\n${url}`);
    } catch {
        showMessage(copy("share"), `${copy("linkManual")}\n\n${url}`);
    }
}

function openLinkedPuzzle() {
    const request = readShareLink(location.hash, byId);
    if (!request) return;
    history.replaceState(null, "", location.pathname + location.search);
    if (request.invalid) showMessage(copy("sharedPuzzle"), copy("linkFailed"));
    else openLaunch({ link: request.link });
}
window.addEventListener("hashchange", openLinkedPuzzle);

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
        showMessage(copy("settings"), $("startup").querySelector("p").textContent);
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
updateRecommendations();
applyLocale();
openLinkedPuzzle();
