// The shared Tk engine emits literal colors. Translate its presentation in
// the browser and keep the original drawing data for a live theme switch.
const surfaces = new Map([
    ["#f6f3eb", "#141c18"], ["#fffef9", "#1a2520"], ["#fffdf6", "#1a2520"],
    ["#faf9f3", "#23312a"], ["#ffffff", "#1a2520"], ["#233a32", "#101713"],
]);
const catFace = new Map([
    ["#27644c", "#80cbb2"], // Fur
    ["#fffef9", "#172e25"], // Eyes
    ["#efc4b2", "#a04f57"], // Nose
]);
const cache = new Map();

export function themeColor(value, role) {
    if (typeof value !== "string" || !value || document.documentElement.dataset.theme !== "dark") return value;
    const key = role + value;
    if (cache.has(key)) return cache.get(key);
    const color = translateHex(value, role);
    cache.set(key, color);
    return color;
}

function translateHex(value, role) {
    if (role === "cat-outline") return "#213e33";
    if (role === "cat-face") return catFace.get(value) ?? value;
    if ((value === "black" || value === "#000") && role !== "surface") return "#e1ece4";
    const hex = value.toLowerCase();
    if (!/^#[0-9a-f]{6}$/.test(hex)) return value;
    if (role === "surface" && surfaces.has(hex)) return surfaces.get(hex);
    const rgb = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));
    const lightness = (Math.min(...rgb) + Math.max(...rgb)) / 2;
    if ((role === "surface" && lightness < 164) || (role === "ink" && lightness >= 180)) return value;

    // Keep colored hints, selections and tiles in their original hue families.
    let shade;
    if (role === "surface") shade = Math.round(30 + (255 - lightness) * .55);
    else if (role === "line" && lightness >= 150) shade = Math.round(125 - (lightness - 150) * .29);
    else shade = Math.round(224 - lightness * .27);
    const toned = rgb.map(n => Math.max(0, Math.min(255, Math.round(shade + (n - lightness) * .62))));
    return `rgb(${toned.join(", ")})`;
}
