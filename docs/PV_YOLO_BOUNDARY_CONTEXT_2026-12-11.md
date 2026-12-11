# YOLO-Randverwerfung und öffentlicher Bildkontextvergleich

11.12.2026 · PV-YOLO-BOUNDARY-CONTEXT-01 · Forschungsbefund, keine neue Runtime-Fassung

Der vom Nutzer kopierte s-Bericht zählt 9/9 Modellfenster, 15 Instanzen nach Konfidenzfilter/NMS und 15 Randverwerfungen; 0 Umrisse erreichen die nachfolgenden Prüfungen. Die neue Diagnosefassung funktioniert. Dies sind Modellinstanzen, keine 15 bestätigten unterschiedlichen physischen Module. Die Ursache des Nullergebnisses liegt in dieser Verarbeitungsstufe; ein Implementierungsfehler ist damit noch nicht bewiesen.

Die vorhandene Funktion `projective_outlines` verwirft nach Mindestflächenprüfung eine Instanz, wenn ihre Box den Modellfensterrand erreicht/überschreitet oder ihre Maske ein Randpixel enthält. Der Bericht fasst Box und Maske zusammen; welche Bedingung im Kundenausschnitt ausgelöst hat, ist unbekannt. Der aggregierte Wert beweist keine Datensatzuntauglichkeit und keine DSM-Ursache. Die Prüfung schützt vor Teilmodulen; sie wurde nicht abgeschaltet oder gelockert.

## Begrenzte öffentliche Gegenprobe

Dieselben bereits mehrfach verwendeten öffentlichen PVIS-033-Entwicklungsbilder 14/17/18 mit 348 Referenzbeobachtungen, ursprüngliches Anbieter-SHA-geprüftes Archiv. Beide unveränderten veröffentlichten CVUT-n/s-Gewichte, vorhandene CPU-Umgebung, gleiche Schwellen und bestehende Decoder-/Umriss-/Kachel-/Dubletten-/COCO-Helfer. Gegenüberstellung: native 1024er und 2048er Fenster, jeweils auf 256 Pixel reduziert und zu 50 Prozent überlappt. Zusätzlich beide fertigen Ergebnismengen mit dem vorhandenen Dublettenfilter vereinigt. Keine Referenzlabels bei der Inferenz; keine neue Ausbildung oder unabhängige Genauigkeitsmessung. Keine 024-/030-/Kundenpixel, kein Download, keine Installation. Originalpixel vor/nach der Verarbeitung per SHA gleich.

Strenge Maskenüberdeckung IoU >= 0,75; Zahlen sind Treffer / zusätzliche Vorschläge / fehlende Referenzbeobachtungen:

| Modell | 1024 | 2048 | Vereinigung |
| --- | --- | --- | --- |
| n | 86 / 483 / 262 | 96 / 117 / 252 | 117 / 529 / 231 |
| s | 30 / 411 / 318 | 72 / 150 / 276 | 83 / 419 / 265 |

Der Gesamteindruck verdeckt gegensätzliche Ansichten: s auf Bild 14 steigt von 6 auf 72 strenge Treffer, auf Bild 17 sinkt es von 24 auf 0. Das schwierige Bild 18 bleibt bei beiden Modellen und allen drei Methoden ohne Treffer. Mehr Bildkontext ist folglich ein aussichtsreicher, aber ansichtsabhängiger Ansatz. Die Vereinigung erhöht auch zusätzliche Vorschläge; unverändertes Zusammenwerfen ist keine bestätigte Lösung.

## Entscheidung und Fortsetzung

Keine pauschale Umstellung des lokalen Vergleichs auf größere Fenster, kein Entfernen des Randschutzes und keine neue private Wiederholung desselben s-Laufs. Zuerst eine nachvollziehbare Maßstabs-/Ganzmodulauswahl auf den vorhandenen öffentlichen Entwicklungsansichten qualifizieren. Gegenüber dem unveränderten lokalen 1024er Profil müssen passende ganze Grenzen, zusätzliche und fehlende Umrisse auf allen drei Ansichten getrennt bewertet werden. Erst eine begründet ausgewählte Änderung im bestehenden lokalen Vergleich verbinden. Der aktuelle Kundenbefund bestätigt weder, dass ein größerer Ausschnitt hilft, noch dass Nachtraining allein die Ursache behebt.

[Prüfergebnis](evidence/pv-yolo-boundary-context-2026-12-11.json) · [Quellbeleg](evidence/pv-yolo-boundary-context-2026-12-11-sources.zip). Ergebniszählungen und Summen geprüft, JSON erneut lesbar. Keine Änderung an `src`, `scripts`, Tests oder Gewichten; lokale Forschungs-/Übergabenotizen, kein neuer Commit/Push/CI-Lauf. Letzter abgeschlossener HEAD 7fc34c8164a8fe355d8fd04b8725ff738029f4cc, alle neun CI-Jobs grün (48793421521 / 48793421581 / 48793414626), Draft PR 9 offen, main unverändert. Quelle c85463f1 bleibt die aktuelle bedienbare Zählerfassung.
