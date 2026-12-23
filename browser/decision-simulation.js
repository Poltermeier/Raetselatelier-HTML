import { locale, pick } from "./language.js?v=340dd95f";

const section = document.getElementById("decision-simulation");
let experiment = null;
let tries = 1000;
let probability = 0;
let wins = null;
let summary;
let outcome;

function number(value, options) {
    return new Intl.NumberFormat(locale(), options).format(value);
}

function showResults() {
    const [mode, original, gain, loss] = experiment;
    const percent = value => number(value, { style: "percent", maximumFractionDigits: 2 });
    if (mode === "points") {
        const mean = probability * gain - (1 - probability) * loss;
        const decimal = { maximumFractionDigits: 3 };
        summary.textContent = pick([
            `Erwartungswert pro Versuch: ${number(mean, decimal)} · Erwarteter Gesamtpunktestand: ${number(tries * mean, decimal)}`,
            `Expected points per trial: ${number(mean, decimal)} · Expected total: ${number(tries * mean, decimal)}`,
        ]);
        outcome.textContent = wins === null ? "" : pick([
            `Simulierter Punktestand: ${number(wins * gain - (tries - wins) * loss)} · ${number(wins)} Erfolge`,
            `Simulated total: ${number(wins * gain - (tries - wins) * loss)} · ${number(wins)} successes`,
        ]);
    } else if (mode === "doors") {
        summary.textContent = pick(["Theoretische Trefferquoten: Wechseln 2/3 · Bleiben 1/3", "Theoretical win rates: switch 2/3 · stay 1/3"]);
        outcome.textContent = wins === null ? "" : pick([
            `Simuliert: Wechseln ${percent(wins / tries)} · Bleiben ${percent(1 - wins / tries)}`,
            `Simulated: switch ${percent(wins / tries)} · stay ${percent(1 - wins / tries)}`,
        ]);
    } else {
        summary.textContent = pick([`Wartezeit höchstens drei Minuten: theoretisch ${percent(original)}`,
            `Waiting time at most three minutes: theoretically ${percent(original)}`]);
        outcome.textContent = wins === null ? "" : pick([
            `Simuliert: ${number(wins)} von ${number(tries)} Ankünften (${percent(wins / tries)})`,
            `Simulated: ${number(wins)} out of ${number(tries)} arrivals (${percent(wins / tries)})`,
        ]);
    }
}

export function renderSimulation() {
    section.replaceChildren();
    section.hidden = !experiment;
    if (!experiment) return;
    const [mode, original, gain, loss] = experiment;
    const title = document.createElement("h2");
    title.id = "simulation-title";
    title.textContent = pick(["Interaktive Simulation", "Interactive simulation"]);
    section.append(title);
    if (mode === "points") {
        const explanation = document.createElement("p");
        explanation.textContent = pick([`Ein Erfolg bringt +${gain} Punkte, ein Misserfolg −${loss}.`,
            `A success earns +${gain} points and a failure costs ${loss} points.`]);
        const label = document.createElement("label");
        const caption = document.createElement("span");
        const slider = document.createElement("input");
        slider.type = "range";
        slider.min = "0";
        slider.max = "1";
        slider.step = "any";
        slider.value = String(probability);
        const showProbability = () => {
            const current = number(probability, { style: "percent", maximumFractionDigits: 2 });
            const starting = number(original, { style: "percent", maximumFractionDigits: 2 });
            caption.textContent = pick([`Erfolgswahrscheinlichkeit: ${current} · Aufgabe: ${starting}`,
                `Success probability: ${current} · Puzzle: ${starting}`]);
        };
        showProbability();
        slider.addEventListener("input", () => {
            probability = slider.valueAsNumber;
            wins = null;
            showProbability();
            showResults();
        });
        label.append(caption, slider);
        section.append(explanation, label);
    }
    const label = document.createElement("label");
    label.textContent = pick(["Versuche", "Trials"]);
    const select = document.createElement("select");
    for (const count of [100, 1000, 10000]) select.add(new Option(number(count), count));
    select.value = String(tries);
    select.addEventListener("change", () => {
        tries = Number(select.value);
        wins = null;
        showResults();
    });
    label.append(select);
    summary = document.createElement("p");
    outcome = document.createElement("p");
    outcome.setAttribute("role", "status");
    const run = document.createElement("button");
    run.type = "button";
    run.textContent = pick(["Experiment simulieren", "Run experiment"]);
    run.addEventListener("click", () => {
        wins = 0;
        for (let trial = 0; trial < tries; trial++) {
            // For three doors, staying wins exactly when switching loses.
            if (Math.random() < probability) wins++;
        }
        showResults();
    });
    section.append(label, summary, run, outcome);
    showResults();
}

export function setSimulation(config) {
    if (JSON.stringify(config) === JSON.stringify(experiment)) return;
    experiment = config;
    tries = 1000;
    probability = config?.[1] ?? 0;
    wins = null;
    renderSimulation();
}
