# Arbeitsanleitung für das Rätselatelier

Dieses Repository enthält die Browserfassung von Simon’s Rätselatelier und die gemeinsame Python-Engine mit lokalem CLI- und Tk-Einstieg. Die Webfassung läuft statisch auf GitHub Pages und ist die Oberfläche für Änderungen am Atelier. [Architektur](ARCHITECTURE.md) · [Entscheidungen](DECISIONS.md) · [Roadmap](ROADMAP.md) · [README](README.md)

## Wo du anfängst

- Katalog, Seeds, Generatoroptionen und Stufen stehen in `raetselkalender/catalog.py`. Browser-Metadaten zusätzlich in `browser/catalog-source.txt`. Bei einem neuen Typ beide Einstiege prüfen. Einzelne Spiele werden direkt über die gemeinsame GUI aufgebaut und folgen dem jeweiligen Spielzustand.
- Regeln und Generatoren stehen in `raetselkalender/`, die gemeinsame Oberfläche in `gui.py` und den Fachmodulen `*_ui.py`. Für Browserprobleme den Weg über `browser/app.py`, den Tk-Adapter `browser/tkinter.py` und `browser/interface.js` bis zum DOM verfolgen.
- Startseite, Auswahl, Favoriten, Fortsetzen und Tutorials liegen in `browser/atelier.js`. Die deutschen und englischen Texte liegen je nach Bereich in `language.js`, `game-rules.js`, `game-messages.js`, `localized-clues.js` und `tutorial-examples.js` unter `browser/`. Bei Textänderungen auch dynamische Hinweise, Statusmeldungen und Eingabelabels in beiden Sprachen prüfen.
- Tests und Prüfbefehle stehen in der [Architekturübersicht](ARCHITECTURE.md#entwicklung-und-prüfung). Für produktbezogene Entscheidungen und ihre Hintergründe siehe [DECISIONS.md](DECISIONS.md).

## Beim Ändern berücksichtigen

- Rätsel-IDs und gespeicherte Spielstände möglichst kompatibel halten. Änderungen an Generatoren können beeinflussen, was ein alter Seed erzeugt. Wenn ein Generator versionierte Optionen unterstützt, diese beim Wiederherstellen berücksichtigen.
- Gültige alternative Lösungen nach den Spielregeln akzeptieren. Feldweise Fehleranzeigen bleiben auf geeignete, nachweislich eindeutige Rätsel beschränkt. Hinweise zuerst auf den relevanten Bereich lenken und dann die konkrete Folgerung aus dem aktuellen Zustand erklären.
- Anzeigen können andere Eingabeschlüssel verwenden als der Solver. Synthetische Eingaben wie das gemeinsame Codefeld des Kombinationsschlosses vor dem Zugriff auf Modellbereiche abgrenzen.
- Titel und Regeln beim Einstieg einblenden. Bei Änderungen am Spielfeld die Werkzeugleiste, Dialoge und breite Spielfelder auf dem Smartphone mitprüfen. Abschluss, Neustart und Rätselwechsel auch mit aktivem Notizblock oder gespeichertem Spielstand betrachten. Der freie Notizblock bleibt temporär im Tab.
- Nach Änderungen an Python-Quellen, gebündelten Rätseldaten oder `browser/catalog-source.txt` den Build mit `python tools/build_runtime.py` ausführen und die betroffenen generierten Dateien mit abgeben. Bei Änderungen an ausgelieferten Browserdateien die vorhandenen Versionsparameter der betroffenen Imports und Einstiegspunkte prüfen. Die Version von `browser/interface.js` steuert auch den Cache für Worker und Browserarchiv.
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
