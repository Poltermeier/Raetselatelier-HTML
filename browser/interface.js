"use strict";

import { locale, translate } from "./language.js?v=9d0e004b";
import { themeColor } from "./theme-colors.js?v=fbe2a176";
import { createNumberPad } from "./number-pad.js?v=c51470c2";

const host = document.querySelector("#atelier");
const startup = document.querySelector("#startup");
const dialog = document.querySelector("#message-dialog");
const widgets = new Map();
const styles = new Map();
const fonts = new Map();
const images = new Map();
const pendingDraw = new Set();
const preferencesKey = "simons-raetselatelier.settings";
const runtimeVersion = new URL(import.meta.url).search;
const compactLayout = matchMedia("(max-width: 760px), (max-height: 600px) and (pointer: coarse)");
let engine, frame, audio, currentDialog;
let engineReady;
const dialogs = [];

function post(data) {
    engine?.postMessage(data);
}

function announce(name, detail) {
    document.dispatchEvent(new CustomEvent("atelier:" + name, { detail }));
}

export function cancelGeneration() {
    post({ kind: "cancel-generation" });
}

export function selectPuzzle(typeId, clearSeed, level = null) {
    const root = [...widgets.values()].find((widget) => widget.kind === "Root");
    if (root) post({ kind: "select-puzzle", id: root.id, type_id: typeId, clear_seed: clearSeed, level });
}

export function resumePuzzle(snapshot) {
    const root = [...widgets.values()].find((widget) => widget.kind === "Root");
    if (root) post({ kind: "resume-puzzle", id: root.id, snapshot });
}

export function openShared(link) {
    const root = [...widgets.values()].find((widget) => widget.kind === "Root");
    if (root) post({ kind: "open-shared", id: root.id, link });
}

const numberPad = createNumberPad((value) => {
    const root = [...widgets.values()].find((widget) => widget.kind === "Root");
    if (root) post({ kind: "number-pad", id: root.id, value });
});

function updateKeyboards() {
    for (const { input, numeric } of widgets.values()) {
        if (numeric) input.inputMode = numberPad.replacesKeyboard ? "none" : "numeric";
    }
}

export function openSettings() {
    const widget = [...widgets.values()].find((item) => item.element.classList.contains("tk-role-open-settings"));
    if (widget) post({ kind: "command", id: widget.id });
}

export function refreshLanguage() {
    numberPad.translate();
    for (const widget of widgets.values()) {
        const { options, element, input } = widget;
        if (typeof options.text === "string" && !element.classList.contains("tk-role-symbol-tile")) {
            setOptions(widget, { text: options.text });
        }
        if (options.values) setOptions(widget, { values: options.values });
        if (widget.rawName) (input || element).setAttribute("aria-label", translate(widget.rawName));
        if (widget.caseColor !== undefined) updateCaseColorLabel(widget);
        if (widget.heading && widget.rawTitle) widget.heading.textContent = translate(widget.rawTitle);
        if (widget.scrollControls) {
            widget.scrollControls.toggle.textContent = translate("Scrollmodus");
            updateBoardScrollControls(widget);
        }
        if (widget.kind === "Canvas" && widget.items) queueDraw(widget);
    }
}

function fontStyle(spec) {
    const [family, size, ...traits] = Array.isArray(spec) ? spec : ["Helvetica", 10];
    const key = JSON.stringify(spec);
    if (!fonts.has(key)) {
        const flags = traits.join(" ");
        const pixels = Math.abs(size) * (size < 0 ? 1 : 4 / 3);
        const families = family.startsWith("Times") ? 'Georgia, "Times New Roman", serif' :
            family.startsWith("Courier") ? 'monospace' : 'Helvetica, Arial, sans-serif';
        fonts.set(key, {
            css: `${flags.includes("italic") ? "italic " : ""}${flags.includes("bold") ? "bold " : ""}${pixels}px ${families}`,
            pixels
        });
    }
    return fonts.get(key);
}

const length = (value) => typeof value === "number" ? `${value}px` : value;
const pair = (value = 0) => Array.isArray(value) ? value : [value, value];

function makeWidget(id, kind, parentId) {
    const parent = widgets.get(parentId);
    const element = document.createElement(kind === "Toplevel" ? "dialog" : "div");
    element.className = `tk-widget tk-${kind.toLowerCase()}`;
    element.dataset.widget = id;
    element.hidden = kind !== "Root";
    const widget = { id, kind, element, parent, options: {}, bindings: new Set() };
    widgets.set(id, widget);
    (kind === "Toplevel" || kind === "Menu" ? document.body : parent?.element || host).append(element);
    const tag = { Button: "button", Entry: "input", Combobox: "select", Scale: "input", Checkbutton: "input" }[kind];
    if (tag) {
        const input = widget.input = document.createElement(tag);
        if (kind === "Entry") {
            input.type = "text";
            input.autocomplete = "off";
            input.spellcheck = false;
        }
        if (kind === "Scale") input.type = "range";
        if (kind === "Checkbutton") {
            input.type = "checkbox";
            const label = document.createElement("label");
            widget.label = document.createElement("span");
            label.append(input, widget.label);
            element.append(label);
        } else element.append(input);

        if (kind === "Button") input.addEventListener("click", () => {
            if (widget.onClick) widget.onClick();
            else post({ kind: "command", id });
        });
        if (kind === "Entry") input.addEventListener("input", () => {
            const revision = (widget.inputRevision || 0) + 1;
            widget.inputRevision = revision;
            post({ kind: "input", id, value: input.value, revision, selection: selection(widget) });
        });
        if (kind === "Combobox" || kind === "Checkbutton" || kind === "Scale") {
            input.addEventListener(kind === "Scale" ? "input" : "change", () => {
                post({ kind: "change", id, value: kind === "Checkbutton" ? input.checked : input.value });
            });
        }
        input.addEventListener("focus", () => eventFor(widget, "<FocusIn>"));
        input.addEventListener("blur", () => {
            if (widget.bindings.has("<<ExpressionSelection>>")) eventFor(widget, "<<ExpressionSelection>>");
            eventFor(widget, "<FocusOut>");
        });
    }
    if (kind === "Canvas") setupCanvas(widget);
    else {
        for (const [type, sequence] of [["pointerdown", "<Button-1>"], ["dblclick", "<Double-Button-1>"]]) {
            element.addEventListener(type, (event) => {
                if (widget.bindings.has(sequence) && event.target.closest("[data-widget]") === element && event.button === 0) {
                    eventFor(widget, sequence, event);
                }
            });
        }
    }
    if (kind === "Toplevel") {
        const heading = widget.heading = document.createElement("h2");
        heading.className = "tk-toplevel-heading";
        heading.id = `tk-dialog-title-${id}`;
        element.setAttribute("aria-labelledby", heading.id);
        element.append(heading);
        element.hidden = false;
        element.addEventListener("cancel", (event) => {
            event.preventDefault();
            post({ kind: "close", id });
        });
        element.showModal();
    }
}

