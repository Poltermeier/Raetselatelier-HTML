export const onesId = "lauter-einser-und-zweier";
const previousIds = new Set([onesId + "-5x5", onesId + "-6x6"]);

export function currentPuzzleId(id) {
    return previousIds.has(id) ? onesId : id;
}

export function mergeSizeStatistics({ plays, solved }) {
    for (const id of previousIds) {
        if (!Object.hasOwn(plays, id)) continue;
        plays[onesId] = (plays[onesId] || 0) + plays[id];
        delete plays[id];
    }
    // The solution key already includes the grid size separately.
    for (const [key, entry] of Object.entries(solved)) {
        if (!previousIds.has(entry?.id)) continue;
        const updated = key.replace(entry.id, onesId);
        delete solved[key];
        solved[updated] ??= { ...entry, id: onesId };
    }
}
