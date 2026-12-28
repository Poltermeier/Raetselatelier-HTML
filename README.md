# Simon’s Rätselatelier

Webport des Rätselkalender-Generators mit **138 spielbaren Rätsel- und Spieltypen**. Das Atelier läuft auf Desktop, Tablet und Smartphone auf Deutsch und Englisch. [Online spielen](https://poltermeier.github.io/Raetselatelier-HTML/) · [Ursprungsprojekt](https://github.com/Poltermeier/Raetselkalender-Generator)

## Funktionen

- Suche mit gängigen Zweitnamen und Toleranz für Tippfehler, acht Kategorien nach Spieltätigkeit, einem Filter für längere Denkspiele, Spielzeitfilter und Vorschaubilder. Gelöste Typen tragen einen Haken. **Noch nie gespielt** blendet bekannte Typen aus. Das Zufallsrätsel berücksichtigt die aktuellen Filter. 
- **Für dich empfohlen** zeigt zehn Rätseltypen. Beim ersten Besuch fragen fünf kleine Szenen, was für ein Rätseltyp du bist, etwa wie du mit einer verschlossenen Truhe umgehst. Daraus entstehen ein Rätselprofil und die Vorschläge. Mindestens zwei davon sind bewusst „Mal was anderes“. Mit der Zeit fließt ein, was du spielst. Alle Fragen sind freiwillig, die Antworten bleiben im Browser und lassen sich jederzeit ändern. Der Katalog bleibt vollständig.
- Das **Rätsel des Tages** ist für alle gleich. Ein Kalender zeigt die gelösten Tage. **Mehr → Rätsel teilen** erzeugt einen Link, der genau dieses Rätsel öffnet.
- Unter **Weiterspielen** liegen bis zu zehn Spielstände, je Rätseltyp einer. Die Startseite zeigt außerdem Favoriten und Katalogeinträge in alphabetischer Reihenfolge. Favoriten, Spielstatistik und unterstützte Spielstände bleiben lokal im Browser gespeichert. Laufende Botpartien, zeitbasierte Spiele, die beiden längeren Labyrinthe und FreeCell lassen sich im selben Tab fortsetzen.
- Am Spielfeld stehen je nach Rätsel Notizen, Rückgängig, Wiederholen und zweistufige Tipps zur Verfügung. Bei Logikrätseln wie Sudoku oder Slitherlink merkt sich **Mehr → Annahme testen** einen Zwischenstand, zu dem du zurückkehren kannst. Zahlenraster haben Zifferntasten mit den noch fehlenden Ziffern. Linien und Brücken lassen sich auch mit Pfeiltasten und Leertaste zeichnen. **Titel und Regeln** lassen sich für mehr Spielfeldfläche aus- und wieder einblenden. Das Atelier merkt sich die Wahl je Rätseltyp. Auf kleinen Bildschirmen lässt sich die Werkzeugleiste unter **Mehr** fixieren. Die Anzeige falscher Eingaben ist für geeignete eindeutige Rätsel verfügbar. Auf breiten Spielfeldern weist ein Hinweis auf seitlich verbleibende Felder hin, sobald der sichtbare Bereich bearbeitet ist.
- Der **Notizblock** in der Browser-Werkzeugleiste bietet Text und Freihandzeichnungen und lässt sich auf breiten Bildschirmen rechts neben dem Spielfeld anheften. Er hält die Notizen vorübergehend im Tab und leert sich beim Abschluss oder beim Start eines neuen Rätsels.
- Jedes Tutorial enthält eine Übung. Fülle Lücken, führe Züge aus oder löse ein Mini-Rätsel. Die Erklärung am Ende zeigt, warum die Lösung funktioniert. Du kannst das Tutorial überspringen und im Hilfemenü erneut öffnen. Dein Spielstand bleibt dabei erhalten.
- Unter **Mehr → Rätseldaten** stehen die technischen Informationen. Ein mathematischer Eindeutigkeitsnachweis und ein vollständiger didaktischer Lösungsweg werden getrennt ausgewiesen, soweit die jeweilige Prüfung vorliegt. Ein Seed ermöglicht die Wiederholung unterstützter Aufgaben. JSON-Export, Lösungsansicht und Schwierigkeitswahl sind je nach Rätsel verfügbar.
- Die Statistik erfasst gelöste Rätsel, gespielte Typen, Spielzeit und Lösungen ohne Hilfe.

## Alle Rätsel und Spiele

### Logik

- **Abknicker** · Zeichne eine einzige Schleife durch alle Feldmitten. Volle und leere Kreise bestimmen, wo sie abknickt.
- **Aquarium** · Fülle Becken so mit Wasser, dass die Randzahlen für jede Zeile und Spalte stimmen.
- **Battleships** · Finde die versteckten Schiffe. Die Randzahlen zählen die Schiffsfelder je Zeile und Spalte.
- **Beziehungskiste** · Trage 1 bis 9 in die Kreise ein. Verbundene Zahlen unterscheiden sich um mindestens 2.
- **Binärsystem** · Fülle das Raster per Klick mit Nullen und Einsen, ohne dass drei gleiche direkt aufeinanderfolgen.
- **Breite Plus Höhe** · Unterteile das Raster in Rechtecke. Jede Zahl gibt die Summe aus Breite und Höhe an.
- **Camping** · Stelle neben jeden Baum ein Zelt. Zelte dürfen sich nicht berühren.
- **Country Road** · Zeichne eine einzige Schleife, die jede Region genau einmal besucht.
- **Crossie** · Setze 1 bis 5 je einmal in jede Zeile, Spalte und in das graue Kreuz in der Mitte.
- **Der unzuverlässige Solver** · Finde den ersten unbegründeten Schluss unter sechs oder acht auswählbaren Aussagen und baue auf Schwer ein Gegenbeispiel.
- **Einsteinrätsel** · Ordne die Merkmale mit den Hinweisen eindeutig zu.
- **Ermittlungsakte** · Stufe Personen anhand freigeschalteter Hinweise als schuldig oder unschuldig ein. Du kannst Personenfelder mit vier Farben markieren.
- **Farbenkarte** · Färbe eine Karte mit möglichst wenigen Farben, ohne dass Nachbarn dieselbe Farbe haben.
- **Fillomino** · Fülle jede Zelle mit der Größe ihres zusammenhängenden Gebiets.
- **Gleisbau** · Verlege ein durchgehendes Gleis von der Einfahrt zur Ausfahrt. Die Randzahlen zählen die Gleisfelder.
- **Handwerklich begabt** · Finde anhand räumlicher Hinweise die richtige Figur im Berufsraster.
- **Harakiri** · Trage in jeden Ring und auf jeden Durchmesser die Zahlen 1 bis 8 genau einmal ein.
- **Hidato** · Ergänze eine durchgehende Zahlenkette. Aufeinanderfolgende Zahlen berühren sich, auch diagonal.
- **Hitori** · Schwärze doppelte Zahlen in Zeilen und Spalten. Die weißen Felder bleiben verbunden.
- **Hochhäuser** · Setze in jede Zeile und Spalte jede Höhe einmal. Die Randzahlen nennen, wie viele Häuser von dort zu sehen sind.
- **Jump Puzzle** · Erreiche das Ziel mit den erlaubten Sprüngen und suche einen möglichst kurzen Weg.
- **Käsekästchen** · Fülle das Raster mit X und O, ohne dass vier gleiche in einer Linie stehen.
- **Katzensuche** · Setze in jede Zeile, jede Spalte und jeden farbigen Bereich genau eine Katze. Katzen berühren sich nicht.
- **Kistenguck** · Platziere Kisten auf freien Feldern. Jede Zahl zählt die Kisten in ihrer Zeile und Spalte.
- **Kombinationsschloss** · Finde den Code aus den Hinweisen zu passenden Ziffern und ihren Positionen.
- **Kontakt** · Verbinde jede Zahl mit einem blauen Teller. Die Zahl gibt die Länge des Wegs an.
- **Labyrinth** · Finde einen Weg durch verzweigte Gänge und offene Räume. Zeichne ihn oder tippe ihn Feld für Feld an.
- **Laserlabor** · Stelle eine feste Zahl Spiegel so auf, dass jeder Laserstrahl beim gleichen Buchstaben ankommt.
- **Lauter Einser und Zweier** · Wähle 5×5 oder 6×6 und fülle das Raster passend zu den Zeilen-, Spalten- und Diagonalsummen.
- **Leo Laternenmann** · Setze Laternen in die Straßen. Jede Hausnummer zählt die Laternen, die vom Haus aus zu sehen sind.
- **Lichtstrahl** · Zeichne von den Zahlen aus Strahlen, bis jedes leere Feld auf genau einem Strahl liegt.
- **Logikschaltungen** · Setze die Eingänge so, dass die Logikgatter die geforderten Ausgänge liefern.
- **Lügnerdorf** · Finde anhand der Aussagen heraus, wer die Wahrheit sagt, wer lügt und wer abwechselt.
- **Magisches Quadrat** · Platziere 1 bis 25 so, dass jede Zeile, Spalte und beide Hauptdiagonalen 65 ergeben.
- **Mein guter Nachbar** · Setze 1 bis 6 in jede Zeile und Spalte. Neben einer geraden Zahl steht immer eine ungerade.
- **Minesweeper** · Finde alle Minen. Jede Zahl zählt die Minen auf den Feldern ringsum.
- **Musterwiedererkennung** · Finde alle gedrehten Vorkommen einer farbigen Vorlage im Raster.
- **Netzwerktopologie** · Schalte Verbindungen um, bis Nachbarzahlen und kürzeste Wege im Netz stimmen.
- **Nonogramm - Motiv** · Male eines von 72 Motiven im 15 × 15-Gitter anhand der Blocklängen aus. Auf Schwer sind die Motive asymmetrisch. Fertige Linien werden automatisch ausgekreuzt.
- **Numberlink** · Verbinde gleiche Zahlen durch Pfade, die sich nicht kreuzen und das ganze Raster füllen.
- **Pfeil-Labyrinth** · Finde den kürzesten Weg zur Flagge. Der Pfeil auf deinem Feld bestimmt die nächste Richtung.
- **Pipes** · Drehe Rohre, bis alle zu einem Netz ohne offene Enden verbunden sind.
- **Pontifex Hashikake** · Verbinde jede Insel mit so vielen Brücken, wie ihre Zahl angibt.
- **Rechenchaos** · Werte Rechenzeichen anhand der Legende aus und trage die Ergebnisse ein.
- **Regelmutation** · Plane deinen Weg durch ein verzweigtes Feld. Diagonalzüge und Wandsprünge bleiben aktiv, Wände und Wege lassen sich wiederholt vertauschen.
- **Rekonstruktion** · Wähle die drehbaren Teile, die eine Silhouette lückenlos füllen.
- **Ripple Effect** · Fülle jede Region der Größe n mit 1 bis n. Zwischen gleichen Zahlen einer Linie muss genug Abstand liegen.
- **Schach-Labyrinth** · Finde den kürzesten Weg zur Flagge. Du ziehst wie die Figur auf deinem Feld und landest auf einer der anderen Farbe.
- **Schachaufstellung** · Setze die geforderten Figuren so auf leere Felder, dass keine eine andere angreift.
- **Schaltmatrix** · Schalte alle Lampen aus. Schalter kippen direkte Nachbarn, diagonale Nachbarn oder eine ganze Zeile.
- **Schatzkisten-Logik** · Prüfe die Aussagen der Kisten und bestimme ihren Inhalt anhand der Vorgaben über wahre und falsche Aussagen.
- **Sets** · Finde drei Karten, bei denen jedes Merkmal entweder überall gleich oder überall verschieden ist.
- **Shikaku** · Zerlege das Raster in Rechtecke. Jedes enthält genau eine Zahl, die seine Fläche angibt.
- **Slitherlink** · Zeichne eine geschlossene Schleife. Jede Zahl zählt die Kanten der Schleife um ihr Feld.
- **Solitär** · Springe über Steine und nimm sie vom Brett, bis das gezeigte Zielbild übrig bleibt.
- **Spiral Galaxien** · Teile das Raster in Gebiete, die bei einer halben Drehung um ihren Mittelpunkt gleich bleiben.
- **Straßen** · Fülle jede weiße Straße mit einer lückenlosen Zahlenfolge in beliebiger Reihenfolge, ohne Wiederholung in Zeilen und Spalten.
- **Stromnetz** · Verteile Strom entlang der Pfeile, sodass jeder Verbraucher genau seinen Bedarf bekommt.
- **Suguru** · Fülle jedes Gebiet mit n Feldern mit 1 bis n. Gleiche Ziffern berühren sich auch diagonal nicht.
- **Superhirn** · Knacke den geheimen Farbcode mithilfe der Rückmeldung zu jedem Versuch.
- **Tatami** · Setze in jede Matte die Zahlen 1 bis 3. Gleiche Zahlen berühren sich nicht an einer Kante.
- **Teilbarkeit** · Bilde rund um das schwarze Mittelfeld vier zusammenhängende Gebiete mit je sechs verschiedenen Symbolen.
- **Water Sort** · Gieße farbige Schichten um, bis jedes Gefäß nur noch eine Farbe enthält.
- **Zahlen Nonogramm** · Male anhand der Randzahlen ein Bild aus, das drei Ziffern zeigt.
- **Zeitliniendetektiv** · Finde anhand der Hinweise heraus, wer wann an welchem Ort war.

### Mathematik

- **Denk Denk** · Verwende jede Zahl pro Zeile und Spalte genau einmal und erfülle das Rechenziel jedes Käfigs.
- **Denk Denk Pyramide** · Fülle eine Zahlenpyramide. Jeder Stein ist die Summe oder Differenz der beiden darunter.
- **Die Balkenwaage** · Bestimme das Gewicht jedes Symbols aus der Neigung der Waagen und den beschrifteten Referenzgewichten.
- **Die unbekannte Maschine** · Teste eigene Eingaben und finde heraus, nach welcher Regel die Maschine rechnet.
- **Distanz** · Nummeriere die Punkte so, dass die Strecke zum nächsten Punkt jedes Mal länger wird.
- **Entscheidungslogik** · Vergleiche Wahrscheinlichkeiten und Strategien in 51 Szenarien. Im Setup kannst du nach Schwierigkeitsgrad ein Szenario auswählen. Bei ausgewählten Aufgaben kannst du nach der Antwort ein Experiment simulieren.
- **Fehlende Zahl** · Trage dieselbe Zahl an allen markierten Stellen ein, sodass beide Seiten der Gleichung gleich sind.
- **Friedman Zahlen** · Bilde die Zielzahl aus ihren eigenen Ziffern in derselben Reihenfolge und mit mindestens einer Rechenoperation.
- **Gemeinsamer Teiler** · Finde einen ganzzahligen Teiler größer als 1, der alle sechs vorgegebenen Zahlen ohne Rest teilt.
- **Logic Equations** · Ordne den Symbolen Zahlen zu, sodass alle Gleichungen stimmen.
- **Optimal umgefüllt** · Gieße Wasser zwischen drei Gefäßen um und erreiche die Zielmengen mit möglichst wenigen Zügen.
- **Rechenfreude** · Bestimme die Werte verschiedener Symbole aus vier Gleichungen und setze sie in die Schlussformel ein.
- **Streichholzrätsel** · Verlege die angegebene Anzahl Streichhölzer, bis die dargestellte Gleichung stimmt.
- **Summe Produkt** · Setze verschiedene Zahlen ein, sodass jede Zeile dieselbe Summe und jede Spalte dasselbe Produkt hat.
- **Vier Zahlen – ein Ziel** · Kombiniere die vier vorgegebenen Zahlen zu einem Ausdruck mit dem Zielwert und benutze jede Zahl genau einmal.
- **Von 1 bis 9** · Verteile die Zahlen 1 bis 9 so im Feld, dass die Summen der Zeilen und Spalten stimmen.
- **Widerspruchsmechanik** · Repariere widersprüchliche Gleichungen mit möglichst wenigen Änderungen und erhalte genau eine Belegung.
- **Windrose** · Bestimme die Zahlen der acht Himmelsrichtungen aus Gleichungen mit der Zahl in der Mitte.
- **Zahl gesucht** · Übersetze die Aussage in eine Gleichung und mache die Rechenschritte in umgekehrter Reihenfolge rückgängig.
- **Zahlenfolge** · Ergänze eine fehlende Zahl oder finde die Zahl, die der Reihenregel widerspricht.
- **Zahlenlabyrinth** · Finde einen Weg von oben nach unten, der einer Folge von Teilern folgt.
- **Zehnergitter** · Verwende 0–9 je einmal pro Zeile und erfülle die Spaltensummen.

### Wörter

- **Gruppen** · Ordne 16 deutsche Wörter vier Gruppen mit je einem gemeinsamen Thema zu.
- **Kryptogramm** · Entschlüssele einen deutschen Text, in dem jedes Zeichen für einen festen Buchstaben steht.
- **Schlängelwort** · Finde ein langes deutsches Wort entlang der gezeichneten Verbindungen und nutze jedes Feld genau einmal.
- **Spelling Bee** · Bilde deutsche Wörter mit mindestens vier Buchstaben und dem Pflichtbuchstaben in der Mitte.
- **Suchsel** · Verbinde Buchstaben waagerecht und senkrecht zu Wörtern aus einer Kategorie. Die übrigen Buchstaben ergeben in Leserichtung das Lösungswort.
- **Wordle** · Errate ein deutsches Wort anhand der farbigen Rückmeldung zu jedem Versuch.
- **Wörter im Wort** · Finde das ganze Wort anhand umgestellter Buchstaben in überlappenden Bereichen. Trage mögliche Buchstaben direkt als Feldnotizen ein.
- **Wortgeflecht** · Vertausche Buchstaben, bis sechs gekreuzte Wörter stimmen.
- **Wortleiter** · Verwandle ein deutsches Wort schrittweise in ein anderes. Jeder Weg ohne Wiederholungen zählt.
- **Wortring** · Finde das deutsche Wort zum Thema, das im Kreis geschrieben ist. Anfang und Leserichtung sind offen.

### Sudoku

- **Bienensudoku** · Setze 1 bis 6 in jede Wabe. Zahlen beiderseits einer Wabenkante ergeben zusammen 7.
- **Fensterkreuz Sudoku X** · Löse ein Sudoku, bei dem auch die markierten Fenster und die beiden Diagonalen jede Ziffer genau einmal enthalten.
- **Formen Sudoku** · Löse ein Sudoku mit unregelmäßig geformten Gebieten statt 3×3-Blöcken.
- **Kakuro Sudoku** · Löse ein Sudoku, bei dem Pfeile die Summen der angrenzenden Zahlengruppen angeben.
- **Killer-Sudoku** · Löse ein Sudoku, bei dem umrandete Käfige eine vorgegebene Summe ergeben.
- **Klassisches Sudoku** · Jede Zeile, Spalte und jeder 3×3-Block enthält 1–9 genau einmal. Spielbar von Leicht bis Experte.
- **Kropki Sudoku** · Löse ein Sudoku, bei dem Punkte zwischen den Feldern zeigen, ob sich zwei Zahlen um 1 unterscheiden oder eine doppelt so groß ist.
- **Mini-Sudoku** · Fülle ein einzelnes 3×3-Feld mit 1 bis 9 anhand der Summen an den Schnittpunkten.
- **Osternest Sudoku** · Lege in jede Zeile, jede Spalte und jedes umrandete Gebiet zwei Eier. Hinweiszahlen zählen die Eier ringsum.
- **Perlenschnursudoku** · Löse ein Sudoku mit Perlenschnüren statt Blöcken. Auch die langen Diagonalen enthalten jede Ziffer genau einmal.
- **Rinjin-Sudoku** · Setze 1 bis 8 in jede Zeile und Spalte. Jedes umrandete Gebiet enthält eine lückenlose Zahlenfolge.
- **Tür an Tür – Sudoku X** · Löse ein Sudoku mit Diagonalen. Gestrichelte Grenzen zeigen alle Nachbarn, die sich um 1 unterscheiden.

### Strategie und Karten

- **FreeCell** · Lege Karten nach Farbe auf die Ablagen, vom Ass aufwärts.
- **Klondike-Solitär** · Lege alle Karten nach Farbe vom Ass bis zum König ab. Auf Mittel deckst du eine Karte auf, auf Schwer drei.
- **Programm ohne Programmierer** · Ein Programm steuert zwei Roboter zum Stern. Auf Schwer liefern vier Roboter je ein Paket aus.
- **Schach - Best move** · Finde den besten Zug in einer vorgegebenen Stellung.

### Muster und Formen

- **Mustervervollständigung** · Erkenne die Regeln eines Musters und wähle die Kachel, die es fortsetzt.
- **Pentomino Puzzle** · Bedecke das Raster lückenlos mit Teilen aus vier bis sechs Zellen.
- **Rotate Rings** · Drehe bunte Ringe, bis ihre Lücken in den Mulden liegen, und löse sie nach und nach vom Brett.
- **Row Shift** · Schiebe Zahlensteine in die Lücke, bis die gezeigte Anordnung entsteht.
- **Twiddle** · Drehe quadratische Felderblöcke, um die Zahlen zeilenweise von links oben zu sortieren.
- **Würfelnetz** · Falte ein Netz in Gedanken und finde den passenden Würfel.

### Merken

- **Affentest** · Merke dir verdeckte Zahlen und tippe sie der Reihe nach an.
- **Farbfolge** · Wiederhole eine Folge mit 20 Signalen, um zu gewinnen. Danach kannst du weiterspielen.
- **Farbfolge Extrem** · Gewinne mit 20 Signalen auf dem 3 × 3 Feld und spiele auf Wunsch weiter.
- **Memory** · Alle Karten sind kurz zu sehen, danach findest du die Paare.
- **Was fehlt?** · Erkenne, welche Symbole beim zweiten Mal nicht mehr dabei sind.

### Längere Denkspiele

- **Abalone** · Schiebe mit deinen Kugelreihen sechs Kugeln der Engine vom Brett.
- **Das Zeitparadoxon** · Koordiniere mehrere Zeitschleifen, um Türen zu öffnen und mit dem Schlüssel zu entkommen.
- **Game of the Amazons** · Ziehe eine Amazone wie eine Schachdame und blockiere anschließend ein erreichbares Feld mit einem Pfeil.
- **Hearts** · Spiele das Kartenspiel gegen drei Gegner und sammle möglichst wenige Strafpunkte.
- **Hex** · Verbinde die beiden blauen Kanten mit einer durchgehenden Kette eigener Steine auf angrenzenden Sechsecken.
- **Mahjong** · Räume das Feld, indem du passende freie Steinpaare entfernst.
- **Minotaurus-Labyrinth** · Erreiche den Ausgang, bevor dich der Minotaurus fängt. Er macht nach jedem deiner Züge bis zu zwei Schritte.
- **Quoridor** · Erreiche vor der Engine die andere Brettkante und bremse sie mit Mauern.
- **Reversi** · Schließe gegnerische Steine ein und drehe sie um. Am Ende gewinnt die größere Zahl eigener Steine.
- **Schach** · Spiele eine Partie gegen Stockfish mit wählbarer Farbe und Spielstärke.
- **Spiegellabyrinth** · Steuere zwei Figuren, die sich spiegelverkehrt bewegen, gleichzeitig ins Ziel.
- **Symbolduell** · Tippe das einzige Symbol an, das auf beiden Karten vorkommt.
- **Vier gewinnt** · Bringe vor der Engine vier eigene Steine in eine Linie.
- **Vier gewinnt - entfernen** · Spiele Vier gewinnt mit einer Zusatzregel. Du darfst auch deinen eigenen untersten Stein einer Spalte entfernen.

## Lokal starten

Python 3 genügt. Starte im Projektordner den lokalen Webserver und öffne das Atelier unter <http://127.0.0.1:8750/>.

```sh
python start_local.py
```

Der lokale Server stellt die mitgelieferten Laufzeiten und Daten bereit. Das Atelier funktioniert damit auch offline.

## Aufbau und Entwicklung

[Architektur](ARCHITECTURE.md) · [Arbeitsanleitung für neue Chats](AGENTS.md) · [Entscheidungen](DECISIONS.md) · [Roadmap](ROADMAP.md) · [Übergabe für neue Chats](Handover.md)

- `raetselkalender/` enthält Generatoren, Regeln, Solver und die gemeinsame Spiellogik für Tk und Browser.
- `browser/` enthält Katalog, Tutorials und den HTML- sowie Canvas-Adapter. Pyodide führt die Python-Engine in einem Web Worker aus. Stockfish WebAssembly übernimmt die Schachprüfung im Browser.
- `tools/` baut das Browserarchiv, den Katalog und die Vorschauen. `tests/` enthält die automatisierten Python-Tests.
- `third_party/` dokumentiert Laufzeiten, Datenquellen und Lizenzen. [Quellen und Lizenzen](third_party/NOTICE.md)

Nach Änderungen am Python-Code oder an `browser/catalog-source.txt` den statischen Katalog und die Laufzeit neu erzeugen.

```sh
python tools/build_runtime.py
python -m unittest discover -s tests
```

`python tools/build_previews.py <rätsel-id>` aktualisiert einzelne Vorschaubilder mit Playwright, Chromium und Pillow.

## Automatisierte Qualitätssicherung

[Rätselqualität](https://github.com/Poltermeier/Raetselatelier-HTML/actions/workflows/quality.yml) prüft bei Push und Pull Request die Unit-Tests, zwei reproduzierbare Seeds je Generator und Stufe sowie den Browser. Reine Textänderungen an Markdown-Dateien starten keine Prüfung. Schachaufgaben brauchen Stockfish und werden nur geprüft, wenn sich seit dem letzten erfolgreich geprüften Stand von `main` etwas am Schach geändert hat. Zur Browserprüfung gehören die Spiele mit eigenen Browser-Einstiegen, ein absichtlich blockierter Generator und Layout-Prüfungen bei 360 und 1440 Pixeln. Screenshots werden mit der letzten erfolgreichen Ausführung auf dem Hauptbranch verglichen. Abweichungen und Differenzbilder landen im Artefakt. Layout-Verletzungen lassen den Test fehlschlagen. Änderungen im Pixelvergleich stehen zur Durchsicht bereit. Der Runtime-Test vergleicht den neu gebauten Katalog, die Versionen der Browserdateien und alle einzelnen Dateien des Browserarchivs mit den eingecheckten Versionen.

[Die wöchentliche Qualitätsprüfung](https://github.com/Poltermeier/Raetselatelier-HTML/actions/workflows/quality-nightly.yml) prüft montags um 02:17 UTC, ob sich `main` seit ihrem letzten erfolgreichen Lauf geändert hat. Bei gleichem Commit endet der Workflow nach dieser Vorprüfung. Beim ersten Lauf, nach Änderungen und bei manuellem Start läuft die vollständige Prüfung einschließlich Schach. Fehlgeschlagene Prüfungen werden beim nächsten Termin erneut versucht.

Je nach Rechenaufwand prüft der Workflow pro Typ und Stufe 100, 300 oder 1.000 Seeds. Ein separater Benchmark wiederholt Seed 42 dreimal pro Typ und Stufe und markiert Abweichungen zum vorigen verfügbaren Bericht ab mehr als 30 Prozent und 0,10 Sekunden. Die Artefakte bleiben drei Tage verfügbar. Bei einer Woche Abstand entfällt daher der Vergleich mit dem Vorbericht. Die GitHub-Zusammenfassung zeigt die Ergebnisse pro Typ und Stufe. Die JSONL-Artefakte enthalten jeden Seed, den zuletzt geprüften Kandidaten, die Zahl der Generierungsversuche, Laufzeit, Fehlerursache und die Generatorversion als Commit und Fingerabdruck der Quellen. Spiele ohne entsprechenden Generator haben Browser- statt Seed-Stichproben.

Ein auffälliger Seed lässt sich mit der im Bericht genannten Version im Projektordner reproduzieren. Die Seed-Prüfung benötigt für Schach zusätzlich Stockfish und das mitgelieferte Python-Paket `chess`.

```sh
python tools/quality.py run --profile commit --type mini-sudoku --output quality-output/seeds.jsonl
python tools/quality.py summary --input quality-output --output quality-output/uebersicht.md
python -m pip install playwright
python -m playwright install chromium
PYTHONPATH=. python tests/browser_quality.py
```

Der Browser führt die Rätselgenerierung in einem eigenen Worker aus. **Abbrechen** beendet den laufenden Worker. Nach 20 Sekunden stoppt ihn die Anwendung automatisch. Du kannst direkt danach erneut starten.

## Feedback 

Das Projekt besitzt eine dedizierte Feedback Email. Dort können Nutzer unteranderem Feedback über Schwierigkeitsgrad, Rätselumsetzung und Vorschläge für neue Rätseltypen abgeben. 
