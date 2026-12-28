import puzzles from "./catalog-data.js?v=995e2739";
import { translateClue } from "./localized-clues.js?v=5dfca9da";
import { translateMessage } from "./game-messages.js?v=b67ebb5a";

const preference = "simons-raetselatelier.language";
export const homeText = {
    notepad: ["Notizblock", "Notepad"],
    notepadPin: ["Rechts anheften", "Pin to the right"],
    notepadUnpin: ["Abheften", "Unpin"],
    notepadText: ["Textnotizen", "Written notes"],
    notepadDraw: ["Freihand zeichnen", "Freehand drawing"],
    notepadUndo: ["Letzten Strich zurücknehmen", "Undo last stroke"],
    yourStudio: ["Dein Atelier", "Your studio"],
    recommended: ["Für dich empfohlen", "Recommended for you"],
    recommendEdit: ["Interessen ändern", "Change interests"],
    recommendStart: ["Passende Rätsel finden", "Find puzzles for me"],
    recommendHide: ["Empfehlungen ausblenden", "Hide recommendations"],
    recommendMix: ["Eine bunte Mischung", "A colorful mix"],
    recommendNew: ["Mal was anderes", "Something different"],
    interestTitle: ["Welche Rätsel passen zu dir?", "Which puzzles suit you?"],
    interestIntro: ["Drei freiwillige Fragen für deine persönlichen Vorschläge. Der ganze Katalog bleibt offen.",
        "Three optional questions for your personal suggestions. The whole catalog stays open."],
    interestEditIntro: ["Deine Antworten bleiben in diesem Browser. Der ganze Katalog bleibt offen.",
        "Your answers stay in this browser. The whole catalog stays open."],
    interestQuestion: ["Was rätselst du gerne?", "What do you like to solve?"],
    interestSeveral: ["Mehrere Antworten möglich", "Choose as many as you like"],
    timeQuestion: ["Wie viel Zeit möchtest du investieren?", "How much time would you like to spend?"],
    levelQuestion: ["Wie knifflig darf es sein?", "How tricky may it be?"],
    interestNoAnswer: ["Ohne Antwort weiter", "Continue without an answer"],
    interestShow: ["Vorschläge zeigen", "Show suggestions"],
    back: ["Zurück", "Back"],
    favorites: ["Deine Favoriten", "Your favorites"],
    favorite: ["Zu Favoriten hinzufügen", "Add to favorites"],
    unfavorite: ["Aus Favoriten entfernen", "Remove from favorites"],
    pinToolbar: ["Mobile Werkzeugleiste fixieren", "Pin mobile toolbar"],
    tutorialQuestion: ["Kurze Regelfrage", "Quick rules question"],
    tutorialGuided: ["Geführte Spielfeldinteraktion", "Guided board practice"],
    tutorialMini: ["Vollständiges Mini-Rätsel", "Complete mini puzzle"],
    brand: ["Rätselatelier", "Puzzle Studio"],
    statistics: ["Statistik", "Statistics"],
    statisticsTitle: ["Deine Rätselstatistik", "Your puzzle statistics"],
    statsSolved: ["Gelöste Rätsel", "Puzzles solved"],
    statsTypes: ["Geschaffte Rätseltypen", "Puzzle types completed"],
    statsTried: ["Ausprobierte Rätseltypen", "Puzzle types tried"],
    statsUnaided: ["Ohne Hilfe gelöst", "Solved without help"],
    statsTime: ["Gesamte Spielzeit", "Total play time"],
    statsMostPlayed: ["Deine meistgespielten Rätseltypen", "Your most-played puzzle types"],
    statsEmpty: ["Hier erscheinen deine Rätsel, sobald du spielst.", "Play a puzzle to see it here."],
    statsStorage: ["Dein Fortschritt wird in diesem Browser gespeichert.", "Your progress is stored in this browser."],
    settings: ["Einstellungen", "Settings"],
    catalogTitle: ["Was möchtest du heute lösen?", "What would you like to solve?"],
    discover: ["Rätsel entdecken", "Explore puzzles"],
    random: ["Zufallsrätsel", "Random puzzle"],
    randomShort: ["Zufall", "Random"],
    randomAnother: ["Anderes Zufallsrätsel", "Another random puzzle"],
    resume: ["Weiterspielen", "Resume"],
    search: ["Rätsel suchen …", "Search puzzles …"],
    noResults: ["Zu dieser Auswahl gibt es keine Rätsel.", "No puzzles match your selection."],
    clear: ["Filter zurücksetzen", "Clear filters"],
    category: ["Rätseltyp", "Puzzle type"],
    time: ["Spielzeit", "Play time"],
    anyTime: ["Beliebig", "Any duration"],
    short: ["Bis 10 Min.", "Up to 10 min"],
    puzzleDetails: ["Titel und Regeln", "Title and rules"],
    showPuzzleDetails: ["Titel und Regeln einblenden", "Show title and rules"],
    hidePuzzleDetails: ["Titel und Regeln ausblenden", "Hide title and rules"],
    medium: ["10–25 Min.", "10–25 min"],
    longTime: ["Ab 25 Min.", "25 min and up"],
    allPuzzles: ["Alle Rätsel", "All puzzles"],
    new: ["Neues Rätsel", "New puzzle"],
    generating: ["Das Rätsel wird vorbereitet …", "Preparing your puzzle …"],
    engineLoading: ["Die Rätsel-Engine wird geladen …", "Loading the puzzle engine …"],
    firstTutorial: ["Zum ersten Mal? Probiere das Kurztutorial aus oder starte direkt.", "First time? Try the quick tutorial or start playing."],
    tutorial: ["Tutorial", "Tutorial"],
    tutorialTitle: ["Kurztutorial", "Quick tutorial"],
    restartTutorial: ["Neu starten", "Restart"],
    skip: ["Überspringen", "Skip"],
    next: ["Weiter", "Next"],
    done: ["Fertig", "Done"],
    correct: ["Richtig!", "Correct!"],
    tryAgain: ["Versuch es noch einmal.", "Try again."],
    tutorialReady: ["Das Prinzip kennst du jetzt. Probiere es im Rätsel aus.", "You’ve practiced the rule. Now try it in the puzzle."],
    bridgeGoal: ["Verbinde die beiden Inseln. Tippe auf die Strecke zwischen den Kreisen.", "Connect both islands. Tap the space between the circles."],
    bridgeTap: ["Eine Brücke hinzufügen", "Add a bridge"],
    bridgeOne: ["Eine Brücke liegt. Jede Insel braucht zwei.", "One bridge is in place. Each island needs two."],
    bridgeDone: ["Richtig! Beide Inseln haben jetzt zwei Brücken.", "Correct! Both islands now have two bridges."],
    paintFive: ["Der Hinweis 5 gilt für diese Reihe aus fünf Feldern. Tippe auf die Felder, die du ausmalen musst.", "The clue 5 applies to this row of five cells. Tap the cells you need to fill."],
    practiceCell: ["Feld", "Cell"],
    check: ["Prüfen", "Check"],
    advanced: ["Erweiterte Einstellungen", "Advanced settings"],
    seedHelp: ["Mit demselben Seed kannst du dieses Rätsel erneut erzeugen.", "Reuse the seed to generate this puzzle again."],
    technical: ["Rätseldaten", "Puzzle details"],
    help: ["Hilfe", "Help"],
    rules: ["Spielregeln", "Rules"],
    feedback: ["Feedback", "Feedback"],
    feedbackTitle: ["Feedback und Rätselvorschläge", "Feedback and puzzle suggestions"],
    feedbackPrompt: ["Was können wir verbessern? Welches Rätsel fehlt dir im Atelier?", "What could we improve? Which puzzle would you like to see in the studio?"],
    feedbackGame: ["Schreib uns gerne, um welches Rätsel und welche Stufe es geht.", "Please include the puzzle name and difficulty in your email."],
    copyEmail: ["E-Mail-Adresse kopieren", "Copy email address"],
    emailCopied: ["Adresse kopiert", "Address copied"],
    emailManual: ["Bitte die markierte Adresse manuell kopieren.", "Please copy the selected address manually."],
    more: ["Mehr", "More"],
    close: ["Schließen", "Close"],
    cancel: ["Abbrechen", "Cancel"],
    resumeIncompatible: ["Dieser Spielstand stammt aus einer älteren Version und passt nach dem Update nicht mehr. Du kannst das Rätsel neu beginnen – deine Statistik bleibt erhalten.",
        "This saved game comes from an older version and no longer fits after the update. You can start the puzzle again – your statistics are kept."],
    resumeRestart: ["Neu beginnen", "Start again"],
    language: ["Sprache", "Language"],
    appearance: ["Darstellung", "Appearance"],
    solvedBefore: ["Schon gelöst", "Solved before"],
    onlyNew: ["Noch nie gespielt", "Never played"],
    daily: ["Rätsel des Tages", "Daily puzzle"],
    daySolved: ["gelöst", "solved"],
    previousMonth: ["Vorheriger Monat", "Previous month"],
    nextMonth: ["Nächster Monat", "Next month"],
    launch: ["Rätsel starten", "Start puzzle"],
    share: ["Rätsel teilen", "Share puzzle"],
    sharedPuzzle: ["Geteiltes Rätsel", "Shared puzzle"],
    linkCopied: ["Link kopiert", "Link copied"],
    linkHelp: ["Der Link öffnet genau dieses Rätsel. Deine Eingaben sind nicht enthalten.",
        "The link opens this exact puzzle. It does not include your entries."],
    linkManual: ["Kopiere diesen Link, um das Rätsel zu teilen.", "Copy this link to share the puzzle."],
    linkFailed: ["Dieser Link passt zu keinem Rätsel in dieser Version.", "This link does not match a puzzle in this version."],
    numberPad: ["Zifferntasten", "Number keys"],
    padDelete: ["Feld leeren", "Clear cell"],
    padNotes: ["Notizen", "Notes"],
    padMinus: ["Vorzeichen wechseln", "Change sign"],
    padComma: ["Komma", "Comma"],
};

