# Problemstellen im gespeicherten PV-Ausschnitt gezielt prüfen

28.–29.11.2026 · PV-AI-EXCEPTION-LOCAL-01 · [Aktueller Entwicklungsstand](AKTUELLER_ENTWICKLUNGSSTAND.md).

Der lokale Korrekturweg ist technisch implementiert und mit synthetischen Daten geprüft. Der Nutzer hat den bisherigen lokalen Prüfweg ausgeführt. Die neue Orientierungshilfe ist synthetisch geprüft; ihre Windows10-Sichtabnahme und fachlich qualifizierte Erkennungsqualität bleiben offen. Kein neues Modell, Training, Matching oder Orthofoto erforderlich. Vorhandene RGB-/Thermal-Dateien, eigene Thermalposen, GeoTIFF-Tags und Paarimport-Sperre bleiben erhalten. Die echte Teilvorschau bleibt **„unvollständig: 280 von 287 Bildern“**; kleinere synthetische Tests benutzen entsprechend kleinere Bildzahlen.

## Einstieg mit der aktualisierten Testversion

1. Den bereits gespeicherten RGB-/Thermal-Sichtvergleich öffnen, anschließend die gespeicherten PV-Modul-Entwürfe. Vorherige Beurteilung des Vergleichs muss lokal als passend gespeichert sein. Keine neue Detektion starten, um gespeicherte Prüfungen wieder zu öffnen.
2. Falls Modulumrisse oder Notizen geändert wurden, zuerst **„Modul-Entwürfe und Prüfung lokal speichern“**. Dann **„Problemstellen gezielt prüfen“** öffnen. Der Knopf bleibt bedienbar und zeigt bei fehlender Speicherung den konkreten Grund. Ein laufender KI-Vergleich muss zuvor beendet/abgebrochen sein.
3. Die Liste startet mit **offenen und weiterhin unklaren Problemstellen**. Wahlweise auf einen Ausschnitt begrenzen oder bereits bearbeitete Bereiche einblenden. Ziel, Prüfgrund und lokaler Stand stehen in der Tabelle. Beim Auswählen erscheint **direkt rechts in demselben Fenster das RGB-Bild** der Stelle: ausgewählter Umriss orange mit dunklem Kontrastrand, übrige aktive Entwürfe grau. Ausschnittnummer und lokale ID im Bildtitel passen zur gewählten Tabellenzeile. Das Bild zeigt automatisch die Stelle und ihre Nachbarschaft. **„Ausschnittübersicht“** zeigt ihre Lage im gesamten gespeicherten Ausschnitt; **„Problemstelle vergrößern“** kehrt zum Detail zurück. Die Trennlinie zwischen Liste und Bild lässt sich verschieben; das Fenster lässt sich maximieren. **„Nächste Problemstelle“** und **„Liste aktualisieren“** wenden die Filter auf den geänderten Arbeitsstand an.
4. Für die Orientierung genügt die automatische RGB-Ansicht neben der Liste. Für den zusätzlichen Sensorvergleich **„RGB / Thermal anzeigen“** nutzen. Das ist der umschließende Ausschnitt in den bestehenden GeoTIFF-Koordinaten, mit Überblendung und Zoom; keine neue Sensorregistrierung/Temperaturkalibrierung. Bei einer Modul-Zeile öffnet **„Umriss korrigieren“** den vorhandenen maximierbaren Editor mit hervorgehobenem Umriss, nativen Ecken und Zoom. **„Modul ergänzen“** erstellt einen offenen lokalen Entwurf. **„Umriss löschen“** entfernt nur den ausgewählten Entwurf aus der aktiven Ansicht; die ID bleibt reserviert und kann im bisherigen PV-Fenster über die gelöschten Umrisse wiederhergestellt werden.
5. Bei einer nicht sicher erkennbaren Stelle **„Unklaren Bereich markieren“** wählen und vier Bereichsecken setzen. Auch ein Ausschnitt ohne jeden Kandidaten lässt sich so bearbeiten. Die Bereichsgrenze ist **kein Modulumriss und keine Lernmaske**. Keine unsichtbaren Modulecken erraten.
6. Für Module gelten die vorhandenen Zustände **Offen / Umriss passt / Verwerfen**. Für markierte Bereiche und den gesamten Ausschnitt gibt es **Offen / Bearbeitet / Weiter unklar**, jeweils mit lokaler Notiz bis1000Zeichen. Eine Bereichsbeurteilung bestätigt weder Modulzahl noch vollständige Abdeckung oder geometrische Genauigkeit. Unauflösbare Fälle ausdrücklich offen oder weiter unklar lassen.
7. **„Problemstellen und Modulprüfung lokal speichern“** sichert den gesamten lokalen Stand. Danach schließen und erneut über die gespeicherten PV-Entwürfe öffnen. Ohne weiteres Speichern schließen verwirft nur die seit der letzten Speicherung vorgenommenen Änderungen. Frühere gespeicherte Entscheidungen bleiben erhalten.
8. Optional **„Gespeicherte Problemstellen-Kennzahlen kopieren (ohne Bilder und Pfade)“** verwenden. Dafür muss der sichtbare Stand gespeichert sein. Kopiert werden nur aggregierte Zähler/Status und feste Hinweise, keine Bilder, Koordinaten, Dateipfade, Modul-IDs, Notizen oder Quellhashs. Nach Wiederöffnung müssen die Kennzahlen identisch sein. Freigabeflags bleibenfalse; keine Erkennungsquote aus diesen Zahlen ableiten.

