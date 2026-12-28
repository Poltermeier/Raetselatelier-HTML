# Architektur des Rätselateliers

Das Rätselatelier wird als statische Anwendung auf GitHub Pages ausgeliefert. Die Anwendung lädt die eigenen Spielregeln und Generatoren als Python-Archiv und führt sie im Browser mit Pyodide aus. Der lokale Webserver liefert dieselben Dateien aus, auch offline. Die Python-Engine lässt sich außerdem per Kommandozeile und mit einer nativen Tk-Oberfläche ausführen.

## Orientierung im Repository

| Pfad | Aufgabe |
| --- | --- |
| [index.html](index.html), [browser/atelier.js](browser/atelier.js), [browser/atelier.css](browser/atelier.css) | Web-Einstieg, Katalog, Suche, Filter, Zufallsauswahl, Vorbereitung, Tutorials und Toolbar |
| [browser/interface.js](browser/interface.js), [browser/style.css](browser/style.css) | DOM- und Canvas-Darstellung, Bedienereignisse, Dialoge und Verbindung zum Worker |
| [browser/worker.js](browser/worker.js), [browser/app.py](browser/app.py), [browser/tkinter.py](browser/tkinter.py) | Pyodide-Start, Browseranpassungen der gemeinsamen App und Übersetzung der Tk-Widget-Aufrufe |
| [raetselkalender/catalog.py](raetselkalender/catalog.py), [raetselkalender/puzzle.py](raetselkalender/puzzle.py), [raetselkalender/solver.py](raetselkalender/solver.py) | Generatorregistrierung, Datenmodell, Prüfung und Solver |
| [raetselkalender/gui.py](raetselkalender/gui.py), [raetselkalender/](raetselkalender/) | Gemeinsame Spieloberfläche mit Fachmodulen für Raster, Graphen, Wörter, Karten-, Brett- und Schachspiele |
| [raetselkalender/boards.py](raetselkalender/boards.py) | Verzeichnis der Spielfeldarten. Jede Art nennt hier ihre Methoden zum Aufbauen, Aktualisieren, Lösen, Zurücksetzen und Speichern |
| [browser/catalog-source.txt](browser/catalog-source.txt), [tools/build_browser_catalog.py](tools/build_browser_catalog.py) | Redaktionelle Web-Metadaten und Erzeugung von `browser/catalog-data.js` |
| [runtime/](runtime/), [third_party/NOTICE.md](third_party/NOTICE.md) | Ausgeliefertes Archiv, Pyodide, Stockfish sowie Herkunft und Lizenzen von Abhängigkeiten und Daten |
| [tools/](tools/), [tests/](tests/), [.github/workflows/](.github/workflows/) | Buildwerkzeuge, Unit- und Browsertests, Seed-Stichproben und Qualitätsberichte |

## Vom Katalog zum Spielfeld

1. **Auswahl.** `index.html` lädt `browser/atelier.js` und den statischen Katalog. Dadurch sind Suche, Kategorien und Vorschauen verfügbar, während die Engine startet. Das Setup übergibt Rätsel-ID, Schwierigkeit und gegebenenfalls Seed oder typspezifische Optionen.
2. **Laufzeit.** `interface.js` startet den Engine-Worker aus `browser/worker.js`. Dieser lädt Pyodide und entpackt `runtime/atelier.zip`. `BrowserApp` erbt von `raetselkalender.gui.App` und ergänzt Webfunktionen. Der Tk-Adapter bündelt Widget- und Zeichenoperationen, die `interface.js` in HTML und Canvas umsetzt. Eingaben laufen über den Worker zurück zu den Python-Handlern.
3. **Generierung.** Der Engine-Worker startet bei Bedarf einen separaten Generator-Worker, der Kandidaten über `catalog.generate()` erzeugt. Der Engine-Worker kann diesen Worker bei Abbruch oder nach 20 Sekunden beenden und beim nächsten Versuch ersetzen. Das Zeitbudget in `catalog.py` setzt Grenzen für Wiederholungsversuche und Schwierigkeitsanpassung. Die tatsächliche Unterbrechung eines blockierenden Aufrufs erfolgt im Browser über den Worker. Einzelne Spiele haben eigene Einstiege und Validatoren.
4. **Schach.** `browser/chess_adapter.py` bindet die Python-Schachfunktionen an. Der Browser verwendet Stockfish WebAssembly in einem eigenen Worker. Lokale Schachgeneratoren und Seed-Prüfungen benötigen das mitgelieferte Python-Paket `chess` und zusätzlich eine native Stockfish-Installation.
5. **Abschluss.** Die zuständige Prüfung löst die gemeinsame Erfolgsrückmeldung aus. Browser-Ereignisse aktualisieren Statistik, Fortsetzen und Notizblock. Endzustände wie eine Aufgabe im Schach können den Notizblock auch ohne gelöstes Rätsel leeren.

