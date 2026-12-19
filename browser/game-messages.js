import { groupTheme } from "./group-themes.js?v=3";

// Display strings for the running puzzles. The engine retains the original
// keys, text and values so that switching languages cannot change a solution.
const phrases = new Map(`
Längere Denkspiele|Longer games
Rätsel suchen|Search puzzles
Rätseltyp|Puzzle type
Spiel auswählen|Choose a game
Stockfish-Elo|Stockfish Elo
Wähle einen Rätseltyp oder lass dich überraschen.|Choose a puzzle type or try a random puzzle.
Zufälliger Rätseltyp|Random puzzle type
Zurück zur Partie|Back to game
Voriger Hinweis|Previous clue
Nächster Hinweis|Next clue
Hinweise|Clues
Gesuchte Zahl|Unknown number
Die Gleichung|The equation
Die sechs Zahlen|The six numbers
Personen|People
Getränke|Drinks
Haustiere|Pets
Hobbys|Hobbies
Tee|Tea
Kakao|Hot chocolate
Saft|Juice
Kaffee|Coffee
Wasser|Water
Limo|Lemonade
Milch|Milk
Hund|Dog
Katze|Cat
Fisch|Fish
Hase|Rabbit
Papagei|Parrot
Schildkröte|Turtle
Hamster|Hamster
Lesen|Reading
Gärtnern|Gardening
Tanzen|Dancing
Malen|Painting
Wandern|Hiking
Musik|Music
Schwimmen|Swimming
Büro|Office
Bahnhof|Train station
Café|Café
Museum|Museum
Markt|Market
Park|Park
Kino|Cinema
Links|Left
Rechts|Right
oben|up
unten|down
links|left
rechts|right
↶ Links|↶ Counterclockwise
↻ Rechts|↻ Clockwise
Links schwerer|Left is heavier
Rechts schwerer|Right is heavier
Gleich schwer|Equal weight
Kreis|Circle
Dreieck|Triangle
Quadrat|Square
Raute|Diamond
Stern|Star
Eigene Wägung|Your weighing
Gewicht pro Symbol in g|Weight of each symbol (g)
Wähle die Gewichte für beide Schalen und klicke auf Wiegen.|Choose the weights for the two pans and select Weigh.
Beispiellösung|Example solution
Setze die Ziffern in der vorgegebenen Reihenfolge ein.|Enter the digits in their given order.
Eingabe (A, B)   →   Maschine   →   Ausgabe|Inputs (A, B)   →   Machine   →   Output
Eingabe A|Input A
Eingabe B|Input B
Noch keine eigenen Tests|No tests yet
Welche Regel passt?|Which rule fits?
Ergebnis|Result
Wähle das passende Teil|Choose the missing tile
Die markierte Lücke|The highlighted gap
Noch keiner gespielt|No cards played
verbinde alle Rohranschlüsse passend.|connect all the matching pipe ends.
schließe den Rundweg.|close the loop.
leere Felder zählen als frei.|empty cells count as clear.
zeichne die fehlenden Grenzen ein.|draw the missing edges.
R dreht, M spiegelt.|R rotates, M flips.
klicken für X oder O.|click to choose X or O.
folge dem Pfeil. Blau gestrichelte Felder sind erreichbar.|follow the arrow. Blue dashed outlines mark reachable cells.
Reihenfolge: aufsteigend (Gleichstände erlaubt)|Order: ascending (ties allowed)
Reihenfolge: absteigend (Gleichstände erlaubt)|Order: descending (ties allowed)
Keine Ziffer dieser Kombination gehört zum gesuchten Code.|None of the digits in this guess are in the code.
Genau eine Ziffer ist richtig und steht an der richtigen Position.|Exactly one digit is correct and is in the right position.
Genau eine Ziffer ist richtig, steht aber an der falschen Position.|Exactly one digit is correct but in the wrong position.
eine steht an der richtigen Position|one is in the right position
eine an der falschen Position|one is in the wrong position
zwei|two
drei|three
vier|four
fünf|five
Beides gilt:|Both statements are true:
Genau eines gilt:|Exactly one statement is true:
Klicken: Kiste setzen / entfernen.|Click to place or remove a box.
Notizen: freie Felder durchstreichen.|Use Notes to cross out empty cells.
Thema|Theme
Alle Eingänge bestimmen, sodass die markierten Messpunkte stimmen.|Find inputs that match all the marked readings.
Gesuchte Eingänge|Unknown inputs
blaue Endausgänge|blue final outputs
gelbe Hilfsmessungen|yellow intermediate readings
Buchstaben einsetzen|Enter letters
alle gleichen Zeichen ändern sich gemeinsam.|all matching symbols update together.
Eine kürzeste Umfüllfolge|A shortest sequence of pours
deine Zugliste bleibt erhalten.|your move list is kept.
Wort eingeben und prüfen.|Enter a word and check it.
Die Versuche sind aufgebraucht. Du kannst die Lösung ansehen oder einen Versuch zurücknehmen.|You're out of guesses. You can show the answer or undo a guess.
Markierungen werden übernommen|Marks are kept
mit „Fertig – prüfen“ prüfen.|choose Done – check to verify.
Von hier aus führt kein sicherer Weg zum Ziel. Nimm einen Zug zurück oder starte neu.|There's no safe route to the goal from here. Undo a move or restart.
Das Ziel ist erreicht.|You reached the goal.
Warte, bis der Minotaurus seinen Zug beendet hat.|Wait until the Minotaur finishes its turn.
Warte einen Zug.|Wait one turn.
Tiere|Animals
Obst und Gemüse|Fruit and vegetables
Musikinstrumente|Musical instruments
Kleidung und Accessoires|Clothing and accessories
Werkzeug und Werkstatt|Tools and workshop
Verkehrsmittel|Transportation
Wetter und Himmel|Weather and sky
Am Körper|Body parts
Bäume und Blumen|Trees and flowers
Küche und Tisch|Kitchen and table
Backwaren und Gebäck|Baked goods and pastries
Gewürze und Küchenkräuter|Spices and culinary herbs
Berufe|Occupations
Landschaften und Gewässer|Landscapes and waterways
Gesteine und Mineralien|Rocks and minerals
Weltraum und Astronomie|Space and astronomy
Vögel|Birds
Insekten|Insects
Sport und Bewegung|Sports and exercise
Handarbeiten und Basteln|Crafts and handiwork
Im Garten|In the garden
Schule und Unterricht|School and classes
Technik im Alltag|Everyday technology
Im Weltall|In space
Küstenformen|Coastal landforms
Büromaterial|Office supplies
Geduld|Patience
Zusammenhalt|Solidarity
Neugier|Curiosity
Lernen|Learning
Natur|Nature
Freundschaft|Friendship
Mut|Courage
Logik|Logic
Zeit|Time
Kreativitaet|Creativity
Wissen|Knowledge
Ausdauer|Perseverance
Entdecken|Discovery
Erholung|Rest
Zuversicht|Confidence
Raetsel|Puzzles
Kerze|Candle
Zielbild|Target layout
Figur ziehen|Move pawn
Mauer ↔|Horizontal wall
Mauer ↕|Vertical wall
Mauern|Walls
Du|You
noch nicht gespielt|not played yet
Sieger|Winner
Geteilter Sieg|Shared victory
Partie gewonnen.|You won the game.
Runde beendet|Round over
die Punkte wurden addiert.|the points have been added.
Du gewinnst den Stich.|You win the trick.
Die anderen erhalten je 26.|Everyone else receives 26 points.
Minotaurus zieht …|The Minotaur is moving …
Vom Minotaurus gefangen.|The Minotaur caught you.
Ausgang erreicht!|You reached the exit!
Beide Ziele erreicht!|Both goals reached!
Ziel erreicht|Goal reached
Dein Ausdruck:|Your expression:
Die Aussage|The statement
Beispiel einer gültigen Lösung|Example of a valid solution
andere Ausdrücke zählen ebenfalls.|other expressions count too.
Mögliche Wörter|Possible words
Holz anklicken, dann eine freie Segmentposition wählen.|Select a matchstick, then a free segment.
Mit den vier Zahlen und Rechenzeichen 24 erreichen.|Use the four numbers and arithmetic operations to make 24.
Quelle und Ziel anklicken|Select a source and destination
gleiche Farben zusammengießen.|pour matching colors together.
benachbarte Steine anklicken|select adjacent tiles
wähle Stein und Zielloch.|choose a peg and a destination hole.
stelle das Zielbild her.|match the target layout.
wähle Quelle und Ziel.|choose a source and destination.
Zwischenräume anklicken.|click between islands.
übrige Felder zählen als frei.|other cells count as empty.
Vier Zahlen|Four numbers
jede genau einmal|use each exactly once
Wähle den gefalteten Würfel|Choose the folded cube
gegen den Uhrzeigersinn|counterclockwise
im Uhrzeigersinn|clockwise
einen Schritt im Uhrzeigersinn|one step clockwise
einen Schritt gegen den Uhrzeigersinn|one step counterclockwise
bewegt nur sich selbst|moves only itself
↻ gleiche Richtung · ↺ Gegenrichtung|↻ same direction · ↺ opposite direction
Ausgang|Exit
Alle Lücken stehen am Ausgang.|Every gap is at the exit.
keine Wiederholung|no repeats
Keine falschen Eingaben gefunden.|No incorrect entries found.
1 Fehler gefunden.|Found one mistake.
Keine falschen Markierungen gefunden.|No incorrect marks found.
Dieses Wort hast du schon eingetragen.|You have already entered this word.
Prüfe die Anschlüsse rund um die markierte Kante.|Check the connections around the highlighted edge.
Kombiniere die gesetzten Kanten mit den erlaubten Fortsetzungen.|Compare the edges already drawn with the possible continuations.
Auf beiden liegen dieselben Symbole.|Both have the same symbols.
Die unterschiedlichen Referenzgewichte grenzen den Gewichtsunterschied der Symbolgruppen auf eine ganze Zahl ein.|The different reference weights narrow the difference between the groups to one integer.
Prüfe, welche Vorgänger und Nachfolger in Kreisen ohne Verbindung zum markierten Kreis stehen können.|Check which predecessor and successor can go in circles not connected to the highlighted one.
der Wabengruppe um das markierte Feld|the honeycomb group around the highlighted cell
der Perlenschnur durch das markierte Feld|the string of pearls through the highlighted cell
der Diagonale durch das markierte Feld|the diagonal through the highlighted cell
dem Durchmesser durch das markierte Feld|the diameter through the highlighted cell
dem blauen Fenster um das markierte Feld|the blue window around the highlighted cell
der Gruppe der unterschiedlichen Werte|the group of distinct values
Berücksichtige die eingetragenen Kreuze und gefüllten Felder.|Take the marked crosses and filled cells into account.
Dreimal dieselbe Zahl nebeneinander und eine falsche Anzahl von Nullen oder Einsen fallen weg.|Rule out three identical digits in a row and sequences with the wrong number of zeros or ones.
Prüfe, welche Nachbarfelder allein damit abgedeckt werden können.|Check which neighboring cells only those placements can cover.
Vergleiche das markierte Feld mit den zwei Feldern direkt darüber oder darunter.|Compare the highlighted cell with the two directly above or below it.
Die Pyramidenregel verbindet die drei Werte.|The pyramid rule links the three values.
Kombiniere seine offenen Zahlen mit den bereits feststehenden.|Combine the remaining digits with those already fixed.
Beginne die Kette am markierten Kreis.|Start the chain at the highlighted circle.
Vergleiche von dort zuerst die kürzeren Abstände zu noch freien Kreisen.|From there, compare the shorter distances to the empty circles first.
Verschiebe die markierte Karte auf den markierten Zielstapel.|Move the highlighted card onto the highlighted foundation.
Verwende das Zwischenergebnis zusammen mit den übrigen Zahlen.|Use the intermediate result with the remaining numbers.
Die markierten H lassen sich nur über das markierte freie Feld verbinden.|The highlighted hydrogen atoms can only connect through the highlighted blank cell.
Setze dort O.|Put O there.
Weiße Zahlen dürfen sich dort nicht wiederholen, schwarze Felder dürfen sich nicht berühren.|Unshaded numbers cannot repeat there and shaded cells cannot share edges.
Das markierte Zahlenfeld wird weiß gelassen.|Leave the highlighted number unshaded.
Das markierte Zahlenfeld wird gestrichen.|Cross out the highlighted number.
Vergleiche auf der markierten Platte die erlaubten Käsemuster mit den bereits feststehenden Feldern.|Compare the allowed cheese patterns on the highlighted plate with the cells already fixed.
Auf das markierte Feld gehört Käse.|Put cheese in the highlighted cell.
Das markierte Feld bleibt ohne Käse.|Leave the highlighted cell without cheese.
Vergleiche die Positionen in den beiden Gruppen.|Compare the positions in the two groups.
Der markierte Eintrag muss zur sichtbaren Zuordnung passen.|The highlighted entry must fit the visible assignment.
Auf das markierte Feld gehört eine Kiste.|Place a box in the highlighted cell.
Auf dem markierten Feld steht keine Kiste.|There is no box in the highlighted cell.
Auf das markierte Feld gehört ein Zelt.|Place a tent in the highlighted cell.
Auf dem markierten Feld steht kein Zelt.|There is no tent in the highlighted cell.
Im markierten Nest liegt ein Ei.|Place an egg in the highlighted nest.
Das markierte Nest bleibt leer.|Leave the highlighted nest empty.
Zähle die Felder der Wege von den Startzahlen zu den Platten.|Count the cells on the paths from the starting numbers to the plates.
Ein Weg darf nur an einer Platte enden und muss die Startzahl erfüllen.|A path must end on a plate and use the number of cells given by the starting clue.
Vergleiche die Sichtfelder überlappender Häuser.|Compare the areas that the two houses can see.
Ziehe die gemeinsam sichtbaren Laternen auf beiden Seiten ab.|Subtract the lanterns visible from both houses from each clue.
Das markierte Feld bleibt ohne Laterne.|Leave the highlighted cell without a lantern.
Auf das markierte Feld gehört eine Laterne.|Place a lantern in the highlighted cell.
Vergleiche, welche Zahlen die markierte Kante mit einem geraden Strahl erreichen können.|Check which numbers could reach the highlighted edge with a straight ray.
Jeder Strahl zählt zur Reichweite seiner Startzahl.|Each ray counts toward its starting number's reach.
Eine Belegung scheidet aus, sobald ein gemessener Ausgang abweicht.|Rule out any input that gives the wrong measured output.
Entferne das markierte freie Paar.|Remove the highlighted free pair.
Danach bleibt ein geprüfter Weg zum leeren Brett.|You can still clear the board after that move.
Ziehe die bereits feststehenden Minen ab.|Subtract the mines you already know about.
Das markierte Feld ist minenfrei.|The highlighted cell contains no mine.
Das markierte Feld enthält eine Mine.|The highlighted cell contains a mine.
Verfolge zunächst die Form des linken Symbols in einer vollständigen Zeile.|First track the left symbol's shape in a complete row.
Übertrage die Regel auf die Lücke.|Apply the rule to the gap.
Drehe das markierte Rohr gedanklich.|Turn the highlighted pipe in your mind.
Seine Enden dürfen weder am Rand auslaufen noch einem feststehenden Anschluss widersprechen.|Its ends cannot be open at the edge or conflict with a fixed connection.
Ziehe die dort bereits feststehenden Brücken ab.|Subtract the bridges already confirmed there.
Von dort aus lässt sich die Belegung vervollständigen.|The board can be completed from there.
Zähle die Kanten an der zugehörigen Vorgabe.|Count the edges around the corresponding clue.
Suche für die Straße durch das markierte Feld einen lückenlosen Zahlenbereich.|Find a consecutive set of digits for the street through the highlighted cell.
Die bereits festen Zahlen müssen hineinpassen.|The fixed numbers must be in that set.
Die Rückmeldung verrät, wie viele dieser vier Farben im Code vorkommen.|The feedback shows how many of those four colors are in the code.
Teste zuerst Rot, Blau, Grün und Gelb.|Try red, blue, green and yellow first.
Zähle in der markierten Matte, wie oft jede Zahl schon vorkommt.|Count how often each digit already appears in the highlighted mat.
Die vorgegebene Häufigkeit begrenzt die übrigen Felder.|The required counts restrict the remaining cells.
Diese Eingabe liefert für die noch möglichen Regeln unterschiedliche Ergebnisse.|This input gives different results for the rules that still fit.
Gleiche die möglichen Summanden mit den Randsummen am markierten Feld ab.|Compare the possible addends with the row and column sums at the highlighted cell.
Lies vom markierten Buchstaben aus in beide Richtungen.|Read both ways from the highlighted letter.
Welche ergibt einen Anfang zum Thema?|Which direction gives a beginning that fits the theme?
Beide können an dieser Ecke nicht sichtbar sein.|They cannot both be visible at that corner.
Beginne mit der markierten Karte.|Start with the highlighted card.
Vergleiche ihre vier Merkmale mit den übrigen Karten.|Compare its four features with the other cards.
Springe zum markierten Feld.|Jump to the highlighted cell.
Welche Fluchtfelder bleiben dem gegnerischen König?|What escape squares does the opposing king have?
Rechne nach einem möglichen Zug zuerst die stärkste gegnerische Antwort.|After a candidate move, calculate the opponent's strongest reply first.
Nur dieser erste Zug erzwingt Matt im zweiten eigenen Zug gegen jede legale Verteidigung.|This is the only first move that forces mate on your second move against every legal defense.
Der Zug setzt sofort matt.|The move gives immediate checkmate.
Der gegnerische König hat kein Fluchtfeld und keine legale Abwehr.|The opposing king has no escape square and no legal defense.
Der Gegner muss auf das Schach reagieren.|The opponent must respond to the check.
Die Ausgangsstellung wurde verändert.|The starting position has changed.
Setze diese Terme in die beiden gleichen Zeilensummen ein.|Use these expressions in the two equal row sums.
Nenne das gleiche Spaltenprodukt P.|Call the common column product P.
Vergleiche, welche noch offenen Zahlenfelder die Figur von dort aus erreicht.|Compare which remaining numbered squares the piece attacks from there.
Sonne|Sun
Mond|Moon
Wolke|Cloud
Blitz|Lightning bolt
Regenbogen|Rainbow
Tropfen|Droplet
Schneeflocke|Snowflake
Apfel|Apple
Banane|Banana
Kirsche|Cherry
Erdbeere|Strawberry
Karotte|Carrot
Pilz|Mushroom
Kaktus|Cactus
Tanne|Fir tree
Vogel|Bird
Maus|Mouse
Schmetterling|Butterfly
Schnecke|Snail
Biene|Bee
Haus|House
Zelt|Tent
Brücke|Bridge
Auto|Car
Fahrrad|Bicycle
Boot|Boat
Rakete|Rocket
Flugzeug|Airplane
Schlüssel|Key
Schloss|Lock
Schere|Scissors
Hammer|Hammer
Pinsel|Paintbrush
Stift|Pen
Buch|Book
Brille|Glasses
Uhr|Clock
Kamera|Camera
Lampe|Lamp
Tasse|Cup
Regenschirm|Umbrella
Würfel|Die
Anker|Anchor
Herz|Heart
Geschenk|Gift
Krone|Crown
Flagge|Flag
Glocke|Bell
Gitarre|Guitar
Knochen|Bone
Hufeisen|Horseshoe
Zahn|Tooth
Pokal|Trophy
Kopfhörer|Headphones
Burg|Castle
Blume|Flower
Drachen|Kite
Telefon|Telephone
Schwan|Swan
Kran|Crane
Teekanne|Teapot
Saxofon|Saxophone
Ente|Duck
Wasserhahn|Faucet
Vulkan|Volcano
Gießkanne|Watering can
Propellerflugzeug|Propeller plane
Segelboot|Sailboat
U-Boot|Submarine
Windrad|Windmill
Rucksack|Backpack
Eule|Owl
Tannenbaum|Fir tree
Sternschnuppe|Shooting star
Mütze|Beanie
Fotorahmen|Photo frame
Tamburin|Tambourine
Heißluftballon|Hot air balloon
Roboter|Robot
Krokodil|Crocodile
Motorrad|Motorcycle
Pinguin|Penguin
Sichelmond|Crescent moon
Laute|Lute
Pfeife|Pipe
Küchenschürze|Apron
Trompete|Trumpet
Teebeutel|Tea bag
Vogelscheuche|Scarecrow
Fernglas|Binoculars
Handwagen|Handcart
Kirschen|Cherries
Hantel|Dumbbell
Kamm|Comb
Melone|Melon
Schneemann|Snowman
Rettungsring|Life ring
Schachbrett|Chessboard
Lolli|Lollipop
Kopfkissen|Pillow
Wimpelkette|Bunting
Laternenmast|Lamp post
Rollschuh|Roller skate
Tukan|Toucan
Notenschlüssel|Clef
Eichhörnchen|Squirrel
Gitarrenkoffer|Guitar case
Straßenbahn|Tram
Leuchtrakete|Signal flare
Handbohrer|Hand drill
Hängematte|Hammock
Gabelstapler|Forklift
Regenstiefel|Rain boot
Schaufelbagger|Excavator
Bleistift|Pencil
Flasche|Bottle
Tischlampe|Table lamp
Gabel|Fork
Krawatte|Necktie
Stiefel|Boot
Vase|Vase
Sanduhr|Hourglass
Leuchtturm|Lighthouse
Tür|Door
Kochtopf|Cooking pot
Zahnbürste|Toothbrush
Schraubendreher|Screwdriver
Sektglas|Champagne flute
Spaten|Spade
Schachbauer|Chess pawn
Zahnpastatube|Toothpaste tube
Laterne|Lantern
Rollkoffer|Rolling suitcase
Stoppuhr|Stopwatch
Kaffeetasse|Coffee cup
Akkuschrauber|Cordless drill
Holzhammer|Mallet
Vorhängeschloss|Padlock
Feuerlöscher|Fire extinguisher
Mikrofon|Microphone
Kamera auf Stativ|Camera on a tripod
Fernbedienung|Remote control
Eis am Stiel|Ice pop
Bauer|Pawn
Schachmatt|Checkmate
Patt|Stalemate
Unzureichendes Material|Insufficient material
75-Züge-Regel|75-move rule
Fünffache Stellungswiederholung|Fivefold repetition
Stockfish analysiert diese Stellung …|Stockfish is analyzing this position …
Stockfish denkt …|Stockfish is thinking …
Stockfish hat keinen Zug oder keine Bewertung geliefert.|Stockfish returned no move or evaluation.
Remis beansprucht nach der 50-Züge-Regel oder durch Stellungswiederholung.|Draw claimed under the 50-move rule or by repetition.
Du gewinnst!|You win!
Remis.|Draw.
Die Engine passt.|The engine passes.
Du musst passen.|You have to pass.
Verwende nur die angezeigten Buchstaben.|Use only the given letters.
Verwende jeden Buchstaben im Wort höchstens einmal.|Use each letter at most once in the word.
Dafür gibt es keinen durchgehenden Weg im Gitter.|There is no continuous path for that word in the grid.
Die Buchstaben passen noch nicht in alle Bereiche.|The letters do not fit all the ranges yet.
Suche einen Wortanfang zum Thema und folge den Linien.|Look for the beginning of a word that fits the theme, then follow the lines.
Vergleiche zuerst zwei Bereiche, die sich überlappen.|Start by comparing two ranges that overlap.
Dieses Wort steht nicht im deutschen Spielwortschatz.|This word is not in the game's German dictionary.
Lies den ganzen Ring in einer Richtung, ohne einen Buchstaben zu überspringen.|Read the whole ring in one direction without skipping any letters.
Diese Lesart passt nicht zum Thema.|That reading does not match the theme.
Prüfe die markierte Kombination.|Check the highlighted pair.
Sie widerspricht den Hinweisen.|It conflicts with the clues.
Die bisherigen Angaben widersprechen sich.|Your entries conflict with one another.
Prüfe die markierten Zuordnungen.|Check the highlighted matches.
Alle Zuordnungen stimmen.|All matches are correct.
Jede Position wird innerhalb derselben Gruppe einmal vergeben.|Each position is assigned once within a group.
Verfolge zuerst, wie das kleine Symbol im rechten Bereich seine Position von Feld zu Feld ändert.|First track how the smaller symbol on the right changes position from cell to cell.
Vergleiche deine Messwerte mit allen vorgeschlagenen Regeln.|Compare your measurements with all the suggested rules.
Nur eine Regel liefert jedes Ergebnis.|Only one rule gives every result.
Deine Auswahl stimmt.|Your choice is correct.
Prüfe, wie die drei Flächen beim Falten an derselben Ecke zusammentreffen.|Check how the three faces meet at the same corner when folded.
`.trim().split("\n").map(row => row.split("|")));

