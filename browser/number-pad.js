// Number keys below number grids. The cell keeps the focus, so a hardware keyboard works as well.
import { copy } from "./language.js?v=340dd95f";

const coarse = matchMedia("(pointer: coarse)");

export function createNumberPad(press) {
    const element = document.createElement("div");
    element.id = "number-pad";
    element.hidden = true;
    element.setAttribute("role", "group");
    // Pressing a key must not take the focus away from the selected cell.
    element.addEventListener("mousedown", (event) => event.preventDefault());
    let keys = [], notes, comma;

    function key(label, value, name) {
        const button = document.createElement("button");
        button.type = "button";
        button.dataset.pad = value;
        if (name) button.dataset.label = name;
        const text = document.createElement("span");
        text.textContent = label;
        button.append(text);
        button.addEventListener("click", () => press(value));
        element.append(button);
        return button;
    }

    function translateLabels() {
        element.setAttribute("aria-label", copy("numberPad"));
        for (const button of element.querySelectorAll("[data-label]")) {
            button.setAttribute("aria-label", copy(button.dataset.label));
            button.title = copy(button.dataset.label);
        }
    }

    return {
        element,
        translate: translateLabels,
        get replacesKeyboard() { return !element.hidden && coarse.matches; },
        show(values, negative, typing) {
            element.hidden = !values;
            element.replaceChildren();
            if (!values) return;
            keys = values.map((value) => key(String(value), value));
            if (negative) key("−", "-", "padMinus");
            comma = typing ? key(",", ",", "padComma") : null;
            notes = key("✎", "notes", "padNotes");
            key("⌫", "delete", "padDelete");
            translateLabels();
        },
        update(counts, noteMode, locked) {
            keys.forEach((button, index) => {
                const left = counts?.[index];
                button.querySelector("small")?.remove();
                button.classList.toggle("pad-complete", left <= 0);
                if (left === undefined) return;
                const rest = document.createElement("small");
                rest.textContent = Math.max(0, left);
                button.append(rest);
            });
            if (comma) comma.hidden = !noteMode;
            element.style.setProperty("--keys", element.querySelectorAll("button:not([hidden])").length);
            notes?.setAttribute("aria-pressed", String(noteMode));
            element.classList.toggle("pad-notes", noteMode);
            for (const button of element.children) button.disabled = locked;
        },
    };
}