## Modelle, Lösungen und Hinweise

`Puzzle` enthält Typ, Regeln, Modell, Vorgaben, Beispiel- oder Referenzlösung und typspezifische Darstellungsdaten in `view`. `Model` enthält Variablendomänen und Constraints. `solver.deduce()` propagiert die Constraints und kann Schritte protokollieren. `solver.solve()` verwendet zusätzlich Suche. Der Eindeutigkeitsnachweis stoppt bei zwei Lösungen und akzeptiert genau eine geprüfte Lösung. Modelle mit mehreren Lösungen werden anhand ihrer Constraints geprüft. Ausdrucks-, Zug- und andere Spieltypen können eigene Validatoren verwenden.

`Puzzle.certify()` unterscheidet mathematische Eindeutigkeit, Lösbarkeit durch Constraint-Propagation und den engeren didaktischen Nachweis. Letzterer setzt einen vollständigen Pfad mit den als nachvollziehbar eingestuften Regeltypen voraus. Die Schwierigkeitsschätzung in `difficulty.py` ist heuristisch und gilt für ausgewählte Typen. Die verfügbaren Schwierigkeitsstufen werden pro Typ im Katalog bestimmt.

Für die klassifizierten Rätsel und die neuen Logikschaltungen erfasst `difficulty.py` zusätzlich Metriken im JSON-Export und in den Qualitätsberichten. Pro Runde werden alle Regeln auf demselben Kandidatenstand geprüft. Mehrere gleichzeitig erkennbare Streichungen für dasselbe Feld ergeben einen möglichen Schritt. Der Pfad schöpft einfachere Techniken aus, bevor er zu schwierigeren greift. Erfasst werden die stärkste benötigte Technik, die Tiefe der aus den beteiligten Kandidatenständen abgeleiteten Schlusskette, die verfügbaren Schritte je Runde, die tatsächlich ausgeführten Schritte insgesamt sowie die Vorgaben je offenem Modellfeld. Als Engpass zählt eine Runde mit genau einem verfügbaren Feld, wenn die Herleitung über einfache Ausschlüsse durch feste Werte hinausgeht. Die Metriken beschreiben diesen Modellpfad und verändern die bisherigen Stufengrenzen noch nicht.

`assistance.py` und `assistance_ui.py` wählen verfügbare Hilfe und mehrstufige Hinweise. Fachmodule können Regeln aus dem aktuellen Spielstand erklären. Beispielsweise berücksichtigt Aquarium mögliche Wasserstände und Randzahlen. Netzwerktopologie kann bei der Erzeugung Kandidatennetze auflisten. Das Spielmodell prüft die veröffentlichten Bedingungen mit eigenen Graphregeln und Summen.

### Suchsel

- `suchsel.vocabulary()` führt die Themen aus `gruppen.theme_bank("mittel")` mit `data/suchsel.json` zusammen. Die Ergänzungen sind separat gespeichert, damit sich die Seeds bestehender Wortspiele nicht verschieben.
- Der Generator verteilt die Wörter entlang eines zufällig umgebauten Gitterwegs ohne diagonale Schritte oder Feldwiederholungen. Die ausgelassenen Felder enthalten in Zeilenreihenfolge das Lösungswort. Der Löser sucht im gesamten Themenwortschatz nach vier bzw. sechs verschiedenen Wörtern auf disjunkten Wegen. Angezeigt werden nur bereits gefundene Wörter. Nur das Lösungswort muss eindeutig sein. Bei zu vielen Kombinationen oder mehrdeutiger automatischer Worterkennung wird das Feld verworfen. Alte Suchsel-Spielstände mit Pflichtdiagonalen erfordern einen Neustart.
- `found` speichert abgeschlossene Wege als Feldindizes, `path` die laufende Auswahl oder das angefangene Lösungswort. Jeder abgeschlossene Weg muss mit mindestens einer vollständigen Lösung vereinbar sein.

