// A link carries only type, level, seed and generator options. No server is involved.
const levels = new Set(["leicht", "mittel", "schwer", "experte", "profi"]);

export function shareUrl([id, level, seed, options]) {
    const values = new URLSearchParams({ raetsel: id, stufe: level, seed });
    if (Object.keys(options).length) values.set("optionen", JSON.stringify(options));
    const url = new URL(location.href);
    url.search = "";
    url.hash = values;
    return url.href;
}

export function readShareLink(hash, known) {
    const values = new URLSearchParams(hash.replace(/^#/, ""));
    if (!values.has("raetsel")) return null;
    const [id, level, seed] = ["raetsel", "stufe", "seed"].map((name) => values.get(name));
    let options = {};
    try { options = JSON.parse(values.get("optionen") || "{}"); } catch { return { invalid: true }; }
    const plain = options && typeof options === "object" && !Array.isArray(options) &&
        Object.values(options).every((value) => ["string", "number"].includes(typeof value));
    if (!known.has(id) || !levels.has(level) || !/^-?\d{1,40}$/.test(seed || "") || !plain) return { invalid: true };
    return { link: [id, level, seed, options] };
}
