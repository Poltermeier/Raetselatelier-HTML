// One saved game per puzzle type. Each has its own key, so a move rewrites only that game.
import { currentPuzzleId } from "./puzzle-ids.js?v=a0908d58";

const prefix = "simons-raetselatelier.";
const limit = 10;
let index = [];
const session = new Map();

function read(key) {
    try { return JSON.parse(localStorage.getItem(prefix + key)); } catch { return null; }
}

function forget(id) {
    session.delete(id);
    try { localStorage.removeItem(prefix + "savegame." + id); } catch { /* Optional storage. */ }
}

function saveIndex() {
    try { localStorage.setItem(prefix + "savegames", JSON.stringify(index)); } catch { /* Keep this tab's games. */ }
}

export const savegames = {
    /** Newest first, without the snapshots. */
    list: () => index,
    get(id) {
        const entry = index.find((item) => item.id === id);
        const snapshot = session.get(id) ?? read("savegame." + id);
        return entry && typeof snapshot === "string" ? { ...entry, snapshot } : null;
    },
    put({ snapshot, ...entry }) {
        index = [entry, ...index.filter((item) => item.id !== entry.id)];
        for (const { id } of index.splice(limit)) forget(id);
        session.set(entry.id, snapshot);
        for (;;) {
            try {
                localStorage.setItem(prefix + "savegame." + entry.id, JSON.stringify(snapshot));
                break;
            } catch (error) {
                // Make room by dropping the oldest game. Private windows may not store anything.
                if (error?.name !== "QuotaExceededError" || index.length < 2) break;
                forget(index.pop().id);
            }
        }
        saveIndex();
    },
    update(id, changes) {
        const entry = index.find((item) => item.id === id);
        if (!entry) return;
        Object.assign(entry, changes);
        saveIndex();
    },
    drop(id) {
        index = index.filter((item) => item.id !== id);
        forget(id);
        saveIndex();
    },
    load(known) {
        const saved = read("savegames");
        const entries = Array.isArray(saved) ? saved : [];
        index = entries.filter((item) => known.has(item?.id)).slice(0, limit);
        // Games of a type that has left the catalog cannot be opened again.
        for (const { id } of entries.filter((item) => item?.id && !known.has(item.id))) forget(id);
        // Earlier versions kept a single game under another key.
        const single = read("checkpoint");
        const id = single && currentPuzzleId(single.id);
        if (known.has(id) && typeof single.snapshot === "string" && !index.some((item) => item.id === id)) {
            savegames.put({ ...single, id });
        }
        try { localStorage.removeItem(prefix + "checkpoint"); } catch { /* Optional storage. */ }
    },
};