## Vorhandenen Vergleich mit der neuen Quelle starten

Die aktualisierte Quelle in einen eigenen Ordner entpacken, vorhandene Python-Umgebung und private Projektdaten beibehalten. Aus PowerShell kann der bisherige Vergleichseinstieg gestartet werden; Pfade werden nur lokal abgefragt:

```powershell
$solarCheckRoot = (Read-Host 'Vollständiger Pfad zum entpackten neuen Quellordner').Trim().Trim('"')
$solarCheckThermalRun = (Read-Host 'Vollständiger Pfad zum vorhandenen Thermal-Ausgangslauf').Trim().Trim('"')
$solarCheckCompare = Join-Path $solarCheckRoot 'scripts\MCM_SolarCheck_THERMAL_RGB_VERGLEICH.py'
if (-not (Test-Path -LiteralPath $solarCheckCompare -PathType Leaf)) { throw 'Entpackten Quellordner prüfen.' }
& 'F:\MCM-SolarCheck\.venv\Scripts\python.exe' $solarCheckCompare --source $solarCheckThermalRun
```

Die Schreibweise des gespeicherten Ausgangspfads beibehalten, insbesondere den Laufwerksbuchstaben (z.B. `F:`). Beim bestätigten Windows10-Start öffnete die genaue Schreibweise den Vergleich; `f:` wurde vom vorhandenen Verweis nicht erkannt. Keine Verweis-/Prüfdateien löschen oder von Hand ändern.

Den bereits benutzten Thermal-Ausgangslauf wählen; der Einstieg lädt die fertige Teilvorschau und den gespeicherten RGB-Vergleich. Er startet keine neue Berechnung. Keine Bilder oder privaten Pfade hier mitteilen. Der vollständige Befehl benutzt den vorhandenen F:-Python und installiert nichts.

## Was die Prüfhinweise leisten

Das feste lokale Profil verwendet Überlappung/enthaltene Teilflächen, Nähe zum Ausschnittrand, niedrigen Modellwert und noch nicht beurteilte manuelle Änderungen. Auch hohe Scores können einen Überlappungshinweis auslösen. Die Schwellen sind **nicht fachlich validiert**; ein Hinweis ist keine automatische Ablehnung und ein fehlender Hinweis keine Annahme. Bereits passende, verworfene oder gelöschte Entwürfe werden nicht allein wegen ihres Scores erneut als Problem angeboten. Ihre Notizen/Entscheidungen bleiben erhalten.

Eine Liste von1000regelmäßigen Entwürfen wird nicht in1000Pflichtprüfungen umgewandelt. Die Zahl aller noch offenen Entwürfe bleibt trotzdem sichtbar; außerhalb der Liste bleiben sie fachlich ungeprüft. Zusätzlich hat jeder gespeicherte Ausschnitt einen zunächst offenen Bereichs-Prüfhinweis. Ein leerer Ausschnitt heißt **„keine aktiven Vorschläge, weiterhin ungeklärt“**, nicht „keine Module vorhanden“. Die Liste kann übersehene Module nicht vollständig finden und erfindet keine fehlenden physischen Modul-IDs.

Ändern sich Modulumrisse, lokale Modulentscheidungen, Löschstatus oder markierte Bereiche, wird eine frühere erledigte Bereichsbeurteilung bei abweichendem Modulstand wieder **Offen**. Der vorherige gespeicherte Stand und die Notiz bleiben erhalten. Eine reine Notizkorrektur am Modul gilt nicht als neue Geometrie. Passende Modulentscheidungen anderer Einträge werden nicht geändert.

## Speicherung, alte Versionen und Abbruch

Die vorhandene private Datei `pv-modules.LOCAL.json` im Teilvorschauordner enthält weiterhin die Modulprüfung und nun auch die Problemstellen. **Schema4** liest ältereSchemata1–3; ältere Programmversionen lehnen4 ab, damit neue Bereichsdaten nicht versehentlich verloren gehen. Nach Speicherung mit der neuen Version diese Version weiterverwenden. Keine SQLite-Migration oder zweite Bild-/Projektregistrierung. Max20Ausschnitte/2000Modulentwürfe/500markierte Bereiche; keine neuen bestätigten physischen IDs.

