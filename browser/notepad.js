import { copy } from "./language.js?v=340dd95f";

const dialog = document.getElementById("notepad-dialog");
const dock = document.getElementById("notepad-dock");
const panel = document.getElementById("notepad-panel");
const pin = document.getElementById("notepad-pin");
const wide = matchMedia("(min-width: 1150px)");
const text = document.getElementById("notepad-text");
const drawing = document.getElementById("notepad-drawing");
const undo = document.getElementById("notepad-undo");
const ink = drawing.getContext("2d");
const strokes = [];
let puzzleKey;
let finished = false;
let pointer = null;

function setInk() {
    ink.strokeStyle = ink.fillStyle = getComputedStyle(document.documentElement).getPropertyValue("--ink").trim();
}
setInk();
ink.lineWidth = 3;
ink.lineJoin = ink.lineCap = "round";

function point(event) {
    const rect = drawing.getBoundingClientRect();
    return [(event.clientX - rect.left - drawing.clientLeft) * drawing.width / drawing.clientWidth,
        (event.clientY - rect.top - drawing.clientTop) * drawing.height / drawing.clientHeight];
}

function dot([x, y]) {
    ink.beginPath();
    ink.arc(x, y, ink.lineWidth / 2, 0, Math.PI * 2);
    ink.fill();
}

function line(from, to) {
    ink.beginPath();
    ink.moveTo(...from);
    ink.lineTo(...to);
    ink.stroke();
}

function redraw() {
    ink.clearRect(0, 0, drawing.width, drawing.height);
    for (const stroke of strokes) {
        dot(stroke[0]);
        for (let i = 1; i < stroke.length; i++) line(stroke[i-1], stroke[i]);
    }
    undo.disabled = !strokes.length;
}
document.addEventListener("atelier:theme", () => {
    setInk();
    redraw();
});

function stop(event) {
    if (pointer === event.pointerId) pointer = null;
}

drawing.addEventListener("pointerdown", (event) => {
    if (pointer !== null || event.button !== 0) return;
    pointer = event.pointerId;
    drawing.setPointerCapture(pointer);
    const start = point(event);
    strokes.push([start]);
    dot(start);
    undo.disabled = false;
});
drawing.addEventListener("pointermove", (event) => {
    if (event.pointerId !== pointer) return;
    const stroke = strokes.at(-1);
    const next = point(event);
    line(stroke.at(-1), next);
    stroke.push(next);
});
for (const event of ["pointerup", "pointercancel", "lostpointercapture"]) drawing.addEventListener(event, stop);
function close(restoreFocus = false) {
    pointer = null;
    if (dialog.open) dialog.close();
    if (!dock.hidden) {
        dock.hidden = true;
        dialog.append(panel);
        pin.dataset.copy = "notepadPin";
        pin.textContent = copy("notepadPin");
        if (restoreFocus) document.getElementById("game-notepad").focus();
    }
}

dialog.addEventListener("close", () => { pointer = null; });
document.getElementById("notepad-close").addEventListener("click", () => close(true));
wide.addEventListener("change", () => {
    if (!wide.matches && !dock.hidden) {
        close();
        if (!document.getElementById("game-page").hidden) dialog.showModal();
    }
});
pin.addEventListener("click", () => {
    if (!dock.hidden) {
        close();
        dialog.showModal();
        return;
    }
    dialog.close();
    dock.append(panel);
    dock.hidden = false;
    pin.dataset.copy = "notepadUnpin";
    pin.textContent = copy("notepadUnpin");
    pin.focus();
});
undo.addEventListener("click", () => {
    pointer = null;
    strokes.pop();
    redraw();
});

function clear() {
    close();
    text.value = "";
    pointer = null;
    strokes.length = 0;
    redraw();
}

export const notepad = {
    open() {
        if (finished) return;
        if (!dock.hidden) text.focus();
        else if (!dialog.open) dialog.showModal();
    },
    start(key, restored = false) {
        if (restored && key === puzzleKey) return;
        clear();
        puzzleKey = key;
        finished = false;
        document.getElementById("game-notepad").disabled = false;
    },
    finish(key) {
        if (key !== puzzleKey || finished) return;
        clear();
        finished = true;
        document.getElementById("game-notepad").disabled = true;
    }
};
