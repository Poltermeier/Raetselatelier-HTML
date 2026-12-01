import puzzles from "./catalog-data.js?v=3";
import { translateClue } from "./localized-clues.js?v=2";
import { translateMessage } from "./game-messages.js?v=3";

const preference = "simons-raetselatelier.language";
export const homeText = {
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
    more: ["Mehr", "More"],
    close: ["Schließen", "Close"],
    cancel: ["Abbrechen", "Cancel"],
    language: ["Sprache", "Language"],
};

export const categories = {
    all: ["Alle", "All"],
    logic: ["Logik", "Logic"],
    math: ["Mathematik", "Math"],
    words: ["Wörter", "Words"],
    sudoku: ["Sudoku", "Sudoku"],
    strategy: ["Strategie", "Strategy"],
    visual: ["Muster & Formen", "Patterns & shapes"],
    grids: ["Raster", "Grids"],
    paths: ["Wege", "Paths"],
    cards: ["Karten", "Cards"],
    memory: ["Gedächtnis", "Memory"],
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
Feldgröße Katzensuche|Find the Cats grid size
Feldgröße Pipes|Pipes grid size
Bauform|Layout
Zufällig|Random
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
Wähle zuerst ein leeres Feld als O.|First select an empty cell for O.
Wähle ein freies H direkt neben dem ausgewählten O.|Select an unused H beside the selected O.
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
    [/^Am Knoten ([A-Z]) muss Abfluss minus Zufluss (-?\d+) ergeben\. (.+)$/,
        (_, node, total, next) => `At node ${node}, outflow minus inflow must equal ${total}. ${translate(next)}`],
    [/^Fasse die Knoten (.+) zusammen\. Über ihre äußeren Leitungen fließen (\d+) Einheiten mehr hinaus als hinein\. (.+)$/,
        (_, nodes, total, next) => `Group nodes ${nodes}. Across their boundary, ${total} more units must flow out than in. ${translate(next)}`],
    [/^Setze genau (\d+) Brücken zwischen die markierten Inseln\.$/, "Place $1 bridges between the highlighted islands."],
    [/^Prüfe die Spur(?:en)? (.+)\. Drücke Tipp erneut, um die Person zu sehen\.$/, "Check clue $1. Ask for another hint to highlight the person."],
    [/^Die markierte Person (.+) lässt sich mit diesen Spuren eindeutig zuordnen\.$/, "These clues determine the role of the highlighted person, $1."],

];

export function translate(text) {
    if (language === "de" || typeof text !== "string" || !text) return text ?? "";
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
