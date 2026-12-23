# Arbeitsanleitung für das Rätselatelier

Dieses Repository enthält die Browserfassung von Simon’s Rätselatelier und die gemeinsame Python-Engine mit lokalem CLI- und Tk-Einstieg. Die Webfassung läuft statisch auf GitHub Pages und ist die Oberfläche für Änderungen am Atelier. [Architektur](ARCHITECTURE.md) · [Entscheidungen](DECISIONS.md) · [Roadmap](ROADMAP.md) · [README](README.md) · [Übergabe für neue Chats](Handover.md)

## Wo du anfängst

- Bei einem neuen Chat zuerst den Stand des Checkouts mit `origin/main` vergleichen und vorhandene lokale Änderungen berücksichtigen. Als Ausgangspunkt für die Umsetzung einen bestehenden Rätseltyp mit derselben Eingabeform und Prüfung auswählen. Die Integrationspunkte und Beispiele stehen unter [Rätseltypen integrieren](ARCHITECTURE.md#rätseltypen-integrieren).
- Katalog, Seeds, Generatoroptionen und Stufen stehen in `raetselkalender/catalog.py`. Browser-Metadaten zusätzlich in `browser/catalog-source.txt`. Bei einem neuen Typ beide Einstiege prüfen. Einzelne Spiele werden direkt über die gemeinsame GUI aufgebaut und folgen dem jeweiligen Spielzustand.
- Regeln und Generatoren stehen in `raetselkalender/`, die gemeinsame Oberfläche in `gui.py` und den Fachmodulen `*_ui.py`. Welche Methoden zu einer Spielfeldart gehören, steht in `boards.py`. Für Browserprobleme den Weg über `browser/app.py`, den Tk-Adapter `browser/tkinter.py` und `browser/interface.js` bis zum DOM verfolgen.
- Startseite, Auswahl, Favoriten, Fortsetzen und Tutorials liegen in `browser/atelier.js`. Die deutschen und englischen Texte liegen je nach Bereich in `language.js`, `game-rules.js`, `game-messages.js`, `localized-clues.js` und `tutorial-examples.js` unter `browser/`. Bei Textänderungen auch dynamische Hinweise, Statusmeldungen und Eingabelabels in beiden Sprachen prüfen.
- Tests und Prüfbefehle stehen in der [Architekturübersicht](ARCHITECTURE.md#entwicklung-und-prüfung). Für produktbezogene Entscheidungen und ihre Hintergründe siehe [DECISIONS.md](DECISIONS.md).

## Beim Ändern berücksichtigen

- Rätsel-IDs und gespeicherte Spielstände möglichst kompatibel halten. Änderungen an Generatoren können beeinflussen, was ein alter Seed erzeugt. Wenn ein Generator versionierte Optionen unterstützt, diese beim Wiederherstellen berücksichtigen.
- Gültige alternative Lösungen nach den Spielregeln akzeptieren. Feldweise Fehleranzeigen bleiben auf geeignete, nachweislich eindeutige Rätsel beschränkt. Hinweise zuerst auf den relevanten Bereich lenken und dann die konkrete Folgerung aus dem aktuellen Zustand erklären.
- Anzeigen können andere Eingabeschlüssel verwenden als der Solver. Synthetische Eingaben wie das gemeinsame Codefeld des Kombinationsschlosses vor dem Zugriff auf Modellbereiche abgrenzen.
- Titel und Regeln beim Einstieg einblenden, außer der Spieler hat sie bei diesem Rätseltyp zuletzt ausgeblendet. Bei Änderungen am Spielfeld die Werkzeugleiste, Dialoge und breite Spielfelder auf dem Smartphone mitprüfen. Abschluss, Neustart und Rätselwechsel auch mit aktivem Notizblock oder gespeichertem Spielstand betrachten. Der freie Notizblock bleibt temporär im Tab.
- Nach Änderungen an Python-Quellen, gebündelten Rätseldaten oder `browser/catalog-source.txt` den Build mit `python tools/build_runtime.py` ausführen und die betroffenen generierten Dateien mit abgeben. Der Build setzt auch die Versionsparameter (`?v=`) aller Browserdateien, daher nach Änderungen an JavaScript, CSS und Vorschaubildern ebenfalls ausführen. Die Versionen nicht von Hand ändern.
- Tests passend zur Änderung ausführen. Generatorfehler mit Rätsel-ID, Stufe, Seed und Commit reproduzieren. Bei Vorschauen das tatsächliche Spielfeld und die Regeln des Typs als Vorlage verwenden. Quellen und Lizenzen externer Laufzeiten, Daten und Grafiken in `third_party/NOTICE.md` nachhalten.

## Änderungen veröffentlichen

- Abgeschlossene und geprüfte Änderungen committen und direkt auf `origin/main` pushen. Falls für eine Aufgabe ausdrücklich etwas anderes vereinbart wurde, gilt diese Vorgabe.
- Nach Änderungen an der Website die Bereitstellung über GitHub Pages abwarten und prüfen, ob die öffentliche Seite den neuen Stand ausliefert. Falls die automatische Veröffentlichung ausbleibt oder fehlschlägt, Ursache prüfen und die Bereitstellung bei Bedarf erneut anstoßen. Den bestätigten Stand oder einen verbleibenden Fehler melden.

## Definition of Done für neue Rätseltypen

Ein neuer Rätseltyp gilt erst als vollständig implementiert, wenn folgende Anforderungen erfüllt sind:

- Spielregeln und zulässige Eingaben sind eindeutig definiert.
- Der Generator unterstützt reproduzierbare Seeds.
- Die Lösbarkeit jeder veröffentlichten Instanz wird überprüft.
- Falls Eindeutigkeit erforderlich ist, wird sie mathematisch nachgewiesen.
- Alternative regelkonforme Lösungen werden akzeptiert.
- Die Schwierigkeitsstufen unterscheiden sich nachvollziehbar.
- Hinweise basieren möglichst auf dem aktuellen Spielstand und nicht auf der gespeicherten Lösung.
- Regeln, Eingaben, Statusmeldungen und Hilfestellungen sind auf Deutsch und Englisch verfügbar.
- Maus-, Tastatur- und Touch-Bedienung wurden berücksichtigt.
- Rückgängig, Zurücksetzen, Abschluss und Spielstandspeicherung wurden entsprechend der Spielmechanik integriert.
- Katalogeintrag, authentische Vorschau und Tutorial sind vorhanden.
- Unit-Tests, Seed-Tests und erforderliche Browserprüfungen wurden ergänzt.
- Browserarchiv und generierter Katalog wurden aktualisiert.
- Externe Quellen und Lizenzen wurden dokumentiert.

Nicht anwendbare Anforderungen müssen begründet werden.

### So prüfst du die Fertigstellung

- **Regeln und Stufen.** Vor dem Bau festhalten, was ein legaler Schritt ist, woran der Spieler einen Fehler erkennt und was als Erfolg zählt. Je Stufe eine konkrete Aufgabe mit Lösungsweg durchspielen. Beschreiben, welche zusätzliche Schlussfolgerung die höhere Stufe verlangt. Wenn mehrere Lösungen möglich sind, neben der Referenzlösung mindestens eine zulässige Alternative und eine ähnliche ungültige Eingabe prüfen.
- **Hilfe und Einstieg.** Das Tutorial aus dem Setup öffnen und selbst zu Ende spielen. Eine komplexe Mechanik anhand einer echten Eingabe üben lassen, etwa in einer geführten Aufgabe oder einem Mini-Rätsel. Ein Katalogtext mit zwei Antworten fällt auf die kurze Regelfrage zurück. Die zwei Tippstufen nach einer tatsächlichen Spielaktion prüfen. Die erste lenkt auf eine Regel oder einen Bereich, die nächste erklärt den konkreten Schluss. Bei einer Sackgasse auf eine überprüfbare Korrektur hinweisen.
- **Browser aus Spielersicht.** Mindestens einen festen Seed über den sichtbaren Katalog öffnen und bis zum Abschluss bedienen. Relevante Varianten bei etwa 360 px und 1440 px prüfen, in beiden Sprachen und mit den vorgesehenen Eingabemethoden. Prüfen, ob Regeln, Hinweise, Zustandswechsel und Fehlermeldungen verständlich und lesbar sind. Bei Canvas-Text zusätzlich den Screenshot ansehen. Ein sichtbarer Canvas allein bestätigt weder fertig aufgebaute Steuerelemente noch bedienbare Schaltflächen. Für relevante Bedienelemente reale Klicks, Touch oder Tastatur verwenden.
- **Spielfluss und Abgabe.** Beim unterstützten Fortsetzen einen veränderten Spielstand tatsächlich aus der Startseite wieder laden. Rückgängig, bestätigtes Zurücksetzen und Abschluss einschließlich Statistik und Notizblock über die gemeinsamen Wege prüfen. Bei einem neuen Katalogeintrag auch die Liste und Anzahl in der README aktualisieren. Bei Generatorproblemen Seed, Stufe und Version festhalten. In der Zusammenfassung nennen, welche Fälle geprüft wurden, welche Kriterien offen bleiben und warum Ausnahmen gelten. Eine bestandene CI deckt die dort ausgeführten Fälle ab.
