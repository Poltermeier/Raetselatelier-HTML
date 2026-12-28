# Architektur- und Designentscheidungen

Diese Übersicht hält die im Projekt umgesetzten Entscheidungen und ihren Bezug zum Code fest. Die verlinkten Dateien zeigen die aktuelle Umsetzung.

## 1. Statische Website mit gemeinsamem Python-Kern

GitHub Pages stellt die Anwendung und alle für den Spielbetrieb nötigen Dateien bereit. Browser und native Tk-App verwenden dieselbe Python-Engine und gemeinsame UI-Mixins. Der Tk-Adapter bildet die vom Projekt benötigten Operationen im Browser ab. So lassen sich vorhandene Generatoren und Spielregeln weiterverwenden und das Atelier kann lokal offline laufen. Browserfunktionen wie Startseite und Statistik bleiben in der Webschicht. [Browser-App](browser/app.py) · [Tk-Adapter](browser/tkinter.py) · [Lokaler Server](start_local.py)

## 2. Unterbrechbare Generierung im Browser

Die Generierung läuft in einem separaten Worker. Abbrechen und Zeitlimit beenden den Worker, während die Engine die laufende Oberfläche weiter betreuen kann. Der Worker wird bei Bedarf neu gestartet. Reproduzierbare Seeds und die Erfassung des tatsächlich geprüften Kandidaten erleichtern die Diagnose fehlgeschlagener Generierungsversuche. [Worker](browser/worker.js) · [Katalog](raetselkalender/catalog.py) · [Seed-Prüfung](tools/quality.py)

## 3. Gültigkeit, Eindeutigkeit und didaktischer Nachweis

Bei mehreren gültigen Lösungen entscheidet die Einhaltung der Rätselregeln. Die gespeicherte Lösung dient dann als Beispiel. Eine feldweise Fehleranzeige ist für ausgewählte eindeutige Rätsel vorgesehen. Die Zertifizierung weist mathematische Eindeutigkeit und einen didaktisch nachvollziehbaren Pfad getrennt aus. Die aktuelle Einstufung des didaktischen Pfads prüft die verwendeten Regeltypen. [Rätselmodell](raetselkalender/puzzle.py) · [Solver](raetselkalender/solver.py) · [Hilfe](raetselkalender/assistance.py)

## 4. Hinweise erklären einen Schritt, Stufen orientieren sich an der Denkarbeit

Mehrstufige Hinweise weisen zunächst auf relevante Spuren, Felder oder Regeln hin und erklären anschließend eine konkrete Schlussfolgerung. Wo verfügbar, dient der aktuelle Lösungsstand als Grundlage. Bei klassifizierten Rätseln fließt der Propagationsverlauf in die heuristische Einstufung ein. Das Angebot an Stufen und die Einstufung unterscheiden sich je nach Rätseltyp. [Hinweisoberfläche](raetselkalender/assistance_ui.py) · [Schwierigkeitsbewertung](raetselkalender/difficulty.py) · [Verfügbare Stufen](raetselkalender/catalog.py)