### Gleisbau

[track_puzzle.py](raetselkalender/track_puzzle.py) modelliert jede Verbindung zweier Felder als Kante und jedes Feld als besucht oder leer. Vier Regelgruppen gelten nacheinander: Randzahlen, Anschlüsse je Feld, Verbot von Schleifen und abgetrennten Stücken, Erreichbarkeit. Mittel (6 × 6) ist ohne die Erreichbarkeit lösbar. Schwer (8 × 8) wird nur veröffentlicht, wenn sie nötig ist. Jede Aufgabe ist eindeutig und vollständig herleitbar. [track_ui.py](raetselkalender/track_ui.py) zeichnet auf dem gemeinsamen Linienfeld. Ein Zug merkt sich seinen Weg als Feldliste und wird bei jeder Bewegung neu über den Stand vor dem Zug gelegt. Älteres Gleis weicht dabei, sodass keine Verzweigung entsteht.

### Lichtstrahl

[ray_ui.py](raetselkalender/ray_ui.py) beschreibt jeden Strahl durch Zahl, Richtung und Länge und leitet daraus die gespeicherten Kanten ab. Geknickte Linien und Verbindungen zwischen Zahlen sind so nicht möglich. Kanten aus älteren Spielständen, die zu keinem geraden Strahl gehören, verschwinden mit der nächsten Eingabe.

### Hochhäuser

[skyscrapers.py](raetselkalender/skyscrapers.py) beschreibt jede Randzahl als Tabelle der passenden Reihenfolgen. Leicht hat 4 × 4 Felder und 8 Randzahlen, Mittel 5 × 5 und 10. Beide sind allein durch Ausschließen lösbar. Schwer (6 × 6) behält nur die nötigen Randzahlen und verlangt zusätzlich den Schluss, dass eine Höhe nur noch an einer Stelle Platz hat. Jede Aufgabe ist eindeutig und vollständig herleitbar.

### Laserlabor

- [laser_puzzle.py](raetselkalender/laser_puzzle.py) zählt für jeden Strahl alle möglichen Wege und vergleicht sie untereinander. Leicht (4 × 4, drei Spiegel) und Mittel (vier Spiegel) brauchen höchstens den Vergleich zweier Strahlen. Leicht zeigt sechs Strahlen, Mittel nur die nötigen. Schwer (5 × 5, fünf Spiegel) verlangt mindestens einmal den Vergleich von drei Strahlen.
- Jede Aufgabe hat genau eine Lösung. [laser_ui.py](raetselkalender/laser_ui.py) verfolgt die Strahlen nach jeder Eingabe. Hinweise gehen vom aktuellen Stand aus.

### Klondike-Solitär

- [klondike.py](raetselkalender/klondike.py) mischt aus dem Seed so lange neu, bis die Suche eine vollständige Partie zum Sieg findet. Mittel deckt eine Karte auf, Schwer drei. Alle anderen Wege zum Sieg gelten ebenfalls.
- Der Spielstand enthält nur die Züge. Das Brett entsteht daraus neu. Die Suche nach einem Tipp startet beim aktuellen Brett. Findet sie in der begrenzten Zeit keinen Weg, nennt der Tipp, wie viele Züge du zurücknehmen kannst, um wieder auf einen bekannten Weg zu kommen.
- Bei einer Änderung an Mischen, Zugauswahl oder Suchgrenze ergeben alte Seeds andere Partien. Dann eine Versionsoption ergänzen.

### Wortgeflecht