Der vorhandene atomare Dateiersatz veröffentlicht den vollständigen Prüfstand. Geänderte Raster blockieren die Speicherung; eine außerhalb des geöffneten Problemfensters geänderte Prüfdatei wird erkannt und nicht überschrieben. In diesem Fall Fenster schließen und neu öffnen. Abbrechen im Editor übernimmt keine neuen Ecken; Schließen ohne Speicherung verändert keine bisher gespeicherte Prüfdatei. Korrekturen, Löschungen und neue Bereiche werden beim Wiederladen nicht neu erkannt.

Problemstellen sind getrennt von der Lernvorbereitung. Sie werden nicht automatisch zu Trainingslabels oder Ignoremasken und lösen kein Kundentraining/Export aus. Eine Lernvorbereitung behält ihre eigene Vollständigkeits-/Quellstand-/Maskenprüfung. Keine automatische Modellübernahme, Qualitäts-/Abdeckungs-/Geometrie-/Celsiusfreigabe.

## Technische Prüfung

36neue synthetische Fälle prüfen innere Fragmente trotz hoher Scores,1000Entwürfe ohne1000Pflichtzeilen, Null-Kandidaten, Markierung ohne Lernmasken, Korrektur/Ergänzung/reversible Löschung/IDs, unveränderte passende Entscheidungen, Abbruch/Speichern/Wiederöffnung, neue/alte Schemata, Quelländerung/Dateikonflikt und Kennzahlen ohne private Inhalte. 141gezielte Modul-/Lern-/Masken-/Modellvergleichs-/Qt-Lebenszyklus-/Übergabeverträge sind insgesamt bestanden. Qt-Sichtprobe1280×800/900×650 zeigt lesbare Liste und erreichbare Knöpfe; nur erzeugte Raster. Die erste lokale Ausführung war durch zu wenig Cloud-Speicher blockiert. Alle öffentlichen Quellarchive bleiben SHA-geprüft in `/tmp/solarcheck-pvis-verified`; nur bytegleiche redundante Kopien und eigene fertige Testfixture-Dateien wurden entfernt. Ein temporärer lokaler pytest-Helfer entfernt abgeschlossene synthetische Fixture-Ordner nach dem Teardown; Produkt-Speicherprüfung/Behauptungen unverändert. CI führt die normalen Tests mit eigenem ausreichend großem Speicher aus.

Feste Testquelle **c465563c76cc23ba8d1c932af94092ff30c2c4ae**, [Quell-ZIP herunterladen](https://codeload.github.com/multicoptermedia-ship-it/MCM-SolarCheck/zip/c465563c76cc23ba8d1c932af94092ff30c2c4ae),3537203Bytes/SHA256 `44f8e69817c5b94b6f3c00fcc6344e45b54f6540162ec2feed31500761e70c3e`. Alle716Runtime-Python-Dateien und10Konfig-/Paketlisten gegen den Remote-ZIP bytegleich geprüft. Nachfolgende Änderung nur Übergabedokumentation; Runtime unverändert; finale exakte HEAD-CI im [Checkpoint](AKTUELLER_ENTWICKLUNGSSTAND.md)/DraftPR9 separat. Keine neue lokale Softwareinstallation nötig. Neue Feldqualität oder echte Windows10-Abnahme wird daraus nicht behauptet.

Zusätzlicher Lebenszyklusfall29.11.: Ein mit ungültiger Quelle abgewiesenes, bereits dem Elternfenster zugeordnetes Dialogobjekt kann sicher geschlossen werden. Die Quellenprüfung bleibt aktiv; kein leerer Prüfstand wird gespeichert.


**Orientierungshilfe29.11.2026 / PV-AI-EXCEPTION-LOCATE-UX-01:** Fünf neue synthetische GUI-Fälle prüfen tatsächliche orange Darstellung/Pixelzuordnung, Auswahl-/Übersichts-/Größenwechsel ohne Dateischreibzugriff, begrenztes Wiederverwenden desselben RGB-Ausschnitts, mehrere Ausschnitte mit lokalen IDs sowie leere/geänderte Quellen ohne veraltete Bildzuordnung. 146gezielte Vertrags-/Regressionstests bestanden. Qt-Sichtprobe1280×800/900×650 mit erzeugten Rastern lesbar. Native Umrisse/Quellpixel/Tags/Modell/Prüfdateiformat unverändert; keine neue Installation. Feste Bildansichtquelle/ZIP siehe oben; finale exakte HEAD-CI in DraftPR9 separat.
