const professions = new Map([
    ["Zoll", "customs"], ["Fotografie", "photography"], ["Kurierdienst", "courier service"],
    ["Technik", "engineering"], ["Redaktion", "editorial"], ["Küche", "kitchen"],
    ["Lotsendienst", "pilot service"], ["Fahrdienst", "transport"], ["Sanitätsdienst", "medical service"],
    ["Gärtnerei", "gardening"],
]);

function location(where) {
    const rules = [
        [/^in Reihe (\d+)$/i, "in row $1"],
        [/^in Spalte ([A-D])$/i, "in column $1"],
        [/^auf den Randfeldern$/i, "on the edges"],
        [/^auf den Eckfeldern$/i, "in the corners"],
        [/^in der Berufsgruppe (.+)$/i, (_, job) => `in the ${professions.get(job) || job} team`],
        [/^unter den Nachbarn von (.+)$/i, "among $1’s neighbors"],
        [/^unter den gemeinsamen Nachbarn von (.+) und (.+)$/i, "among the common neighbors of $1 and $2"],
        [/^links von (.+)$/i, "to the left of $1"],
        [/^rechts von (.+)$/i, "to the right of $1"],
        [/^oberhalb von (.+)$/i, "above $1"],
        [/^unterhalb von (.+)$/i, "below $1"],
        [/^zwischen (.+) und (.+)$/i, "between $1 and $2"],
    ];
    for (const [pattern, replacement] of rules) {
        if (pattern.test(where)) return where.replace(pattern, replacement);
    }
    return where;
}

const counts = { zwei: "two", drei: "three", vier: "four", fünf: "five" };

const caseRules = [
    [/^Die Person auf Feld ([A-D]\d) ist (unschuldig|schuldig)\.$/,
        (_, field, role) => `The person at ${field} is ${role === "schuldig" ? "guilty" : "innocent"}.`],
    [/^(.+) ist niemand schuldig\.$/, (_, where) => `Nobody ${location(where)} is guilty.`],
    [/^(.+) ist genau eine Person schuldig\.$/, (_, where) => `Exactly one person ${location(where)} is guilty.`],
    [/^(.+) sind genau (\w+|fünf) Personen schuldig\.$/,
        (_, where, count) => `Exactly ${counts[count] || count} people ${location(where)} are guilty.`],
    [/^Die Zahl der Schuldigen (.+) ist (gerade|ungerade)\.$/,
        (_, where, parity) => `The number of guilty people ${location(where)} is ${parity === "gerade" ? "even" : "odd"}.`],
    [/^Es gibt (eine schuldige Person|zwei Schuldige) mehr (.+) als (.+)\.$/,
        (_, count, a, b) => `There ${count.startsWith("eine") ? "is one more guilty person" : "are two more guilty people"} ${location(a)} than ${location(b)}.`],
    [/^Es gibt (.+) genauso viele Schuldige wie (.+)\.$/,
        (_, a, b) => `There are as many guilty people ${location(a)} as ${location(b)}.`],
    [/^Die Schuldigen (.+) bilden eine lückenlos verbundene Gruppe\.$/,
        (_, where) => `The guilty people ${location(where)} form a continuous group.`],
    [/^Keine zwei Schuldigen (.+) sitzen direkt nebeneinander\.$/,
        (_, where) => `No two guilty people ${location(where)} sit next to each other.`],
];

const labRules = [
    [/^(Weiß|Schwarz) ist am Zug\. Finde den einzigen ersten Zug, der Matt in höchstens (\d+) (?:Zug|Zügen) erzwingt\..*$/,
        (_, side, moves, translate) => `${translate(side)} to move. Find the only first move that forces mate within ${moves} ${moves === "1" ? "move" : "moves"}. Select a piece and its destination. Undo returns to the starting position.`],
    [/^(Weiß|Schwarz) ist am Zug\. Finde den von Stockfish eindeutig bevorzugten besten Zug\..*$/,
        (_, side, translate) => `${translate(side)} to move. Find the unique best move as evaluated by Stockfish. Select a piece and its destination. Undo returns to the starting position.`],
    [/^„(.+)“ gehört zu Haus (\d+)\.$/, '“$1” belongs to house $2.'],
    [/^„(.+)“ und „(.+)“ gehören zum selben Haus\.$/, '“$1” and “$2” belong to the same house.'],
    [/^„(.+)“ gehört zum Haus direkt links neben „(.+)“\.$/, '“$1” belongs to the house immediately left of “$2”.'],
    [/^„(.+)“ und „(.+)“ gehören zu benachbarten Häusern\.$/, '“$1” and “$2” belong to neighboring houses.'],
    [/^„(.+)“ gehört zu einem Haus links von „(.+)“\.$/, '“$1” belongs to a house left of “$2”.'],
    [/^(.+) hat (nicht )?die Rolle „(.+)“\.$/,
        (_, name, negation, role, translate) => `${name} ${negation ? "does not have" : "has"} the role “${translate(role)}”.`],
    [/^(.+) und (.+) haben denselben Typ\.$/, "$1 and $2 have the same role."],
    [/^(.+) und (.+) haben verschiedene Typen\.$/, "$1 and $2 have different roles."],
    [/^Eine Zeugin sah (.+) um (\d\d:\d\d) am Ort „(.+)“\.$/, 'A witness saw $1 at “$3” at $2.'],
    [/^(.+) traf eine Stunde nach „(.+)“ am Ort „(.+)“ ein\.$/, '$1 arrived at “$3” one hour after visiting “$2”.'],
    [/^(.+) war zuerst bei „(.+)“ und später bei „(.+)“\.$/, '$1 was at “$2” first and later at “$3”.'],
    [/^(.+) und (.+) trafen sich am Ort „(.+)“\.$/, '$1 and $2 met at “$3”.'],
    [/^(.+) kam eine Stunde nach (.+) am Ort „(.+)“ an\.$/, '$1 arrived at “$3” one hour after $2.'],
    [/^Erhöhe die gesuchte Zahl um (\d+)\. Multipliziere das Ergebnis mit (\d+) und ziehe anschließend (\d+) ab\. Dann erhältst du (\d+)\.$/,
        "Add $1 to the number. Multiply the result by $2, then subtract $3. You get $4."],
    [/^Addiere (\d+) zur gesuchten Zahl und teile das Ergebnis durch (\d+)\. Du erhältst (\d+) ohne Rest\.$/,
        "Add $1 to the number and divide the result by $2. You get $3 with no remainder."],
    [/^Addiere (\d+) zur gesuchten Zahl und teile das Ergebnis durch (\d+)\. Du erhältst (\d+) mit Rest (\d+)\.$/,
        "Add $1 to the number and divide the result by $2. You get $3 with a remainder of $4."],
];

export function translateClue(text, translate) {
    for (const [pattern, replacement] of caseRules) {
        if (pattern.test(text)) return text.replace(pattern, replacement);
    }
    for (const [pattern, replacement] of labRules) {
        const match = pattern.exec(text);
        if (!match) continue;
        return typeof replacement === "function" ? replacement(match[0], ...match.slice(1), translate) : text.replace(pattern, replacement);
    }
    return null;
}