- [word_lattice.py](raetselkalender/word_lattice.py) wählt aus `data/word_lattices.json` ein geprüftes Geflecht und vertauscht Buchstaben. `swaps_needed()` berechnet die kleinste Zahl von Zügen exakt. Mittel braucht 8 Züge bei 5 in Reserve, Schwer 10 bei 3.
- Jedes andere Geflecht aus sechs verschiedenen bekannten Wörtern gilt ebenfalls als Lösung.
- Der Seed bestimmt die Position im gespeicherten Pool. Bestehende Einträge daher nicht umsortieren oder entfernen. [Pool erzeugen](tools/build_word_lattices.py)

### Programme, Zeitschleifen und Wortleitern

[planning.py](raetselkalender/planning.py) prüft beim Erzeugen eine vollständige Beispiellösung. Die drei Aktivitäten akzeptieren andere regelkonforme Wege. [planning_ui.py](raetselkalender/planning_ui.py) verwendet dafür die gemeinsame Eingabehistorie mit einer Liste von Bausteinen, Zügen oder Wörtern.

- Der Roboter führt auf allen Feldern denselben Befehlssatz aus. Auf Mittel stehen acht Plätze für zwei Felder bereit. Auf Schwer müssen zwölf Plätze für vier sichtbare Paketaufgaben reichen. Die Felder sind jeweils der Anfang der früheren Feldfolge für denselben Seed. Schleifen wiederholen 2–32 Mal bis zum optionalen Ende oder Abschnittswechsel. Mehrere Schleifen hintereinander sind möglich. Alte Programme behalten ihre 32 Durchläufe. Ablauf A ist eine wiederverwendbare Folge am Programmende. Eine Bedingung steuert eine Aktion oder einen Funktionsaufruf. Pro Feld gilt eine Obergrenze von 512 ausgeführten Anweisungen.
- Im Zeitparadoxon entscheiden die Positionen **vor** dem gemeinsamen Zug über die Türen. Die Prüfung spielt auch frühere Aufzeichnungen einzeln mit den jeweils damals verfügbaren Figuren ab. Auf Mittel gibt es drei, auf Schwer vier Schleifen mit je zwölf Zügen. Die Wegsuche berücksichtigt die Zeit und den Schlüsselbesitz.
- Die Wortleiter nutzt die deutschen Wortlisten von Spelling Bee und Wordle sowie ergänzte geläufige Wörter. Kanten verbinden Wörter mit genau einer abweichenden Stelle. Die Breitensuche findet kürzeste Wege mit vier bis sechs Schritten auf Mittel und acht bis zwölf auf Schwer. Für die Fortsetzung bleiben bereits benutzte Wörter gesperrt. Die Länge der Beispiellösung begrenzt die Spielzüge nicht.

## Browserzustand und Sprache

- Das Atelier startet im hellen Farbschema. Der Knopf in der Kopfzeile wechselt zwischen Hell, Dunkel und Automatisch. Automatisch folgt dem System. Die Browser-App speichert die Auswahl lokal. Das Schema erfasst auch die vom Tk-Adapter gezeichneten Spielfelder und den Notizblock.

- Einstellungen, Favoriten, Statistik und unterstützte Checkpoints liegen im lokalen Browserspeicher. [checkpoint.py](raetselkalender/checkpoint.py) kodiert Seed, Stufe, Generatoroptionen und Fortschritt, damit das Rätsel beim Fortsetzen rekonstruiert werden kann. Einige Spiele halten einen laufenden Zustand nur im aktuellen Tab.
- [recommendations.js](browser/recommendations.js) wählt die Vorschläge unter **Für dich empfohlen**. Die Funktion `recommend()` rechnet ohne DOM und liefert bei gleichen Eingaben dasselbe Ergebnis.
  - Jeder Typ hat dafür in [catalog-source.txt](browser/catalog-source.txt) ein oder zwei Stärken und einen Anspruch von 1 bis 3. Die acht Stärken sind Spuren lesen, Ordnung schaffen, Sprache, genaues Hinsehen, Wege finden, Vorausdenken, Tüfteln und Merken.
  - Fragen und Antworten stehen zweisprachig in `questions`. Eine Antwort zählt auf bis zu zwei Stärken ein oder setzt Zeit oder Anspruch. Weitere Szenen lassen sich dort ergänzen, der Einleitungstext `interestIntro` in `language.js` nennt ihre Anzahl. Die beiden höchsten Werte ergeben das Rätselprofil.
  - Die Stärken aus den Antworten teilen sich acht Plätze. Zwei weitere gehen an Typen, auf deren wichtigste Stärke keine Antwort hingewiesen hat. Ohne Hinweis auf eine Stärke verteilen sich alle zehn Plätze auf alle acht. Gibt es zu einer Stärke nur wenige Typen, füllen weitere Entdeckungen auf zehn auf.
  - Zeit und Anspruch gewichten, sie schließen nichts aus. Gespielte Typen und Favoriten verschieben die Plätze allmählich bis zur Hälfte. Favoriten selbst erscheinen nicht noch einmal.
  - Die Auswahl wird beim Laden der Seite und nach neuen Antworten berechnet und wechselt wöchentlich.
  - Die Antwort zum Anspruch setzt Leicht, Mittel oder Schwer als erste Stufe, bis der Spieler in der Sitzung selbst eine wählt. Spiele mit eigener Stufenauswahl wie Hearts oder Schach behalten ihre Voreinstellung.