function applyWidgetPalette({ options, element, input, kind }) {
    const target = input || element;
    const style = styles.get(options.style || `T${kind}`) || {};
    const background = options.state === "readonly" && kind === "Entry" && options.readonlybackground ||
        options.bg || options.background || (kind === "Frame" || kind === "Label" ? style.background : "");
    const foreground = options.foreground || options.fg || (kind === "Button" ? "" : style.foreground);
    target.style.backgroundColor = themeColor(background, "surface") || "";
    target.style.color = themeColor(foreground, "ink") || "";
    if (options.highlightthickness !== undefined) {
        const width = options.highlightthickness;
        const border = themeColor(options.highlightbackground || "#d1d8cf", "line");
        target.style.border = width ? `${width}px solid ${border}` : "0";
    }
}

document.addEventListener("atelier:theme", () => {
    for (const widget of widgets.values()) {
        applyWidgetPalette(widget);
        if (widget.kind === "Canvas") queueDraw(widget);
    }
});

function setOptions(widget, changed) {
    Object.assign(widget.options, changed);
    const options = widget.options;
    const { element, input, kind } = widget;
    const target = input || element;
    const style = styles.get(options.style || `T${kind}`) || {};
    const font = options.font || style.font;
    if (font) target.style.font = fontStyle(font).css;
    applyWidgetPalette(widget);
    if (options.wraplength && kind === "Label") element.style.maxWidth = length(options.wraplength);
    if (options.justify) target.style.textAlign = options.justify;
    if (options.padding != null) {
        const [horizontal, vertical] = pair(options.padding);
        target.style.padding = `${vertical}px ${horizontal}px`;
    }
    if (options.cursor !== undefined) {
        target.style.cursor = ({ hand2: "pointer", xterm: "text", fleur: "move", crosshair: "crosshair" })[options.cursor] || "";
    }
    if (options.takefocus === false) target.tabIndex = -1;
    if (input) {
        input.disabled = options.state === "disabled";
        if (kind === "Entry") {
            input.readOnly = options.state === "readonly";
            if (widget.parent?.kind === "Canvas") {
                input.setAttribute("aria-label", translate(widget.accessibleName || "Rätselfeld"));
                const lockCode = element.classList.contains("tk-role-lock-code");
                if (lockCode || (options.validate === "key" && options.justify === "center" && options.width === 3)) {
                    widget.numeric = !lockCode;
                    input.inputMode = !lockCode && numberPad.replacesKeyboard ? "none" : "numeric";
                }
                else if (!element.classList.contains("tk-role-word-trail-entry")) input.removeAttribute("inputmode");
            }
        }
    }
    if (kind === "Button") {
        if (options.style?.startsWith("Suchsel")) {
            input.dataset.suchsel = options.style[7];
            input.setAttribute("aria-pressed", "true");
        } else if (options.style === "SnakeLetter.TButton" && "suchsel" in input.dataset) {
            delete input.dataset.suchsel;
            input.setAttribute("aria-pressed", "false");
        }
        input.classList.toggle("accent", ["Accent.TButton", "NotesOn.TButton", "DifficultyOn.TButton", "DeductionSelected.TButton", "CardSelected.TButton", "SnakeSelected.TButton"].includes(options.style));
        if ("text" in changed || "image" in changed) {
            input.replaceChildren();
            if (options.image) {
                const { width, height, rects } = options.image;
                const icon = document.createElement("canvas");
                icon.width = width; icon.height = height;
                icon.setAttribute("aria-hidden", "true");
                const context = icon.getContext("2d");
                for (const [color, x1, y1, x2, y2] of rects) {
                    context.fillStyle = color;
                    context.fillRect(x1, y1, x2 - x1, y2 - y1);
                }
                input.append(icon);
            }
            const cardFace = options.style?.startsWith("Card") && (options.text || "").match(/^(.+)([♣♦♠♥])$/u);
            if (widget.element.classList.contains("tk-role-case-person")) {
                const parts = (options.text || "").split("\n");
                const classes = ["case-name", "case-job", "case-status"];
                parts.forEach((value, index) => {
                    const line = document.createElement("span");
                    line.className = classes[index];
                    line.textContent = translate(value);
                    input.append(line);
                });
                input.dataset.caseStatus = parts[2] || "";
                if (widget.caseColor !== undefined) updateCaseColorLabel(widget);
            } else if (cardFace) {
                const corner = document.createElement("span");
                corner.className = "hearts-card-index";
                const suit = document.createElement("span");
                suit.className = "hearts-card-suit";
                suit.textContent = cardFace[2];
                corner.append(cardFace[1], suit);
                const pip = document.createElement("span");
                pip.className = "hearts-card-pip";
                pip.textContent = cardFace[2];
                pip.setAttribute("aria-hidden", "true");
                input.setAttribute("aria-label", options.text);
                input.append(corner, pip);
            } else if (widget.element.classList.contains("tk-role-group-tile")) {
                const [word, ...labels] = (options.text || "").split("\n");
                input.append(document.createTextNode([word, ...labels.map(translate)].join("\n")));
            } else {
                input.append(document.createTextNode(translate(options.text)));
            }
        }
        if (options.text === "×" && !widget.rawName) input.setAttribute("aria-label", translate("Schließen"));
        if (options.style === "DifficultyOn.TButton" || ["Leicht", "Mittel", "Schwer", "Experte", "Profi", "Ausmalen", "Kreuz setzen"].includes(options.text)) {
            input.setAttribute("aria-pressed", options.style === "DifficultyOn.TButton");
        }
        if ((options.text || "").startsWith("Notizen")) input.setAttribute("aria-pressed", options.style === "NotesOn.TButton");
        if (["Falsche anzeigen", "Falsche ausblenden"].includes(options.text)) {
            input.setAttribute("aria-pressed", options.text === "Falsche ausblenden");
        }
        if (options.style?.startsWith("Deduction")) {
            input.setAttribute("aria-pressed", options.style === "DeductionSelected.TButton");
            input.classList.toggle("deduction-linked", options.style === "DeductionLinked.TButton");
            input.classList.toggle("deduction-resolved", options.style === "DeductionResolved.TButton");
        }
        if (options.style?.startsWith("Card")) {
            input.setAttribute("aria-pressed", options.style === "CardSelected.TButton");
            input.classList.toggle("card-red", options.style === "CardRed.TButton");
        }
        if (options.style?.startsWith("Tile")) input.dataset.tile = options.style.slice(4, -8).toLowerCase();
        input.classList.toggle("switch-lit", options.style === "LightOn.TButton");
        input.classList.toggle("switch-unlit", options.style === "LightOff.TButton");
        if (input.classList.contains("switch-lit") || input.classList.contains("switch-unlit")) {
            input.textContent = options.text.trim().at(-1);
        }
    }
    if (kind === "Label" && "text" in changed) element.textContent = translate(options.text);
    if (kind === "Checkbutton" && "text" in changed) widget.label.textContent = translate(options.text);
    if (kind === "Combobox" && "values" in changed) {
        const active = input.value;
        input.replaceChildren();
        for (const value of options.values) input.add(new Option(translate(String(value)), value));
        if ([...input.options].some((option) => option.value === active)) input.value = active;
    }
    if (kind === "Scale") {
        input.min = options.from_ ?? 0;
        input.max = options.to ?? 100;
        input.setAttribute("aria-label", translate("Lautstärke"));
    }
    if (kind === "Canvas") {
        if ("scrollregion" in changed) {
            const [, , width, height] = changed.scrollregion;
            widget.content.style.width = length(width);
            widget.content.style.height = length(height);
        }
        queueDraw(widget);
    }
}

