// Search that forgives one or two typing mistakes once nothing matches exactly.
export function folded(value) {
    return value.toLowerCase().replace(/ß/g, "ss").normalize("NFD").replace(/\p{Diacritic}/gu, "");
}

function distance(a, b) {
    let before = [], previous = Array.from({ length: b.length + 1 }, (_, i) => i);
    for (let i = 1; i <= a.length; i++) {
        const row = [i];
        for (let j = 1; j <= b.length; j++) {
            row[j] = Math.min(previous[j] + 1, row[j - 1] + 1, previous[j - 1] + (a[i - 1] !== b[j - 1]));
            if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) row[j] = Math.min(row[j], before[j - 2] + 1);
        }
        before = previous;
        previous = row;
    }
    return previous[b.length];
}

function similar(term, word) {
    if (term.length < 4 || word.length < 4) return false;
    const allowed = term.length < 8 ? 1 : 2;
    // Compare with the start of longer words, because the player may still be typing.
    for (let size = term.length - allowed; size <= Math.min(word.length, term.length + allowed); size++) {
        if (distance(term, word.slice(0, size)) <= allowed) return true;
    }
    return false;
}

export function searchPuzzles(entries, query) {
    const terms = folded(query.trim()).split(/\s+/).filter(Boolean);
    if (!terms.length) return entries.map(([puzzle]) => puzzle);
    const texts = entries.map(([puzzle, names]) => [puzzle, folded(names)]);
    const exact = texts.filter(([, text]) => terms.every((term) => text.includes(term)));
    const found = exact.length ? exact : texts.filter(([, text]) => {
        const words = text.split(/[^\p{L}\p{N}]+/u);
        return terms.every((term) => text.includes(term) || words.some((word) => similar(term, word)));
    });
    return found.map(([puzzle]) => puzzle);
}
