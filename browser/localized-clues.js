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
        const english = typeof replacement === "function" ?
            replacement(match[0], ...match.slice(1), translate) : text.replace(pattern, replacement);
        return english.replace(/“([^”]+)”/g, (_, value) => `“${translate(value)}”`);
    }
    const implication = /^Aus »(.+)« folgt:\s*»(.+)«\.$/s.exec(text);
    if (implication) return `If “${translate(implication[1])}”, then “${translate(implication[2])}”.`;
    const chest = /^Schatz in Kiste ([A-E](?: oder [A-E])*)([.;]?)$/.exec(text);
    if (chest) return `the treasure is in chest ${chest[1].replaceAll(" oder ", " or ")}${chest[2]}`;
    const honest = /^([A-E]) (lügt|sagt die Wahrheit)([.;]?)$/.exec(text);
    if (honest) return `${honest[1]} ${honest[2] === "lügt" ? "is lying" : "is telling the truth"}${honest[3]}`;
    const same = /^([A-E]) und ([A-E]) sind gleich ehrlich([.;]?)$/.exec(text);
    if (same) return `${same[1]} and ${same[2]} are equally honest${same[3]}`;
    const chess = translateChess(text, translate);
    if (chess) return chess;
    return null;
}

const sanLetters = { D: "Q", T: "R", L: "B", S: "N" };
function englishSan(text) {
    return text.replace(/(^|[.(\s=])([DTLS])(?=[a-h1-8x+#])/g, (_, prefix, piece) => prefix + sanLetters[piece])
        .replace(/=([DTLS])(?=[+#]?(?:[.\s)]|$))/g, (_, piece) => "=" + sanLetters[piece]);
}

function chessPiece(value, translate) {
    const noun = value.replace(/^(?:die|den|einen|eine) /i, "");
    return noun === "Bauern" ? "pawn" : translate(noun).toLowerCase();
}

function translateChess(text, translate) {
    if (/^Geprüfte Hauptvariante · .+/.test(text)) return "Verified principal variation · " + englishSan(text.split(" · ")[1]);
    if (/^Variante · .+/.test(text)) return "Variation · " + englishSan(text.split(" · ")[1]);
    if (/^(?:[KDTLS]?[a-h1-8]?x?[a-h][1-8](?:=[DTLS])?|O-O(?:-O)?)[+#]?\.$/.test(text)) return englishSan(text);
    let m = /^Gespielt (\d+[.…]) (\S+)$/.exec(text);
    if (m) return `Played ${m[1]} ${englishSan(m[2])}`;
    m = /^Stockfish empfiehlt (ebenfalls )?(\S+) \((.+)\)\.$/.exec(text);
    if (m) return `Stockfish ${m[1] ? "also " : ""}recommends ${englishSan(m[2])} (${translate(m[3]).replace(",", ".")}).`;
    m = /^Gespielt wurde (\S+) \((.+)\)\.$/.exec(text);
    if (m) return `The played move was ${englishSan(m[1])} (${translate(m[2]).replace(",", ".")}).`;
    m = /^(?:Der|Die) ([A-Za-zä]+) schlägt (.+) auf ([a-h][1-8])\.$/.exec(text);
    if (m) return `The ${chessPiece(m[1], translate)} captures the ${chessPiece(m[2], translate)} on ${m[3]}.`;
    m = /^(?:Der|Die) ([A-Za-zä]+) zieht nach ([a-h][1-8])\.$/.exec(text);
    if (m) return `The ${chessPiece(m[1], translate)} moves to ${m[2]}.`;
    m = /^Der König rochiert (kurz|lang)\.$/.exec(text);
    if (m) return `The king castles ${m[1] === "kurz" ? "kingside" : "queenside"}.`;
    m = /^Der Bauer wandelt sich auf ([a-h][1-8]) in (.+) um\.$/.exec(text);
    if (m) return `The pawn promotes on ${m[1]} to a ${chessPiece(m[2], translate)}.`;
    if (text === "Der Bauer schlägt en passant und nimmt den gegnerischen Bauern neben seinem Ausgangsfeld vom Brett.") {
        return "The pawn captures en passant, removing the opposing pawn next to its starting square.";
    }
    m = /^Selbst wenn der Gegner mit (\S+) (.+) schlägt, setzt (\S+) matt\.$/.exec(text);
    if (m) return `Even if the opponent takes the ${chessPiece(m[2], translate)} with ${englishSan(m[1])}, ${englishSan(m[3])} gives mate.`;
    m = /^Auf (\S+) folgt (\S+)\.$/.exec(text);
    if (m) return `After ${englishSan(m[1])}, play ${englishSan(m[2])}.`;
    m = /^Der Gegner kann mit (\S+) (.+)\.$/.exec(text);
    if (m) {
        const action = m[2] === "zurückschlagen" ? "recapture" : "take the " + chessPiece(m[2].replace(/ schlagen$/, ""), translate);
        return `The opponent can ${action} with ${englishSan(m[1])}.`;
    }
    m = /^Mit (\S+) schlägt (Weiß|Schwarz) in der Fortsetzung (.+) auf ([a-h][1-8])\.$/.exec(text);
    if (m) return `In the continuation, ${translate(m[2])} takes the ${chessPiece(m[3], translate)} on ${m[4]} with ${englishSan(m[1])}.`;
    m = /^Die Materialbilanz verbessert sich in dieser Variante um rund (\S+) Bauernwert(?:e)?\.$/.exec(text);
    if (m) return `This line improves the material balance by about ${m[1].replace(",", ".")} pawn units.`;
    m = /^Nach (\S+) kann der Gegner mit (\S+) (.+) auf ([a-h][1-8]) schlagen\.$/.exec(text);
    if (m) return `After ${englishSan(m[1])}, the opponent can take the ${chessPiece(m[3], translate)} on ${m[4]} with ${englishSan(m[2])}.`;
    m = /^Nach (\S+) antwortet der Gegner in der Engine-Variante mit (\S+)\.$/.exec(text);
    if (m) return `After ${englishSan(m[1])}, the opponent replies with ${englishSan(m[2])} in the engine line.`;
    m = /^Nach (\S+) fällt die Bewertung deutlich ab\.$/.exec(text);
    if (m) return `After ${englishSan(m[1])}, the evaluation drops significantly.`;
    m = /^Stockfish bewertet den Lösungszug mit (\S+) und (\S+) mit (\S+), jeweils aus Sicht der Seite am Zug\.$/.exec(text);
    if (m) return `From the side to move, Stockfish gives the solution ${m[1].replace(",", ".")} and ${englishSan(m[2])} ${m[3].replace(",", ".")}.`;
    return null;
}