- [savegames.js](browser/savegames.js) hält je Rätseltyp einen Spielstand und behält die letzten zehn. Der einzelne Spielstand früherer Versionen wird übernommen.
- [share.js](browser/share.js) schreibt Typ, Stufe, Seed und Generatoroptionen in den URL-Teil hinter `#`. `checkpoint.complete_options()` ergänzt fehlende Versionen wie bei alten Spielständen.
- [daily.js](browser/daily.js) leitet Typ, Stufe und Seed aus dem Datum ab. Die Typenliste ist eingefroren, damit vergangene Tage gleich bleiben. Unter der Woche gilt Mittel, am Wochenende Schwer. Eine neue Generatorversion kann vergangene Tage trotzdem ändern.
- [number-pad.js](browser/number-pad.js) zeigt Zifferntasten. Welche Tasten ein Raster braucht und wie viele Ziffern fehlen, bestimmt `browser/app.py`. Auf Touchgeräten bleibt die Bildschirmtastatur bei diesen Rastern geschlossen.
- `redo_stack` und `branch_state` in [history_ui.py](raetselkalender/history_ui.py) steuern Wiederholen und **Annahme testen**. `ASSUMPTION_TYPES` legt fest, welche Typen die Annahme anbieten. Ein neuer Typ gehört dazu, wenn ein Eintrag weitere erzwingt und sichtbare Hinweise einen Widerspruch zeigen. Der Zwischenstand wird mit gespeichert, Wiederholen gilt nur für die laufende Sitzung.
- Binärsystem und Käsekästchen teilen sich die Klickeingabe `*_two_state` in [calendar_ui.py](raetselkalender/calendar_ui.py). Ist das zuletzt angeklickte Feld der einzige Fehler, wartet die Meldung 1,5 Sekunden auf einen weiteren Klick. Andere Fehler erscheinen sofort.
- [abalone.py](raetselkalender/abalone.py) enthält Regeln und Alpha-Beta-Suche von Abalone. Tiefe, Bedenkzeit und Zufallsanteil je Stufe stammen aus der [Vorlage](third_party/NOTICE.md). Die Suche endet nach Zeit, deshalb ist eine Partie nicht allein durch den Seed festgelegt.
- Affentest, Memory und Was fehlt? liegen in [memory_games.py](raetselkalender/memory_games.py) mit den Mengen und Anzeigezeiten je Stufe. [memory_ui.py](raetselkalender/memory_ui.py) zeichnet sie mit den Symbolen aus Symbolduell. Die Zeit läuft erst nach **Runde starten**. Zwischenstände werden nicht gespeichert, und es gibt weder Rückgängig noch Tipps, weil beides die Merkaufgabe aufheben würde.
- [line_ui.py](raetselkalender/line_ui.py) zeichnet Linien durch Ziehen von Feld zu Feld, bei Slitherlink von Ecke zu Ecke. Es gilt für Slitherlink, Numberlink, Country Road, Kontakt und Abknicker. Das Antippen einzelner Kanten bleibt möglich.
- [edge_cursor_ui.py](raetselkalender/edge_cursor_ui.py) bewegt auf Linien-, Brücken- und Rechteckfeldern einen Tastaturcursor. Die Leertaste setzt den Stift an oder ab.
- Der Status gesehener Tutorials wird in einem Cookie für den Projektpfad gespeichert. Tutorials bleiben über das Hilfemenü erreichbar. Alle aktuellen Typen haben interaktive Übungen. Die Übung läuft unabhängig von der Spielinstanz. Sie behält bestätigte Eingaben nach Fehlern und markiert in den geführten Aufgaben nach zwei Fehlversuchen den nächsten Schritt.
- [browser/notepad.js](browser/notepad.js) hält Text und Zeichenstriche im Speicher des aktuellen Tabs. Der Notizblock wird bei Abschluss, bestätigtem Zurücksetzen oder Rätselwechsel geleert. Auf breiten Browseransichten lässt sich derselbe Notizblock rechts anheften. Feldnotizen zum Spiel gehören zur jeweiligen Rätseloberfläche.
- Deutsch ist die Standardsprache. Webtexte und dynamische Spielmeldungen werden von den Übersetzungsmodulen in `browser/` auf Englisch dargestellt. Wortspiele verwenden weiterhin deutsche Inhalte.