function pack(widget, options) {
    const { element, parent } = widget;
    const [left, right] = pair(options.padx);
    const [top, bottom] = pair(options.pady);
    const row = options.side === "left" || options.side === "right";
    if (!widget.slot && (!widget.packed || options.before)) {
        const before = widgets.get(options.before)?.element;
        if (before?.parentElement === parent.element) parent.element.insertBefore(element, before);
        else if (options.side === "bottom") parent.element.append(element);
    }
    widget.packed = true;
    element.hidden = false;
    if (row && widget.kind !== "Scrollbar") parent.element.classList.add("tk-row");
    Object.assign(element.style, {
        position: "relative",
        margin: `${top}px ${right}px ${bottom}px ${left}px`,
        flexGrow: options.expand ? 1 : "",
        flexShrink: options.expand ? 1 : 0,
        flexBasis: options.expand && (row ? options.fill?.includes("x") : options.fill?.includes("y") || options.fill === "both") ? "0" : "",
        alignSelf: row ? (options.fill === "y" || options.fill === "both" ? "stretch" : "center") :
            (options.fill === "x" || options.fill === "both" ? "stretch" : options.anchor?.includes("w") ? "flex-start" :
                options.anchor?.includes("e") ? "flex-end" : "center"),
    });
    if (widget.kind === "Canvas" && !options.expand && widget.options.height) element.style.height = length(widget.options.height);
    if (options.side === "right") element.style.marginLeft = "auto";
}

function anchorOffset(anchor = "center") {
    return [
        anchor.includes("w") ? 0 : ["e", "ne", "se"].includes(anchor) ? 1 : .5,
        ["n", "ne", "nw"].includes(anchor) ? 0 : anchor.includes("s") ? 1 : .5
    ];
}

function place(widget, options) {
    const [x, y] = anchorOffset(options.anchor);
    const { element } = widget;
    const openingSuccess = element.hidden && element.classList.contains("tk-role-success");
    Object.assign(element.style, {
        position: "absolute",
        left: `calc(${100 * (options.relx || 0)}% + ${options.x || 0}px)`,
        top: `calc(${100 * (options.rely || 0)}% + ${options.y || 0}px)`,
        transform: `translate(${-100 * x}%, ${-100 * y}%)`,
        width: options.relwidth != null ? `${options.relwidth * 100}%` : length(options.width ?? ""),
        height: options.relheight != null ? `${options.relheight * 100}%` : length(options.height ?? "")
    });
    element.hidden = false;
    if (openingSuccess && !document.querySelector("dialog[open]")) {
        element.focus({ preventScroll: true });
    }
}

function setupCanvas(widget) {
    const { element } = widget;
    const content = widget.content = document.createElement("div");
    const surface = widget.surface = document.createElement("canvas");
    const windows = widget.windows = document.createElement("div");
    surface.setAttribute("aria-hidden", "true");
    content.className = "tk-canvas-content";
    surface.className = "tk-canvas-surface";
    windows.className = "tk-canvas-windows";
    content.append(surface, windows);
    element.append(content);
    widget.items = [];
    widget.windowIds = new Set();
    let touchStart = null;
    let dragPointer = null;
    const scrollMode = () => element.dataset.scrollMode === "true";
    const chessSurface = (event) => element.dataset.chessPuzzle === "true" && event.target === surface;
    const moved = (event) => Math.hypot(event.clientX - touchStart.x, event.clientY - touchStart.y) > 8;
    const pointer = (sequence, event) => {
        if (scrollMode() || event.target.closest("[data-widget]") !== element) return;
        if (widget.bindings.has(sequence)) eventFor(widget, sequence, event);
    };
    element.addEventListener("pointerdown", (event) => {
        if (scrollMode() || dragPointer !== null || event.target.closest("[data-widget]") !== element) return;
        const draggable = widget.bindings.has("<B1-Motion>");
        if (event.pointerType === "touch" && !draggable) {
            // Apply a touch tap after distinguishing it from a swipe.
            touchStart = event.isPrimary ? { id: event.pointerId, x: event.clientX, y: event.clientY } : null;
            return;
        }
        if (event.button === 0 && draggable) {
            dragPointer = event.pointerId;
            element.setPointerCapture(dragPointer);
        }
        if (event.button === 0) pointer("<Button-1>", event);
        if (event.button === 2) pointer("<Button-3>", event);
    });
    // Without this, the browser treats a quick drag as a swipe with momentum and swallows the next tap.
    element.addEventListener("touchmove", (event) => {
        if (dragPointer !== null && event.cancelable) event.preventDefault();
    }, { passive: false });
    element.addEventListener("dblclick", (event) => pointer("<Double-Button-1>", event));
    element.addEventListener("pointerup", (event) => {
        if (dragPointer !== null && event.pointerId !== dragPointer) return;
        dragPointer = null;
        if (touchStart?.id === event.pointerId) {
            if (!moved(event)) pointer("<Button-1>", event);
            touchStart = null;
        }
        if (event.button === 0) pointer("<ButtonRelease-1>", event);
    });
    const cancelDrag = (event) => {
        if (event.pointerId !== dragPointer) return;
        dragPointer = null;
        if (widget.bindings.has("<ButtonCancel-1>")) eventFor(widget, "<ButtonCancel-1>", event);
        else pointer("<ButtonRelease-1>", event);
    };
    element.addEventListener("pointercancel", (event) => {
        if (touchStart?.id === event.pointerId) touchStart = null;
        cancelDrag(event);
    });
    element.addEventListener("lostpointercapture", cancelDrag);
    element.addEventListener("pointermove", (event) => {
        if (touchStart?.id === event.pointerId && moved(event)) touchStart = null;
        if (dragPointer !== null && event.pointerId !== dragPointer) return;
        if (dragPointer === event.pointerId || event.buttons & 1) pointer("<B1-Motion>", event);
        else pointer("<Motion>", event);
    });
    element.addEventListener("pointerleave", (event) => pointer("<Leave>", event));
    element.addEventListener("contextmenu", (event) => {
        if (widget.bindings.has("<Button-3>") || widget.bindings.has("<ButtonCancel-1>") || chessSurface(event)) event.preventDefault();
    });
    element.addEventListener("dragstart", (event) => {
        if (chessSurface(event)) event.preventDefault();
    });
    element.addEventListener("scroll", () => {
        post({ kind: "event", id: widget.id, sequence: "<Scroll>", scroll: scrollPosition(widget) });
        queueDraw(widget);
    }, { passive: true });
    element.addEventListener("focus", () => eventFor(widget, "<FocusIn>"));
    element.addEventListener("blur", () => eventFor(widget, "<FocusOut>"));
}

