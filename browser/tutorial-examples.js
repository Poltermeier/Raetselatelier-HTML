import { copy, pick } from "./language.js?v=10";

// Small positions tailored to the rule being practiced. Only the marked
// alternatives are interactive; the position is independent of the live game.
const examples = {
    "spiral-galaxien": {
        rows: ["· · · ·", "■ ○ ? ·", "· ? · ·"], targets: [6, 9], correct: 6,
        prompt: ["Tippe auf das Feld, das bei einer Halbdrehung auf das grüne Feld fällt.", "Tap the cell that rotates onto the green cell in a half-turn."],
        why: ["Eine Halbdrehung vertauscht links und rechts. Beide Felder liegen auf derselben Höhe wie der Mittelpunkt.", "A half-turn swaps left and right. Both cells are level with the center."],
    },
    aquarium: {
        rows: ["· ¹ ²", "· ≈ ≈", "· ≈ ·"], water: [2], targets: [1, 2], correct: 2,
        prompt: ["Die blauen Felder gehören zu einem Becken. In der obersten Reihe soll genau ein Wasserfeld liegen. Welches Feld eignet sich als Wasserstand, wenn ¹ zu einem anderen Becken gehört?", "The blue cells form one tank. Exactly one cell in the top row must hold water. Which cell sets that level if ¹ belongs to a different tank?"],
        why: ["Mit ² füllst du auch alle tieferen Felder dieses Beckens. Das Nachbarbecken behält seinen eigenen Wasserstand.", "Using ² also fills all lower cells in its tank. The neighboring tank keeps its own level."],
    },
    battleships: {
        rows: ["? ? ·", "· ▰ ·", "· · ·"], targets: [0, 1], correct: 0,
        prompt: ["Welche der beiden markierten Zellen muss wegen des Schiffsfelds sicher Wasser sein?", "Which marked cell must be water because of the ship segment?"],
        why: ["Ein diagonaler Nachbar kann weder zum selben geraden Schiff noch zu einem anderen Schiff gehören.", "A diagonal neighbor can be neither part of the same straight ship nor part of another ship."],
    },
    netzwerktopologie: {
        rows: ["A ─ B", "│ · │", "D ─ C"],
        prompt: ["Das Netz ist ein Ring aus vier Verbindungen. Welche zusätzliche Kante macht den kürzesten Weg von A nach C genau eine Kante lang?", "The network is a four-edge ring. Which new edge makes the shortest path from A to C exactly one edge long?"],
        choices: [["A–C", "A–C"], ["B–D", "B–D"]],
        why: ["Nur die direkte Kante A–C macht die Distanz gleich eins. Der Ring hält das Netz auch nach Ausfall einer einzelnen Kante zusammen.", "Only the direct A–C edge makes the distance one. The ring also keeps the network connected after any single edge fails."],
    },
    stromnetz: {
        rows: ["Q → 4", "V → 3", "V → ?"],
        prompt: ["Beim Verteiler V kommen 4 Einheiten an. Die erste Leitung führt 3 ab, die zweite fasst höchstens 2. Stelle die zweite Leitung ein.", "Junction V receives 4 units. One line carries out 3, and the other can carry at most 2. Set the second line."],
        choices: [["1 / 2", "1 / 2"], ["2 / 2", "2 / 2"]],
        why: ["Der Verteiler muss genau so viel weiterleiten, wie bei ihm ankommt. 3 + 1 ergibt 4.", "A junction must send out exactly what arrives. 3 + 1 equals 4."],
    },
    nonogramm: {
        rows: ["· ? ? ? ·"], targets: [1, 2, 3], correct: 2,
        prompt: ["Eine Zeile hat fünf Felder und die Blockzahl 3. Welches Feld ist in jeder möglichen Lage des Blocks ausgemalt?", "A row has five cells and a clue of 3. Which cell is filled in every possible location of the block?"],
        why: ["Der Block kann im ersten, zweiten oder dritten Feld anfangen. Diese drei Möglichkeiten überschneiden sich in der Mitte.", "The block can start in the first, second or third cell. The three placements overlap at the middle cell."],
    },
    "bild-nonogramm": {
        why: ["Wenn Blockzahl und Zeilenlänge gleich sind, bleibt keine Lücke für ein freies Feld. So kannst du eine ganze Zeile auf einmal markieren.", "When the run equals the line length, there is no room for an empty cell. You can mark the entire line in one go."],
    },
    "formen-sudoku": {
        rows: ["2 · 6", "4 ■ ?", "· ? 5"], region: [0, 3, 4, 7],
        choices: [["Das Feld rechts neben dem grünen Gebiet", "The cell to the right of the green shape"], ["Das Feld im grünen Gebiet", "The cell in the green shape"]],
        prompt: ["Die 2 oben links und das untere Fragezeichen sind Teil desselben unregelmäßigen Gebiets. Die Zeile und die Spalte beider Fragezeichen sind noch frei von 2. Welche Stelle kann eine 2 enthalten?", "The 2 in the upper left and the lower question mark share the same irregular region. Neither question mark has a 2 in its row or column. Which one may hold a 2?"],
        why: ["Die Zugehörigkeit zum Gebiet zählt genauso wie Zeile und Spalte. Im unteren Fragezeichen ist die 2 deshalb ausgeschlossen.", "Region membership matters just as much as row or column. That rules out 2 in the lower question mark."],
    },
    "killer-sudoku": {
        rows: ["4 3", "? ?"],
        prompt: ["Der Käfig über die zwei Fragezeichen hat Summe 9. In der linken Spalte steht schon eine 4 und in der rechten eine 3. Welche Verteilung ist möglich?", "The cage over the two question marks has sum 9. The left column already has a 4 and the right a 3. Which assignment can work?"],
        choices: [["links 3, rechts 6", "3 left, 6 right"], ["links 6, rechts 3", "6 left, 3 right"]],
        why: ["Beide Paare ergeben 9. Die rechte Spalte schließt die 3 aus und bestimmt so die Anordnung.", "Both pairs add to 9. The right column rules out 3, fixing the placement."],
    },
    "kropki-sudoku": {
        rows: ["4 ● ?"],
        prompt: ["Der Punkt ist schwarz. Welche Möglichkeiten lässt allein der Punkt rechts neben der 4 zu?", "The dot is black. Which possibilities does the dot alone allow to the right of 4?"],
        choices: [["2 oder 8", "2 or 8"], ["3 oder 5", "3 or 5"]],
        why: ["Beim schwarzen Punkt ist eine Zahl das Doppelte der anderen. Der weiße Punkt steht für Abstand 1.", "A black dot means one digit is twice the other. The white dot means a difference of 1."],
    },
    "perlenschnursudoku": {
        rows: ["2 ─ 7", "└ ─ ?"],
        prompt: ["Diese drei Felder bilden ein gedachtes Teilstück einer Schnur. Die Zahl am Fragezeichen liegt in einer freien Zeile und Spalte. Welchen vorgemerkten Wert kannst du allein wegen der Schnur streichen?", "These three cells lie on one string. The question mark has a free row and column. Which pencilled-in digit can you remove because of the string alone?"],
        choices: [["7", "7"], ["5", "5"]],
        why: ["Die Felder einer Schnur haben verschiedene Ziffern, auch wenn sie in verschiedenen Zeilen und Spalten liegen.", "Cells on one string have distinct digits even when they are in different rows and columns."],
    },
    "tuer-an-tuer-sudoku": {
        rows: ["6 ┆ ?"],
        prompt: ["Links der markierten Tür steht eine 6. In der Spalte des rechten Felds steht bereits eine 7. Welche Zahl bleibt an der Tür?", "A 6 is left of the marked door. The right cell's column already contains a 7. Which value remains at the door?"],
        choices: [["5", "5"], ["8", "8"]],
        why: ["Nur 5 und 7 unterscheiden sich um genau 1 von 6. Die Spalte schließt 7 aus.", "Only 5 and 7 differ from 6 by exactly 1. The column rules out 7."],
    },
    "fensterkreuz-sudoku": {
        rows: ["❹ ·", "· ?"],
        prompt: ["Die zwei Felder liegen im selben blauen Fenster, aber in unterschiedlichen Zeilen und Spalten. Links oben steht eine 4. Welche Notiz streichst du im Fragezeichen?", "The two cells are in the same blue window but in different rows and columns. The top left is 4. Which note do you erase in the other cell?"],
        choices: [["4", "4"], ["6", "6"]],
        why: ["Das blaue Fenster hat seine eigene Einmaligkeitsregel, zusätzlich zu Zeile, Spalte und Diagonalen.", "The blue window has its own uniqueness rule, in addition to rows, columns and diagonals."],
    },
    "osternest-sudoku": {
        rows: ["? · ·", "· 0 ?", "· · ·"],
        prompt: ["Welche markierten Felder kannst du wegen der 0 als leer kennzeichnen?", "Which marked cells can you mark as empty because of the 0?"],
        choices: [["Beide", "Both"], ["Nur das Feld direkt rechts", "Only the cell immediately to the right"]],
        why: ["Ein Nesthinweis zählt alle acht Nachbarn, einschließlich der Diagonalen.", "A nest clue counts all eight neighbors, including diagonals."],
    },
    windrose: {
        rows: ["? · ·", "6 2 ·", "· · ·"],
        prompt: ["Die Vorgabe lautet 2 = W − NW. West steht links von der Mitte. Welcher Wert gehört nordwestlich davon hin?", "The clue is 2 = W − NW. West is left of the center. Which value belongs northwest of the center?"],
        choices: [["4", "4"], ["8", "8"]],
        why: ["Mit W = 6 liest sich der Hinweis als 2 = 6 − NW. Nur NW = 4 erfüllt ihn.", "With W = 6, the clue becomes 2 = 6 − NW. Only NW = 4 satisfies it."],
    },
    minesweeper: {
        rows: ["⚑ 1 ?", "· ? ·"],
        prompt: ["Die Flagge ist eine bestätigte Mine. Welche der beiden Fragezeichen kannst du wegen der 1 als frei behandeln?", "The flag is a confirmed mine. Which question marks can you treat as safe because of the 1?"],
        choices: [["Beide", "Both"], ["Nur das rechte", "Only the one on the right"]],
        why: ["Die 1 zählt auch diagonale Nachbarn. Mit einer bestätigten Mine sind alle weiteren Nachbarn frei.", "The 1 also counts diagonal neighbors. With one mine confirmed, all other neighbors are safe."],
    },
    "schachraetsel": {
        rows: ["· · ♚", "· · ·", "♔ ♕ ·"],
        prompt: ["Der schwarze König steht auf h8. Dein König steht auf f6, deine Dame auf g6. Welches Schach ist matt?", "The black king is on h8. Your king is on f6 and your queen is on g6. Which check is mate?"],
        choices: [["Dame nach g7", "Queen to g7"], ["Dame nach g8", "Queen to g8"]],
        why: ["Auf g7 ist die Dame vom eigenen König geschützt und kontrolliert g8 und h7. Auf g8 könnte der schwarze König sie schlagen.", "On g7 the queen is protected by her king and covers g8 and h7. On g8 the black king could capture her."],
    },
    "vier-gewinnt": {
        rows: ["· · · ·", "× · · ·", "● ● × ·"], targets: [8, 10], correct: 8,
        prompt: ["Du spielst ●. Tippe auf einen der beiden markierten Bodensteine, den du entfernen darfst.", "You play ●. Tap one of the marked bottom discs that you may remove."],
        why: ["Du darfst nur einen eigenen Bodenstein entfernen. Die Steine darüber sinken eine Position ab.", "You may remove only one of your own bottom discs. The discs above it fall by one space."],
    },
    spiegellabyrinth: {
        rows: ["□ ◉ ▪", "▪ ◎ □"],
        prompt: ["Drücke gedanklich →. Links steht ◉ vor einer Wand, rechts ist für ◎ nach links frei. Was passiert in diesem einen Zug?", "Imagine pressing →. The left token ◉ faces a wall, while the right token ◎ is clear to its left. What happens this turn?"],
        choices: [["Links bleibt ◉ stehen, rechts geht ◎ nach links.", "The left token stays; the right token moves left."], ["Beide bleiben stehen.", "Both tokens stay."]],
        why: ["Die rechte Figur spiegelt nur die waagerechte Richtung. Beide Felder werden getrennt auf Wände geprüft.", "The right token mirrors horizontal movement only. Wall checks are independent."],
    },
    "minotaurus-labyrinth": {
        rows: ["· · T", "· ▪ ·", "M · ·"],
        prompt: ["Theseus T steht rechts oben und wartet. Minotaurus M steht links unten und sein horizontaler Weg ist frei. Wohin geht M danach?", "Theseus T waits at the top right. Minotaur M is at the bottom left and its horizontal path is clear. Where does M move?"],
        choices: [["Zwei Felder nach rechts", "Two cells right"], ["Zwei Felder nach oben", "Two cells up"]],
        why: ["Der Minotaurus versucht bei jedem seiner bis zu zwei Schritte zuerst waagerecht näher zu kommen.", "On each of its up to two steps the Minotaur first tries to get closer horizontally."],
    },
    gruppen: {
        rows: ["Birne Flöte Geige", "Apfel Trommel Cello"],
        prompt: ["Flöte, Geige, Trommel und Cello sind noch offen. Welche Gruppe kannst du bestätigen?", "Flute, violin, drum and cello are still open. Which group can you confirm?"],
        choices: [["Musikinstrumente", "Musical instruments"], ["Streichinstrumente", "Bowed strings"]],
        why: ["Das Thema muss auf alle vier Wörter zutreffen. Flöte und Trommel schließen Streichinstrumente aus.", "The theme must fit all four words. Flute and drum rule out bowed strings."],
    },
    ermittlungsakte: {
        rows: ["A1 B1 C1", "A2 B2 C2"],
        prompt: ["In Reihe 1 ist genau eine Person schuldig. A1 ist bestätigt schuldig, A2 in Reihe 2 steht noch offen. Welche Zuordnung ist aus der Spur sicher?", "Exactly one person in row 1 is guilty. A1 is confirmed guilty. A2 in row 2 is still open. What can you prove from this clue?"],
        choices: [["B1 ist unschuldig.", "B1 is innocent."], ["A2 ist unschuldig.", "A2 is innocent."]],
        why: ["A1 erfüllt die Anzahl für Reihe 1 bereits ganz. Die Spur liefert keine Zuordnung in Reihe 2.", "A1 already accounts for the required total in row 1. The clue does not classify row 2."],
    },
    "row-shift": { why: ["Du kannst einen Stein nur entlang derselben Zeile oder Spalte in Richtung der Lücke bewegen.", "A tile can move toward the gap only along its row or column."] },
    twiddle: {
        rows: ["1 2", "3 4"],
        why: ["Eine Rechtsdrehung bewegt jedes der vier Felder zum nächsten Eckplatz im Uhrzeigersinn.", "A clockwise turn moves every cell to the next corner in clockwise order."],
    },
    fillomino: {
        rows: ["2 2 ?", "· · ·"],
        why: ["Waagerecht verbundene Felder mit gleichem Wert bilden ein Gebiet. Eine dritte 2 würde das Gebiet zu groß machen.", "Orthogonally connected cells of the same value form one region. A third 2 would make it too large."],
    },
    "summe-produkt": {
        rows: ["4 5", "15 ?"],
        why: ["Das Produkt der linken Spalte ist 60. Rechts muss daher 60 ÷ 5 = 12 stehen.", "The left column product is 60. The right column therefore needs 60 ÷ 5 = 12."],
    },
    "friedman-zahlen": {
        rows: ["1 2 7"],
        why: ["2⁷ ist 128. Das vorangestellte −1 senkt den Wert auf 127, während die Ziffern 1, 2 und 7 in ihrer Reihenfolge bleiben.", "2⁷ is 128. The leading −1 reduces it to 127 while keeping digits 1, 2 and 7 in order."],
    },
    "h2o": {
        rows: ["H · H", "· H ·"],
        why: ["Jedes H gehört genau einem Wassermolekül. Ein O verbindet sich mit zwei orthogonal benachbarten H.", "Each H belongs to exactly one molecule. An O joins two orthogonally adjacent H cells."],
    },
    farbfolge: {
        why: ["Spiele jede neue Folge vollständig vom ersten Ton an. Im Trainingsmodus kannst du sie erneut abspielen.", "Play each new sequence from the first tone. In practice mode you can replay it."],
    },
    "farbfolge-extrem": {
        rows: ["① · ·", "· ② ·", "· · ·"],
        why: ["Ein Feld darf mehrfach in derselben Folge vorkommen. Merke dir seine Position und die Reihenfolge der Töne.", "A field can occur more than once in a sequence. Remember its position and the order of the tones."],
    },
    wortspur: {
        why: ["Gelb bestätigt den Buchstaben, schließt aber diese Position aus. Ein grünes Feld bestätigt beides.", "Yellow confirms the letter but rules out that position. Green confirms both."],
    },
    zehnergitter: {
        rows: ["1 2 3 4 5", "6 7 8 9 ?"],
        prompt: ["Eine Zeile enthält bereits 1 bis 9. Welche Ziffer fehlt dort selbst dann, wenn die Spaltensumme Alternativen zulässt?", "A row already contains 1 through 9. Which digit is missing even if the column total would allow other entries?"],
        why: ["Jede Zeile enthält alle zehn Ziffern genau einmal. Danach prüfst du noch die Spaltensumme und die Nachbarschaft.", "Each row uses all ten digits exactly once. Then check the column total and nearby duplicates."],
    },
    "unbekannte-maschine": {
        rows: ["A B → ?"],
        why: ["Bei 2 und 2 liefern beide Regeln 4. Bei 2 und 3 liefern sie 5 und 6, sodass eine Abfrage genügt.", "On 2 and 2 both rules return 4. On 2 and 3 they return 5 and 6, so one test separates them."],
    },
    einsteinraetsel: {
        rows: ["· Tee Kaffee", "Ada ✓ ?", "Ben · ·"],
        why: ["Jede Person hat genau ein Getränk. Ein Haken schließt im zugehörigen Teilraster die weiteren Möglichkeiten seiner Reihe und Spalte aus.", "Each person has exactly one drink. A check eliminates the other possibilities in its row and column of that subgrid."],
    },
    schachaufstellung: {
        rows: ["· · ·", "· 0 ?", "· · ·"],
        why: ["Eine 0 ist eine besonders starke Vorgabe: Kein Turm, keine Dame und keine andere Figur darf dieses Feld erreichen.", "A 0 is a strong clue: no rook, queen or other piece may attack that square."],
    },
    "pentomino-puzzle": {
        rows: ["▓ ▓ ·", "· ▓ ·", "· ▓ ▓"],
        why: ["Drehen und Spiegeln ändern die Form, die Platzierung muss aber in das freie Netz passen. Ein bereits belegtes Feld ist tabu.", "Rotate or mirror the piece to fit the free space. You cannot reuse a cell that is already covered."],
    },
    slitherlink: {
        rows: ["· · ·", "· 0 ·", "· · ·"],
        why: ["Die 0 betrifft alle vier Seiten genau dieses Feldes. Setze dort Ausschlussmarkierungen, bevor du den Nachbarhinweis prüfst.", "The 0 applies to all four sides of this cell. Mark them excluded before checking the adjacent clue."],
    },
    quoridor: {
        why: ["Stelle dir nach dem Mauerzug einen Weg für jede Figur vor. Selbst ein großer Umweg zählt, wenn das Ziel erreichbar bleibt.", "After placing a wall, trace a path for each pawn. Even a long detour counts if the goal is reachable."],
    },
    "lichtstrahl": {
        why: ["Verfolge beide Strahlen vom Startpunkt. Wenn sie dasselbe freie Feld beanspruchen, muss mindestens ein Verlauf geändert werden.", "Trace both beams from their origins. If they claim the same empty cell, at least one path must change."],
    },
    "streichholzraetsel": {
        rows: ["6 + 4 = 13"],
        prompt: ["Ändere die 6 mit genau einem versetzten Streichholz. Welche Ziffer macht die Gleichung richtig?", "Change the 6 by moving exactly one match. Which digit fixes the equation?"],
        choices: [["9", "9"], ["8", "8"]],
        why: ["Versetze das untere linke Holz der 6 nach rechts oben. So entsteht die 9 und 9 + 4 ergibt 13.", "Move the bottom left match of the 6 to the top right. This forms a 9 and 9 + 4 equals 13."],
    },
};