## Rätseltypen integrieren

| Bereich | Einstieg und vorhandenes Beispiel |
| --- | --- |
| Modell und Prüfung | Für ein Constraint-Raster `Model`, `Puzzle.check()` und `certify()` verwenden. Für eigene Zustände oder Züge eine fachliche Prüfung wie in [meta_logic.py](raetselkalender/meta_logic.py) wählen. Regelmutation spielt Befehle nach. Widerspruchsmechanik prüft alle minimalen Reparaturen. Der unzuverlässige Solver wertet Gegenbeispiele anhand der Aussagen aus. |
| Spielfeldart | Einen Eintrag in `BOARDS` in [boards.py](raetselkalender/boards.py) anlegen und die genannten Methoden im Fachmodul schreiben. `gui.py` braucht dafür keine neue Verzweigung. [skyscraper_ui.py](raetselkalender/skyscraper_ui.py) und [laser_ui.py](raetselkalender/laser_ui.py) sind kurze Beispiele. `tests/test_boards.py` prüft, ob alle Methoden vorhanden sind. |
| Gemeinsame Spieloberfläche | Für interaktive Aufgaben mit `view.kind == "activity"` die Dispatch-Punkte in [activity_ui.py](raetselkalender/activity_ui.py) prüfen. Die drei Beispiele nutzen [discovery_ui.py](raetselkalender/discovery_ui.py) und [meta_logic_ui.py](raetselkalender/meta_logic_ui.py). Eingaben laufen über `on_change()`. Ein gültiger Abschluss verwendet `show_success()`, damit auch Statistik und Notizblock reagieren. |
| Spielstand | Prüfen, ob der Zustand in [history_ui.py](raetselkalender/history_ui.py) erfasst und über [checkpoint.py](raetselkalender/checkpoint.py) und [browser/app.py](browser/app.py) wiederhergestellt wird. Für Änderungen an bestehenden Generatoren sind `wager_version` und `circuit_version` Beispiele dafür, wie alte Aufgaben beim Fortsetzen erhalten bleiben. |
| Katalog und Texte | Die stabile ID in [catalog.py](raetselkalender/catalog.py) und [catalog-source.txt](browser/catalog-source.txt) verwenden. Sichtbare Titel lassen sich unabhängig ändern. Entscheidungslogik behält beispielsweise die ID `wettlogik`. Neben dem Katalogtext die Regeln im laufenden Spiel und dynamischen Text aus Python prüfen. `discovery_text(de, en)` ist der vorhandene Übersetzungsweg für Texte in Discovery-Aktivitäten. |
| Empfehlungen | Stärken und Anspruch in [catalog-source.txt](browser/catalog-source.txt) eintragen, die wichtigste Stärke zuerst. Der Build lehnt fehlende oder unbekannte Angaben ab. |
| Suche und Kategorie | Die Kategorie in [catalog-source.txt](browser/catalog-source.txt) beschreibt, was man auf dem Feld tut. Weitere gebräuchliche Namen stehen in `ALIASES` in [build_browser_catalog.py](tools/build_browser_catalog.py). |
| Vorschau und Tutorial | Die Vorschau aus dem ausgelieferten Spielfeld erzeugen. Falls Text im Bild steht, die englische Vorschau ebenfalls prüfen oder erzeugen. `stepsFor(id)` in [tutorial-steps.js](browser/tutorial-steps.js) liest [Lückenaufgaben](browser/tutorial-gaps.js) und [Zugfolgen](browser/tutorial-moves.js). Individuelle Mini-Rätsel liefert `miniPuzzleFor(id)` in [tutorial-examples.js](browser/tutorial-examples.js). Für Brücken gibt es eine eigene Eingabe in [atelier.js](browser/atelier.js). Die Katalogfrage bleibt als Rückfall erhalten. [Browserprüfung](tests/tutorials.js) für beide Sprachen ergänzen, wenn die Übung eigene Bedienelemente hat. |
| Hinweise | [assistance.py](raetselkalender/assistance.py) registriert die verfügbaren Hilfen. [assistance_ui.py](raetselkalender/assistance_ui.py) steuert die beiden Tippstufen. Bei Aktivitätsrätseln führt der Weg über `discovery_hint()` zum Fachmodul. Beim Test prüfen, ob der Hinweis auf die geänderte Spielsituation eingeht. |

