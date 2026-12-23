# Roadmap

Die freigegebenen Prioritäten für die Weiterentwicklung des Rätselateliers. Die Reihenfolge ist eine Empfehlung für die Umsetzung.

## 1. Erklärende Hinweise und nachvollziehbare Lösungsnachweise

Mit Netzwerktopologie, Spiral Galaxien und Battleships beginnen. Hinweise aus dem aktuellen Spielstand und den veröffentlichten Regeln ableiten. Zuerst den betroffenen Bereich oder die Regel zeigen, dann etwa erklären, welche Verbindung für die Ausfallsicherheit nötig ist oder weshalb ein Feld keinen Schiffsteil enthalten kann.

Bei repräsentativen Aufgaben gesondert prüfen, ob genau eine Lösung existiert und ob die Folge erklärbarer Schlüsse vollständig bis zur Lösung führt. Beispiele für abweichende oder widersprüchliche Eingaben aufnehmen, damit Hinweise sinnvoll bleiben und jede regelkonforme Lösung akzeptiert wird.

## 2. Vollständige Spielabläufe im Browser absichern

Die bestehenden Browserprüfungen um weitere Abläufe vom Einstieg bis zum Abschluss ergänzen. Zuerst repräsentative Raster-, Graph- und Brettspiele bei kleinen Ansichten abdecken. Die Prüfungen sollen Lösungsdialog, Statistik, Fortsetzen, Abbruch der Generierung und anschließenden Neustart erfassen. Bei breiten Spielfeldern und umgebrochenen Werkzeugleisten die Erreichbarkeit von Hinweisen und Bedienelementen prüfen.

## 3. Schwierigkeitsstufen kalibrieren

Einige Typen mit unterschiedlichen Spielmechaniken auswählen und die nötigen Techniken pro Stufe festhalten. Direkte Schlüsse, Kombination mehrerer Vorgaben und längere Abhängigkeitsketten an konkreten Aufgaben vergleichen. Seed-Stichproben verwenden, um Überschneidungen zwischen Stufen, Ausreißer und den Einfluss auf Generierungsdauer und Versuchsanzahl sichtbar zu machen.

## 4. Mehr lösbare Mini-Tutorials und zweisprachige Spieltexte

Für komplexe Rätsel weitere kurze, vollständig spielbare Übungen erstellen. Jede Übung sollte das zentrale Spielprinzip zeigen, Rückmeldung zu Eingaben geben und sich selbstständig abschließen lassen. Beim Ausbau Regeln, dynamische Hinweise, Fehlermeldungen und Abschlussmeldungen auf Deutsch und Englisch im Spiel prüfen.

## Mögliche Ideen für die Zukunft

Diese Punkte sind noch nicht zur Umsetzung freigegeben.

- **Installierbare Offline-App.** Das Atelier lässt sich auf dem Startbildschirm ablegen und nach dem ersten Laden ohne Internet spielen. Zu klären ist, wie ein neuer Stand die gespeicherten Dateien ersetzt und wie viel Speicher Engine, Stockfish und Vorschauen belegen dürfen.
- **Rückmeldung nach dem Lösen.** Nach dem Abschluss lässt sich „Zu leicht“, „Passend“ oder „Zu schwer“ antippen. Die Angabe bleibt auf dem Gerät und kann beim nächsten Rätsel desselben Typs eine Stufe vorschlagen. Auf Wunsch öffnet sich eine vorbereitete Feedback-Mail mit Rätsel, Stufe und Seed.
