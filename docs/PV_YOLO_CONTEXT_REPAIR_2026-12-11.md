# Automatischer Kontextvergleich der veröffentlichten RGB-YOLO-Modelle

11.12.2026 · PV-YOLO-CONTEXT-REPAIR-01 · technisch verbunden, lokale Kundendachprobe offen

Der lokale s-Vergleich liefert 15 Instanzen, die vollständig durch die unveränderte Randprüfung verworfen werden. Größere Bildfenster helfen auf öffentlichen Bildern abhängig von der Ansicht. Ein eigener Vergleich kombiniert deshalb den bisherigen Maßstab mit übereinstimmenden größeren Kontextumrissen; der Standardvergleich bleibt erhalten.

## Bedienbarer lokaler Weg

Die neue feste SolarCheck-Quellfassung und ihr geprüfter ZIP-Hash stehen im Draft PR 9 und in der Startanweisung. Das separate `MCM_SolarCheck_THERMAL_RGB_VERGLEICH.py --source <ursprünglicher Thermal-Lauf mit job.json>` mit dem bestehenden App-Python öffnen. Im Vergleich **„PV-Modulgrenzen und Entwurfs-IDs prüfen“**, dann den bisherigen gespeicherten Ausschnitt wählen.

**„KI mit erweitertem Bildkontext vergleichen“** anklicken. Die vorhandene `cvut-yolov8s-rgb.LOCAL.json` auswählen. Beide bereits vorbereiteten n-/s-Modelle müssen im selben RGB-Lernversuchsordner liegen. Die Wahl bestimmt die Basisvariante; die jeweils andere Variante bestätigt nur die Kontextgeometrie. Keine neue Modellbereitstellung, Paketinstallation, Lernmaske oder DSM-Berechnung.

Das Ergebnis zeigt die bisherigen Vorschläge, übereinstimmende Kontextumrisse, verwendete Kontextumrisse, ersetzte Vorschläge und endgültigen RGB-Vorschläge. **„KI-Kennzahlen kopieren“** enthält die feste Modellkennung mit `_context_consensus` und getrennte Stufenzähler. `pv-yolov8n-context-model-comparison.LOCAL.json` und `pv-yolov8s-context-model-comparison.LOCAL.json` erhalten die bisherigen n-/s-/U-Net-/PV-Hawk-Berichte und manuellen Umrisse. **„Gespeicherten KI-Vergleich öffnen“** bietet den erweiterten Bildkontext gesondert an; Wiederöffnung startet keine Inferenz. Alle vorgeschlagenen Umrisse bleiben ungeprüft.

## Feste Auswahlregel

Der gewählte Basisdetektor arbeitet unverändert auf nativen 1024er Fenstern mit 50 Prozent Überlappung. Zwei zusätzliche Aufrufe verwenden jeweils denselben ausgewählten RGB-Ausschnitt im 2048er Kontext: Basis- und Partnermodell. Alle Eingaben bleiben 256 Pixel groß; bei maximal 2048 × 2048 Originalpixeln sind höchstens neun plus zwei Modellfenster nötig. Box-/Maskenrand, Geometrie, Datenstützung und Dubletten werden mit den vorhandenen Helfern geprüft.

Kontextpolygone benötigen einen eindeutigen Partner mit mindestens 0,75 Polygon-IoU. Die ursprünglichen Ecken und die Konfidenz der Basisvariante bleiben erhalten; keine Mittelung oder Konfidenzerhöhung. Bei vorhandenem Basisergebnis werden nur Kontextpolygone verwendet, die eine bestehende Hypothese mit IoU über 0,2 überlappen. Diese Konflikte werden ersetzt, übrige Basisvorschläge bleiben. Bei vollständig leerem Basisergebnis sind alle gepaarten Kontextpolygone als Rückfall zulässig. Der vorhandene globale Dubletten- und äußere RGB-Filter folgt anschließend. Modellübereinstimmung ist keine unabhängige fachliche Bestätigung.

## Öffentliche Entwicklung und Grenzen