### Befunde aus der Erweiterung um drei Logikrätsel

In der ersten Fassung wurde bei Regelmutation, Widerspruchsmechanik und dem unzuverlässigen Solver die kurze Regelfrage im Browser auf Deutsch und Englisch reproduziert. Für eine geführte Übung bietet sich je ein vollständiger kleiner Schritt an. In Regelmutation einen Schalter betreten und den nächsten tatsächlichen Zug vorhersagen. In Widerspruchsmechanik eine rechte Seite korrigieren und die Eindeutigkeit der Belegung prüfen. Beim unzuverlässigen Solver ein konkretes Gegenbeispiel bauen. [Erweiterung auf GitHub](https://github.com/Poltermeier/Raetselatelier-HTML/commit/1be7bf4)

Die drei Typen bieten Mittel und Schwer. Beim ersten Generator für Regelmutation überschnitten sich die Längen der kürzesten Wege in einer Stichprobe der Seeds 0 bis 99. Die zusätzliche Regelwechselwirkung ist daher ein eigener Teil der Schwierigkeit. Wer die Stufen weiterentwickelt, sollte die tatsächlich erforderlichen Regelwechsel und Schlussfolgerungen an mehreren Aufgaben prüfen. Der vertiefte Tipp nennt aktuell einen konkreten nächsten Befehl aus der Wegsuche. Für einen erklärenden Tipp bietet die Auswirkung des aktuellen Regelfelds einen Ansatz, den der Spieler selbst prüfen kann. [Generator](raetselkalender/meta_logic.py) · [Hinweise](raetselkalender/meta_logic_ui.py)

Neue Regelmutationen mischen geprüfte Ausgangslayouts aus `raetselkalender/data/regelmutation.json` mit Spiegelungen, Transpositionen und lokalen Wandänderungen. Die Zustandssuche prüft die Notwendigkeit aller drei Effekte, Abzweigungen auf möglichen Lösungsrouten und die Zahl erreichter Felder auf Routen mit höchstens vier Zusatzschritten. W wechselt die Wandphase bei jedem Betreten. Ein Teil der Layouts erfordert mehrere Wechsel. `meta_version` bewahrt ältere Aufgaben beim Fortsetzen. Regelmutation und der unzuverlässige Solver haben inzwischen eigene interaktive Übungen. [Aktueller Stand der Übergabe](Handover.md#letzter-arbeitsstand)

## Entwicklung und Prüfung

Im Projektordner ausführen.

```sh
python start_local.py
python -m raetselkalender --list
python -m raetselkalender --headless --type mini-sudoku --difficulty mittel --seed 42
python tools/build_runtime.py
python -m unittest discover -s tests
```

Der lokale Webserver verwendet standardmäßig `http://127.0.0.1:8750/`. Der Runtime-Build bündelt Python-Code und ausgewählte Daten in `runtime/atelier.zip` und erzeugt `browser/catalog-data.js`. Danach trägt [version_assets.py](tools/version_assets.py) in `index.html` und in alle Importe eine Version (`?v=`) ein, die aus dem Inhalt der Datei entsteht. Eine geänderte Datei bekommt so eine neue Adresse, ebenso jede Datei, die sie lädt. Worker und Browserarchiv zählen zur Version von `interface.js`. Auch nach reinen Änderungen an JavaScript, CSS oder Vorschaubildern den Build ausführen. Die Vorschauen unter `browser/preview-assets/` lassen sich mit `python tools/build_previews.py <rätsel-id>` aktualisieren. Dafür werden Playwright, Chromium und Pillow benötigt.

```sh
python tools/quality.py run --profile commit --type mini-sudoku --output quality-output/seeds.jsonl
python -m pip install playwright
python -m playwright install chromium
PYTHONPATH=. python tests/browser_quality.py
```

Für gezielte Seed-Stichproben lassen sich `--type`, `--level` und `--samples` kombinieren. Die Vorschau für Englisch entsteht mit `python tools/build_previews.py --language en <rätsel-id>`. Screenshots aus dem normalen Spielablauf ergänzen die Vorschauprüfung, weil das Vorschaubild mit einem eigenen Layout erzeugt wird. Bei laufenden Browsertests gezielt auf das relevante Steuerelement oder die erwartete Rückmeldung warten. [Browserprüfungen](tests/browser_quality.py) · [Vorschaubild-Generator](tools/build_previews.py)

Bestehende Layout-Regressionen liefern konkrete Prüffälle für ähnliche Rätsel. Bei Netzwerktopologie muss zwischen umgebrochenen Kanten-Buttons und der ersten Bedingung Platz bleiben. Im Stromnetz müssen Leitungswerte neben Quell- und Bedarfstexten lesbar bleiben. Beim Kombinationsschloss müssen Teilcodes und führende Nullen über das synthetische Eingabefeld funktionieren. Beim freien Notizblock bleiben Text und Zeichnung beim Wechsel zwischen angedockter und modaler Ansicht erhalten und werden beim Abschluss gelöscht. [Browserprüfungen](tests/browser_quality.py) · [Layout-Test für Netzwerktopologie](tests/test_topology_layout.py)

Bei Push und Pull Request prüft [quality.yml](.github/workflows/quality.yml) Unit-Tests, archivierte Dateien, Seeds und Browserabläufe. Reine Markdown-Änderungen lösen keine Prüfung aus. Der Job `chess` installiert Stockfish und läuft nur, wenn sich Schachdateien, `tools/quality.py` oder der Workflow gegenüber dem letzten erfolgreichen Lauf auf `main` geändert haben. Die Installation bricht bei hängenden Paketservern ab und versucht es bis zu dreimal ([Action](.github/actions/stockfish/action.yml)). Layoutprüfungen laufen bei 360 und 1440 Pixeln. Pixeldifferenzen werden zur Durchsicht veröffentlicht, geometrische Layoutverletzungen schlagen fehl. [quality-nightly.yml](.github/workflows/quality-nightly.yml) führt montags um 02:17 UTC größere Seed-Stichproben und Benchmarks aus. Die Vorprüfung vergleicht den Commit mit dem letzten erfolgreichen Lauf desselben Workflows auf dem Branch. Bei unverändertem Stand entfallen die Matrix, der Benchmark und die Zusammenfassung. Manuelle Starts führen immer alle Prüfungen aus. Die Berichte erfassen unter anderem ursprünglichen Seed, zuletzt geprüften Kandidaten, Anzahl der Versuche, Generatorversion und Fehlerursache.

GitHub Pages veröffentlicht die statischen Dateien von `main`. Das Browserarchiv und der Katalog liegen eingecheckt vor. Die Qualitätsworkflows prüfen die Übereinstimmung mit den Quelldateien.