function setupBoardScrollControls(widget) {
    if (!navigator.maxTouchPoints) return;
    const { element } = widget;
    const toolbar = document.createElement("div");
    toolbar.className = "board-scroll-controls";
    toolbar.hidden = true;
    const hint = document.createElement("p");
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.textContent = translate("Scrollmodus");
    toggle.setAttribute("aria-pressed", "false");
    element.id = `board-${widget.id}`;
    toggle.setAttribute("aria-controls", element.id);
    toggle.addEventListener("click", () => {
        element.dataset.scrollMode = String(element.dataset.scrollMode !== "true");
        updateBoardScrollControls(widget);
    });
    toolbar.append(toggle, hint);
    element.before(toolbar);
    widget.scrollControls = { toolbar, hint, toggle };
}

function updateBoardScrollControls(widget) {
    if (!widget.scrollControls) return;
    const { element, scrollControls: { toolbar, hint, toggle } } = widget;
    // A few hidden pixels of margin do not need a hint. Half a cell does.
    const overflows = element.scrollWidth - element.clientWidth > 20 || element.scrollHeight - element.clientHeight > 20;
    const draggable = element.dataset.drag === "true";
    if (!overflows || !draggable) element.dataset.scrollMode = "false";
    const scrolling = element.dataset.scrollMode === "true";
    toolbar.hidden = !overflows;
    toggle.hidden = !draggable;
    toggle.classList.toggle("accent", scrolling);
    toggle.setAttribute("aria-pressed", String(scrolling));
    const message = !draggable ? "Wische, um den Rest des Spielfelds zu sehen." :
        scrolling ? "Wische über das Spielfeld. Tippe erneut auf Scrollmodus, um weiterzuspielen." :
            "Schalte zum Wischen den Scrollmodus ein.";
    if (hint.textContent !== translate(message)) hint.textContent = translate(message);
}

function remindAboutHiddenFields(widget, columns) {
    const { element } = widget;
    const left = element.scrollLeft - widget.content.offsetLeft;
    const right = left + element.clientWidth;
    if (!widget.scrollControls || widget.scrollReminderShown || currentDialog ||
        element.scrollWidth - element.clientWidth < 2) return;

    const visible = columns.filter(([x]) => x >= left && x < right);
    if (!visible.length || visible.some(([, filled]) => !filled)) return;
    const pending = columns.filter(([, filled]) => !filled);
    const message = pending.some(([x]) => x >= right)
        ? "Du bist noch nicht fertig. Scroll nach rechts, um die übrigen Felder zu sehen."
        : pending.some(([x]) => x < left)
            ? "Du bist noch nicht fertig. Scroll nach links, um die übrigen Felder zu sehen."
            : "";
    if (message) {
        widget.scrollReminderShown = true;
        dialogs.push(["Das Spielfeld geht weiter", message, false]);
        showNextDialog();
    }
}

function selection(widget) {
    return [widget.input?.selectionStart ?? 0, widget.input?.selectionEnd ?? 0];
}

function scrollPosition(widget) {
    return [widget.element.scrollLeft, widget.element.scrollTop];
}

function geometry(widget) {
    const { element, parent } = widget;
    const box = element.getBoundingClientRect();
    const base = parent?.element.getBoundingClientRect();
    return {
        width: element.clientWidth, height: element.clientHeight,
        x: base ? box.left - base.left - parent.element.clientLeft : box.left,
        y: base ? box.top - base.top - parent.element.clientTop : box.top,
    };
}

function eventFor(widget, sequence, event, kind = "event") {
    const payload = { kind, id: widget.id, sequence, selection: selection(widget) };
    if (widget.kind === "Canvas") payload.scroll = scrollPosition(widget);
    if (event instanceof PointerEvent || event instanceof MouseEvent) {
        const box = widget.element.getBoundingClientRect();
        const contentLeft = widget.kind === "Canvas" ? widget.content.offsetLeft : 0;
        payload.x = event.clientX - box.left - widget.element.clientLeft - contentLeft;
        payload.y = event.clientY - box.top - widget.element.clientTop;
        payload.x_root = event.clientX;
        payload.y_root = event.clientY;
        payload.state = (event.shiftKey ? 1 : 0) | (event.ctrlKey ? 4 : 0) | (event.altKey ? 8 : 0);
    }
    if (event instanceof KeyboardEvent) {
        payload.keysym = event.key;
        payload.char = event.key.length === 1 ? event.key : "";
    }
    post(payload);
}

const observer = new ResizeObserver((entries) => {
    for (const entry of entries) {
        const widget = widgets.get(Number(entry.target.dataset.widget));
        if (!widget) continue;
        const area = geometry(widget);
        if (widget.kind === "Canvas") queueDraw(widget);
        post({ kind: "event", id: widget.id, sequence: "<Configure>", geometry: area,
            width: area.width, height: area.height });
    }
});

function queueDraw(widget) {
    pendingDraw.add(widget);
    if (!frame) frame = requestAnimationFrame(() => {
        frame = 0;
        for (const next of pendingDraw) if (widgets.has(next.id)) paint(next);
        pendingDraw.clear();
    });
}

function updateCaseColorLabel(widget) {
    const { input, options, caseColor } = widget;
    if (caseColor) {
        const name = options.text.split("\n").map(translate).join(", ");
        input.setAttribute("aria-label", `${name} · ${translate(caseColor)}`);
    } else {
        input.removeAttribute("aria-label");
    }
}

function registerImage(id, imageData) {
    const image = new Image();
    const record = { image, users: new Set() };
    image.onload = () => {
        for (const user of record.users) queueDraw(user);
        record.users.clear();
    };
    image.src = "data:image/png;base64," + imageData;
    images.set(id, record);
}

function imageFor(descriptor, widget) {
    const record = images.get(descriptor?.source);
    if (!record) return null;
    if (!record.image.complete) record.users.add(widget);
    return record.image.complete && record.image.naturalWidth ? record.image : null;
}

function textLines(context, text, width) {
    return String(text).split("\n").flatMap((paragraph) => {
        if (!width) return [paragraph];
        const lines = [];
        let line = "";
        for (const word of paragraph.split(" ")) {
            const candidate = line ? line + " " + word : word;
            if (line && context.measureText(candidate).width > width) {
                lines.push(line);
                line = word;
            } else line = candidate;
        }
        lines.push(line);
        return lines;
    });
}