Die Stufen sollen unterschiedliche Denkarbeit verlangen. Brettgröße, Anzahl der Züge und Kandidatenzahl liefern Kontext. Eine neue Regelwechselwirkung, eine zusätzliche Abhängigkeit oder ein zu konstruierendes Gegenbeispiel beschreibt konkreter, was der Spieler auf der höheren Stufe leisten muss. Bei Kropki Sudoku und Killer-Sudoku legt zusätzlich ein Bereich je Stufe fest, wie viele Zahlen vorgegeben sind. Punkte und Käfigsummen verraten dort so viel, dass Mittel sonst fast ohne Zahlen auskam. Hochhäuser und Laserlabor verlangen auf Schwer einen Schluss, der auf den anderen Stufen nicht nötig ist. Klondike-Solitär unterscheidet die Stufen nach der üblichen Regel, eine oder drei Karten aufzudecken. [Schwierigkeitsmetriken](ARCHITECTURE.md#modelle-lösungen-und-hinweise) · [Beispiele](raetselkalender/meta_logic.py)

## 5. Katalog und Spielfeld haben unterschiedliche Aufgaben

Die Startseite bietet Suche, Kategorien, Zeitfilter, Vorschauen, Favoriten, Fortsetzen und eine Zufallsauswahl. Ohne Filter zieht sie aus dem gesamten Web-Katalog, mit Filtern oder Suche aus den angezeigten Rätseln. Die acht Kategorien beschreiben die Tätigkeit auf dem Feld. „Merken“ enthält die Spiele, bei denen man sich Verdecktes einprägt. „Logik“ traf auf fast alle Rätsel zu und half beim Filtern wenig. „Längere Denkspiele“ ergänzt sie auf Wunsch als eigene Auswahl. Varianten wie Entscheidungslogik-Szenarien werden innerhalb ihres Typs gewählt, damit sie dessen Loschancen nicht vervielfachen. Im Spiel werden Titel und Regeln zunächst gezeigt und lassen sich gemeinsam ausblenden. Die letzte Wahl gilt je Rätseltyp für die nächsten Partien, auf allen Bildschirmgrößen. So entscheidet der Spieler und nicht die Zahl der Partien. Werkzeuge wie Rückgängig und Tipp liegen am Feld. Technische Daten liegen im Mehr-Menü. Linien werden auf dem Smartphone gezogen. Bei Gleisbau und Lichtstrahl zählt deshalb das ganze Feld als Trefferfläche, und das Ziehen kann keine Linie erzeugen, die die Regeln grundsätzlich ausschließen. Graphbedienung und Hinweise bekommen getrennte Layoutbereiche, damit umgebrochene Bedienelemente keine Hinweise verdecken. [Startseite und Toolbar](browser/atelier.js) · [Layout-Prüfung](tests/browser_quality.py)

Neue Besucher bekommen auf der Startseite fünf freiwillige Fragen. Sie erzählen kleine Szenen, statt Kategorien, Zeiten und Stufen abzufragen, denn dafür gibt es schon die Filter. Welche Rätsel zu einer Antwort gehören, bleibt im Hintergrund. Sichtbar wird es als Rätselprofil und als kurzer Grund auf jeder Karte. Ein Tippen beantwortet eine Szene und führt zur nächsten. Die Fragen stehen als Bereich auf der Seite, damit der Katalog sofort nutzbar bleibt. Die Antworten filtern nichts. Mindestens zwei Vorschläge verlangen etwas, worauf keine Antwort hindeutet, und sind als „Mal was anderes“ gekennzeichnet. Wer schon gespielt hat, wird nicht gefragt und findet die Fragen über „Passende Rätsel finden“. [Empfehlungen](browser/recommendations.js)

## 6. Tutorials, Sprache und Wortschatz

Deutsch ist voreingestellt. Englisch ist über Startseite und Einstellungen wählbar und umfasst auch Spielregeln und Meldungen. Wortspiele verwenden einen deutschen Wortschatz. Spelling Bee nutzt eine eigene Auswahl aus belegten DWDS- und OdeNet-Stichwörtern und geprüften häufigen Wortformen. Tutorials sind überspringbar und wieder aufrufbar. Eine geführte Interaktion oder ein Mini-Rätsel erklärt die Regeln. [Sprache](browser/language.js) · [Tutorialübungen](browser/tutorial-examples.js) · [Wortdaten](third_party/NOTICE.md#german-word-puzzles)

Eine einzelne Frage reicht zum Einüben oft nicht aus. Deshalb hat auch jeder Typ mit einfacher Eingabe eine [mehrstufige Übung](browser/tutorial-steps.js). Bei komplexen Rätseln soll die Einführung die zentrale Handlung auf einem Übungsfeld zeigen. Die Vorschau zeigt die tatsächliche Spielmechanik, etwa ein typisches Spielfeld mit relevanten Hinweisen und Bedienelementen. Dadurch kann der Spieler schon im Katalog erkennen, welche Aufgabe ihn erwartet. [Tutorialübungen](browser/tutorial-examples.js) · [Vorschau-Generator](tools/build_previews.py)

## 7. Fortschritt lokal speichern, freie Notizen temporär halten

Favoriten, Statistiken und unterstützte Spielstände werden im Browser gespeichert. Beim Fortsetzen sind Rätsel-ID, Seed und Generatoroptionen Teil des Checkpoints. Der freie Notizblock bleibt im Tab und leert sich beim Abschluss, Zurücksetzen oder Rätselwechsel. Feldnotizen folgen der jeweiligen Spielmechanik. Das automatische Tutorial-Angebot merkt sich seine Anzeige über ein Cookie für den Projektpfad. [Checkpoint](raetselkalender/checkpoint.py) · [Statistik](browser/statistics.js) · [Notizblock](browser/notepad.js)

Die Rätsel-ID dient als dauerhafter Schlüssel für Katalog, Favoriten, Statistik und Fortsetzen. Der sichtbare Titel kann sich ändern. Bei einer Generatoränderung, die vorhandene Aufgaben aus demselben Seed anders aufbauen würde, können Versionsoptionen ältere Checkpoints auf die frühere Generierung leiten. Wird eine alte Version bewusst entfernt, wie die erste Themenliste von Gruppen, lehnt der Generator ihre Option ab. Die Startseite meldet den Spielstand dann als nicht mehr kompatibel und bietet an, das Rätsel neu zu beginnen. Die Statistik bleibt erhalten. [Beispiele für Entscheidungslogik und Logikschaltungen](raetselkalender/checkpoint.py)

Links und Tagesrätsel kommen ohne Server aus. Ein Link beschreibt nur die Aufgabe, nie die Eingaben. Das Tagesrätsel hängt am Datum des Geräts. [Teilen](browser/share.js) · [Tagesrätsel](browser/daily.js)

## 8. Qualitätsprüfung auf mehreren Ebenen

Unit-Tests prüfen Regeln und Sonderfälle. Seed-Stichproben messen Generatorqualität über Typen und Stufen. Browserprüfungen decken Bedienabläufe und responsive Layouts ab. Wöchentliche Läufe suchen mit größeren Stichproben nach seltenen Problemen und vergleichen Laufzeiten mit noch verfügbaren Berichten. Der Runtime-Test prüft die Übereinstimmung von ausgeliefertem Archiv, Web-Katalog und Quellcode. [Qualitätsworkflow](.github/workflows/quality.yml) · [Wochenlauf](.github/workflows/quality-nightly.yml)