Zuerst zwei feste Rahmenansätze getestet: Die bisherige Vier-Rahmenprüfung wählt auf den drei bekannten vollen 033-Bildern immer den alten Maßstab und bringt keinen Gewinn. Rahmenpriorität mit Überlappungsunterdrückung verschlechtert n von 86 auf 57 strenge Treffer. Beide verworfen. Ein erster Modellkonsens fügt im zweiten Bild einen falschen isolierten Vorschlag hinzu. Die überarbeitete Regel beschränkt Änderungen bei vorhandenem Ergebnis auf überlappende Hypothesen; diese Entscheidung ist Entwicklung auf bekannten Bildern und kein unabhängiger Test.

Auf den drei bisherigen vollen 033-Bildern steigt n bei strenger IoU >= 0,75 von 86 auf 106 Treffer, zusätzliche Vorschläge sinken von 483 auf 381. Für s: 30 auf 83 Treffer, 411 auf 299 zusätzliche Vorschläge. Jedes Bild besteht beide Vergleichsbedingungen bei IoU 0,5 und 0,75.

Die Regel danach unverändert auf **24 feste mittige 2048er Ausschnitte** derselben bereits verwendeten 033-Entwicklungsbilder angewendet. 717 Referenzbeobachtungen sind keine 717 eindeutigen physischen Module. Angeschnittene und außerhalb liegende Referenzen werden für beide Methoden identisch als COCO-Crowd ignoriert. Daher können Vorschläge unbewertet bleiben; Treffer plus zusätzliche Vorschläge müssen nicht alle Vorschläge ergeben.

| Variante, strenge IoU >= 0,75 | Treffer vorher → nachher | Zusätzlich vorher → nachher | Fehlend vorher → nachher |
| --- | --- | --- | --- |
| n | 248 → 257 | 830 → 778 | 469 → 460 |
| s | 167 → 196 | 644 → 579 | 550 → 521 |

**Alle 24 Ausschnitte pro Variante** bestehen die festgelegten Bedingungen: kein Rückgang der Treffer und kein Anstieg zusätzlicher Vorschläge je Ausschnitt bei beiden IoU-Stufen, plus Gesamtgewinn strenger Treffer. Der schwierige Vollbildfall 18 bleibt ohne passende Erkennung. Die 24 Ausschnitte enthalten keinen vollständig leeren Basisfall; der Rückfall von Null auf Kontextumrisse ist deshalb hier nur technisch/synthetisch geprüft. Ob er beim Kundendach hilft, bleibt ausdrücklich offen. Keine Testanlage 024, keine neue Nutzung von 030 und keine Kundenpixel gelesen. Gewichte, Quellen, Training und ursprüngliche Module unverändert; dieselben verwandten Modelle sind keine unabhängigen Experten.

## Technische Prüfung

95 gezielte Fälle einschließlich 24 neuer Fälle bestanden, darunter vier echte veröffentlichte Gewichts-Worker mit synthetischen GeoTIFFs, Speicherung/Wiederöffnung, Fehlererhalt, unveränderte Quellen und getrennte Berichte. Neue Runtime-Auswahl gegen den qualifizierten Forschungshelfer auf sechs öffentlichen Fällen: gleiche Polygone, Konfidenzen und Zähler. Der Standarddetektor nach der kleinen Helferextraktion gegen die vorherige Fassung geprüft: n 8 / s 7 Vorschläge, Polygone und Scores exakt gleich. Elf geschützte Quellteile einschließlich Decoder, Umriss-, Kachel-, PV-Hawk- und Trainingshelfern bytegleich. Die abschließende CI am exakten finalen HEAD wird im Draft PR 9 belegt; technische Prüfungen ersetzen keine reale Windows-10-/Fachabnahme.

[Befund und Hashs](evidence/pv-yolo-context-repair-2026-12-11.json) · [24 Ausschnitte](evidence/pv-yolo-context-public-repair-24-qualification.json) · [Quellbeleg](evidence/pv-yolo-context-repair-2026-12-11-sources.zip).