function drawText(context, x, y, options, compass) {
    if (options.angle) {
        context.save();
        context.translate(x, y);
        context.rotate(-options.angle * Math.PI / 180);
        x = y = 0;
    }
    const font = fontStyle(options.font);
    context.font = font.css;
    let text = options.tags?.includes("group-words") ? options.text : translate(options.text);
    if (compass) text = String(text).replace(/\b(?:NO|SO|O)\b/g, (value) => ({ NO: "NE", SO: "SE", O: "E" })[value]);
    const lines = textLines(context, text, options.width);
    const widths = lines.map((line) => context.measureText(line).width);
    const widest = Math.max(...widths);
    const lineHeight = font.pixels * 1.19;
    const [ax, ay] = anchorOffset(options.anchor);
    const left = x - widest * ax;
    const top = y - lines.length * lineHeight * ay;
    context.textBaseline = "middle";
    context.fillStyle = themeColor(options.fill || "black", "ink");
    const align = options.justify === "right" ? 1 : options.justify === "left" ? 0 : .5;
    lines.forEach((line, i) => context.fillText(line, left + (widest - widths[i]) * align, top + (i + .5) * lineHeight));
    if (options.angle) context.restore();
}

function drawShape(context, kind, points, options, puzzle) {
    const [x, y, x2, y2] = points;
    context.beginPath();
    if (kind === "rectangle") context.rect(x, y, x2 - x, y2 - y);
    if (kind === "oval" || kind === "arc") {
        const start = kind === "arc" ? -(options.start || 0) * Math.PI / 180 : 0;
        const end = kind === "arc" ? start - (options.extent ?? 90) * Math.PI / 180 : 2 * Math.PI;
        const centerX = (x + x2) / 2, centerY = (y + y2) / 2;
        if (kind === "arc" && (options.style || "pieslice") === "pieslice") context.moveTo(centerX, centerY);
        context.ellipse(centerX, centerY, Math.abs(x2 - x) / 2, Math.abs(y2 - y) / 2, 0, start, end, kind === "arc" && end < start);
        if (kind === "arc" && options.style !== "arc") context.closePath();
    }
    if (kind === "line" || kind === "polygon") {
        const closed = kind === "polygon";
        const n = points.length;
        if (options.smooth && n >= 6) {
            context.moveTo(closed ? (points[n - 2] + x) / 2 : x, closed ? (points[n - 1] + y) / 2 : y);
            for (let i = closed ? 0 : 2; i < n - (closed ? 0 : 2); i += 2) {
                const next = (i + 2) % n;
                context.quadraticCurveTo(points[i], points[i + 1], (points[i] + points[next]) / 2, (points[i + 1] + points[next + 1]) / 2);
            }
            if (!closed) context.lineTo(points[n - 2], points[n - 1]);
        } else {
            context.moveTo(x, y);
            for (let i = 2; i < n; i += 2) context.lineTo(points[i], points[i + 1]);
        }
        if (closed) context.closePath();
    }
    const fill = kind === "line" || options.style === "arc" ? "" : options.fill;
    const cat = options.tags?.includes("cat-icon");
    const stroke = themeColor(kind === "line" ? options.fill ?? "black"
        : options.outline ?? (kind === "polygon" ? "" : "black"), cat && kind !== "line" ? "cat-outline" : "line");
    if (fill) {
        const nonogramInk = (puzzle === "nonogramm" || puzzle === "bild-nonogramm") && fill === "#233a32";
        const chessSquare = options.tags?.includes("chess-cell");
        const role = cat ? "cat-face" : nonogramInk ? "ink" : "surface";
        context.fillStyle = chessSquare ? fill : themeColor(fill, role);
        if (options.stipple) context.globalAlpha = ({ gray25: .25, gray75: .75 })[options.stipple] ?? .5;
        context.fill();
        context.globalAlpha = 1;
    }
    if (stroke && options.width !== 0) {
        context.strokeStyle = stroke;
        context.lineWidth = options.width || 1;
        context.lineCap = options.capstyle === "round" ? "round" : options.capstyle === "projecting" ? "square" : "butt";
        context.lineJoin = options.joinstyle || "round";
        context.setLineDash(Array.isArray(options.dash) ? options.dash : []);
        context.lineDashOffset = options.dashoffset || 0;
        context.stroke();
    }
    if (kind === "line" && options.arrow) {
        const [inset, size, spread] = options.arrowshape || [8, 10, 4];
        const arrow = (i, j) => {
            const angle = Math.atan2(points[i + 1] - points[j + 1], points[i] - points[j]);
            context.save();
            context.translate(points[i], points[i + 1]);
            context.rotate(angle);
            context.beginPath();
            context.moveTo(0, 0); context.lineTo(-size, spread);
            context.lineTo(-inset, 0); context.lineTo(-size, -spread);
            context.closePath();
            context.fillStyle = stroke || "#000";
            context.fill();
            context.restore();
        };
        if (["first", "both"].includes(options.arrow)) arrow(0, 2);
        if (["last", "both"].includes(options.arrow)) arrow(points.length - 2, points.length - 4);
    }
}

function setWindow(child, widget, item, width, height, left, top) {
    const hidden = item.state === "hidden";
    const previous = child.canvasGeometry;
    if (child.element.parentElement !== widget.windows) widget.windows.append(child.element);
    Object.assign(child.element.style, {
        width: length(width), height: length(height), left: length(left), top: length(top),
        position: "absolute", margin: 0
    });
    child.element.hidden = hidden;
    if (!hidden && (!previous || previous.width !== width || previous.height !== height || previous.left !== left || previous.top !== top)) {
        child.canvasGeometry = { width, height, left, top };
        post({ kind: "event", id: child.id, sequence: "<Configure>", width, height,
            geometry: { width, height, x: left, y: top } });
    }
}