export function practiceFor(id) {
    return examples[id];
}

export function renderPracticeDiagram(target, example, solved, active, picked) {
    const rows = example.rows.map((row) => row.split(" "));
    const diagram = document.createElement("div");
    diagram.className = "practice-diagram";
    diagram.style.setProperty("--columns", Math.max(...rows.map((row) => row.length)));
    rows.flat().forEach((value, index) => {
        const interactive = example.targets?.includes(index);
        const tile = document.createElement(interactive ? "button" : "span");
        const selected = solved && index === example.correct;
        tile.textContent = selected ? (value === "?" ? "✓" : value) : value === "·" ? "" : value;
        if (value === "■" || value === "▰" || value === "✓" || example.region?.includes(index)) tile.classList.add("practice-fixed");
        if (value === "≈" || example.water?.includes(index)) tile.classList.add("practice-water");
        if (selected) tile.classList.add("practice-answer");
        if (interactive) {
            tile.type = "button";
            tile.disabled = !active || solved;
            tile.setAttribute("aria-label", `${copy("practiceCell")} ${Math.floor(index/rows[0].length)+1}, ${index%rows[0].length+1}`);
            tile.addEventListener("click", () => picked(index === example.correct));
        }
        diagram.append(tile);
    });
    target.replaceChildren(diagram);
}
