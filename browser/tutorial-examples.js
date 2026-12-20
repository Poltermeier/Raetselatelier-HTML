import { copy, pick } from "./language.js?v=33";

// Small positions tailored to the rule being practiced. Only the marked
// alternatives are interactive; the position is independent of the live game.
const examples = {
    "programm-ohne-programmierer": {
        rows: ["· ▧ ·", "★ ↑ ▧", "· · ·"],
        prompt: ["Der Roboter schaut nach oben. Vor ihm steht eine Wand. Was bringt ihn zum Stern?", "The robot faces up towards a wall. How can it reach the star?"],
        choices: [["Nach links drehen, dann vorwärts", "Turn left, then move forward"], ["Nach rechts drehen, dann vorwärts", "Turn right, then move forward"]],
        why: ["Setze „Wenn Wand voraus“ vor „Nach links drehen“. So dreht sich nur ein Roboter mit einer Wand vor sich. Der nächste Baustein „1 Feld vorwärts“ gilt wieder für alle.", "Place “If wall ahead” before “Turn left”. Only robots facing a wall turn. The next block “Move one tile” applies to everyone."],
    },
    zeitparadoxon: {
        rows: ["1 a ·", "2 A ★"],
        prompt: ["Figur 1 zieht jetzt auf a. Was muss Figur 2 in diesem Zug tun, bevor sie durch A gehen kann?", "Actor 1 is moving onto a. What must actor 2 do this turn before passing through A?"],
        choices: [["Warten", "Wait"], ["Sofort durch A", "Pass through A now"]],
        why: ["Nur die Positionen zu Zugbeginn zählen. Im nächsten Zug hält Figur 1 die Tür offen.", "Only starting positions count. Actor 1 holds the door open next turn."],
    },
    wortleiter: {
        rows: ["H A U S", "· · · ·", "M A U L"],
        prompt: ["Welches deutsche Wort verbindet HAUS mit MAUL in zwei Schritten?", "Which German word connects HAUS to MAUL in two moves?"],
        choices: [["MAUS", "MAUS"], ["BAUM", "BAUM"]],
        why: ["Ersetze H durch M und dann S durch L. Alle anderen Buchstaben bleiben an ihrem Platz.", "Replace H with M and then S with L. Every other letter stays in place."],
    },
    musterwiedererkennung: {
        rows: ["◆ ◆ ·", "▲ ● ·", "● ▲ ·"],
        targets: [3, 5], correct: 5,
        prompt: ["Die Vorlage ist eine Zweierreihe ● ▲ mit ● als Klickfeld. In welcher Zeile kannst du sie in der gezeigten Drehung markieren?",
                 "The template is a two-cell row ● ▲ with ● as its anchor. Which row fits the current orientation?"],
        why: ["Unten liegt ▲ direkt rechts von ●. In der Mitte müsstest du die Vorlage erst um 180° drehen.",
              "The bottom row has ▲ immediately to the right of ●. The middle row would require a half-turn."],
    },
    zahlenlabyrinth: {
        rows: ["25 17 20", "24 36 42", "31 35 33"],
        region: [0], targets: [1, 3], correct: 3,
        prompt: ["Du startest bei 25. Als Nächstes muss die Zahl durch 6 teilbar sein. Auf welches Nachbarfeld gehst du?",
                 "You start on 25. The next number must be divisible by 6. Which neighboring cell can you enter?"],
        why: ["24 ist direkt unter 25 und durch 6 teilbar. Bei 17 bleibt beim Teilen ein Rest.",
              "24 is directly below 25 and divisible by 6. Dividing 17 leaves a remainder."],
    },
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
    sudoku: {
        rows: ["1 2 ?", "4 5 6", "· 8 9"],
        prompt: ["In diesem Block fehlen zwei Ziffern. In der obersten Zeile steht außerhalb des Blocks schon eine 7. Welche Ziffer gehört ins Fragezeichen?", "Two digits are missing from this box. The top row already contains a 7 outside the box. Which digit belongs at the question mark?"],
        choices: [["3", "3"], ["7", "7"]],
        why: ["Im Block fehlen 3 und 7. Die Zeile schließt die 7 oben aus. Also steht oben rechts die 3 und unten links die 7.", "The box needs 3 and 7. The top row rules out 7, so 3 goes at the top right and 7 at the bottom left."],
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

const miniPuzzles = {
    labyrinth: {
        prompt: ["Gehe vom Start zum Stern. Tippe auf begehbare Nachbarfelder.",
                 "Go from the start to the star. Tap neighboring cells with open passages."],
        why: ["Der offene Gang führt zuerst nach rechts und dann nach unten.",
              "The open passage goes right, then down."],
        render: classicMazePractice,
    },
    teilbarkeit: {
        prompt: ["Ergänze das markierte Gebiet um die zwei fehlenden Symbole.",
                 "Add the two missing symbols to the marked region."],
        why: ["Kreuz und Stern schließen seitlich an das Gebiet an. Damit kommt jedes Symbol einmal vor.",
              "The cross and star share a side with the region, which now has one of each symbol."],
        render: symbolRegionPractice,
    },
    schlaengelwort: {
        prompt: ["Lege BAUM. Folge den Linien und benutze alle vier Felder.",
                 "Spell BAUM (tree) by following the lines and using all four tiles."],
        why: ["Gehe von B diagonal zu A, von A nach oben zu U und von U diagonal zu M.",
              "Go diagonally from B to A, up to U, then diagonally to M."],
        render: snakeWordPractice,
    },
    "woerter-im-wort": {
        prompt: ["Finde ein Wort aus sechs Buchstaben. Die beiden Hinweise geben die Buchstaben für die markierten Bereiche.",
                 "Find a six-letter German word. The clues give the letters for the marked ranges."],
        why: ["GART enthält T, R, A, G. In ARTEN stecken dieselben Buchstaben wie in RATEN.",
              "GART contains T, R, A, G. ARTEN has the same letters as RATEN."],
        render: overlappingWordPractice,
    },
    regelmutation: {
        prompt: ["Setze die Figur zuerst auf den Diagonalpfeil. Ziehe danach zum Stern.",
                 "Move the pawn onto the diagonal arrow first, then reach the star."],
        why: ["Der Diagonalpfeil schaltet den direkten Zug zum Stern frei.",
              "The diagonal arrow unlocks the direct move to the star."],
        render: mutationPractice,
    },
    "unzuverlaessiger-solver": {
        prompt: ["Prüfe die drei Folgerungen. Tippe auf die erste, die aus den Vorgaben nicht zwingend folgt.",
                 "Check the three inferences. Select the first one that does not necessarily follow from the givens."],
        why: ["Ein Objekt kann zu C und D gehören, solange es nicht in B liegt. Die Vorgaben schließen diese Belegung nicht aus.",
              "An object can be in C and D as long as it is outside B. The givens allow that counterexample."],
        render: solverPractice,
    },
    stromnetz: {
        prompt: ["Verteile fünf Einheiten von Q über A und B. X braucht drei, Y zwei. Jeder Verteiler gibt genau weiter, was er erhält.",
                 "Route five units from Q through A and B. X needs three and Y needs two. Each junction sends on exactly what it receives."],
        why: ["X braucht beide Zuleitungen voll ausgelastet. Y hat nur eine Zuleitung, also muss A insgesamt vier Einheiten weitergeben.",
              "X needs both incoming lines at capacity. Y has only one incoming line, so A must pass on four units in all."],
        render: flowPractice,
    },
    ermittlungsakte: {
        prompt: ["Ordne die drei Personen zu. Begründe jede Zuordnung mit einer bereits freigeschalteten Spur.",
                 "Classify the three people. Use an unlocked clue to justify each decision."],
        why: ["Jede bewiesene Zuordnung schaltet eine neue Spur frei. Die letzte Spur kann man erst auswerten, wenn Emils Rolle feststeht.",
              "Each proven classification unlocks a clue. The final clue can only be used once Emil’s role is known."],
        render: casePractice,
    },
    quoridor: {
        prompt: ["Erreiche mit der blauen Figur die obere Kante. Die rote Übungsfigur bleibt stehen. Über sie darfst du springen, wenn das Feld dahinter frei ist. Der dicke Strich ist eine Mauer.",
                 "Reach the top edge with the blue pawn. The red practice pawn stays still. You can jump it if the square beyond is free. The thick line is a wall."],
        why: ["Eine Mauer blockiert nur den Übergang zwischen zwei Feldern. Ein Sprung über die benachbarte Figur kann zwei Schritte ersetzen.",
              "A wall blocks the crossing between two squares. Jumping an adjacent pawn can replace two steps."],
        render: quoridorPractice,
    },
    schaltmatrix: {
        prompt: ["Schalte alle Lampen aus. Jeder Klick kippt das Feld und seine direkten Nachbarn. Derselbe Schalter wirkt zweimal wie kein Schalter.",
                 "Turn every light off. Each click toggles the chosen square and its direct neighbors. Two presses cancel out."],
        why: ["Für jede anfangs leuchtende Lampe brauchst du eine ungerade Anzahl an Änderungen. Bereits dunkle Lampen brauchen eine gerade Anzahl.",
              "An initially lit lamp needs an odd number of changes. Lamps that started dark need an even number."],
        render: switchPractice,
    },
    "rotate-rings": {
        prompt: ["Löse alle Ringe. B und C hängen in den Mulden von A. Die Stange zwischen B und C lässt keine Lücke an ihren Enden vorbei.",
                 "Free every ring. B and C hang in the sockets of A. The rod between B and C lets no gap past its ends."],
        why: ["Liegt eine Lücke in der Mulde, gleitet der Ring heraus. Fällt C weg, fällt auch die Stange, und B kann seine Lücke auf dem kurzen Weg zur Mulde drehen. Mit leeren Mulden gleitet A zuletzt von selbst heraus.",
              "Once a gap sits in the socket, that ring slides out. When C is gone, the rod drops too, and B can turn its gap the short way to the socket. With empty sockets, A finally slides out on its own."],
        render: ringsPractice,
    },
};

export function miniPuzzleFor(id) {
    return miniPuzzles[id];
}

function exerciseButton(label, action) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = label;
    button.addEventListener("click", action);
    return button;
}

function classicMazePractice(target, state, active, grade) {
    const grid = document.createElement("div");
    grid.className = "practice-diagram";
    grid.style.setProperty("--columns", 2);
    state.classicMaze ??= 0;
    for (const [i, mark] of ["S", "·", "·", "★"].entries()) {
        const button = exerciseButton(mark, () => {
            if (state.classicMaze === 0 && i === 1) {
                state.classicMaze = 1;
                classicMazePractice(target, state, active, grade);
                target.querySelector('[data-goal]')?.focus();
            } else if (state.classicMaze === 1 && i === 3) {
                state.classicMaze = 3;
                grade(true);
            } else grade(false);
        });
        if (i === 0) button.style.borderBottom = "4px solid currentColor";
        if (i === 2) button.style.borderRight = "4px solid currentColor";
        if (i === 3) button.dataset.goal = "";
        button.disabled = !active || state.classicMaze === i;
        button.classList.toggle("practice-answer", state.classicMaze === i);
        grid.append(button);
    }
    target.replaceChildren(grid);
}

function symbolRegionPractice(target, state, active, grade) {
    const grid = document.createElement("div");
    grid.className = "practice-diagram";
    grid.style.setProperty("--columns", 3);
    state.regionSymbols ??= [];
    const symbols = [["◉", "#1c63a1"], ["▲", "#a44908"], ["◇", "#91236e"],
        ["▦", "#127346"], ["✚", "#ab302d"], ["★", "#785704"]];
    for (const [i, kind] of [0, 1, 2, 3, null, 4, 5, 2, 0].entries()) {
        const [symbol, color] = symbols[kind] ?? [];
        const tile = symbol ? exerciseButton(symbol, () => {
            if (i !== 5 && i !== 6) return grade(false);
            state.regionSymbols.push(i);
            if (state.regionSymbols.length === 2) grade(true);
            else symbolRegionPractice(target, state, active, grade);
        }) : document.createElement("span");
        if (symbol) {
            const selected = i < 4 || state.regionSymbols.includes(i);
            tile.style.color = color;
            tile.disabled = !active || selected;
            tile.classList.toggle("practice-answer", selected);
        } else tile.classList.add("practice-fixed");
        grid.append(tile);
    }
    target.replaceChildren(grid);
}

function snakeWordPractice(target, state, active, grade) {
    const diagram = document.createElement("div");
    diagram.className = "practice-diagram";
    diagram.style.setProperty("--columns", 3);
    state.snakeWordPath ??= [];
    const marks = ["B", "─", "U", "│", "╳", "│", "M", "─", "A"];
    const answer = [0, 8, 2, 6];
    for (const [index, mark] of marks.entries()) {
        const letter = /^[A-Z]$/.test(mark);
        const tile = letter ? exerciseButton(mark, () => {
            if (index !== answer[state.snakeWordPath.length]) {
                grade(false);
                return;
            }
            state.snakeWordPath.push(index);
            if (state.snakeWordPath.length === answer.length) grade(true);
            else {
                snakeWordPractice(target, state, active, grade);
                target.querySelector('[data-next]')?.focus();
            }
        }) : document.createElement("span");
        tile.textContent = mark;
        if (letter) {
            tile.disabled = !active || state.snakeWordPath.includes(index);
            tile.classList.toggle("practice-answer", state.snakeWordPath.includes(index));
            if (index === answer[state.snakeWordPath.length]) tile.dataset.next = "";
        }
        diagram.append(tile);
    }
    target.replaceChildren(diagram);
}

function overlappingWordPractice(target, state, active, grade) {
    const panel = document.createElement("div");
    panel.className = "mini-case";
    for (const clue of ["1–4 · TRAG", "2–6 · RATEN"]) {
        const row = document.createElement("div");
        row.textContent = clue;
        panel.append(row);
    }
    const form = document.createElement("form");
    form.className = "tutorial-answer";
    const field = document.createElement("input");
    field.type = "text";
    field.maxLength = 6;
    field.value = state.overlapWord ?? "";
    field.setAttribute("aria-label", pick(["Sechs Buchstaben", "Six letters"]));
    const check = document.createElement("button");
    check.type = "submit";
    check.textContent = copy("check");
    field.disabled = check.disabled = !active;
    form.addEventListener("submit", (event) => {
        event.preventDefault();
        state.overlapWord = field.value.trim().toUpperCase();
        const solved = state.overlapWord === "GARTEN";
        grade(solved);
        if (!solved) target.querySelector("input")?.focus();
    });
    form.append(field, check);
    panel.append(form);
    target.replaceChildren(panel);
}

function mutationPractice(target, state, active, grade) {
    const grid = document.createElement("div");
    grid.className = "practice-diagram";
    grid.style.setProperty("--columns", 3);
    const position = state.mutationPosition ?? 0;
    for (const [index, mark] of ["", "↗", "■", "■", "■", "★"].entries()) {
        const move = index === 1 || index === 5;
        const tile = move ? exerciseButton(mark, () => {
            if (index === 1) {
                state.mutationPosition = index;
                mutationPractice(target, state, active, grade);
                target.querySelector('[data-goal]')?.focus();
            } else if (position === 1) {
                state.mutationPosition = index;
                grade(true);
            } else {
                grade(false);
            }
        }) : document.createElement("span");
        tile.textContent = position === index ? "♟" : mark;
        tile.classList.toggle("practice-fixed", mark === "■");
        tile.classList.toggle("practice-answer", position === index);
        if (move) {
            tile.disabled = !active || (index === 1 && position === 1);
            tile.setAttribute("aria-label", index === 1 ? pick(["Diagonalpfeil", "Diagonal arrow"]) : pick(["Stern", "Star"]));
            if (index === 5) tile.dataset.goal = "";
        }
        grid.append(tile);
    }
    target.replaceChildren(grid);
}

function solverPractice(target, state, active, grade) {
    const panel = document.createElement("div");
    panel.className = "mini-case";
    const givens = [["Alle A sind B.", "All A are B."], ["Einige A sind D.", "Some A are D."],
                    ["Kein B ist C.", "No B are C."]];
    for (const statement of givens) {
        const line = document.createElement("div");
        line.textContent = pick(statement);
        panel.append(line);
    }
    const inferences = [["Einige B sind D.", "Some B are D."], ["Kein D ist C.", "No D are C."],
                        ["Kein A ist C.", "No A are C."]];
    for (const [index, statement] of inferences.entries()) {
        const line = document.createElement("div");
        const button = exerciseButton(`${index+1}. ${pick(statement)}`, () => {
            state.solverChoice = index;
            grade(index === 1);
        });
        button.disabled = !active;
        button.classList.toggle("accent", state.solverChoice === index);
        line.append(button);
        panel.append(line);
    }
    target.replaceChildren(panel);
}

function flowPractice(target, state, active, grade) {
    const lines = [["Q", "A", 4], ["Q", "B", 2], ["A", "X", 2], ["A", "Y", 2], ["B", "X", 1]];
    state.flows ??= lines.map(() => 0);
    const panel = document.createElement("div");
    panel.className = "mini-flow";
    for (const [index, [from, to, capacity]] of lines.entries()) {
        const label = document.createElement("label");
        label.textContent = `${from} → ${to}`;
        const select = document.createElement("select");
        for (let amount = 0; amount <= capacity; amount++) select.add(new Option(`${amount} / ${capacity}`, amount));
        select.value = state.flows[index];
        select.disabled = !active;
        select.addEventListener("change", () => { state.flows[index] = Number(select.value); });
        label.append(select);
        panel.append(label);
    }
    const check = exerciseButton(copy("check"), () => {
        const balance = { Q: 0, A: 0, B: 0, X: 0, Y: 0 };
        lines.forEach(([from, to], i) => { balance[from] += state.flows[i]; balance[to] -= state.flows[i]; });
        grade(balance.Q === 5 && balance.A === 0 && balance.B === 0 && balance.X === -3 && balance.Y === -2);
    });
    check.disabled = !active;
    panel.append(check);
    target.replaceChildren(panel);
}

function casePractice(target, state, active, grade) {
    const names = ["Nora", "Emil", "Mina"];
    const roles = [false, true, false];
    const clues = [
        ["In A1 sitzt eine unschuldige Person.", "The person in A1 is innocent."],
        ["Direkt rechts von Nora sitzt eine schuldige Person.", "The person immediately to Nora’s right is guilty."],
        ["Von Emil und Mina ist genau eine Person schuldig.", "Exactly one of Emil and Mina is guilty."],
    ];
    state.caseEntries ??= 0;
    const panel = document.createElement("div");
    panel.className = "mini-case";
    const clue = document.createElement("p");
    clue.textContent = pick(clues[Math.min(state.caseEntries, 2)]);
    panel.append(clue);
    for (const [index, name] of names.entries()) {
        const row = document.createElement("div");
        row.textContent = `${String.fromCharCode(65+index)}1 · ${name} `;
        for (const role of [false, true]) {
            const label = role ? pick(["Schuldig", "Guilty"]) : pick(["Unschuldig", "Innocent"]);
            const button = exerciseButton(label, () => {
                if (index !== state.caseEntries || role !== roles[index]) {
                    grade(false);
                    return;
                }
                state.caseEntries++;
                if (state.caseEntries === names.length) grade(true);
                else {
                    casePractice(target, state, true, grade);
                    target.querySelector("button:enabled")?.focus();
                }
            });
            button.setAttribute("aria-label", `${name} · ${label}`);
            button.disabled = !active || index < state.caseEntries;
            button.classList.toggle("accent", index < state.caseEntries && role === roles[index]);
            row.append(button);
        }
        panel.append(row);
    }
    target.replaceChildren(panel);
}

function quoridorPractice(target, state, active, grade) {
    const size = 5, opponent = 12;
    state.pawn ??= 22;
    const panel = document.createElement("div");
    panel.className = "mini-grid mini-quoridor";
    panel.style.setProperty("--columns", size);
    const wall = (a, b) => Math.min(a,b) === 6 && Math.max(a,b) === 11;
    const playable = new Set();
    const [r, c] = [Math.floor(state.pawn/size), state.pawn%size];
    for (const [dr, dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
        const rr = r+dr, cc = c+dc, near = rr*size+cc;
        if (rr<0 || rr>=size || cc<0 || cc>=size || wall(state.pawn,near)) continue;
        if (near !== opponent) playable.add(near);
        else if (rr+dr>=0 && rr+dr<size && cc+dc>=0 && cc+dc<size && !wall(near,near+dr*size+dc)) {
            playable.add(near+dr*size+dc);
        } else {
            for (const side of [-1,1]) {
                const corners = [rr+side*dc, cc+side*dr];
                const diagonal = corners[0]*size+corners[1];
                if (corners.every((value) => value>=0 && value<size) && !wall(near,diagonal)) playable.add(diagonal);
            }
        }
    }
    for (let index = 0; index < size*size; index++) {
        const button = exerciseButton(index === opponent ? "●" : index === state.pawn ? "◆" : index<size ? "·" : " ", () => {
            state.pawn = index;
            if (index < size) grade(true);
            else {
                quoridorPractice(target, state, true, grade);
                target.querySelector("button:enabled")?.focus();
            }
        });
        button.setAttribute("aria-label", `${copy("practiceCell")} ${Math.floor(index/size)+1}, ${index%size+1}${index===state.pawn ? " · ◆" : ""}`);
        button.classList.toggle("accent", index === state.pawn);
        button.classList.toggle("mini-opponent", index === opponent);
        button.classList.toggle("mini-wall", index === 6);
        button.disabled = !active || !playable.has(index);
        panel.append(button);
    }
    target.replaceChildren(panel);
}

function ringsPractice(target, state, active, grade) {
    // Eight positions, counted counterclockwise from the right. B and C run through sockets on A
    // and come out with their gaps on 4 (B) and 2 (C). A rod lies between B and C and rests on
    // B at 5 and on C at 1: no gap may turn onto these ends until B or C is gone.
    const slots = 8, names = ["A", "B", "C"], radius = 22;
    const centers = [[64, 50], [134, 50], [64, 120]];
    state.rings ??= [0, 6, 4];
    state.present ??= [true, true, true];
    const rod = () => state.present[1] && state.present[2];
    const settle = () => {
        if (state.present[1] && state.rings[1] === 4) state.present[1] = false;
        if (state.present[2] && state.rings[2] === 2) state.present[2] = false;
        if (!state.present[1] && !state.present[2]) state.present[0] = false;
    };
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 200 170");
    svg.setAttribute("width", "200");
    svg.setAttribute("height", "170");
    svg.setAttribute("role", "img");
    svg.style.justifySelf = "center";
    const left = state.present.filter(Boolean).length;
    svg.setAttribute("aria-label", pick([`${left} von 3 Ringen hängen noch`, `${left} of 3 rings still attached`]));
    const element = (name, attributes) => {
        const node = document.createElementNS(svg.namespaceURI, name);
        Object.entries(attributes).forEach(([key, value]) => node.setAttribute(key, value));
        return node;
    };
    svg.append(element("rect", {x: 2, y: 2, width: 196, height: 166, rx: 10, fill: "#f7f0e3"}));
    const colors = ["#ff8a14", "#2f7bff", "#9b4dea"];
    const stubs = [[[86, 50], [112, 50]], [[64, 72], [64, 98]]];
    stubs.forEach(([from, to], index) => {
        if (state.present[0] && state.present[index + 1]) {
            svg.append(element("line", {x1: from[0], y1: from[1], x2: to[0], y2: to[1], stroke: colors[0], "stroke-width": 5}));
        }
    });
    colors.forEach((color, ring) => {
        if (!state.present[ring]) return;
        const [cx, cy] = centers[ring];
        if (ring === 0) {
            svg.append(element("circle", {cx, cy, r: radius + 4, fill: color}));
            svg.append(element("circle", {cx, cy, r: 10, fill: "#fffdf7"}));
        } else {
            const gap = state.rings[ring] * Math.PI / 4, half = .47;
            const point = (angle) => `${cx + radius * Math.cos(angle)} ${cy - radius * Math.sin(angle)}`;
            svg.append(element("path", {d: `M ${point(gap + half)} A ${radius} ${radius} 0 1 0 ${point(gap - half)}`,
                fill: "none", stroke: color, "stroke-width": 9, "stroke-linecap": "round"}));
        }
        const label = element("text", {x: cx, y: cy + 5, "text-anchor": "middle", "font-size": 14, "font-weight": 700, fill: "#233a32"});
        label.textContent = names[ring];
        svg.append(label);
    });
    stubs.forEach(([, to], index) => {
        if (state.present[0] && state.present[index + 1]) {
            const [x, y] = to;
            svg.append(element("rect", {x: x - 7, y: y - 7, width: 14, height: 14, rx: 4, fill: colors[0], stroke: "#233a32", "stroke-opacity": .35}));
        }
    });
    if (rod()) {
        svg.append(element("line", {x1: 119, y1: 61, x2: 71, y2: 109, stroke: "#5d6977", "stroke-width": 10, "stroke-linecap": "round"}));
        svg.append(element("line", {x1: 119, y1: 61, x2: 71, y2: 109, stroke: "#8f9cab", "stroke-width": 6, "stroke-linecap": "round"}));
        svg.append(element("rect", {x: 87, y: 77, width: 16, height: 16, rx: 4, fill: "#fbf8f1", stroke: "#c9c2b3",
            transform: "rotate(45 95 85)"}));
    }
    const buttons = document.createElement("div");
    [1, 2].forEach((ring) => [[-1, "↺"], [1, "↻"]].forEach(([direction, glyph]) => {
        const name = names[ring];
        const button = exerciseButton(`${name} ${glyph}`, () => {
            const next = (state.rings[ring] - direction + slots) % slots;
            const stop = ring === 1 ? 5 : 1;
            if (rod() && next === stop) {
                state.note = pick([`Die Stange hält die Lücke von ${name} auf. Dreh andersherum oder löse zuerst den anderen Ring.`,
                    `The rod stops ${name}'s gap. Turn the other way or free the other ring first.`]);
            } else {
                state.note = "";
                state.rings[ring] = next;
                settle();
            }
            if (!state.present.some(Boolean)) grade(true);
            else {
                ringsPractice(target, state, true, grade);
                target.querySelectorAll("button")[(ring - 1) * 2 + (direction > 0)].focus();
            }
        });
        button.disabled = !active || !state.present[ring];
        button.setAttribute("aria-label", pick([`Ring ${name} ${direction > 0 ? "im Uhrzeigersinn" : "gegen den Uhrzeigersinn"} drehen`,
            `Turn ring ${name} ${direction > 0 ? "clockwise" : "counterclockwise"}`]));
        buttons.append(button);
    }));
    const note = document.createElement("p");
    note.setAttribute("role", "status");
    note.textContent = state.note || "";
    const panel = document.createElement("div");
    panel.className = "mini-case";
    panel.append(svg, buttons, note);
    target.replaceChildren(panel);
}

function switchPractice(target, state, active, grade) {
    const masks = Array.from({length: 9}, (_, index) => {
        const r = Math.floor(index/3), c = index%3;
        return Array.from({length: 9}, (_, i) => Math.abs(r-Math.floor(i/3))+Math.abs(c-i%3) <= 1 ? 1<<i : 0)
            .reduce((mask, bit) => mask | bit, 0);
    });
    state.lights ??= masks[0] ^ masks[4] ^ masks[8];
    const panel = document.createElement("div");
    panel.className = "mini-grid";
    panel.style.setProperty("--columns", 3);
    masks.forEach((mask, i) => {
        const lit = Boolean(state.lights & (1<<i));
        const cell = exerciseButton(lit ? "●" : "○", () => {
            state.lights ^= mask;
            if (!state.lights) grade(true);
            else {
                switchPractice(target, state, true, grade);
                target.querySelectorAll("button")[i].focus();
            }
        });
        cell.className = lit ? "mini-lit" : "";
        cell.disabled = !active;
        cell.setAttribute("aria-pressed", String(lit));
        cell.setAttribute("aria-label", `${copy("practiceCell")} ${i+1}`);
        panel.append(cell);
    });
    target.replaceChildren(panel);
}
