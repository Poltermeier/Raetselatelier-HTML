// Each turn expects a zero-based tile or a command from the optional key row.
// Apply the indicated cell changes only after the learner performs the move.
export const moveLessons = {
    laserlabor: ["_ _ _ A _/_ · · · _/A · · · _/B · · · _/_ _ B _ _", [
        [13,{11:"─",12:"─",13:"╱",8:"│"}, "Zwei Spiegel fehlen. Strahl A kommt von links und muss oben beim anderen A ankommen. In welchem Feld knickt er ab? Der erste Klick setzt ╱.", "Two mirrors are missing. Beam A comes from the left and has to reach the other A at the top. In which cell does it turn? The first click places ╱."],
        [17,{16:"─",17:"╱",12:"┼",7:"│"}, "Strahl B muss unten ankommen. Klicke das Feld an, in dem er nach unten abbiegen muss.", "Beam B has to arrive at the bottom. Click the cell where it has to turn down."],
        [17,{17:"╲",12:"─",7:"·"}, "Mit ╱ läuft B nach oben hinaus. Klicke noch einmal auf den Spiegel, dann steht dort ╲.", "With ╱, B leaves at the top. Click the mirror again to turn it into ╲."],
    ], "Beide Strahlen kommen beim gleichen Buchstaben an. Ein dritter Klick würde den Spiegel wieder entfernen.", "Both beams arrive at the same letter. A third click would remove the mirror again."],
    gleisbau: ["_ 1 3 0/2 → · ·/1 · · ·/1 · ↓ ·", [
        [6,{6:"┓",7:"×"}, "Das Gleis kommt links herein. Die Randzahlen zählen Gleisfelder. Die obere Zeile braucht 2, die rechte Spalte 0. Wo geht es weiter?", "The track enters on the left. The border numbers count track cells. The top row needs 2 and the right column 0. Where does it continue?"],
        [10,{9:"×",10:"┃",11:"×"}, "Die mittlere Spalte braucht 3 Gleisfelder. Verbinde das Gleis mit der Ausfahrt.", "The middle column needs 3 track cells. Connect the track to the exit."],
        [13,{13:"×",15:"×"}, "Die untere Zeile hat ihr einziges Gleisfeld schon. Streiche das linke Feld.", "The bottom row already has its only track cell. Cross out the left cell."],
    ], "Zeilen und Spalten stimmen und das Gleis führt ohne Abzweig zur Ausfahrt.", "Every row and column count fits and the track reaches the exit without branching."],
    wortgeflecht: ["T✓ G↔ E/A _ _/E✓ _ _", [
        [1,{1:"[G]"}, "✓ steht richtig. ↔ gehört an eine andere Stelle im selben Wort. Wähle den Buchstaben mit ↔ in der Zeile.", "✓ is in the right place. ↔ belongs elsewhere in the same word. Select the letter marked ↔ in the row."],
        [2,{1:"E",2:"G✓"}, "In der Zeile ist nur noch ein anderes Feld frei. Tausche das G dorthin.", "Only one other place in the row is free. Swap the G there."],
        [1,{1:"[E]"}, "Jetzt fehlt in der Zeile T□G ein Buchstabe. Wähle das E, das dort nicht passt.", "The row now reads T□G. Select the E that does not fit there."],
        [3,{1:"A✓",3:"E✓"}, "Tausche es mit dem Buchstaben, der aus T□G ein Wort macht.", "Swap it with the letter that turns T□G into a German word."],
    ], "TAG und TEE teilen sich das T. Ein Tausch ändert oft zwei Wörter zugleich.", "TAG (day) and TEE (tea) share the T. One swap often changes two words at once."],
    suchsel: ["B I K/N R I/E W I", [
        [0,{0:"✓"}, "Das Thema ist Obst. Suche eine Frucht. Beginne hier zur Übung links oben.", "The theme is fruit. Find a German fruit name. For practice, start at the top left."],
        [1,{1:"✓"}, "Gehe zum I rechts neben dem B. Du darfst nur waagerecht oder senkrecht gehen.", "Move to the I to the right of B. Only horizontal and vertical steps are allowed."],
        [4,{4:"✓"}, "Biege nach unten zum R ab.", "Turn down to R."],
        [3,{3:"✓"}, "Gehe vom R nach links zum N.", "Move left from R to N."],
        [6,{6:"✓"}, "BIRN… Welcher Buchstabe direkt unter dem N vervollständigt die Frucht?", "BIRN… Which letter directly below N completes the fruit name?"],
        [2,{2:"✓"}, "BIRNE ist gefunden. Lies für das Lösungswort die freien Felder zeilenweise. Beginne ganz oben.", "You found BIRNE (pear). Read the free tiles in row order for the final word. Start at the top."],
        [5,{5:"✓"}, "Welcher Buchstabe ist in der zweiten Zeile noch frei?", "Which letter is left in the second row?"],
        [7,{7:"✓"}, "In der letzten Zeile geht es beim ersten freien Feld von links weiter. Jetzt zählt die Leserichtung.", "In the last row, start at the first free tile from the left. Only reading order matters now."],
        [8,{8:"✓"}, "Wähle das letzte freie Feld.", "Select the last free tile."],
    ], "BIRNE schlängelt sich waagerecht und senkrecht durchs Gitter. Die übrigen Buchstaben ergeben in Leserichtung KIWI.", "BIRNE winds horizontally and vertically through the grid. The remaining letters spell KIWI in reading order."],
    "programm-ohne-programmierer": ["· ■ _ · ·/★ ↑ _ ★ ←/· · _ · ·", [
        ["wall", {1:"■✓"}, "Nur der linke Roboter hat eine Wand vor sich. Setze zuerst eine Bedingung, damit nur er abbiegt.", "Only the left robot faces a wall. Start with a condition so only that robot turns."],
        ["left", {1:"■",6:"←"}, "Die Bedingung gilt für den nächsten Block. Drehe den Roboter vor der Wand zum Stern.", "The condition guards the next block. Turn the robot facing the wall towards its star."],
        ["go", {5:"✓",6:"·",8:"✓",9:"·"}, "Beide Roboter schauen jetzt zum jeweiligen Stern. Wähle die gemeinsame Bewegung.", "Both robots now face their stars. Choose the shared move."],
    ], "Nur der linke Roboter dreht sich. Der Vorwärtsblock steht außerhalb der Bedingung und bewegt beide.", "Only the left robot turns. The forward block is outside the condition and moves both robots.", "go left right wall"],
    zeitparadoxon: ["F1 a ■ ■/F2 A ◆ ★", [
        [1,{0:"·",1:"F1"}, "F1 soll Tür A öffnen. Tippe auf die passende Druckplatte. Figur F2 wartet diesen Zug.", "Help F1 open door A. Tap its plate. Actor F2 waits this turn."],
        [5,{4:"·",5:"F2"}, "F1 bleibt stehen. Die Platte war zu Zugbeginn belegt. Ziehe F2 durch A.", "F1 stays put. The plate was occupied at the start. Move F2 through A."],
        [6,{5:"A",6:"F2"}, "Hole mit F2 den Schlüssel.", "Collect the key with F2."],
        [7,{6:"·",7:"✓"}, "Erreiche jetzt den Ausgang.", "Now reach the exit."],
    ], "In der zweiten Schleife spielt F1 die aufgezeichneten Schritte nach. Die Tür öffnet erst einen Zug nach Betreten der Platte.", "In loop two, F1 replays the recording. The door opens one turn after stepping on the plate."],
    "jump-puzzle": ["S2 1 1/2 1 ★/1 1 2", [
        [2,{0:"✓",2:"1✓"}, "Vom Start genau zwei Felder springen. Welcher Sprung bringt dich direkt neben den Stern?", "Jump exactly two tiles. Which landing is next to the star?"],
        [5,{5:"✓"}, "Die 1 erlaubt jetzt genau ein Feld zum Ziel.", "The 1 allows exactly one tile to the goal."],
    ], "Die Sprungweite kommt vom Ausgangsfeld. Der kürzeste Weg braucht zwei Sprünge.", "The departure tile determines the distance. Two jumps are optimal."],
    "pfeil-labyrinth": ["→ ← ↓/↑ ← ←/→ ↑ ★", [
        [2,{0:"✓"}, "Starte oben links. Überspringe den Rückpfeil und wähle den Pfeil, der zum Ziel zeigt.", "Start at top left. Skip the backward arrow and choose the one pointing to the goal."],
        [8,{2:"✓",8:"✓"}, "Folge dem neuen Pfeil beliebig weit bis zum Stern.", "Follow the new arrow as far as the star."],
    ], "Zwei lange Züge reichen. Nur der Pfeil am jeweiligen Startfeld zählt.", "Two long moves suffice. Only the departure arrow matters."],
    zahlenlabyrinth: ["25 17 20/24 35 42/31 45 33", [
        [3,{0:"✓",3:"✓"}, "Ab 25 gilt der Zyklus 6, 7, 9. Gehe zu einem Kantennachbarn, den 6 teilt.", "From 25 use the cycle 6, 7, 9. Move to an edge neighbor divisible by 6."],
        [4,{4:"✓"}, "Jetzt brauchst du ein Vielfaches von 7.", "Now find a multiple of 7."],
        [7,{7:"✓"}, "Erreiche die letzte Zeile über ein Vielfaches von 9.", "Reach the last row via a multiple of 9."],
    ], "24 = 4 × 6, 35 = 5 × 7 und 45 = 5 × 9.", "24 = 4 × 6, 35 = 5 × 7 and 45 = 5 × 9."],
    distance: ["1 · · ·/· · · ·/· · · ·", [
        [1,{1:"2"}, "Setze 2 genau ein Feld rechts von 1.", "Place 2 one unit right of 1."],
        [9,{9:"3"}, "Verlängere auf zwei Einheiten senkrecht nach unten.", "Increase to two units straight down."],
        [3,{3:"4"}, "Wähle oben den freien Punkt mit dem größten Abstand zur 3.", "Find the free top-row point farthest from 3."],
    ], "Die letzte Diagonale ist √8 lang. Die Luftlinien werden von Schritt zu Schritt länger.", "The final diagonal measures √8. Straight-line distances increase at every step."],
    hidato: ["1 · 3/6 · 4", [
        [1,{1:"2"}, "Verbinde 1 und 3 über die obere Lücke.", "Connect 1 and 3 through the upper gap."],
        [4,{4:"5"}, "Schließe jetzt die Lücke zwischen 4 und 6.", "Now bridge 4 and 6."],
    ], "Jede Zahl hat Anschluss an die nächste. Auch ein diagonaler Schritt wäre erlaubt.", "Each number touches the next. Diagonal steps are allowed too."],
    camping: ["🌳 · · 🌳/· · · ·", [
        [4,{4:"⛺"}, "Beide Zelte stehen unten. Setze das erste direkt unter den linken Baum.", "Both tents go below. Place the first under the left tree."],
        [7,{7:"⛺"}, "Setze das zweite am anderen Baum, ohne das erste Zelt zu berühren.", "Place the second beside the other tree without touching the first tent."],
    ], "Jeder Baum hat ein Zelt an einer Kante. Zwischen den Zelten bleibt Abstand.", "Each tree has one edge-adjacent tent. The tents stay apart."],
    nonogramm: ["· · · · ·", [
        [2,{2:"▰"}, "Hinweis 3 auf fünf Feldern. Welches Feld überlappt bei ganz linker und ganz rechter Lage?", "Clue 3 in five cells. Which cell overlaps the leftmost and rightmost placements?"],
        [1,{0:"×",4:"×",1:"▰"}, "Die Spalten schließen beide Enden aus. Fülle zuerst links neben der Mitte.", "Column clues exclude both ends. Fill left of center first."],
        [3,{3:"▰"}, "Vervollständige den Dreierblock.", "Complete the block of three."],
    ], "Die Mitte war schon ohne Spaltenwissen sicher. Die beiden Kreuze legen die genaue Lage fest.", "The center was forced even before checking columns. The crosses fix the exact placement."],
    "bild-nonogramm": ["· · · ·", [
        [0,{0:"▰"}, "Hinweis 2, 1 auf vier Feldern. Starte links mit dem Zweierblock.", "Clues 2, 1 in four cells. Start the pair on the left."],
        [1,{1:"▰"}, "Setze den Zweierblock ohne Lücke fort.", "Complete the pair without a gap."],
        [3,{2:"×",3:"▰"}, "Lass ein Feld Abstand und setze das einzelne Bildfeld.", "Leave one blank and fill the single picture cell."],
    ], "2 + 1 Leerfeld + 1 belegt die ganze Breite. Das übrige Feld wird automatisch gestrichen.", "2 + one space + 1 fills the width. The leftover cell is crossed out automatically."],
    "osternest-sudoku": ["· · ·/· 0 ·/· · ·", [
        [0,{0:"×"}, "Die 0 verbietet Eier in ihrer Umgebung. Streiche zuerst den diagonalen Nachbarn oben links.", "The 0 forbids eggs around it. Cross out the top left diagonal neighbor first."],
        [5,{1:"×",2:"×",3:"×",5:"×",6:"×",7:"×",8:"×"}, "Markiere nun den rechten Kantennachbarn. Wir ergänzen die restlichen Ausschlüsse.", "Mark the neighbor directly right. We’ll complete the remaining exclusions."],
    ], "Alle acht Nachbarn bleiben leer. Die zwei Eier jeder Zeile müssen anderswo liegen.", "All eight neighbors stay empty. Both eggs in each row must go elsewhere."],
    minesweeper: ["⚑ 1 ·/1 1 ·", [
        [2,{2:"0"}, "Die Fahne ist eine bestätigte Mine. Öffne das sichere Feld rechts neben der oberen 1.", "The flag is a confirmed mine. Open the safe tile right of the upper 1."],
        [5,{5:"0"}, "Öffne auch den diagonalen Nachbarn der oberen 1.", "Open the diagonal neighbor of the upper 1 too."],
    ], "Die Fahne erfüllt bereits jede 1. Keine zweite Mine darf angrenzen.", "The flag satisfies every 1. No second mine can touch them."],
    katzensuche: ["· 🐈 · ·/· · · ·/· · · ·/· · 🐈 ·", [
        [7,{7:"🐈"}, "Die vier Zeilen sind hier zugleich die Gebiete. Welche Spalte bleibt in Zeile 2 bei Abstand zur oberen Katze?", "Each row is a region here. Which column in row 2 stays clear of the top cat?"],
        [8,{8:"🐈"}, "Fülle die letzte freie Zeile und Spalte.", "Fill the last unused row and column."],
    ], "Die Katzen stehen in Spalte 2, 4, 1 und 3. Keine zwei berühren sich diagonal.", "The cats occupy columns 2, 4, 1 and 3. No two touch diagonally."],
    shikaku: ["4 · 2/· · ·", [
        [4,{0:"4✓",1:"A",3:"A",4:"A"}, "Starte bei 4. Tippe auf die gegenüberliegende Ecke des Rechtecks mit vier Feldern.", "Start at 4. Tap the opposite corner of its four-cell rectangle."],
        [5,{2:"2✓",5:"B"}, "Wähle von der 2 aus die gegenüberliegende Ecke der Restfläche.", "From 2 select the opposite corner of the remainder."],
    ], "2 × 2 und 1 × 2 decken das Raster ab. Jedes Rechteck enthält genau einen Hinweis.", "2 × 2 and 1 × 2 cover the grid. Each rectangle contains one clue."],
    kontakt: ["3 · 🔵/3 · 🔵", [
        [1,{1:"─"}, "Starte oben bei 3. Setze das einzige Zwischenfeld zum blauen Teller.", "Start at the top 3. Choose the single intermediate cell to the blue plate."],
        [2,{2:"✓"}, "Verbinde den oberen Teller. Er zählt als drittes Feld.", "Connect the top plate. It counts as tile three."],
        [4,{4:"─",5:"✓"}, "Ergänze auch unten das Zwischenfeld.", "Complete the lower path with its middle cell."],
    ], "3 zählt Start, Zwischenfeld und Teller. Beide Wege belegen das ganze Raster.", "3 counts start, middle and plate. Both paths fill the grid."],
    numberlink: ["1 · 1/2 · 2", [
        [1,{1:"─"}, "Schließe die beiden Einsen auf direktem Weg zusammen.", "Connect the ones directly."],
        [4,{4:"─"}, "Verbinde die Zweien ohne Kreuzung.", "Connect the twos without crossing."],
    ], "Jedes Feld gehört genau einem Weg.", "Every cell belongs to exactly one path."],
    lichtstrahl: ["· 2 ·/· 2 ·", [
        [0,{0:"←"}, "Die 2 oben braucht zwei freie Felder. Starte mit dem Strahl nach links.", "The top 2 needs two empty tiles. Start with a ray to the left."],
        [2,{2:"→"}, "Die Zahl darunter blockiert. Ergänze den fehlenden Strahl oben.", "The clue below blocks the ray. Finish the top clue."],
        [3,{3:"←",5:"→"}, "Beginne unten links. Der letzte Strahl ergänzt sich rechts.", "Start at bottom left. The final ray completes on the right."],
    ], "Jede 2 beleuchtet zwei Felder. Die Zahl selbst wird nicht mitgezählt.", "Each 2 lights two cells. The clue itself does not count."],
    slitherlink: ["• ─ •/· 3 ·/• × •", [
        [3,{3:"│"}, "Die 3 braucht drei Kanten. Unten ist gesperrt. Setze zuerst die linke Kante.", "The 3 needs three edges. The bottom is blocked. Add the left edge first."],
        [5,{5:"│"}, "Setze die noch fehlende dritte Kante.", "Add the missing third edge."],
    ], "Die offene Seite bleibt frei. Die Linie muss außerhalb dieses Ausschnitts weiterlaufen.", "The open side stays clear. The line continues beyond this excerpt."],
    "country-road": ["A2 A B2/B B B", [
        [1,{0:"┌",1:"┐"}, "Region A verlangt zwei Felder. Gehe von A2 nach rechts.", "Region A requires two cells. Move right from A2."],
        [4,{4:"┘"}, "Biege nach unten in Region B ab.", "Turn down into region B."],
        [3,{3:"└"}, "Schließe über das linke untere Feld. So nutzt auch B genau zwei Felder.", "Close the loop via the bottom left cell. B now has exactly two cells too."],
    ], "Die beiden freien Nachbarn rechts liegen in derselben Region. Jede Region wird nur einmal besucht.", "The unused neighbors on the right share one region. Each region is visited once."],
    abknicker: ["· · · ·/· · · ·/● ○ ─ ·", [
        [0,{0:"┌",4:"│",8:"└"}, "Von rechts geht es gerade durch ○ bis ●. Tippe auf das Ende der geraden Strecke nach dem Knick, ganz oben links.", "Come from the right straight through ○ to ●. Select the end of the straight run after turning, at top left."],
        [1,{1:"─"}, "Gehe oben nach rechts weiter.", "Continue right along the top."],
    ], "Am vollen Punkt knickt die Linie. Direkt davor und danach muss sie gerade bleiben.", "The line turns at the solid dot and stays straight immediately before and after it."],
    "optimal-umgefuellt": ["A B C/5ℓ 0ℓ 0ℓ/5ℓ 3ℓ 2ℓ", [
        [3,{3:"5ℓ↑"}, "Mitte = Inhalt, unten = Kapazität. Ziel 2, 1, 2 Liter. Wähle den Inhalt des vollen Gefäßes.", "Middle = contents, bottom = capacity. Aim for 2, 1, 2 liters. Select the full vessel’s contents."],
        [4,{3:"2ℓ",4:"3ℓ"}, "Fülle B bis zum Rand.", "Fill B to the brim."],
        [4,{4:"3ℓ↑"}, "A stimmt. Aus welchem Gefäß muss noch Wasser abfließen?", "A is correct. Which vessel must still lose water?"],
        [5,{4:"1ℓ",5:"2ℓ"}, "Gieße in das kleinste Gefäß.", "Pour into the smallest vessel."],
    ], "A → B lässt 2 Liter in A. B → C lässt 1 Liter in B. Beide leeren Gefäße brauchen mindestens einen Guss.", "A → B leaves 2 liters in A. B → C leaves 1 in B. Each empty vessel needs at least one pour."],
    "water-sort": ["🔵 🔴 ·/🔴 🔵 ·", [
        [0,{0:"↑"}, "Wir wollen beide roten Schichten links sammeln. Wähle die Schicht, die dort im Weg liegt.", "Collect red in the left tube. Select the layer blocking it."],
        [2,{0:"·",5:"🔵"}, "Gieße in die leere rechte Röhre.", "Pour into the empty right tube."],
        [1,{1:"↑"}, "Wähle das obere Rot in der Mitte.", "Select the top red in the middle."],
        [3,{1:"·",0:"🔴"}, "Gieße Rot auf Rot.", "Pour red onto red."],
        [4,{4:"↑"}, "Wähle das verbleibende Blau in der Mitte.", "Select the remaining middle blue."],
        [5,{4:"·",2:"🔵"}, "Fülle die blaue Röhre auf.", "Complete the blue tube."],
    ], "Der leere Platz war der Zwischenspeicher für Blau.", "The empty tube temporarily held blue."],
    "row-shift": ["1 2 3/· 4 5", [
        [4,{3:"4",4:"·"}, "Ziel unten 4, 5, Lücke. Schiebe den passenden Stein in die linke Lücke.", "Target bottom row 4, 5, gap. Slide the correct tile into the left gap."],
        [5,{4:"5",5:"·"}, "Schiebe den nächsten Stein in die neue Lücke.", "Slide the next tile into the new gap."],
    ], "Die Lücke wandert entgegen der Schieberichtung.", "The gap travels opposite to the tiles."],
    twiddle: ["4 3/2 1", [
        ["↻",{0:"2",1:"4",2:"1",3:"3"}, "Drehe den ganzen Block im Uhrzeigersinn. Beobachte die 1.", "Turn the whole block clockwise. Watch the 1."],
        ["↻",{0:"1",1:"2",2:"3",3:"4"}, "Bringe die 1 von links unten nach links oben.", "Move the 1 from bottom left to top left."],
    ], "Zwei Vierteldrehungen ergeben eine halbe Drehung. Jetzt stimmt die Reihenfolge.", "Two quarter turns make a half turn. The tiles are now in order.", "↺ ↻"],
    pipes: ["→ │ ┌/_ _ ↓", [
        [1,{1:"─"}, "Start links. Drehe zuerst das gerade Rohr waagerecht.", "Start on the left. Turn the straight pipe horizontal."],
        [2,{2:"┐"}, "Drehe die Ecke im Uhrzeigersinn zu einem Anschluss links und einem unten.", "Rotate the bend clockwise to connect left and down."],
    ], "Kein offenes Ende bleibt zwischen Einlass und Auslass.", "There is no loose end between inlet and outlet."],
    solitaer: ["● ● ○ ● ○", [
        [0,{0:"◉"}, "Wähle den linken Stein zum Sprung.", "Choose the left peg to jump."],
        [2,{0:"○",1:"○",2:"●"}, "Springe über genau einen Stein ins mittlere Loch.", "Jump over one peg to the middle hole."],
        [2,{2:"◉"}, "Wähle den gelandeten Stein erneut.", "Select the peg you just moved."],
        [4,{2:"○",3:"○",4:"●"}, "Springe bis zum rechten Loch.", "Jump to the rightmost hole."],
    ], "Jeder Sprung entfernt genau den übersprungenen Stein.", "Each jump removes exactly the peg jumped over."],
    mahjong: ["◆ ● ● ◆", [
        [0,{0:"◇"}, "Beginne links mit dem freien Randstein.", "Start with the free tile on the left edge."],
        [3,{0:"_",3:"_"}, "Entferne das Paar über den passenden freien Stein.", "Remove the pair by choosing its free match."],
        [1,{1:"○"}, "Wähle jetzt den linken der freigewordenen Kreise.", "Select the left circle, now exposed."],
        [2,{1:"✓",2:"✓"}, "Schließe das zweite Paar ab.", "Finish the second pair."],
    ], "Erst nach den Rauten haben die Kreise eine freie Seite.", "Only after removing the diamonds do the circles have a free side."],
    klondike: ["▒ · A♦/8♠ ▒ _/· 7♥ _/· _ _", [
        [7,{7:"7♥↑"}, "Oben liegen der verdeckte Stapel ▒ und ein Zielstapel mit dem Karo-Ass. In den Spalten stapelst du abwärts mit wechselnder Farbe. Wähle die rote 7.", "The face-down stock ▒ and a foundation with the ace of diamonds are at the top. Build down in the columns with alternating colors. Select the red 7."],
        [3,{4:"2♦",6:"7♥",7:"·"}, "Lege sie auf die schwarze 8. Die verdeckte Karte dreht sich dann um.", "Move it onto the black 8. The face-down card then turns over."],
        [4,{4:"2♦↑"}, "2♦ folgt auf das Ass. Wähle sie.", "2♦ follows the ace. Select it."],
        [4,{2:"2♦",4:"·"}, "Tippe die gewählte Karte noch einmal an. So wandert sie direkt auf den Zielstapel.", "Tap the selected card again. That sends it straight to its foundation."],
        [0,{0:"·",1:"6♣"}, "In den Spalten passt nichts mehr. Decke vom Stapel auf.", "Nothing fits in the columns any more. Turn over the stock."],
        [1,{1:"6♣↑"}, "Wähle die aufgedeckte Karte.", "Select the card you turned over."],
        [6,{1:"·",9:"6♣"}, "Wohin passt die schwarze 6?", "Where does the black 6 fit?"],
    ], "Die mittlere Spalte ist leer. Dorthin darf nur ein König mit seiner Folge. Im Spiel kannst du Karten auch ziehen.", "The middle column is empty. Only a king with its run may go there. In the game you can also drag cards."],
    freecell: ["8♣ 7♥ 6♠", [
        [1,{1:"7♥↑"}, "Baue absteigend auf der schwarzen 8. Wähle zuerst die rote 7.", "Build down on the black 8. Select the red 7."],
        [0,{0:"7♥",1:"·"}, "Tippe auf die passende Zielkarte.", "Tap the matching destination."],
        [2,{2:"6♠↑"}, "Wähle die nächste kleinere Karte.", "Choose the next lower card."],
        [0,{0:"6♠",2:"·"}, "Lege die schwarze 6 auf die rote 7.", "Place the black 6 on the red 7."],
    ], "Im Tableau wechseln die Farben. Sichtbar ist hier jeweils die oberste Karte.", "Tableau colors alternate. Only the exposed card of each pile is shown."],
    hearts: ["2♣ 4♥ Q♠ 7♣", [
        [0,{0:"✓"}, "Du eröffnest die Runde. Spiele die vorgeschriebene Kreuzkarte.", "You open the round. Lead the mandatory club."],
        [3,{3:"✓"}, "Im nächsten Stich wird Kreuz angespielt. Bediene mit deiner letzten Kreuzkarte.", "Clubs are led in the next trick. Follow suit with your remaining club."],
    ], "Solange du Kreuz hast, darfst du hier die Pik-Dame mit ihren 13 Strafpunkten nicht abwerfen.", "While holding a club you cannot discard the 13-point queen of spades here."],
    schach: ["· · ·/· · ·/· ♙ ·", [
        [7,{7:"♙↑"}, "Eröffnung aus weißer Sicht. Wähle den Bauern auf e2.", "Opening from White’s side. Select the pawn on e2."],
        [1,{7:"·",1:"♙"}, "Spiele den Doppelschritt auf e4. Beide Felder davor sind frei.", "Play the two-square move to e4. Both squares ahead are empty."],
    ], "Nur von seinem Startfeld darf ein Bauer zwei freie Felder gerade vorrücken.", "Only from its starting square may a pawn advance two clear squares."],
    schachraetsel: ["· · ♚/· · ·/♔ ♕ ·", [
        [7,{7:"♕↑"}, "Ausschnitt f6 bis h8. Wähle die weiße Dame für ein Matt in einem Zug.", "Excerpt f6 to h8. Choose the white queen for mate in one."],
        [4,{7:"·",4:"♕"}, "Stelle die Dame direkt diagonal neben den schwarzen König, gedeckt vom eigenen König.", "Place the queen diagonally next to the black king, protected by your king."],
    ], "Dg7 setzt matt. Die Dame deckt g8 und h7, der weiße König schützt g7.", "Qg7 is mate. The queen covers g8 and h7, and the white king guards g7."],
    schachaufstellung: ["0 · ·/· · ·/· · ·", [
        [4,{4:"♖"}, "Platziere einen Turm in der Mitte. Er darf die 0 nicht angreifen.", "Place a rook at the center. It must not attack the 0."],
        [8,{8:"♘"}, "Wohin darf der Springer? Meide die Linien des Turms und alle Felder, von denen er die 0 angreift. Wähle die untere freie Ecke rechts.", "Choose the bottom right corner for the knight. Check that the rook and 0 stay safe."],
    ], "Der Turm zieht gerade, der Springer im L. Weder die 0 noch die Figuren werden angegriffen.", "Rooks move straight and knights in an L. Neither the 0 nor either piece is attacked."],
    "schach-labyrinth": ["♘ · ♗/· · ♜/· · ⚑", [
        [5,{5:"♜✓"}, "Starte als weißer Springer. Wähle die schwarze Figur im L-Abstand.", "Start as a white knight. Find the black piece one knight move away."],
        [8,{8:"✓"}, "Du ziehst jetzt wie ein Turm. Gehe gerade zur Flagge.", "Now move like a rook. Go straight to the flag."],
    ], "Die Figur am Landefeld legt die nächste Zugart fest.", "The piece at the landing square determines the next move."],
    amazons: ["♛ · ·/· ■ ·/· · ·", [
        [2,{0:"·",2:"♛"}, "Ziehe die Amazone gerade bis in die obere rechte Ecke.", "Move the amazon straight to the top right corner."],
        [0,{0:"■"}, "Schieße zurück auf das gerade verlassene Startfeld.", "Shoot back at the start you just left."],
    ], "Ein Zug besteht aus Bewegung und Pfeil. Das getroffene Feld bleibt blockiert.", "A move combines travel and an arrow. The hit square stays blocked."],
    "vier-gewinnt-klassisch": ["· · · ·/🔵 🔵 🔵 ·/🟠 🟠 🟠 ·", [
        [3,{3:"↓"}, "Du spielst Orange. Wähle oben die Spalte, in der du unten vier erreichst.", "Play orange. Choose the column at the top that completes four at the bottom."],
        [11,{3:"·",11:"🟠"}, "Tippe auf das Feld, in dem der Stein landet.", "Tap the square where the disc lands."],
    ], "Der Stein fällt ganz nach unten und schließt die waagerechte Viererreihe.", "The disc drops to the bottom to complete a horizontal four."],
    "vier-gewinnt": ["· · · ·/· · · 🟠/🟠 🟠 🟠 🔵", [
        [11,{11:"🔵↓"}, "Du spielst Blau. Markiere den einzigen eigenen Bodenstein zum Herausziehen.", "You play blue. Choose your only bottom disc for removal."],
        [7,{7:"·",11:"🟠"}, "Welcher Stein rutscht dadurch nach unten?", "Which disc will fall into its place?"],
    ], "Das wäre ein Fehler. Orange bekäme sofort vier. Prüfe vor dem Herausziehen immer den Stein darüber.", "That would lose. Orange gets four immediately. Always check the disc above before removing one."],
    reversi: ["⚫ ⚪ ⚪ ·", [
        [3,{3:"⚫"}, "Setze Schwarz so, dass beide weißen Steine eingeschlossen sind.", "Place black to bracket both white discs."],
        [2,{2:"⚫",1:"⚫"}, "Tippe auf den weißen Nachbarn des neuen Steins, um das Umdrehen zu sehen.", "Tap the white neighbor of your new disc to see the flip."],
    ], "Alle Steine zwischen den beiden schwarzen Enden wechseln automatisch die Farbe.", "All discs between the two black ends flip automatically."],
    hex: ["🔵 · 🔴/· 🔴 ·/· · ·", [
        [3,{3:"🔵"}, "Verbinde oben und unten. Verlängere die blaue Kette direkt nach unten.", "Connect top to bottom. Extend the blue chain directly down."],
        [6,{6:"🔵"}, "Erreiche die untere Kante in derselben Spalte.", "Reach the bottom edge in the same column."],
    ], "Eine lückenlose Kette eigener Nachbarfelder zwischen den blauen Rändern gewinnt.", "A continuous chain of adjacent blue tiles linking the two blue edges wins."],
    hitori: ["1 1 2/1 2 3/2 3 3", [
        [0,{0:"■"}, "Welche 1 beseitigt mit einer einzigen Schwärzung die Wiederholung oben und links?", "Which 1 removes the repeats in the top row and left column in one move?"],
        [8,{8:"■"}, "Entferne beide Dopplungen der 3 auf dieselbe Weise.", "Resolve both repeats of 3 the same way."],
    ], "Alle weißen Felder sind verbunden. Die schwarzen Felder teilen keine Kante.", "All white cells connect and no black cells share an edge."],
    "schatzkisten-logik": ["A B C/A A B", [
        [2,{2:"×"}, "Oben stehen die Personen, unten ihre Behauptungen zum Schatzort. Genau eine lügt. Wer widerspricht den beiden anderen?", "People above, claimed treasure locations below. Exactly one person lies. Who contradicts both others?"],
        [3,{3:"◆",4:"◆"}, "Tippe unten auf die Behauptung der ersten ehrlichen Person.", "Tap the claim under the first truthful person."],
    ], "A und B bestätigen Kiste A. Nur C lügt.", "A and B agree on chest A. Only C lies."],
    sets: ["◆ ◆◆ ◆◆◆/● ●● ●●●", [
        [0,{0:"✓"}, "Alle Karten haben dieselbe Farbe und Füllung. Starte mit einer Raute.", "All cards have one color and fill. Start with one diamond."],
        [1,{1:"✓"}, "Behalte die Form bei und verdopple die Anzahl.", "Keep the shape and double the count."],
        [2,{2:"✓"}, "Vervollständige das Set mit der dritten unterschiedlichen Anzahl.", "Complete the set with the third distinct count."],
    ], "Gleiche Form, gleiche Farbe, gleiche Füllung und drei verschiedene Anzahlen bilden ein Set.", "Same shape, color and fill with three different counts make a set."],
    "pentomino-puzzle": ["■ · ■/· · ·/■ · ■", [
        [4,{4:"✚"}, "Ein Kreuzteil hat fünf Felder. Setze seinen Mittelpunkt so, dass alle vier Arme Platz haben.", "The cross piece has five squares. Place its center where all four arms fit."],
        [1,{1:"▰",3:"▰",4:"▰",5:"▰",7:"▰"}, "Tippe auf das Feld des oberen Arms, um die Platzierung zu prüfen.", "Tap the upper arm to check the placement."],
    ], "Das Kreuz deckt alle fünf Lücken ab. Drehen ändert bei diesem Teil nichts.", "The cross covers all five gaps. Rotating this piece makes no difference."],
    buchstabenwerkstatt: ["H U S/B A T/· L ·", [
        [0,{0:"H✓"}, "Bilde HAUS in Leserichtung. Tippe auf den ersten Buchstaben.", "Spell HAUS in order. Tap the first letter."],
        [4,{4:"A✓"}, "Der Pflichtbuchstabe in der Mitte muss vorkommen. Setze ihn jetzt ein.", "Use the required center letter next."],
        [1,{1:"U✓"}, "Ergänze den zweiten Vokal.", "Add the second vowel."],
        [2,{2:"S✓"}, "Wähle den letzten Buchstaben von HAUS.", "Select the final letter of HAUS."],
    ], "HAUS hat vier Buchstaben, enthält A und braucht jedes Plättchen nur einmal.", "HAUS has four letters, includes A and uses each tile only once."],
    wortring: ["U S/A H", [
        [3,{3:"H✓"}, "Gesucht ist ein Gebäude mit vier Buchstaben. Beginne beim H.", "Find a German four-letter building. Start at H."],
        [2,{2:"A✓"}, "Lies im Uhrzeigersinn weiter zum ersten Vokal.", "Read clockwise to the first vowel."],
        [0,{0:"U✓"}, "Bleibe am Rand und behalte die Richtung bei.", "Stay on the rim and keep going in the same direction."],
        [1,{1:"S✓"}, "Vervollständige das Wort.", "Complete the word."],
    ], "HAUS beginnt unten rechts. Nur der Einstieg ist frei, danach bleibt die Richtung gleich.", "HAUS starts at bottom right. Choose the starting point freely, then keep one direction."],
    gruppen: ["Birne Flöte Geige/Cello Apfel Trommel", [
        [1,{1:"✓"}, "Suche vier Instrumente. Beginne mit dem Blasinstrument.", "Find four instruments. Start with the wind instrument."],
        [2,{2:"✓"}, "Nimm das kleinere Streichinstrument oben dazu.", "Add the smaller string instrument in the top row."],
        [3,{3:"✓"}, "Ergänze das größere Streichinstrument.", "Add the larger string instrument."],
        [5,{5:"✓"}, "Welches Schlaginstrument macht die Gruppe komplett?", "Which percussion instrument completes the group?"],
    ], "Flöte, Geige, Cello und Trommel sind Instrumente. Birne und Apfel gehören zum Obst.", "Flöte, Geige, Cello and Trommel are instruments. Birne and Apfel are fruit."],
    "symbol-duel": ["⚓ ● ★/◆ ⚓ ▲", [
        [0,{0:"⚓✓"}, "Die Zeilen sind zwei Karten. Tippe oben auf das gemeinsame Symbol.", "Each row is a card. Tap the shared symbol in the top row."],
        [4,{4:"⚓✓"}, "Bestätige den Zwilling auf der unteren Karte.", "Find its twin on the lower card."],
    ], "Nur der Anker kommt zweimal vor. Im Spiel reicht ein Treffer auf einer der Karten.", "Only the anchor occurs twice. In play one tap on either card suffices."],
    abalone: ["· 🔵 🔵 🔴/🔵 · · ·", [
        [1,{1:"🔵✓"}, "Zwei blaue Kugeln stehen vor einer roten am Brettrand. Wähle die linke Kugel der oberen Reihe.", "Two blue marbles face a red one at the edge. Select the left marble of the top row."],
        [2,{2:"🔵✓"}, "Nimm die zweite Kugel dazu. Allein könnte sie nicht schieben.", "Add the second marble. On its own it could not push."],
        [3,{1:"·",2:"🔵",3:"🔵"}, "Schiebe nach rechts auf das Feld der roten Kugel.", "Push right onto the red marble's cell."],
    ], "Zwei gegen eine: Die rote Kugel fällt über den Rand. Sechs davon gewinnen die Partie.", "Two against one: the red marble drops off the edge. Six of these win the game."],
    affentest: ["3 · 1/· 2 ·", [
        [2,{0:"▨",2:"1✓",4:"▨"}, "Merke dir alle drei Zahlen. Tippe dann die 1 an, die anderen werden verdeckt.", "Remember all three numbers. Then tap the 1 and the others are covered."],
        [4,{4:"2✓"}, "Wo war die 2?", "Where was the 2?"],
        [0,{0:"3✓"}, "Jetzt fehlt noch die 3.", "Only the 3 is left."],
    ], "1, 2, 3 in der richtigen Reihenfolge. Im Spiel verschwinden die Zahlen nach ein paar Sekunden von selbst.", "1, 2, 3 in the right order. In play the numbers disappear on their own after a few seconds."],
    memory: ["▨ ▨/▨ ▨", [
        [0,{0:"⚓"}, "Kurz zu sehen waren oben ⚓ und ★, unten ★ und ⚓. Decke zuerst den Anker oben links auf.", "You briefly saw ⚓ and ★ on top, ★ and ⚓ below. Turn over the anchor at the top left first."],
        [3,{0:"⚓✓",3:"⚓✓"}, "Wo liegt der zweite Anker?", "Where is the second anchor?"],
        [1,{1:"★"}, "Das Paar bleibt offen. Decke jetzt den Stern oben auf.", "The pair stays open. Now turn over the top star."],
        [2,{1:"★✓",2:"★✓"}, "Schließe das letzte Paar.", "Complete the last pair."],
    ], "Alle Paare liegen offen. Zwei verschiedene Symbole wären wieder verdeckt worden.", "All pairs are open. Two different symbols would have been covered again."],
    "was-fehlt": ["⚓ ★ ♥/▨ ▨ ▨", [
        [0,{0:"♥",1:"⚓",2:"·",3:"◆",4:"★",5:"●"}, "Merke dir ⚓ ★ ♥. Tippe auf den Anker, dann verschwindet ein Symbol und die übrigen werden gemischt.", "Remember ⚓ ★ ♥. Tap the anchor. One symbol disappears and the others are shuffled."],
        [4,{4:"★✓"}, "Oben sind noch ♥ und ⚓. Welches Symbol unten hat gefehlt?", "The top row now has ♥ and ⚓. Which symbol below was missing?"],
    ], "Der Stern fehlte. Raute und Kreis waren am Anfang gar nicht dabei.", "The star was missing. The diamond and circle were never there."],
    farbfolge: ["🔴 🔵/🟡 🟢", [
        [0,{}, "Merke dir 🔴 → 🟢 → 🔵. Tippe die erste Farbe, dann verschwindet die Vorlage.", "Remember 🔴 → 🟢 → 🔵. Tap the first color to hide the sequence."],
        [3,{}, "Welche Farbe kam als zweite?", "Which color was second?"],
        [1,{}, "Schließe die Folge ab.", "Finish the sequence."],
    ], "Rot, Grün, Blau. In der nächsten Runde kommt ein Signal ans Ende.", "Red, green, blue. The next round adds one signal at the end."],
    "farbfolge-extrem": ["1 2 3/4 5 6/7 8 9", [
        [6,{}, "Merke 7 → 5 → 3 → 5. Tippe den Anfang. Danach verschwindet die Vorlage.", "Remember 7 → 5 → 3 → 5. Tap the first pad to hide the sequence."],
        [4,{}, "Wiederhole das zweite Signal.", "Replay the second signal."],
        [2,{}, "Jetzt das dritte Signal.", "Now the third signal."],
        [4,{}, "Ein Feld kam zweimal vor. Schließe die Folge.", "One pad appeared twice. Finish the sequence."],
    ], "Von links unten ging es diagonal nach rechts oben und zurück zur Mitte.", "The pattern ran diagonally from bottom left to top right and back to the center."],
    "minotaurus-labyrinth": ["· · T/· ■ ·/M · ·", [
        [7,{6:"·",7:"M"}, "Theseus T wartet. Ziehe M zuerst waagerecht auf ihn zu.", "Theseus T waits. Move M horizontally towards him first."],
        [8,{7:"·",8:"M"}, "Der Minotaurus hat einen zweiten Schritt. Nutze wieder die freie Waagerechte.", "The Minotaur has a second step. Use the clear horizontal route again."],
    ], "Ein einziger Wartezug lässt den Minotaurus zweimal ziehen. Er bevorzugt die Waagerechte.", "Waiting once lets the Minotaur move twice. He prefers horizontal moves."],
    spiegellabyrinth: ["● ■ _ · ○/· ★ _ ★ ·", [
        ["→",{3:"○",4:"·"}, "Bewege ○ auf dem rechten Brett nach links. Welcher Befehl wirkt dort gespiegelt?", "Move ○ left on the right board. Which command is mirrored there?"],
        ["↓",{0:"·",3:"·",5:"●",8:"✓"}, "Beide Figuren sollen nach unten gehen.", "Move both figures down."],
        ["→",{5:"·",6:"✓"}, "Erreiche links den Stern. Rechts hält der Rand die Figur auf dem Ziel.", "Reach the left star. The edge keeps the right actor on target."],
    ], "Die Wand hat nur ● aufgehalten. Senkrechte Befehle gelten auf beiden Seiten gleich.", "Only ● was blocked by the wall. Vertical commands work identically on both sides.", "← ↑ ↓ →"],
    "spiral-galaxien": ["· ◆ ·/◆ ○ ·/· · ·", [
        [7,{7:"◆"}, "Spiegle das obere Feld durch eine halbe Drehung um ○.", "Rotate the top diamond half a turn around ○."],
        [5,{5:"◆"}, "Ergänze den Partner zum linken Feld.", "Add the partner of the left diamond."],
    ], "Jedes Paar liegt gleich weit vom Zentrum entfernt und genau gegenüber.", "Partners are equally distant on opposite sides of the center."],
    aquarium: ["A A B/A A B/A A B", [
        [3,{3:"≈",4:"≈",6:"≈",7:"≈"}, "Fülle Becken A bis zur mittleren Reihe. Tippe dort auf das linke Feld.", "Fill tank A to the middle row. Tap the left cell in that row."],
        [8,{8:"≈"}, "Unten sollen drei Felder nass sein, in der Mitte nur zwei. Wähle den Wasserstand für B.", "The bottom needs three wet cells and the middle only two. Set the level in B."],
    ], "Ein Klick füllt die gewählte Höhe und alles darunter im selben Becken.", "One tap fills that level and everything below it in the same tank."],
    battleships: ["▰ · ·/· · ·/· · ·", [
        [4,{4:"≈"}, "Oben links liegt ein einzelnes Schiff. Markiere seinen diagonalen Nachbarn als Wasser.", "A single ship is at top left. Mark its diagonal neighbor as water."],
        [6,{6:"▰"}, "Ein Zweierschiff gehört waagerecht ganz nach unten, Spalte 3 bleibt leer. Setze den Bug links.", "A horizontal pair belongs at the bottom. Column 3 stays empty. Put its bow on the left."],
        [7,{7:"▰"}, "Ergänze das zweite Schiffsfeld.", "Complete the second ship tile."],
    ], "Die freie Mittelreihe verhindert auch diagonale Berührung.", "The empty middle row prevents even diagonal contact."],
    netzwerktopologie: ["A ─ B/│ · │/D ─ C", [
        [0,{0:"A✓"}, "Verkürze den Weg A–C von zwei Kanten auf eine. Wähle A als Anfang.", "Shorten A–C from two links to one. Choose A to start."],
        [8,{4:"╲",8:"C✓"}, "Welcher Endpunkt macht den Weg direkt?", "Which endpoint creates the direct route?"],
    ], "Die Diagonale A–C spart einen Schritt. Der äußere Ring bleibt als Ausweichroute bestehen.", "The A–C diagonal saves a step. The outer ring remains as a backup."],
    musterwiedererkennung: ["● ▲ ·/· · ▲/· · ●", [
        [0,{0:"✓"}, "Vorlage ● ▲. Tippe auf den Anker ● im waagerechten Paar.", "Template ● ▲. Tap the anchor ● in the horizontal pair."],
        [8,{8:"✓"}, "Drehe die Vorlage gedanklich so, dass ▲ über ● liegt. Tippe wieder den Anker.", "Rotate the template so ▲ is above ●. Tap its anchor again."],
    ], "Das Muster wurde um eine Vierteldrehung nach links gedreht. Der Anker bleibt der Kreis.", "The pattern rotated a quarter turn left. The circle remains the anchor."],
    rekonstruktion: ["· · B/B B B/_ _ _/▰ _ _/▰ _ _", [
        [0,{0:"A",1:"A"}, "Oben fehlt ein Teil. Drehe den Zweierstein unten gedanklich passend und wähle das linke Ende der Lücke.", "Fit the domino below into the top shape. Choose the left end of the gap."],
        [2,{2:"✓",3:"✓",4:"✓",5:"✓"}, "Das übrige L hat unten drei Felder. Wähle die Spitze des kurzen Arms.", "The remaining L has three cells along the bottom. Find the tip of its short arm."],
    ], "Das L und der Zweierstein decken sechs Felder ohne Überlappung ab.", "The L and domino cover six squares without overlap."],
    "handwerklich-begabt": ["👩‍🍳 👩‍⚕️ 👨‍🌾/👨‍🎨 👩‍🔧 👩‍🍳/👩‍⚕️ 👨‍🌾 👨‍🎨", [
        [3,{3:"🎨"}, "Die gesuchte Person steht rechts vom Maler und links von der Köchin. Tippe auf den Maler in der passenden Zeile.", "The person is right of the painter and left of the cook. Tap the painter in the matching row."],
        [4,{4:"✓"}, "Wer steht in dieser Zeile zugleich unter einer Ärztin und über einem Gärtner?", "Who in that row is also below a doctor and above a gardener?"],
    ], "Die Mechanikerin in der Mitte erfüllt alle vier Richtungsangaben.", "The mechanic in the middle satisfies all four directions."],
};