const templates = `
{n} von {total} Feldern ausgefüllt.|{n} of {total} cells filled.
{n} von {total} Feldern verbunden.|{n} of {total} cells connected.
{n} von {total} Feldern im Rundweg.|{n} of {total} cells on the loop.
{n} von {total} Bildfeldern ausgemalt.|{n} of {total} picture cells filled.
{n} von {total} leeren Feldern von Strahlen erreicht.|Rays cover {n} of {total} blank cells.
{n} von {total} Minen platziert|{n} of {total} mines marked
{n} von {total} Ostereier platziert|{n} of {total} eggs placed
{n} von {total} Kisten platziert|{n} of {total} boxes placed
{n} von {total} Zelte platziert|{n} of {total} tents placed
{n} von {total} Parzellen gültig|{n} of {total} plots valid
{n} von {total} Teilen gelegt.|{n} of {total} pieces placed.
{n} von {total} Katzen gesetzt.|{n} of {total} cats placed.
{n} von {total} Zuordnungen gesetzt.|{n} of {total} matches entered.
{n} von {total} Molekülen verbunden.|{n} of {total} molecules connected.
{n} von {total} Kästchen ausgefüllt|{n} of {total} cells filled
{n} von {total} Eigenschaften einem Haus zugeordnet.|{n} of {total} attributes matched to a house.
{n} von {total} Karten auf den Zielstapeln.|{n} of {total} cards on the foundations.
{n} von {total} Wörtern gefunden.|{n} of {total} words found.
{n} von {total} Leben|{n} of {total} lives
{n} von {total} Karten gewählt|{n} of {total} cards selected
weiter an {name} ({direction}).|pass to {name} ({direction}).
{n} Züge|{n} moves
{n} Zug|{n} move
{n} Wegstücke gezeichnet|{n} paths drawn
{n} Drehungen|{n} rotations
{n} Steine verbleiben.|{n} tiles remaining.
Zurücklegen|Return to tray
Hier passt das Teil nicht hin.|The piece does not fit here.
Hier ist kein Platz zum Drehen oder Spiegeln.|There is no room to rotate or flip here.
Gelegte Teile: {n} / {total}|Placed pieces: {n} / {total}
Drehungen: {n}|Rotations: {n}
Wägung {n}|Weighing {n}
Gewicht {symbol}|Weight of {symbol}
Links {symbol}|Left {symbol}
Rechts {symbol}|Right {symbol}
Teil {n}|Tile {n}
Teil {n}, {shapes}|Tile {n}, {shapes}
Kreis {color}|{color} circle
Dreieck {color}|{color} triangle
Quadrat {color}|{color} square
Raute {color}|{color} diamond
{side} ist am Zug.|{side} to move.
Nächster Zug nach {dir}|Next move: {dir}
Ziehe nach {dir}.|Move {dir}.
4 Felder im Kreis|4 pads in a circle
Ziffernsumme: {n}|Digit sum: {n}
Verschiedene Ziffern: {n}|Distinct digits: {n}
Genau {n} Ziffern sind richtig; beide stehen an der {pos} Position.|Exactly {n} digits are correct, both in the {pos} positions.
Genau {n} Ziffern sind richtig; alle stehen an der {pos} Position.|Exactly {n} digits are correct, all in the {pos} positions.
Genau {n} Ziffern sind richtig: {match}, {other}.|Exactly {n} digits are correct. {match}, {other}.
{n} stehen an den richtigen Positionen|{n} are in the right positions
{n} an den falschen Positionen|{n} in the wrong positions
Aktueller Füllstand nach {n} Umfüllvorgängen. + ergänzt einen Schritt; Fertig prüft das Ziel.|Water levels after {n} pours. Use + to add a move and Done to check the target.
Ausspiel · {player} {card}|Lead · {player} {card}
Letzter Versuch: {exact} richtig platziert, {other} an anderer Stelle.|Last guess: {exact} in the right position and {other} elsewhere.
Züge: {moves}   ·   Benötigt: {target}|Moves: {moves}   ·   Target: {target}
aktuelle Sprungweite {n}. Blau gestrichelte Felder sind erreichbar.|current jump length {n}. Blue dashed outlines mark reachable cells.
Thema: {theme}|Theme: {theme}
Ergebnis: {result}|Result: {result}
{n} von {total} Wörtern gefunden|{n} of {total} words found
{n} von {total} Inselzahlen erfüllt|{n} of {total} island clues satisfied
{n} von {total} Figuren platziert.|{n} of {total} pieces placed.
{n} von {total} Hölzern versetzt.|{n} of {total} matchsticks moved.
{n} von {total} Versuchen abgegeben.|{n} of {total} guesses submitted.
{n} von {total} Sets gefunden.|{n} of {total} sets found.
{n} Karten gewählt|{n} cards selected
{n} Umfüllvorgänge|{n} pours
{n} Verschiebungen|{n} slides
{n} Fehler gefunden.|Found {n} mistakes.
Gefundene Sets: {n} / {total}|Sets found: {n} / {total}
Versetzte Hölzer: {n} / {total}|Matchsticks moved: {n} / {total}
Versuche: {n} / {total}|Guesses: {n} / {total}
Umfüllvorgänge: {n}|Pours: {n}
kürzester Weg: {n}|shortest path: {n}
Drehungen · {n}|Rotations · {n}
Schiebezüge: {n}|Slides: {n}
Sprünge: {n}|Jumps: {n}
Ziel erreichbar in {n} Sprüngen|target reachable in {n} jumps
Person {letter}|Person {letter}
Karte {n}|Card {n}
Würfel {n}|Cube {n}
Würfel {n}. Oben {top}, links {left}, rechts {right}|Cube {n}. Top {top}, left {left}, right {right}
Ziel: {n}|Target: {n}
Zug: {move}|Move: {move}
Lösung: {code}|Solution: {code}
Du {n}|You {n}
Spielzeit {time}|Play time {time}
Strafzeit {time}|Penalty time {time}
Bei Feld {n} beginnen und {dir} lesen.|Start at cell {n} and read {dir}.
nächster Schritt: Stein {n} in die Lücke schieben.|next step: slide tile {n} into the gap.
Nächster Sprung: {a} nach {b}|Next jump: {a} to {b}
über {square}|over {square}
Nächster Zug: Gefäß {a} nach Gefäß {b}|Next move: tube {a} to tube {b}
{n} Schichten|{n} layers
Vergleiche Waage {a} und {b}.|Compare scales {a} and {b}.
der Zeile {n}|row {n}
der Spalte {n}|column {n}
Zeile {n}|row {n}
Spalte {n}|column {n}
Stelle {n}|position {n}
stelle {n}|position {n}
der Gruppe mit {n} Feldern um das markierte Feld|the group of {n} cells around the highlighted cell
Ring {n} (von innen)|ring {n} from the center
In {unit} sind {values} schon vergeben.|In {unit}, {values} are already taken.
Vergleiche die erlaubten Werte in {unit}.|Compare the allowed values in {unit}.
Jeder Wert darf dort höchstens einmal vorkommen.|Each value can occur there only once.
Vergleiche in {where} alle Lagen der Blöcke {runs}.|Compare all placements of runs {runs} in {where}.
{where} hat keine Blockvorgabe und bleibt deshalb vollständig leer.|{where} has no runs and stays empty.
Für die markierte {n} bleiben {count} Lagen ({sizes}, Höhe × Breite).|Clue {n} has {count} possible placements ({sizes}, height × width).
Für die markierte {n} passt nur das umrandete Rechteck mit {rows} Zeilen und {cols} Spalten.|Only the outlined {rows} × {cols} rectangle fits clue {n}.
Ein noch offenes Wort mit {n} Buchstaben beginnt mit „{start}“.|One remaining {n}-letter word begins with “{start}”.
Zähle die Zelte in {where}.|Count the tents in {where}.
Von insgesamt {total} fehlen noch {rest}.|There are {rest} left out of {total}.
Prüfe den Rechenkäfig mit der Vorgabe {value}.|Check the arithmetic cage with the target {value}.
Prüfe {where}.|Check {where}.
Für {item} bleibt: {value}.|The remaining possibility for {item} is {value}.
Für {item} kommt infrage: {value}.|One remaining possibility for {item} is {value}.
Fasse {expression} und x zusammen.|Combine {expression} and x.
Beide x stehen für dieselbe Zahl.|Both instances of x stand for the same number.
Die benachbarte {n}er-Gruppe bei {where} ist vollständig.|The neighboring {n}-cell group at {where} is complete.
Streiche {n} als Kandidaten für das markierte Feld.|Eliminate {n} as a candidate for the highlighted cell.
Beginne mit {expression}.|Start with {expression}.
Vergleiche {a} und {b}.|Compare {a} and {b}.
Ein gemeinsamer Teiler teilt auch ihre Differenz.|A common divisor also divides their difference.
Teile {a} durch {b} mit Rest.|Divide {a} by {b} and keep the remainder.
Wiederhole die Division mit dem Divisor und dem Rest.|Repeat the division using the divisor and the remainder.
Ein Zahlenpaar kann zusätzliche gemeinsame Faktoren haben.|A pair of numbers can share extra common factors.
Bestimme seinen ggT und bilde dann den ggT dieses Ergebnisses mit der nächsten Zahl.|Find its GCD, then find the GCD of that result and the next number.
Beginne mit den Teilern der kleinsten Zahl {n} und prüfe sie an den übrigen Zahlen.|Start with the divisors of the smallest number, {n}, and check them against the other numbers.
Suche unter den übrigen Wörtern vier zum Thema „{theme}“.|Find four of the remaining words in the category “{theme}”.
Von dort sind es noch {n} Sprünge bis zum Ziel.|From there, you are {n} jumps from the goal.
Die Zahlen im Lauf bei {where} müssen verschieden sein.|The run at {where} must have distinct digits.
Suche dort Kombinationen für die Summe {n}.|Look for combinations in that run that add up to {n}.
Die {n} bei {where} zählt alle Kisten in ihrer Zeile und Spalte.|The clue {n} at {where} counts all boxes in its row and column.
Es fehlen dort noch {n}.|There are {n} still missing there.
Teste {guess} zusammen mit Ziffernsumme und Reihenfolge.|Use guess {guess} together with the digit sum and order.
Für {where} bleiben {digits}.|The candidates for {where} are {digits}.
Grenze sie mit {guess} weiter ein.|Use {guess} to narrow them down further.
Der schwarzer Punkt bedeutet Verhältnis 1:2.|A black dot means a ratio of 1:2.
Der weißer Punkt bedeutet Differenz 1.|A white dot means a difference of 1.
Vergleiche das markierte Feld mit {where}.|Compare the highlighted cell with {where}.
Die Vorgabe für {where} ist {n}.|The clue for {where} is {n}.
Nach Abzug der feststehenden Werte bleiben {n}.|After subtracting the fixed values, {n} remains.
Prüfe „{equation}“ und grenze damit den Wert für {field} ein.|Use “{equation}” to narrow down the value for {field}.
Prüfe, welche Regelfelder du als Nächstes erreichen kannst.|Check which rule tiles you can reach next.
Vergleiche die paarweisen Summen mit der Gesamtsumme.|Compare the pair sums with the total.
Prüfe die Folgerungen in Reihenfolge. Eine wahre Aussage kann trotzdem unbegründet sein.|Check the inferences in order. Even a true statement can be unsupported.
Verfolge den markierten Eingang {n} zu den blauen und gelben Messpunkten.|Follow the highlighted input {n} to the blue and yellow readings.
Gehe die Aussagen von {name} der Reihe nach durch.|Work through {name}'s statements in order.
Prüfe das Zahlenfeld bei {where} mit der {n}.|Check the clue of {n} at {where}.
Es fehlen noch {n}.|There are {n} still missing.
Die Lücke liegt in {where}.|The gap is at {where}.
Fülle als Nächstes von {a} nach {b} um.|Next, pour from {a} into {b}.
Danach bleiben noch {n} Schritte.|There are {n} steps left after that.
Drehe oder spiegle Teil {name}, bis es in die markierte Fläche passt.|Rotate or flip piece {name} until it fits the highlighted area.
Richte die Anschlüsse nach {a} und {b} aus.|Point the connectors {a} and {b}.
Richte die Anschlüsse nach {a} aus.|Point the connectors {a}.
Eine angrenzende Insel verlangt {n} Brücken.|A neighboring island needs {n} bridges.
Prüfe die Nachbarschaftsregel für das markierte Feld und {where} mit dem Wert {n}.|Check the adjacency rule between the highlighted cell and {where}, which holds {n}.
Prüfe die eingezeichnete Beziehung am markierten Feld und {where} mit dem Wert {n}.|Check the marked relationship between the highlighted cell and {where}, which holds {n}.
Schiebe den markierten Stein {n} in die Lücke.|Slide the highlighted tile {n} into the gap.
Für {piece} bleiben {n} markierte Felder.|The highlighted {n} squares are candidates for the {piece}.
Untersuche die Schachs und Mattdrohungen der Figur auf {square}.|Look for checks and mating threats from the piece on {square}.
Untersuche die Figur auf {square}.|Consider the piece on {square}.
Springe mit dem markierten Stein von {a} in das freie Loch {b}.|Jump the highlighted peg from {a} into the hole at {b}.
In {column} ist {number} vorgegeben.|{column} contains the given value {number}.
Schreibe {term} für das markierte Feld und analog für die übrigen Spalten.|Write {term} for the highlighted cell and do the same for the other columns.
Drehe den markierten Block nach {side}.|Turn the highlighted block to the {side}.
Teste A = {a} und B = {b}.|Test A = {a} and B = {b}.
Gieße die obere Farbschicht von Gefäß {a} nach Gefäß {b}.|Pour the top layer from tube {a} into tube {b}.
Aus „{eq}“ kommen für {field} die Werte {values} infrage.|“{eq}” allows {values} for {field}.
Aus „{eq}“ bleiben {values}.|“{eq}” leaves {values}.
Beide Gleichungen erlauben nur {n}.|Both equations allow only {n}.
Im Netz liegen {a} und {b} nach dem Falten gegenüber.|The folded net places {a} opposite {b}.
Setze die Zahl vor der Division aus {terms} zusammen.|Use {terms} to reconstruct the number before division.
und dem Rest {n}|and the remainder {n}
Du spielst {card} aus.|You lead with {card}.
Du spielst {card}.|You play {card}.
{person} spielt {card} aus.|{person} leads with {card}.
{person} spielt {card}.|{person} plays {card}.
Der Stich geht an {person}.|{person} wins the trick.
{person} holt alle 26 Punkte.|{person} takes all 26 points.
Lösungsweg · {n} von {total} Drehungen|Solution · {n} of {total} rotations
Lösungsweg · {n} von {total} Drehungen · als Nächstes {next}|Solution · {n} of {total} rotations · next {next}
{n} Drehungen · {a} von {b} Lücken am Ausgang · kürzester Weg {m}|{n} turns · {a} of {b} gaps at the exit · shortest solution {m}
{n} Drehung · {a} von {b} Lücken am Ausgang · kürzester Weg {m}|{n} turn · {a} of {b} gaps at the exit · shortest solution {m}
nimmt mit: {links}|carries along: {links}
{n} Schritte im Uhrzeigersinn|{n} steps clockwise
{n} Schritte gegen den Uhrzeigersinn|{n} steps counterclockwise
Ring {ring} im Uhrzeigersinn drehen|Turn ring {ring} clockwise
Ring {ring} gegen den Uhrzeigersinn drehen|Turn ring {ring} counterclockwise
Ring {ring} wird nur von seinen eigenen Tasten bewegt. Wie weit steht seine Lücke vom Ausgang entfernt?|Only ring {ring}’s own buttons move it. How far is its gap from the exit?
Die Ringe innerhalb von Ring {ring} stehen schon richtig. Welche Tasten bewegen diesen Ring jetzt noch?|The rings inside ring {ring} are already aligned. Which buttons still move this ring?
Ring {ring} muss noch gedreht werden. Die Reihenfolge der Drehungen ist egal – entscheidend ist, wie oft jede Taste insgesamt gedreht wird.|Ring {ring} still needs turning. The order of the turns does not matter – what counts is how often each button is turned in total.
Ring {ring} wird nur von seinen eigenen Tasten bewegt. Drehe ihn {move}.|Only ring {ring}’s own buttons move it. Turn it {move}.
Die inneren Ringe sind ausgerichtet, also soll keine ihrer Tasten mehr gedreht werden. Dann bleibt nur Ring {ring} selbst: Drehe ihn {move}.|The inner rings are aligned, so none of their buttons should be turned any more. That leaves ring {ring} itself: turn it {move}.
Jede Lücke muss um ihren Abstand zurück, und jede Taste zählt bei allen Ringen mit, die sie bewegt. Daraus folgt eindeutig: Ring {ring} braucht insgesamt noch {move}.|Each gap must travel back by its distance, and each button counts for every ring it moves. This determines uniquely that ring {ring} still needs {move} in total.
Das Wort braucht zwischen {min} und {max} Buchstaben.|The word must have between {min} and {max} letters.
Das Wort braucht genau {n} Buchstaben.|The word must have exactly {n} letters.
{letter} muss im Wort vorkommen.|The word must include {letter}.
Matt in {n} für die Seite am Zug|Mate in {n} for the side to move
Matt in {n} gegen die Seite am Zug|Mated in {n} against the side to move
{color} steht im Schach.|{color} is in check.
{color} am Zug|{color} to move
{color} gewinnt.|{color} wins.
{color} gibt auf.|{color} resigns.
{color} gewinnt durch {cause}.|{color} wins by {cause}.
Remis durch {cause}.|Draw by {cause}.
Bewertung aus Sicht von {color}.|Evaluation from {color}'s perspective.
Halte beim Falten {top} nach oben und {left} nach links.|While folding, keep {top} on top and {left} on the left.
Verfolge, ob {right} dann wirklich rechts zu sehen ist.|Check whether {right} would then be visible on the right.
`.trim().split("\n");

function escapeRegex(text) {
    return text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

const patterns = templates.map((row) => {
    const [de, en] = row.split("|");
    const names = [];
    const source = de.split(/\{(\w+)\}/).map((part, index) => {
        if (index % 2 === 0) return escapeRegex(part);
        names.push(part);
        return "((?:(?![.!?]\\s+\\p{Lu})[^\\n])+?)";
    }).join("");
    return [new RegExp(`^${source}$`, "su"), names, en];
});

// Try longer templates first, e.g. a tile's detailed accessible label before
// the shorter label containing its number alone.
patterns.sort((a, b) => b[0].source.length - a[0].source.length);

export function translateMessage(text, translate) {
    const direct = phrases.get(text) || groupTheme(text);
    if (direct) return direct;
    if (text === "richtigen") return "right";
    if (text === "falschen") return "wrong";
    if (text.includes(", ") && /^(?:Kreis|Dreieck|Quadrat|Raute) /.test(text)) {
        return text.split(", ").map(translate).join(", ");
    }
    for (const [pattern, names, en] of patterns) {
        const match = pattern.exec(text);
        if (!match) continue;
        return en.replace(/\{(\w+)\}/g, (_, field) => translate(match[names.indexOf(field)+1]));
    }
    return null;
}