function paint(widget) {
    const { element, surface } = widget;
    const width = Math.max(1, element.clientWidth), height = Math.max(1, element.clientHeight);
    const [left, top] = scrollPosition(widget);
    const ratio = Math.min(window.devicePixelRatio || 1, 3);
    if (surface.width !== Math.ceil(width * ratio)) surface.width = Math.ceil(width * ratio);
    if (surface.height !== Math.ceil(height * ratio)) surface.height = Math.ceil(height * ratio);
    Object.assign(surface.style, { width: length(width), height: length(height), transform: `translate(${left}px,${top}px)` });
    const context = surface.getContext("2d");
    context.setTransform(ratio, 0, 0, ratio, -left * ratio, -top * ratio);
    context.clearRect(left, top, width, height);
    const newWindows = new Set();
    const puzzle = host.closest("#game-page")?.dataset.puzzle;
    const compass = locale() === "en" && puzzle === "windrose";
    for (const [, kind, points, item] of widget.items) {
        const [x, y] = points;
        if (kind === "window") {
            const child = widgets.get(item.window);
            if (!child) continue;
            const [ax, ay] = anchorOffset(item.anchor);
            const w = item.width || child.element.offsetWidth || 40;
            const h = item.height || child.element.offsetHeight || 24;
            setWindow(child, widget, item, w, h, x - ax * w, y - ay * h);
            newWindows.add(child.id);
            continue;
        }
        if (item.state === "hidden") continue;
        if (kind === "text") drawText(context, x, y, item, compass);
        else if (kind === "image") {
            const image = imageFor(item.image, widget);
            if (!image) continue;
            const [ax, ay] = anchorOffset(item.anchor);
            context.drawImage(image, x - item.image.width * ax, y - item.image.height * ay, item.image.width, item.image.height);
        } else drawShape(context, kind, points, item, puzzle);
    }
    for (const id of widget.windowIds) {
        if (!newWindows.has(id) && widgets.has(id)) widgets.get(id).element.hidden = true;
    }
    widget.windowIds = newWindows;
    updateBoardScrollControls(widget);
    if (widget.focusAfterPaint && !widget.focusAfterPaint.element.hidden) {
        (widget.focusAfterPaint.input || widget.focusAfterPaint.element).focus({ preventScroll: true });
        widget.focusAfterPaint = null;
    }
}

function showNextDialog() {
    if (currentDialog || !dialogs.length) return;
    const [title, message, confirm] = currentDialog = dialogs.shift();
    dialog.returnValue = "";
    document.querySelector("#message-title").textContent = translate(title);
    document.querySelector("#message-text").textContent = translate(message);
    document.querySelector("#message-cancel").hidden = !confirm;
    document.querySelector("#message-ok").textContent = confirm ? translate(title === "Aufgeben" ? title : "Zurücksetzen") : "OK";
    dialog.showModal();
}

dialog.addEventListener("close", () => {
    const confirmation = currentDialog?.[2];
    if (confirmation) {
        const [id, token] = confirmation;
        post({ kind: "confirm", id, token, confirmed: dialog.returnValue === "ok" });
    }
    currentDialog = null;
    showNextDialog();
});

function playSound(volume, frequency, duration) {
    if (!audio || audio.state !== "running" || !volume) return;
    let time = audio.currentTime + .01;
    const notes = frequency == null ? [[523.25, .09], [659.25, .09], [783.99, .17]] : [[frequency, duration]];
    for (const [pitch, length] of notes) {
        const oscillator = audio.createOscillator();
        const gain = audio.createGain();
        oscillator.frequency.value = pitch;
        oscillator.connect(gain).connect(audio.destination);
        const amplitude = .24 * volume / 100;
        gain.gain.setValueAtTime(0, time);
        gain.gain.linearRampToValueAtTime(amplitude, time + .008);
        gain.gain.setValueAtTime(amplitude, time + length - .035);
        gain.gain.linearRampToValueAtTime(0, time + length);
        oscillator.start(time);
        oscillator.stop(time + length);
        time += length;
    }
}

function unlockAudio(event) {
    if (!event.isTrusted) return;
    if (!audio && window.AudioContext) audio = new AudioContext();
    if (audio?.state === "suspended") audio.resume().catch(() => {});
}

document.addEventListener("keydown", unlockAudio);
document.addEventListener("click", unlockAudio);
document.addEventListener("pointerdown", (event) => {
    for (const widget of widgets.values()) {
        if (widget.kind === "Menu" && !widget.element.hidden && !widget.element.contains(event.target)) {
            post({ kind: "close", id: widget.id });
        }
    }
    unlockAudio(event);
});

// The first move closes an open hint. Keep its space until the finger lifts, so the board stays put.
let heldPanel = null;
function releasePanel() {
    if (heldPanel) heldPanel.style.minHeight = "";
    heldPanel = null;
}
document.addEventListener("pointerdown", (event) => {
    releasePanel();
    if (!event.target.closest?.(".tk-role-board")) return;
    heldPanel = document.querySelector(".tk-role-assist");
    if (heldPanel) heldPanel.style.minHeight = heldPanel.offsetHeight + "px";
}, true);
for (const type of ["pointerup", "pointercancel"]) {
    // Wait for the release to reach the board first.
    document.addEventListener(type, () => setTimeout(releasePanel), true);
}

function drawSymbolFace(widget, name, palette, primitives, card, scale, angle) {
    const svgNS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("stroke-width", "1.55");
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");
    svg.style.width = `${scale * 100}%`;
    svg.style.transform = `rotate(${angle}deg)`;
    for (const [kind, coords, accent] of primitives) {
        const [ink, fill] = accent ?? palette;
        const ellipse = kind === "oval" || kind === "dot";
        const shape = document.createElementNS(svgNS, ellipse ? "ellipse" : kind === "line" ? "polyline" : "polygon");
        if (ellipse) {
            const [left, top, right, bottom] = coords;
            for (const [attr, value] of Object.entries({
                cx: (left + right) / 2, cy: (top + bottom) / 2,
                rx: (right - left) / 2, ry: (bottom - top) / 2
            })) shape.setAttribute(attr, value);
        } else {
            shape.setAttribute("points", coords.join(" "));
        }
        shape.setAttribute("fill", kind === "line" ? "none" : kind === "dot" ? ink : fill);
        if (kind !== "dot") shape.setAttribute("stroke", ink);
        svg.append(shape);
    }
    widget.element.classList.add("tk-role-symbol-tile");
    widget.rawName = `${name}, ${card}`;
    widget.input.setAttribute("aria-label", translate(widget.rawName));
    widget.input.replaceChildren(svg);
}

// Keep taps and keyboard activation native. Swipes use the same commands,
// skipping corners grazed while turning.
function wordSwipe(button) {
    let last, swiped;
    button.addEventListener("pointerdown", event => {
        if (!event.isPrimary || event.button !== 0) return;
        last = button;
        swiped = false;
        button.setPointerCapture(event.pointerId);
    });
    button.addEventListener("pointermove", event => {
        if (!event.isPrimary || !button.hasPointerCapture(event.pointerId)) return;
        const { clientX: x, clientY: y } = event;
        const next = document.elementFromPoint(x, y)?.closest(".tk-role-suchsel-letter button");
        if (!next || next.disabled || next === last) return;
        const rect = next.getBoundingClientRect();
        if (Math.abs((x - rect.left) / rect.width - .5) > .40 ||
            Math.abs((y - rect.top) / rect.height - .5) > .40) return;
        if (!swiped && !button.dataset.suchsel) button.click();
        swiped = true;
        last = next;
        next.click();
    });
    button.addEventListener("click", event => {
        if (swiped && event.detail) event.stopImmediatePropagation();
    }, true);
}

