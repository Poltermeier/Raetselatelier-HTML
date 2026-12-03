const dialog = document.getElementById("notepad-dialog");
const text = document.getElementById("notepad-text");
const drawing = document.getElementById("notepad-drawing");
const undo = document.getElementById("notepad-undo");
const ink = drawing.getContext("2d");
const strokes = [];
let puzzleKey;
let finished = false;
let pointer = null;

ink.strokeStyle = ink.fillStyle = "#233a32";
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
dialog.addEventListener("close", () => { pointer = null; });
document.getElementById("notepad-close").addEventListener("click", () => dialog.close());
undo.addEventListener("click", () => {
    pointer = null;
    strokes.pop();
    redraw();
});

function clear() {
    if (dialog.open) dialog.close();
    text.value = "";
    pointer = null;
    strokes.length = 0;
    redraw();
}

export const notepad = {
    open() {
        if (!finished && !dialog.open) dialog.showModal();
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