// Sorted by what the player does on the board. Longer games span several of these groups.
export const categories = {
    all: ["Alle", "All"],
    numbers: ["Zahlen eintragen", "Enter numbers"],
    paths: ["Wege zeichnen", "Draw paths"],
    place: ["Platzieren", "Placement"],
    slide: ["Schieben", "Move and swap"],
    words: ["Wörter", "Words"],
    deduce: ["Schlussfolgern", "Deduce"],
    memory: ["Merken", "Memorize"],
    versus: ["Gegner", "Play a game"],
    long: ["Längere Denkspiele", "Longer games"],
};

let language = "de";
try { if (localStorage.getItem(preference) === "en") language = "en"; } catch { /* optional storage */ }
export const locale = () => language;
export const pick = (pair) => pair[language === "en" ? 1 : 0];
export const copy = (key) => pick(homeText[key]);

export function changeLanguage(value) {
    language = value === "en" ? "en" : "de";
    document.documentElement.lang = language;
    try { localStorage.setItem(preference, language); } catch { /* optional storage */ }
}

const exact = new Map(puzzles.map(({ title }) => title));
for (const row of `
Simon's Rätselatelier|Simon's Puzzle Studio
Einstellungen|Settings
Schwierigkeitsgrad|Difficulty
Wiederholen|Redo
Annahme testen|Test an assumption
Zurück zum Zwischenstand|Return to saved position
Annahme übernehmen|Keep assumption
Leicht|Easy
Mittel|Medium
Schwer|Hard
Experte|Expert
Profi|Pro
Kleine Zahlen mit bekannten Teilern|Small numbers with familiar divisors
Größere Zahlen und weniger offensichtliche Teiler|Larger numbers with less obvious divisors
Größere Zahlen und mehrere Divisionen mit Rest|Larger numbers and several divisions with remainders
Millionenzahlen mit zusätzlichen gemeinsamen Faktoren in jedem Zahlenpaar|Numbers in the millions with extra shared factors in every pair
Weiß|White
Schwarz|Black
Deine Farbe|Your color
Hearts-Schwierigkeit|Hearts difficulty
Vier gewinnt – Schwierigkeit|Four in a Row difficulty
Feldgröße|Grid size
Feldgröße Katzensuche|Find the Cats grid size
Feldgröße Pipes|Pipes grid size
Bauform|Layout
Netzform|Network shape
Die Generierung wurde nach 20 Sekunden abgebrochen.|Generation stopped after 20 seconds.
Generierung abgebrochen.|Generation cancelled.
Der Generator konnte nicht geladen werden.|The generator could not be loaded.
Zufällig|Random
Szenario|Scenario
Gänge|Corridors
Verzweigungen|Branches
Kammern|Chambers
Seed (optional)|Seed (optional)
Neues Rätsel|Start puzzle
Partie starten|Start game
Zufällig überraschen|Surprise me
Neues Rätsel gleichen Typs|Another puzzle of this type
Zufälliges neues Rätsel|Random new puzzle
Weiter rätseln|Keep playing
Notizen (N)|Notes (N)
Notizen aktiv (N)|Notes on (N)
Leitungen|Lines
Menge / Kapazität|Flow / Capacity
Tippe ein Feld an für × (trocken), • (Wasser) oder leer.|Tap a cell to cycle through × (dry), • (water) and blank.
Letzten Schritt zurücknehmen|Undo
Lösung ansehen|Show solution
Lösung anzeigen|Show solution
Zurück zu meinen Eingaben|Back to my entries
Eingaben zurücksetzen|Reset inputs
Rätsel als JSON speichern|Export puzzle as JSON
Alle eigenen Eingaben und Notizen dieses Rätsels leeren?|Clear all your entries and notes for this puzzle?
Zurücksetzen|Reset
Tipp|Hint
Mathematisch eindeutig|Mathematically unique
Didaktisch logisch lösbar|Solvable by explained deductions
Didaktischer Lösungsweg offen|No complete instructional proof yet
Gitternetz|Grid network
Vermaschte Cluster|Meshed clusters
Ring mit Querverbindungen|Ring with chords
Hierarchisches Netz|Hierarchical network
Der Spielstand konnte nicht geladen werden.|The saved game could not be loaded.
Alle Lampen sind aus.|All lamps are off.
Zwei Betätigungen desselben Schalters heben sich auf. Überlege für jede Lampe, wie oft sie insgesamt kippen soll.|Pressing the same switch twice cancels out. Think about how many times each lamp needs to change.
Suche einen Teil des Netzes mit wenigen Verbindungen nach außen.|Look for a part of the network with few links to the outside.
Lass die markierte Kante probeweise weg. Prüfe, ob das Netz dann beim Ausfall einer weiteren Verbindung noch zusammenhält.|Imagine removing the highlighted edge. Check whether the network still holds together if one more link fails.
Vergleiche die übrigen Wasserstände.|Compare the remaining water levels.
Vergleiche die Restzahl mit den Feldern, die noch belegt werden könnten.|Compare the remaining count with the cells that could still be filled.
Zwei diagonal benachbarte Felder können nicht beide zu Schiffen gehören.|Two diagonal neighbors cannot both contain ship segments.
Vergleiche die Wasserstände für das markierte Becken.|Compare the water levels for the highlighted tank.
Gleich hohe Felder müssen denselben Zustand haben.|Cells at the same height must have the same state.
Prüfe, wie viele passende Kanten noch offen sind.|Check how many eligible edges are still undecided.
Prüfe die Lage nach einer Halbdrehung.|Check the position after a half turn.
Ein Feld und sein Gegenstück müssen gemeinsam erreichbar sein.|A cell and its counterpart must both be reachable.
Prüfe, ob es noch zu dieser Galaxie gehören kann.|Check whether it can still belong to that galaxy.
Tipp vertiefen|More detail
Tipp schließen|Close hint
Prüfe zuerst die Startspur.|Start with the opening clue.
Prüfe zuerst, ob eine deiner bisherigen Eingaben mit den Vorgaben in Konflikt gerät.|First check whether one of your entries conflicts with the clues.
Prüfe, welche Spielregel deine Eingaben noch verletzen.|Check which rule your entries still break.
Verfolge offene Wegenden. Welche Fortsetzungen halten den Weg mit den Vorgaben vereinbar?|Trace the open ends of the path. Which extensions still fit the clues?
Vergleiche die Zahlen der Inseln mit den Nachbarn, die noch über freie Brücken erreichbar sind.|Compare island numbers with the neighbors still reachable by bridges.
Vergleiche, welche Zahlen in einem Ring und auf einem Durchmesser bereits vorkommen.|Compare the numbers already used in a ring and along a diameter.
Welche Zahl kommt in beiden Listen vor?|Which number appears in both lists?
Schließe dabei die bereits vergebenen Zahlen aus.|Rule out the numbers already used.
Prüfe vom markierten Zielfeld aus die nächsten erlaubten Sprünge. Welche davon führen näher an den Ausgang?|From the highlighted landing square, check the next legal jumps. Which ones lead closer to the exit?
Welche neue Menge ergibt sich, wenn das eine Gefäß leer oder das andere voll wird?|What amount results if one vessel empties or the other fills?
Für die markierte Zahl passt nur eine Lage. Vergleiche die möglichen Rechteckgrößen mit Rand und eingezeichneten Grenzen.|Only one placement fits the highlighted clue. Compare possible rectangle sizes with the outer edge and the borders you drew.
Notiere für jedes Merkmal, ob die beiden Karten gleich sind. Suche dann eine dritte Karte, die alle vier Merkmale gleichzeitig ergänzt.|For each feature, note whether both cards match. Then find a third card that completes all four features.
Vergleiche die markierte Karte mit deiner Auswahl. Welche Merkmale müsste eine dritte Karte ergänzen?|Compare the highlighted card with your selection. What features would a third card need?
Behalte die Leserichtung deiner ersten beiden Buchstaben bei. Prüfe, wie sich das Wort zum Thema fortsetzen lässt.|Keep reading in the direction set by your first two letters. Check how you can continue the word to fit the theme.
Mit einem weiteren Buchstaben kannst du die aktuelle Folge zu einem Wort ergänzen. Prüfe die noch verfügbaren Endbuchstaben.|One more letter can turn this sequence into a word. Check the possible final letters.
Teste vier verschiedene Farben. Addiere die beiden Trefferzahlen, um zu erfahren, wie viele dieser Farben im Code vorkommen.|Try four different colors. Add both hit counts to find how many occur in the code.
Ändere dort die Farbe und halte im Test möglichst viele andere Stellen gleich.|Change the color there and keep as many other positions the same as possible in your test.
Keines der übrigen Teile kann das markierte Feld abdecken. Prüfe, welche benachbarte Platzierung dort Platz schaffen kann.|None of the remaining pieces can cover the highlighted cell. Check which neighboring piece could move to make room.
Das markierte Feld lässt sich besonders selten abdecken. Welche freien Teile kannst du dort drehen oder spiegeln, ohne ein belegtes Feld zu berühren?|Few placements cover the highlighted cell. Which unused pieces could you rotate or flip into that space without overlapping another piece?
Wähle einen möglichen letzten Rechenschritt. Prüfe rückwärts, welche Zwischenergebnisse er braucht und welche Ziffern dafür übrig bleiben.|Choose a possible final operation. Work backwards to see what intermediate values you need and which digits are still available.
Halbiere oder drittle 24 gedanklich. Welche Teilrechnung könnte einen Faktor liefern? Prüfe auch, ob ein Bruch als Zwischenergebnis hilft.|Halve 24 or divide it by three. Which subexpression could give you a factor? Consider a fraction as an intermediate result.
Spiele den markierten Zug gedanklich durch. Wohin kann der Minotaurus bei seinen zwei Schritten gelangen?|Think through the highlighted move. Where can the Minotaur go in its two steps?
Spiele den markierten Zug gedanklich durch. Welche Figur läuft gegen eine Mauer und welche bewegt sich weiter?|Think through the highlighted move. Which figure hits a wall and which keeps moving?
Vergleiche beide Drehrichtungen für den markierten Block. Welche Zahl kannst du dadurch näher an ihren Platz bringen?|Compare both directions of rotation for the highlighted block. Which number could you move closer to its place?
Vergleiche vom markierten Kreis aus die kürzeren Abstände. Welche Startstrecken lassen für später noch längere übrig?|Compare the shorter distances from the highlighted circle. Which starting stretches leave longer ones for later?
Prüfe bei einem möglichen Zug, welche Freiräume er schafft und welche Fortsetzungen danach möglich bleiben.|For a possible move, check what it frees and which moves remain available afterward.
Prüfe die freien Löcher, die der markierte Stein erreichen kann. Welche Sprünge bleiben anschließend für seine Nachbarn möglich?|Check the holes the highlighted peg can reach. What jumps would still be possible for its neighbors afterward?
Vergleiche den markierten Stein mit seinem Zielplatz. Welche weiteren Steine kannst du erreichen, wenn du die Lücke an seine jetzige Stelle verschiebst?|Compare the highlighted tile with its target position. What other tiles can you reach if you move the gap to its current position?
Suche einen freien Partner für den markierten Stein. Welche weiteren Steine werden nach dem Entfernen dieses Paars zugänglich?|Find a free match for the highlighted tile. Which other tiles become accessible when you remove that pair?
Vergleiche die oberste Farbschicht des markierten Gefäßes mit den anderen. Wo passt sie hinein und welche Farbe wird dadurch frei?|Compare the top layer of the highlighted tube with the others. Where could it go and which color would that expose?
Vergleiche die markierte Karte mit den offenen Karten der anderen Spalten. Wo passt der nächsthöhere Rang mit anderer Farbe?|Compare the highlighted card with the exposed cards in the other columns. Where is the next higher rank in the opposite color?
Welche Karte würde frei, wenn du die markierte Karte vorübergehend in eine freie Zelle legst?|Which card would be exposed if you moved the highlighted card to a free cell for now?
Vergleiche Farbe und Rang der markierten Karte mit den Zielstapeln. Auf welchem kannst du die Reihenfolge fortsetzen?|Compare the highlighted card's suit and rank with the foundations. Which foundation can it continue?
Vergleiche kurze und lange Abstände. Für den Schluss müssen längere Strecken übrig bleiben.|Compare short and long distances. Save longer stretches for the end.
Suche eine Zeile oder Spalte, aus der sich die gemeinsame Summe oder das gemeinsame Produkt ableiten lässt.|Look for a row or column that reveals the common sum or product.
Zähle die Felder gleich großer Gruppen. Welche Gruppen sind vollständig und welche müssen noch wachsen?|Count the cells in groups with the same number. Which groups are complete and which need to grow?
Kombiniere die Ziffernsumme und die Reihenfolge mit den Rückmeldungen der Testcodes.|Combine the digit sum and order with the feedback from the trial codes.
Beginne bei einer Zahl mit wenig Platz. Welche Rechtecke passen zwischen Rand, Grenzen und andere Zahlen?|Start with a number that has little room. Which rectangles fit between the edge, borders and other numbers?
Beginne bei Zahlenfeldern mit null offenen Angriffen. Welche Richtungen sind für die übrigen Figuren ausgeschlossen?|Start with numbered squares that need no more attacks. Which directions does that rule out for the remaining pieces?
Vergleiche die Lage einer Zahl mit ihrem Zielfeld. Welcher Drehblock bringt sie näher ans Ziel?|Compare a number's position with its target. Which block could rotate it closer?
Verfolge mehrere mögliche Sprünge. Welche Zielfelder öffnen einen kürzeren Weg zum Ausgang?|Trace several legal jumps. Which landing squares open a shorter route to the exit?
Prüfe zuerst Schachs, Schlagzüge und Drohungen. Rechne jeweils die stärkste Antwort des Gegners.|Start with checks, captures and threats. Calculate the opponent's strongest reply to each.
Beim Umfüllen wird entweder das Quellgefäß leer oder das Zielgefäß voll. Welche neuen Füllstände erreichst du dadurch?|A pour either empties the source or fills the destination. Which new levels can you reach this way?
Prüfe für ein Wort mehrere Bedeutungen. Suche ein Thema, das zu vier der übrigen Wörter passt.|Consider several meanings of one word. Look for a theme shared by four remaining words.
Achte auf leere Ziellöcher und vereinzelte Steine. Welche Sprünge halten möglichst viele Steine verbunden?|Look for empty landing holes and isolated pegs. Which jumps keep the pegs connected?
Vergleiche die obersten Farben und die freien Plätze. Welches Umfüllen legt eine verdeckte Farbe frei oder bündelt gleiche Farben?|Compare the top colors and free space. Which pour exposes a hidden color or brings matching colors together?
Nutze die Lücke, um einen Stein näher an seinen Zielplatz zu bringen. Halte fertige Reihen möglichst zusammen.|Use the gap to move a tile closer to its target. Keep completed rows together where possible.
Suche unter den freien Paaren nach einem, das andere Steine freilegt. Berücksichtige die Seiten und die obere Ebene.|Find a free pair whose removal opens other tiles. Check both the sides and the upper layer.
Welche Karte möchtest du freilegen? Prüfe, ob ein Zielstapel, eine freie Zelle oder eine passende Spalte dabei hilft.|Which card do you want to free? Check whether a foundation, free cell or matching column can help.
Prüfe jedes Merkmal einzeln. Bei zwei Karten entscheidet Gleichheit oder Verschiedenheit, was die dritte Karte braucht.|Check each feature separately. The first two cards determine whether the third needs the same value or a different one.
Lies den Ring von verschiedenen Startpunkten in beide Richtungen. Welche Buchstabenfolge passt zum Thema?|Read the ring from different starting points in both directions. Which sequence fits the theme?
Zerlege die Zielzahl in einfache Teilrechnungen. Welche Ziffern kannst du für die Teilergebnisse verwenden?|Break the target into simple subexpressions. Which digits can you use to make their results?
Zerlege 24 in Faktoren oder Summanden. Kannst du die vier Zahlen in zwei passende Teilrechnungen aufteilen?|Break 24 into factors or summands. Can you split the four numbers into two expressions that fit?
Beginne mit dem Pflichtbuchstaben und versuche geläufige Wortanfänge oder Endungen.|Start with the required letter and try common beginnings or endings of words.
Beginne bei freien Ecken und engen Lücken. Welche unbenutzten Teile passen dort gedreht oder gespiegelt hinein?|Start with uncovered corners and narrow gaps. Which unused pieces fit after rotating or flipping them?
Trenne richtige Farben von richtigen Positionen. Vergleiche zwei Versuche, die sich möglichst wenig unterscheiden.|Distinguish correct colors from correct positions. Compare two guesses that differ as little as possible.
Rechne erst deinen Schritt, dann beide Schritte des Minotaurus. Wo blockiert eine Mauer seinen bevorzugten Weg?|Work out your step and then both steps of the Minotaur. Where does a wall block its preferred route?
Verfolge beide Figuren gleichzeitig. Eine Mauer kann eine Figur anhalten, während die andere weiterzieht.|Trace both figures at once. A wall can stop one figure while the other moves.
Beginne bei einem Hinweis, der zwei Merkmale direkt verbindet. Nutze das Raster, um andere Paarungen derselben Zeile oder Spalte auszuschließen.|Start with a clue that links two attributes directly. Use the grid to rule out other pairings in the same row or column.
Vergleiche feste Termine und Zeitabstände. Welches Ereignis hat dadurch am wenigsten mögliche Zeitfenster?|Compare fixed appointments and time intervals. Which event has the fewest possible time slots?
Vergleiche bei einer Person die Aussagen in ihrer Reihenfolge. Prüfe für jede Rolle, welches Muster aus Wahrheit und Lüge möglich ist.|Read one person's statements in order. For each role, check which pattern of truths and lies is possible.
Wähle Eingaben, bei denen die noch möglichen Regeln verschiedene Ergebnisse vorhersagen.|Choose inputs for which the remaining rules predict different outputs.
Vergleiche in einer vollständigen Zeile und Spalte jeweils nur ein Merkmal. Form und Position können unterschiedlichen Regeln folgen.|Compare one feature at a time in a complete row and column. Shape and position can follow different rules.
Finde zwei Flächen, die sich beim Falten gegenüberliegen. Solche Paare können nie an derselben Ecke sichtbar sein.|Find two faces that become opposite when folded. They can never both be visible at the same corner.
Suche zwei Waagen mit denselben Symbolgruppen und unterschiedlichen Referenzgewichten.|Look for two scales with the same groups of symbols and different reference weights.
Gehe von der Ergebniszahl aus rückwärts. Welcher Rechenschritt kam zuletzt und wie kannst du ihn rückgängig machen?|Work backwards from the result. Which operation came last and how can you undo it?
Jede Lücke steht für dieselbe Zahl. Schreibe dafür überall x und vereinfache zunächst beide Seiten.|Every blank stands for the same number. Write x in each blank, then simplify both sides.
Beginne mit zwei der sechs Zahlen. Ein gemeinsamer Teiler muss bei beiden ohne Rest aufgehen.|Start with two of the six numbers. A common divisor must divide both without a remainder.
Beginne bei einem Mittelpunkt nahe am Rand. Prüfe zu jedem Kandidatenfeld, wo sein Gegenstück nach einer halben Drehung liegt.|Start with a center near an edge. For each possible cell, find its counterpart after a half turn.
Beginne bei einer Randzahl mit wenig Spielraum. Wasser füllt im selben Becken auf gleicher Höhe alle Felder und auch die Ebenen darunter.|Start with a margin clue with few options. Water fills every cell on the same level in a tank and all levels below.
Vergleiche Randzahlen, freie Felder und übrige Schiffslängen. Die Diagonalen eines Schiffsfeldes bleiben frei.|Compare margin clues, free cells and the lengths of remaining ships. The diagonals of a ship cell stay empty.
Beginne bei einer Bedingung zu direkten Nachbarn. Vergleiche sie mit den festen und den noch schaltbaren Leitungen.|Start with a clue about direct neighbors. Compare it with the fixed and switchable connections.
Falsche anzeigen|Show mistakes
Falsche ausblenden|Hide mistakes
Erzeuge Rätsel und prüfe die Lösbarkeit …|Generating and checking the puzzle …
Generierung fehlgeschlagen|Generation failed
Generierung fehlgeschlagen. Bitte erneut versuchen.|Generation failed. Please try again.
Ungültiger Seed|Invalid seed
Der Seed muss eine ganze Zahl sein.|The seed must be an integer.
Noch kein Rätsel geladen.|No puzzle loaded yet.
Richtig gelöst|Solved
Richtig gelöst!|Solved!
Rätsel prüfen|Check puzzle
Eingabe vollständig.|All entries filled.
Letzte Eingabe vervollständigen …|Finish the last entry …
Ungültige Eingabe: Beachte den erlaubten Zahlenbereich.|Invalid input. Check the allowed range.
Lösungsansicht · deine bisherigen Eingaben bleiben erhalten.|Solution view · your entries are kept.
Lösungsansicht · deine Eingaben bleiben erhalten.|Solution view · your entries are kept.
Deine Eingaben wurden wiederhergestellt.|Your entries have been restored.
Richtig|Correct
Schließen|Close
Zurück|Back
Weiter|Next
Ende|End
Anfang|Start
Abbrechen|Cancel
Erneut laden|Reload
Spiel- und Siegtöne|Game and victory sounds
Lautstärke|Volume
Ton testen|Test sound
Farbblindheitsmodus: Farben mit Buchstaben kennzeichnen|Color vision mode: label colors with letters
Einstellungen konnten nicht gespeichert werden.|Could not save your settings.
Speichern und schließen|Save and close
Rätselfläche|Puzzle board
Rätselfeld|Puzzle cell
Wort eingeben|Enter a word
Wort prüfen|Check word
Wort prüfen oder den Ring weiterlesen.|Check the word or continue around the ring.
Wähle das nächste Feld in derselben Leserichtung.|Select the next tile in the same direction.
Dein Ausdruck|Your expression
König|King
Dame|Queen
Turm|Rook
Läufer|Bishop
Springer|Knight
Ausmalen|Fill
Kreuz setzen|Mark empty
Prüfen|Check
Löschen|Clear
Eingabe löschen|Clear entry
Kandidaten|Candidates
Warten|Wait
Aufgeben|Resign
Möchtest du diese Partie aufgeben?|Do you want to resign this game?
Remis beanspruchen|Claim draw
Regeln kennenlernen und direkte Schlüsse ziehen|Learn the rules and make direct deductions
Mehrere Hinweise kombinieren|Combine several clues
Über mehrere Schritte hinweg Schlüsse ziehen|Make deductions over several steps
Besondere Techniken oder lange Schlussketten nutzen|Use advanced techniques or long chains of deductions
Schiff|Ship
Wasser|Water
Flotte|Fleet
Verteiler|Junction
Setze die Wasserstände so, dass alle Randzahlen stimmen.|Set the water levels to match every edge clue.
Stelle die Leitungen so ein, dass Quellen, Verteiler und Verbraucher ausgeglichen sind.|Set the line flows to balance sources, junctions and consumers.
Prüfe, ob das aktive Netz alle Bedingungen gemeinsam erfüllt.|Check whether the active network satisfies all conditions together.
Auch beim Ausfall einer beliebigen Verbindung bleibt das ganze Netz verbunden.|The whole network stays connected if any one link fails.
Prüfe, welche Drehung um 180° das markierte Feld und seinen Partner in derselben Galaxie hält.|Find which half-turn keeps the highlighted cell and its partner in the same galaxy.
Vergleiche für das markierte Becken die möglichen Wasserstände mit den Randzahlen.|Compare the possible water levels of the highlighted tank with the edge clues.
Jeder Stand füllt auch die tieferen Reihen dieses Beckens.|Each possible level also fills lower rows in this tank.
Prüfe die Randzahlen am markierten Feld und die Diagonalen der bereits gesetzten Schiffsfelder.|Check the edge totals for the highlighted cell and the diagonals next to ship cells.
Prüfe, wie diese Verbindung die Nachbarzahlen, den kürzesten Weg und alternative Wege beeinflusst.|Check how this connection affects neighbor counts, the shortest path and backup routes.
Vergleiche an beiden Enden dieser Leitung die noch fehlende Menge mit den Kapazitäten der anderen Leitungen.|At both ends of this line, compare the remaining flow with the capacity of the other lines.
Münzwurf|Coin toss
Münzwurf …|Tossing the coin …
Du beginnst.|You go first.
Die Engine beginnt.|The engine goes first.
Training starten|Start practice
Training beenden|End practice
Folge wiederholen|Replay sequence
Falsches Feld|Wrong pad
Folge wird wiederholt|Replaying the sequence
Tempo|Speed
Linie markieren|Mark line
Fehlermodus: An|Mistake mode: On
Fehlermodus: Aus|Mistake mode: Off
Mal|Multiply
Geteilt|Divide
Potenz|Power
Klammer auf|Open parenthesis
Klammer zu|Close parenthesis
Live-Vorschau|Live preview
Alle Spuren|All clues
Ungelesen|Unread
Markiert|Bookmarked
Spur markieren|Bookmark clue
Markierung lösen|Remove bookmark
Einklappen|Collapse
Spur öffnen|Expand clue
Gelesen|Read
Spur ist eingeklappt.|Clue is collapsed.
Keine passenden Spuren|No matching clues
Partiehistorie|Move history
← Variante|← Variation
Variante →|Variation →
Partiezug|Game move
Bester Zug|Best move
Guter Zug|Good move
Ungenauigkeit|Inaccuracy
Fehler|Mistake
Grober Fehler|Blunder
Mattchance verpasst|Missed forced mate
Matt zugelassen|Allowed forced mate
Gewinn dauert länger|Longer forced win
Ähnliche Bewertung|Similar evaluation
Variante|Variation
Partie analysieren|Analyze game
Erneut versuchen|Try again
Start|Start
Ziel|Goal
Punkte|Score
Leben|Lives
Runde|Round
Dein Zug|Your turn
Du bist am Zug.|Your turn.
Zug der Engine|Engine turn
Du hast gewonnen!|You won!
Die Engine gewinnt.|The engine wins.
Du gewinnst.|You win.
Remis|Draw
Blau|Blue
Grün|Green
Rot|Red
Gelb|Yellow
Person wählen|Select person
Feld antippen, erneut zum Löschen.|Tap a cell. Tap again to clear.
Orange|Orange
Rosa|Pink
Türkis|Teal
Violett|Purple
Lila|Purple
Farbe|Color
Wahrheitssager|Truth-teller
Lügner|Liar
Wechsler|Alternator
Unschuldig|Innocent
Schuldig|Guilty
Waagerecht|Horizontal
Senkrecht|Vertical
Stein setzen|Place disc
Mauer setzen|Place wall
Deine Hand|Your hand
Letzter Stich|Last trick
Aktueller Stich|Current trick
DIE HINWEISE|CLUES
Dein vierstelliger Code|Your four-digit code
Führende Nullen bitte mit eingeben.|Include leading zeros.
Bitte genau vier Ziffern von 0 bis 9 eingeben.|Enter exactly four digits from 0 to 9.
DIE SYMBOLGLEICHUNGEN|THE SYMBOL EQUATIONS
DEINE SYMBOLWERTE|YOUR SYMBOL VALUES
DIE SCHLUSSFORMEL|THE FINAL FORMULA
DEIN ERGEBNIS|YOUR RESULT
Setze die ermittelten Zahlen in die Schlussformel ein.|Use the values in the final formula.
Fehlt in der Zeile|Missing in this row
Blau und Gelb markieren die Diagonalen; die Mitte gehört zu beiden.|Blue and yellow mark the diagonals. The center belongs to both.
Fertig – prüfen|Done – check
Fertig - Ziel prüfen|Done – check target
Hier liegt bereits ein Teil. Wähle eine freie Stelle.|A piece is already here. Choose a free spot.
Hier passt das Teil nicht hin. Es bleibt an seiner bisherigen Stelle.|The piece does not fit here. It stays where it was.
Dieses Gefäß kann die oberste Farbe gerade nicht aufnehmen.|That vessel cannot accept the top color right now.
Dieser Stein ist blockiert.|This tile is blocked.
Der Zug passt hier nicht. Die gewählte Karte oder Folge bleibt markiert.|That move is illegal. The selected card or run stays selected.
Wähle die Kiste mit dem Schatz.|Choose the chest containing the treasure.
Deine Umfüllfolge|Your pours
Die Zugliste ist noch unvollständig.|The move list is incomplete.
Umfüllfolge geprüft.|Pour sequence checked.
in|into
Gewicht (g)|Weight (g)
Fülle zuerst die offenen Felder aus.|Fill the empty fields first.
Gib zwei ganze Zahlen zwischen −99 und 99 ein.|Enter two integers from −99 to 99.
Klicken: Zelt setzen / entfernen. Notizen: Wiese durchstreichen.|Click to place or remove a tent. Use Notes to cross out grass.
Die Mauer passt hier nicht. Beide Seiten brauchen einen offenen Weg.|That wall cannot be placed here. Both sides need a path.
Spielregeln geprüft|Rules verified
Ohne Raten geprüft|Solvable without guessing
Eindeutigkeit geprüft|Uniqueness verified
Lösbarkeit geprüft|Solvability verified
Optimalität geprüft|Optimality verified
Stockfish geprüft|Verified with Stockfish
Matt & Stockfish geprüft|Mate verified with Stockfish
Partie gegen die Engine|Game against the engine
Scrollmodus|Scroll mode
Das Spielfeld geht weiter|The board continues
Du bist noch nicht fertig. Scroll nach rechts, um die übrigen Felder zu sehen.|You are not done yet. Scroll right to see the remaining cells.
Du bist noch nicht fertig. Scroll nach links, um die übrigen Felder zu sehen.|You are not done yet. Scroll left to see the remaining cells.
Vergleiche erst ein auffälliges Paar benachbarter Farben.|Start by comparing a distinctive pair of neighboring colors.
Vergleiche Außenkanten und Einbuchtungen von Silhouette und Teilen.|Compare the edges and notches of the silhouette and pieces.
Suche ein Rechteck mit vielen Nachbarn und prüfe seine Kanten.|Find a rectangle with many neighbors and examine its edges.
Eine Regel muss sowohl vor als auch nach der gesuchten Stelle gelten.|A rule must apply both before and after the target position.
Vergleiche Nachbarzahlen mit dem nächsten Teiler in der Folge.|Compare neighboring numbers with the next divisor in the cycle.
Lies zuerst das Ziel der Aufgabe. Welche Größe musst du vergleichen?|Start with the task’s objective. What quantity do you need to compare?
Wische, um den Rest des Spielfelds zu sehen.|Swipe to see the rest of the board.
Wische über das Spielfeld. Tippe erneut auf Scrollmodus, um weiterzuspielen.|Swipe on the board. Tap Scroll mode again to continue playing.
Schalte zum Wischen den Scrollmodus ein.|Turn on Scroll mode to swipe the board.
Rätsel starten|Start puzzle
Rückgängig|Undo
Brücken per Klick: 0, 1, 2, 3; danach 2, 1, 0.|Click for 0, 1, 2, 3 bridges, then 2, 1, 0.
Auswahl leeren|Clear selection
Auswahl zurück|Clear selection
Mischen|Shuffle
Gruppe prüfen|Check group
Vorige Spur|Previous clue
Nächste Spur|Next clue
Begriffe|Glossary
Startspur|Opening clue
Ermittlungsakte · Begriffe|Case File · Glossary
wähle eine Person.|choose a person.
Akte abgeschlossen.|Case closed.
Die Spuren belegen die andere Rolle.|The clues prove the other role.
Die offenen Spuren lassen beide Rollen zu.|Both roles are still possible from the open clues.
Die Ableitung konnte gerade nicht geprüft werden.|The deduction could not be verified right now.
Offen|Unknown
Zöllnerin|Customs officer
Zöllner|Customs officer
Fotografin|Photographer
Fotograf|Photographer
Kurierin|Courier
Kurier|Courier
Technikerin|Technician
Techniker|Technician
Redakteurin|Editor
Redakteur|Editor
Köchin|Cook
Koch|Cook
Lotsin|Harbor pilot
Lotse|Harbor pilot
Fahrerin|Driver
Fahrer|Driver
Sanitäterin|Paramedic
Sanitäter|Paramedic
Gärtnerin|Gardener
Gärtner|Gardener
Karten weitergeben|Pass cards
Nächste Runde|Next round
wenige Punkte|Fewest points
Ausspiel|Lead
Neue Partie|New game
Neu starten|Restart
Zug zurück|Undo move
Bereit|Get ready
Du bist dran|Your turn
Schau zu|Watch
Partie beendet|Game over
Farbfolge gewonnen!|You won Color Sequence!
Fantastisch gespielt!|Fantastic performance!
Gewonnen!|You won!
Weiterspielen|Keep playing
Du hast die ganze Folge mit 20 Feldern richtig wiederholt.|You repeated the entire 20-pad sequence correctly.
Du hast dir 20 Signale auf neun Feldern gemerkt.|You remembered 20 signals across nine pads.
Das ist eine außergewöhnliche Gedächtnisleistung!|That is an exceptional feat of memory!
Wenn du weiterspielst, siehst du die nächste Folge einmal langsamer.|If you keep playing, the next sequence plays once at a slower speed.
Die Engine denkt …|The engine is thinking …
Set bestätigen|Confirm set
Versuch abgeben|Submit guess
Fertig – Score|Done – score
Satz prüfen|Check sentence
Ausdruck prüfen|Check expression
Verbindungen prüfen|Check connections
Drehen (R)|Rotate (R)
Spiegeln (M)|Flip (M)
Freie Zellen|Free cells
Zielstapel|Foundations
Zielzahl|Target number
Antwort prüfen|Check answer
✓ Zuordnen|✓ Match
× Ausschließen|× Eliminate
Testen|Test
Wiegen|Weigh
Pfeile zeichnen|Draw arrows
Züge spielen|Play moves
Position wählen|Select position
Figuren ziehen|Move pieces
Markierungen löschen|Clear annotations
Alle Gruppen|All groups
Ein Wort passt noch nicht.|One word is out of place.
Diese vier Wörter bilden keine Gruppe.|These four words do not form a group.
✓ Richtig     ↔ Andere Position     – Fehlt|✓ Correct     ↔ Other position     – Absent
vollständige Eingaben werden automatisch geprüft.|the puzzle checks complete entries automatically.
der vollständige Code wird automatisch geprüft.|the completed code is checked automatically.
deine Eingaben bleiben erhalten.|your entries are kept.
Lösungsansicht|Solution view
Lösungsweg|Solution path
Grüner Rand|Green outline
frei|available
ausgefüllt|filled
Rechteck aufziehen: Parzelle umranden. Einzelklick: Kante umschalten.|Drag to outline a rectangle. Click to toggle an edge.
Notizen aktiv|Notes on
In freien Feldern Kandidaten mit Kommas trennen, z. B. 1,3,7. Erneut klicken für normale Eingaben.|Separate candidates with commas in empty cells, e.g. 1,3,7. Click Notes again to return to normal input.
Klicken markiert oder entfernt einen Kreis für ein weißes Feld.|Click to toggle a circle on an unshaded cell.
Kisten anklicken zum manuellen Durchstreichen.|Click boxes to cross them out.
Felder anklicken zum manuellen Durchstreichen. Automatische Kreuze folgen deinen Auswahlen.|Click cells to cross them out. Automatic crosses follow your choices.
Kanten oder Zwischenräume anklicken zum Durchstreichen.|Click edges or gaps to cross them out.
Kein Treffer. +3 s|No match. +3 s
Partie geschafft!|Game complete!
Die markierte Eingabe widerspricht den Vorgaben. Prüfe oder entferne sie zuerst.|The highlighted entry conflicts with the clues. Review or clear it first.
Alle Felder sind ausgefüllt und stimmen.|All cells are filled and correct.
Für den aktuellen Stand habe ich gerade keinen begründeten nächsten Schritt.|There is no verified next step for the current position.
Prüfe die Startspur. Drücke Tipp erneut, um die Person zu sehen.|Check the opening clue. Ask for another hint to highlight the person.
Alle Personen sind zugeordnet.|Everyone is classified.
Für diese Stellung konnte gerade kein Tipp geprüft werden.|No hint could be verified for this position.
In allen erlaubten Mustern ist das markierte Feld gefüllt.|Every valid pattern fills the highlighted cell.
In allen erlaubten Mustern ist das markierte Feld leer. Setze dort ein Kreuz.|The highlighted cell is blank in every valid pattern. Mark it with a cross.
Die markierte Kante gehört zum Weg.|The highlighted edge is part of the path.
Die markierte Kante muss frei bleiben.|Leave the highlighted edge empty.
Lass die markierte Verbindung frei.|Leave the highlighted link empty.
Orientierung|Orientation
Nachbarschaft|Neighbors
Aussagen|Statements
Spalten A bis D laufen senkrecht, Reihen 1 bis 5 waagerecht. Links und rechts beziehen sich auf dieselbe Reihe, darüber und darunter auf dieselbe Spalte. „Direkt“ meint das nächste Feld.|Columns A to D are vertical and rows 1 to 5 are horizontal. Left and right refer to the same row. Above and below refer to the same column. “Directly” means the next square.
Nachbarn sitzen auch diagonal. Gemeinsame Nachbarn grenzen an beide Personen an. Die beiden Personen selbst zählen dabei nicht. „Zwischen“ meint die Felder ohne die beiden Endpunkte. Eine verbundene Gruppe bildet eine lückenlose waagerechte oder senkrechte Kette. Auch eine Person kann eine Gruppe bilden. Die vier Ecken zählen zum Rand.|Neighbors can touch diagonally. Shared neighbors touch both people without including those two people. “Between” excludes the endpoints. Connected groups form an unbroken chain through shared edges. A single person can form a group. The edge includes the four corners.
Zahlen sind genau gemeint, sofern nichts anderes dasteht. Null zählt als gerade. Alle Personen sagen die Wahrheit. Aus einem Beruf allein folgt keine Rolle.|Numbers are exact unless stated otherwise. Zero is even. Everyone tells the truth. A profession alone does not determine a role.
Der Browser konnte die Rätsel-Engine nicht starten.|The browser could not start the puzzle engine.
Der Browser konnte die Rätsel-Engine nicht laden.|The browser could not load the puzzle engine.
Das Rätselatelier konnte nicht geladen werden. Details stehen in der Browserkonsole.|Puzzle Studio could not load. See the browser console for details.
Bei der Bedienung ist ein Fehler aufgetreten. Details stehen in der Browserkonsole.|Something went wrong. See the browser console for details.
`.trim().split("\n")) {
    const [de, en] = row.split("|");
    exact.set(de, en);
}
const dynamic = [
    [/^Schalter ([A-E]\d) (.+)$/, "Switch $1 $2"],
    [/^(\d+) Züge · (\d+) Lampen an$/, "$1 moves · $2 lamps on"],
    [/^Ein möglicher Lösungsweg: (.+)$/, "One set of switches to press from the start: $1"],
    [/^(\d+) Schalter erreichen die markierte Lampe\. Welche Auswahl kippt sie ungerade oft\?$/,
        "$1 switches affect the highlighted lamp. Which selection toggles it an odd number of times?"],
    [/^In (Zeile|Spalte) (\d+) fehlen noch (-?\d+) von (\d+) belegten Feldern\.$/,
        (_, axis, index, left, total) => `${axis === "Zeile" ? "Row" : "Column"} ${index} still needs ${left} of its ${total} occupied cells.`],
    [/^Betrachte (Zeile|Spalte) (\d+) mit der Randzahl (\d+)\.$/,
        (_, axis, index, count) => `Look at ${axis === "Zeile" ? "row" : "column"} ${index} with margin clue ${count}.`],
    [/^Ein Wasserstand ab Zeile (\d+) ergäbe dort (\d+) Wasserfelder in diesem Becken\.$/,
        "A water level starting at row $1 would contribute $2 water cells from this tank."],
    [/^Ein leeres Becken ergäbe dort (\d+) Wasserfelder in diesem Becken\.$/, "An empty tank would contribute $1 water cells here."],
    [/^Andere Becken brauchen mindestens (\d+) der (\d+) Wasserfelder\.$/, "Other tanks need at least $1 of the $2 water cells."],
    [/^Andere Becken liefern höchstens (\d+) der (\d+) Wasserfelder\.$/, "Other tanks contribute at most $1 of the $2 water cells."],
    [/^Vergleiche die möglichen kürzesten Wege von ([A-Z]) nach ([A-Z])\.$/, "Compare the possible shortest paths from $1 to $2."],
    [/^Von ([A-Z]) nach ([A-Z]) muss der kürzeste Weg genau (\d+) Kanten haben\.$/, "The shortest path from $1 to $2 must have exactly $3 edges."],
    [/^Vergleiche die zusammenhängenden Schiffsfelder mit der Höchstlänge (\d+)\.$/, "Compare consecutive ship cells with the maximum length of $1."],
    [/^Für diese Bedingung fehlen noch (\d+) von (\d+) Verbindungen\.$/, "This condition still needs $1 of its $2 links."],
    [/^Betrachte das Feld bei (.+)\. Zu welchem Mittelpunkt kann es mit seinem Gegenstück gehören\?$/,
        (_, area) => `Look at ${translate(area)}. Which center could it and its counterpart belong to?`],
    [/^Das Gegenstück bei (.+) gehört schon zum Mittelpunkt (\d+)\.$/,
        (_, area, center) => `Its counterpart at ${translate(area)} already belongs to center ${center}.`],
    [/^Bei einer Halbdrehung um Mittelpunkt (\d+) läge das Gegenstück bei (.+)\.$/,
        (_, center, area) => `After a half turn around center ${center}, its counterpart would be at ${translate(area)}.`],
    [/^Verfolge eine freie Verbindung zum Mittelpunkt (\d+)\.$/, "Trace a clear path to center $1."],

    [/^Zeile (\d+), Spalte (\d+)$/, "Row $1, column $2"],
    [/^Rätselfeld (.+)$/, "Puzzle cell $1"],
    [/^Ring (\d+), Position (\d+)$/, "Ring $1, position $2"],
    [/^Pflichtbuchstabe (.+)$/, "Required letter $1"],
    [/^Block drehen ab Zeile (\d+), Spalte (\d+)$/, "Rotate block at row $1, column $2"],
    [/^Feld (\d+)$/, "Cell $1"],
    [/^Lautstärke: (\d+) % · 0 = stumm$/, "Volume: $1% · 0 = muted"],
    [/^Du spielst (Weiß|Schwarz)$/, (_, color) => `You play ${exact.get(color).toLowerCase()}`],
    [/^(\d+ × \d+) Felder$/, "$1 cells"],
    [/^(\d+) Karten$/, "$1 cards"],
    [/^(\d+) Symbole pro Karte$/, "$1 symbols per card"],
    [/^Lösung$/, "Solution"],
    [/^Kürzester Weg$/, "Shortest route"],
    [/^Schritt (\d+) von (\d+)$/, "Step $1 of $2"],
    [/^Nach (oben|unten|links|rechts)$/, (_, direction) => ({ oben: "Up", unten: "Down", links: "Left", rechts: "Right" })[direction]],
    [/^●  Du \(Orange\)     ×  Engine \(Blau\)$/, "● You (orange)     × Engine (blue)"],
    [/^Punkte: (\d+)$/, "Score: $1"],
    [/^Noch (\d+) Leben$/, "$1 lives left"],
    [/^Wort (\d+) von (\d+)$/, "Word $1 of $2"],
    [/^(\d+) von (\d+) Feldern ausgefüllt$/, "$1 of $2 cells filled"],
    [/^(\d+) von 4 Ziffern eingegeben$/, "$1 of 4 digits entered"],
    [/^(\d+) von (\d+) Treffern$/, "$1 of $2 matches"],
    [/^(\d+) von 4 Gruppen gefunden(\.)?$/, "$1 of 4 groups found$2"],
    [/^(\d+) von 4 (?:Wörtern ausgewählt\.|gewählt)$/, "$1 of 4 words selected"],
    [/^Gruppe (\d+)$/, "Group $1"],
    [/^(\d+) von (\d+) Bildfeldern ausgemalt\.$/, "$1 of $2 picture cells filled."],
    [/^Stockfish empfiehlt (ebenfalls )?(.+)\.$/, (_, also, move) =>
        `Stockfish ${also ? "also " : ""}recommends ${translate(move)}.`],
    [/^Bewertung aus Sicht von (Weiß|Schwarz)\.$/, (_, color) => `Evaluation from ${exact.get(color)}’s perspective.`],
    [/^Gespielt (.+)$/, "Played $1"],
    [/^(.+) \(Matt in (\d+) (für|gegen) die Seite am Zug\)$/, (_, move, n, outcome) =>
        `${move} (mate in ${n} ${outcome === "für" ? "for" : "against"} the side to move)`],
    [/^(\d+) von (\d+) Feldern einer Galaxie zugeordnet\.$/, "$1 of $2 cells assigned to a galaxy."],
    [/^(\d+) von (\d+) Schiffsfeldern markiert\.$/, "$1 of $2 ship cells marked."],
    [/^Leitung (.+)$/, "Line $1"],
    [/^Verbindung (.+)$/, "Link $1"],
    [/^Quelle \+(\d+)$/, "Source +$1"],
    [/^Bedarf (\d+)$/, "Demand $1"],
    [/^Das Netz hat genau (\d+) Verbindungen\.$/, "The network has exactly $1 links."],
    [/^([A-Z]) hat genau (\d+) direkte Nachbarn\.$/, "$1 has exactly $2 direct neighbors."],
    [/^Der kürzeste Weg von ([A-Z]) nach ([A-Z]) hat genau (\d+) Verbindungen\.$/, "The shortest path from $1 to $2 uses exactly $3 links."],
    [/^• (.+)$/, (_, line) => "• " + translate(line)],
    [/^Spur von (.+)$/, "Clue from $1"],
    [/^(\d+) von (\d+) Personen zugeordnet\.(?: Spur von (.+) freigeschaltet\.)?$/, (_, done, total, name) =>
        `${done} of ${total} people classified.${name ? ` Clue from ${name} unlocked.` : ""}`],
    [/^(\d+\/\d+) geklärt$/, "$1 classified"],
    [/^Gewählt: (.+)$/, "Selected: $1"],
    [/^Runde (\d+)$/, "Round $1"],
    [/^Runde (\d+) startet gleich$/, "Round $1 is about to start"],
    [/^(\d+) von (\d+) Feldern$/, "$1 of $2 cells"],
    [/^(Erreichter Punktestand|Punktestand): (\d+)$/, (_, prefix, score) => `${prefix === "Punktestand" ? "Score" : "Final score"}: ${score}`],
    [/^(\d+) Steine$/, "$1 tiles"],
    [/^(\d+) frei$/, "$1 available"],
    [/^(\d+ \/ \d+) Karten$/, "$1 cards"],
    [/^(\d+) Buchstaben$/, "$1 letters"],
    [/^(\d+) von (\d+) Versuchen$/, "$1 of $2 guesses"],
    [/^Pflichtbuchstabe: (.+)$/, "Required letter: $1"],
    [/^Hinweis (\d+) von (\d+)$/, "Clue $1 of $2"],
    [/^Haus (\d+)$/, "House $1"],
    [/^(\d+) gesamt$/, "$1 total"],
    [/^Gesamtzeit (.+)$/, "Total time $1"],
    [/^Zu den Messwerten passen noch (\d+) Regeln\. Teste weitere Eingaben\.$/, "$1 rules still fit the observations. Try other inputs."],
    [/^Für die markierte Stelle bleiben damit (.+) als Kandidaten\.$/, "The highlighted cell still has these candidates: $1."],
    [/^Für die markierte Stelle kannst du (.+) streichen\.$/, "Eliminate $1 from the highlighted cell."],
    [/^Für die markierte Stelle bleibt damit nur (.+)\.$/, "Only $1 fits the highlighted cell."],
    [/^Am Knoten ([A-Z]) muss Abfluss minus Zufluss (-?\d+) ergeben\.$/, "At node $1, outflow minus inflow must equal $2."],
    [/^Fasse die Knoten (.+) zusammen\. Über ihre äußeren Leitungen fließen (\d+) Einheiten mehr hinaus als hinein\.$/,
        "Group nodes $1. Across their boundary, $2 more units must flow out than in."],
    [/^Tipp ([12]) von 2 · (.+)$/s, (_, stage, hint) => `Hint ${stage} of 2 · ${translate(hint)}`],
    [/^Betrachte (Zeile|Spalte) (\d+)\. Welche Spielregel schränkt dort die Möglichkeiten ein\.$/,
        (_, axis, index) => `Look at ${axis === "Zeile" ? "row" : "column"} ${index}. Which rule limits the possibilities there?`],
    [/^Betrachte die Bilanz bei (.+)\. Welche Leitungen können dort Strom hinein- oder hinausführen\?$/,
        "Look at the balance at $1. Which lines can carry power in or out?"],
    [/^Betrachte die Gruppe bei (.+)\. Welche Werte sind dort bereits vergeben\?$/,
        (_, area) => `Look at the group near ${translate(area)}. Which values are already used?`],
    [/^Vergleiche die Vorgaben nahe (.+)\. Welche davon schränken sich gegenseitig ein\?$/,
        (_, area) => `Compare the clues near ${translate(area)}. Which ones constrain each other?`],
    [/^Betrachte die Gleichung „(.+)“\.$/, "Look at the equation “$1”."],
    [/^Vergleiche die Gleichungen „(.+)“ und „(.+)“\.$/, "Compare the equations “$1” and “$2”."],
    [/^Prüfe zuerst die (Spur|Spuren) (.+)\.$/,
        (_, label, clues) => `Start with ${label === "Spur" ? "clue" : "clues"} ${clues}.`],
    [/^Vergleiche die Füllstände von ([A-Z]) und ([A-Z])\.$/, "Compare the levels in $1 and $2."],
    [/^Vergleiche die möglichen Farben an Stelle (\d+)\.$/, "Compare the possible colors at position $1."],
    [/^Welche Möglichkeiten scheiden damit für „(.+)“ aus\?$/, (_, key) => `Which possibilities does this rule out for “${translate(key)}”?`],
    [/^Welche Ziffer passt an Stelle (\d+), wenn du danach auch (\d+) prüfst\?$/, "Which digit fits position $1 when you also check $2?"],
    [/^Setze genau (\d+) Brücken zwischen die markierten Inseln\.$/, "Place $1 bridges between the highlighted islands."],
    [/^Prüfe die Spur(?:en)? (.+)\. Drücke Tipp erneut, um die Person zu sehen\.$/, "Check clue $1. Ask for another hint to highlight the person."],
    [/^Die markierte Person (.+) lässt sich mit diesen Spuren eindeutig zuordnen\.$/, "These clues determine the role of the highlighted person, $1."],

];

export function translate(text) {
    if (typeof text !== "string" || !text) return text ?? "";
    if (text.startsWith("␞")) return pick(text.slice(1).split("␟"));
    if (language === "de") {
        const embedded = text.indexOf("␞");
        return embedded === -1 ? text : text.slice(0, embedded) + translate(text.slice(embedded));
    }
    const direct = exact.get(text.trim());
    if (direct) return direct;
    if (text.startsWith("Tipp · ")) return "Hint · " + translate(text.slice("Tipp · ".length));
    for (const [pattern, replacement] of dynamic) {
        if (pattern.test(text)) return text.replace(pattern, replacement);
    }
    const message = translateMessage(text.trim(), translate);
    if (message) return message;
    const clue = translateClue(text, translate);
    if (clue) return clue;
    if (text.includes("\n")) return text.split("\n").map(translate).join("\n");
    const sentences = text.split(/(?<=[.!?])\s+(?=[\p{Lu}„(])/u);
    if (sentences.length > 1) return sentences.map(translate).join(" ");
    if (text.includes(" · ")) return text.split(/\s+·\s+/).map(translate).join(" · ");
    return text;
}