// Dragging uses the same two commands as tapping both letters.
function tileDrag(button) {
    let start, target, dragging = false, dragged = false;
    const clear = () => {
        target?.classList.remove("tile-target");
        button.classList.remove("tile-dragging");
        button.style.translate = "";
        target = start = null;
        dragging = false;
    };
    button.addEventListener("pointerdown", (event) => {
        if (!event.isPrimary || event.button !== 0 || button.disabled) return;
        start = event;
        dragged = false;
        button.setPointerCapture(event.pointerId);
    });
    button.addEventListener("pointermove", (event) => {
        if (!start) return;
        const x = event.clientX - start.clientX, y = event.clientY - start.clientY;
        if (!dragging && Math.hypot(x, y) < 8) return;
        dragging = dragged = true;
        button.classList.add("tile-dragging");
        button.style.translate = `${x}px ${y}px`;
        const next = document.elementsFromPoint(event.clientX, event.clientY)
            .map((element) => element.closest(".tk-role-lattice-letter button")).find((tile) => tile && tile !== button);
        if (next === target) return;
        target?.classList.remove("tile-target");
        target = next;
        target?.classList.add("tile-target");
    });
    button.addEventListener("pointerup", () => {
        const drop = dragging && target;
        clear();
        if (!drop) return;
        const chosen = document.querySelector('.tk-role-lattice-letter button[data-tile="selected"]');
        if (chosen && chosen !== button) chosen.click();
        if (chosen !== button) button.click();
        drop.click();
    });
    button.addEventListener("pointercancel", clear);
    button.addEventListener("click", (event) => {
        if (dragged && event.detail) event.stopImmediatePropagation();
    }, true);
}

function role(widget, name) {
    if (name === "lattice-letter") tileDrag(widget.input);
    if (name === "word-trail-entry" && matchMedia("(pointer: coarse)").matches) widget.input.inputMode = "none";
    if (name === "board-holder") widget.element.after(numberPad.element);
    if (name === "suchsel-letter") wordSwipe(widget.input);
    widget.element.classList.add("tk-role-" + name);
    if (name === "lock-code") widget.input.inputMode = "numeric";
    if (name === "board") {
        widget.element.tabIndex = 0;
        widget.rawName = "Rätselfläche";
        widget.element.setAttribute("aria-label", translate(widget.rawName));
        widget.element.dataset.drag = "false";
        setupBoardScrollControls(widget);
    }
    if (name === "title") {
        widget.element.setAttribute("role", "heading");
        widget.element.setAttribute("aria-level", "1");
    }
    if (name === "sidebar") widget.element.setAttribute("aria-label", "Rätsel auswählen");
    if (["status", "hint-message", "review-message"].includes(name)) widget.element.setAttribute("role", "status");
    if (["case-clue", "nonogram-lives"].includes(name)) widget.element.setAttribute("aria-live", "polite");
    if (name === "nonogram-heart") widget.element.setAttribute("aria-hidden", "true");
    if (name === "case-person") setOptions(widget, { text: widget.options.text });
    if (name === "case-heading") {
        widget.element.setAttribute("role", "heading");
        widget.element.setAttribute("aria-level", "2");
    }
    if (name === "main") widget.element.setAttribute("role", "main");
    if (name === "success" || name === "error") {
        widget.element.setAttribute("role", name === "success" ? "dialog" : "group");
        if (name === "success") widget.element.tabIndex = -1;
        widget.rawName = name === "success" ? "Richtig gelöst" : "Rätsel prüfen";
        widget.element.setAttribute("aria-label", translate(widget.rawName));
    }
    announce("role", { widget, name });
}

function applyOperations(operations) {
    for (const [operation, id, ...args] of operations) {
        const widget = widgets.get(id);
        switch (operation) {
        case "create": makeWidget(id, ...args); break;
        case "style": styles.set(id, args[0]); break;
        case "options": setOptions(widget, args[0]); break;
        case "pack": pack(widget, args[0]); break;
        case "place": place(widget, args[0]); break;
        case "hide": widget.element.hidden = true; break;
        case "propagate":
            if (!args[0] && widget.options.width) widget.element.style.width = length(widget.options.width);
            break;
        case "role": role(widget, args[0]); break;
        case "selection-ready": announce("selected", args[0]); break;
        case "generation": announce("generation", args[0]); break;
        case "generation-cancellable": announce("generation-cancellable"); break;
        case "puzzle-ready":
            for (const board of widgets.values()) {
                if (board.scrollControls) board.scrollReminderShown = false;
            }
            announce("puzzle", args);
            break;
        case "board-unfinished": remindAboutHiddenFields(widget, args[0]); break;
        case "decision-simulation": announce("decision-simulation", args[0]); break;
        case "number-pad": numberPad.show(...args); updateKeyboards(); break;
        case "number-pad-state": numberPad.update(...args); break;
        case "shared-failed": announce("shared-failed", args[0]); break;
        case "puzzle-progress": announce("progress", args); break;
        case "resume-failed": announce("resume-failed", args[0]); break;
        case "puzzle-solved": announce("solved", args[0]); break;
        case "notepad-finished": announce("notepad-finished", args[0]); break;
        case "notepad-reset": announce("notepad-reset", args[0]); break;
        case "puzzle-assisted": announce("assistance", args[0]); break;
        case "chess-puzzle": widget.element.dataset.chessPuzzle = String(args[0]); break;
        case "pressed": widget.input.setAttribute("aria-pressed", String(args[0])); break;
        case "case-color": {
            const [label, fill, border, palette] = args;
            const { input } = widget;
            input.classList.toggle("case-color-choice", palette);
            input.classList.toggle("case-color-mark", !palette && Boolean(label));
            input.style.setProperty("--case-color", fill);
            input.style.setProperty("--case-color-edge", border);
            if (!palette) {
                widget.caseColor = label;
                updateCaseColorLabel(widget);
            }
            break;
        }
        case "label":
            widget.accessibleName = args[0];
            widget.rawName = args[0];
            widget.input.setAttribute("aria-label", translate(widget.rawName));
            break;
        case "maze-direction":
            widget.element.classList.add("tk-role-maze-direction");
            widget.element.classList.toggle("maze-direction-dual", args[1]);
            widget.input.style.setProperty("--maze-turn", `${args[0] * 90}deg`);
            break;
        case "mutation-direction":
            widget.element.classList.add("tk-role-mutation-direction");
            widget.input.style.setProperty("--direction-angle", `${args[0]}deg`);
            break;
        case "sequence-pad": {
            const [name, color, ink, flash, lit, circular] = args;
            widget.element.classList.add("tk-role-sequence-pad");
            widget.element.classList.toggle("sequence-pad-round", circular);
            widget.element.dataset.lit = String(lit);
            widget.rawName = name;
            widget.input.setAttribute("aria-label", translate(name));
            widget.input.style.setProperty("--pad-color", color);
            widget.input.style.setProperty("--pad-ink", ink);
            widget.input.style.setProperty("--pad-flash", flash);
            break;
        }
        case "symbol-face": drawSymbolFace(widget, ...args); break;
        case "invalid":
            if (args[0]) widget.input.setAttribute("aria-invalid", "true");
            else widget.input.removeAttribute("aria-invalid");
            break;
        case "value": {
            const value = String(args[0]);
            const revision = args[1];
            if (revision != null && revision < (widget.inputRevision || 0)) break;
            if (widget.kind === "Checkbutton") widget.input.checked = Boolean(args[0]);
            else if (widget.input.value !== value) widget.input.value = value;
            break;
        }
        case "draw": widget.items = args[0]; queueDraw(widget); break;
        case "image-source": registerImage(id, args[0]); break;
        case "destroy":
            observer.unobserve(widget.element);
            widget.element.remove();
            widgets.delete(id);
            break;
        case "bind": {
            const [sequence, active] = args;
            if (active) widget.bindings.add(sequence);
            else widget.bindings.delete(sequence);
            if (sequence === "<Configure>" && widget.parent?.kind !== "Canvas") {
                if (active) observer.observe(widget.element);
                else observer.unobserve(widget.element);
            }
            if (sequence === "<B1-Motion>" && widget.kind === "Canvas") {
                widget.element.dataset.drag = String(active);
                if (!active) widget.element.dataset.scrollMode = "false";
            }
            break;
        }
        case "focus":
            if (widget.element.hidden && widget.parent?.kind === "Canvas") {
                widget.parent.focusAfterPaint = widget;
            } else (widget.input || widget.element).focus({ preventScroll: true });
            break;
        case "selection":
            if (widget.input?.type === "text") widget.input.setSelectionRange(...args);
            break;
        case "scroll": {
            const [axis, fraction] = args;
            const size = (widget.options.scrollregion || [0, 0, 1, 1])[axis + 2];
            if (axis === 0) widget.element.scrollLeft = fraction * size;
            else widget.element.scrollTop = fraction * size;
            queueDraw(widget);
            break;
        }
        case "title":
            widget.rawTitle = args[0];
            if (widget.heading) widget.heading.textContent = translate(args[0]);
            break;
        case "raise": widget.element.style.zIndex = "3"; break;
        case "reveal":
            if (compactLayout.matches) widget.element.scrollIntoView({ block: "start" });
            break;
        case "progress": widget.element.classList.toggle("running", args[0]); break;
        case "dialog": dialogs.push([id, ...args]); showNextDialog(); break;
        case "download": {
            const url = URL.createObjectURL(new Blob([args[0]], { type: "application/json" }));
            const link = document.createElement("a");
            link.href = url;
            link.download = id;
            link.click();
            setTimeout(() => URL.revokeObjectURL(url), 1000);
            break;
        }
        case "menu_item": {
            const button = document.createElement("button");
            button.textContent = translate(args[1]);
            button.addEventListener("click", () => post({ kind: "menu", id, index: args[0] }));
            widget.element.append(button);
            break;
        }
        case "menu_open":
            widget.element.hidden = false;
            widget.element.style.left = length(Math.max(0, Math.min(innerWidth - widget.element.offsetWidth, args[0])));
            widget.element.style.top = length(Math.max(0, Math.min(innerHeight - widget.element.offsetHeight, args[1])));
            widget.element.querySelector("button")?.focus();
            break;
        }
    }
}

function activeWidget(event) {
    return widgets.get(Number(event.target.closest?.("[data-widget]")?.dataset.widget)) ||
        [...widgets.values()].find((widget) => widget.kind === "Root");
}

document.addEventListener("keydown", (event) => {
    if (host.closest("[hidden]") || document.querySelector("dialog[open]")) return;
    const widget = activeWidget(event);
    if (!widget) return;
    const root = [...widgets.values()].find((item) => item.kind === "Root");
    let sequence;
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "z") {
        sequence = event.shiftKey ? "<Control-y>" : "<Control-z>";
    } else if (event.ctrlKey && event.key.toLowerCase() === "y") sequence = "<Control-y>";
    else if (!event.ctrlKey && !event.metaKey && !event.altKey) {
        if (event.key === "Escape") sequence = "<Escape>";
        else if (event.key === "Enter") sequence = "<Return>";
        else if (event.key === "Backspace") sequence = "<BackSpace>";
        else if (event.key === "Delete") sequence = "<Delete>";
        else if (event.key === " " && widget.bindings.has("<KeyPress-space>")) sequence = "<KeyPress-space>";
        else if (event.key.startsWith("Arrow")) sequence = `<${event.key.slice(5)}>`;
        else if (event.key.length === 1) sequence = `<KeyPress-${event.key}>`;
    }
    if (!sequence || !widget.bindings.has(sequence) && !root?.bindings.has(sequence)) return;
    const nativeEntry = widget.kind === "Entry" || widget.kind === "Combobox";
    const useNativeKey = nativeEntry && !widget.bindings.has(sequence) && (event.key === "n" || event.key === "N");
    if (!useNativeKey) event.preventDefault();
    eventFor(widget, sequence, event, "key");
});

document.addEventListener("keyup", (event) => {
    const widget = activeWidget(event);
    if (widget?.bindings.has("<KeyRelease>")) eventFor(widget, "<KeyRelease>", event);
});

function startupFailure(message) {
    startup.hidden = false;
    startup.querySelector("p").textContent = translate(message);
    const retry = document.createElement("button");
    retry.textContent = translate("Erneut laden");
    retry.addEventListener("click", () => location.reload());
    if (!startup.querySelector("button")) startup.append(retry);
}

export function startEngine() {
    engineReady ??= new Promise((resolve) => {
        function failure(message) {
            startupFailure(message);
            resolve(false);
        }
        let preferences = "{}";
        try { preferences = localStorage.getItem(preferencesKey) || "{}"; } catch { /* optional storage */ }
        try { engine = new Worker("browser/worker.js" + runtimeVersion); }
        catch {
            failure("Der Browser konnte die Rätsel-Engine nicht starten.");
            return;
        }
        engine.onerror = () => failure("Der Browser konnte die Rätsel-Engine nicht laden.");
        engine.onmessage = ({ data }) => {
            if (data.type === "operations") applyOperations(JSON.parse(data.json));
            if (data.type === "ready") { startup.hidden = true; resolve(true); }
            if (data.type === "startup-error") {
                failure("Das Rätselatelier konnte nicht geladen werden. Details stehen in der Browserkonsole.");
            }
            if (data.type === "runtime-error") {
                announce("generation", false);
                dialogs.push(["Rätselatelier", "Bei der Bedienung ist ein Fehler aufgetreten. Details stehen in der Browserkonsole.", null]);
                showNextDialog();
            }
            if (data.type === "sound") playSound(data.volume, data.frequency, data.duration);
            if (data.type === "preferences") {
                try { localStorage.setItem(preferencesKey, data.json); } catch { /* private browsing restrictions */ }
            }
        };
        post({ kind: "start", preferences, reducedMotion: matchMedia("(prefers-reduced-motion: reduce)").matches });
    });
    return engineReady;
}
