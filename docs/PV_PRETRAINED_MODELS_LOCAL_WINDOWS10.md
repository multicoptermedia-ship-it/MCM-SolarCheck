# Vortrainierte RGB-Modelle im lokalen SolarCheck-Vergleich

## Aktualisierung 11.12.: Erweiterter Bildkontext

Neuer gesonderter Knopf **„KI mit erweitertem Bildkontext vergleichen“** im gespeicherten PV-Ausschnitt. Vorhandenes s-Modell auswählen; das vorbereitete n-Modell im selben Ordner wird für die Kontextauswahl weiterverwendet. Eigene Kontextberichte erhalten die bisherigen Ergebnisse. [Bedienung, Auswahlregel, öffentliche Prüfung und Grenzen](PV_YOLO_CONTEXT_REPAIR_2026-12-11.md). Der reale Nullfall ist noch lokal zu prüfen; keine automatische Übernahme oder neue Trainings-/DSM-Voraussetzung.

## Aktualisierung11.12.: Leeres Ergebnis erklären

Der reale n-Vergleich lieferte8Vorschläge und traf keinen der11gespeicherten Teilumrisse. Der s-Bericht meldet0Vorschläge; der Nutzer bestätigt ausschließlich gelbe gespeicherte Vergleichsumrisse. Das ist keine belegte Verbesserung der Modulerkennung. In beiden älteren Berichten war`diagnostics:null`; daraus lässt sich die Ursache des leeren Ergebnisses nicht bestimmen.

Die neue Fassung speichert und zeigt die bereits berechneten Zwischenzähler:

| Stufe | Bedeutung |
| --- | --- |
| `post_nms_instances` | Instanzen nach der bestehenden Modellschwelle0,25und Box-NMS0,7; keine Zahl aller internen Netzhypothesen. |
| `accepted_outlines` | Nach Masken-/Viereckprüfung verbliebene Umrisse; Verwerfungen nach klein/leer, Rand, Füllung und Geometrie/Dubletten getrennt. |
| `output_outlines` | Nach Kachelkanten, Kachelgültigkeit und kachelübergreifender Geometrie-/Dublettenprüfung verblieben. |
| `filtering.final_outlines` | Endgültige Vorschläge nach äußerer Geometrie-/Dubletten- und RGB-NoData-Prüfung. |

Die Zähler müssen sich vollständig aufaddieren und dieselbe endgültige Anzahl wie der Bericht ergeben. Die kopierten Kennzahlen enthalten nur feste aggregierte Zahlen, keine Bilder/Pfade/Koordinaten. Gewichte, Eingangsraster, Schwellen, Umrisse und Anzahl bleiben unverändert. Kein Training oder zusätzlicher Modellaufruf pro Vergleich. Alte gespeicherte Berichte bleiben lesbar; fehlende Zwischenzahlen werden nicht alsNullen erfunden. Sie lassen sich erst bei einem neuen Vergleich erfassen.

**Nächster Schritt:** Neue Zählerfassung öffnen, vorhandene Umgebung/Modellbeschreibungen weiterverwenden und den s-Vergleich einmal im gespeicherten Ausschnitt ausführen. Anschließend die neuen KI-Kennzahlen kopieren. Keine weitere Lernvorbereitung oder Annotation erforderlich. Ein Vergleich allein mit alten gespeicherten Ergebnissen erzeugt keine neuen Zähler.

**Richtiger Einstieg:** Das gesonderte Vergleichsfenster direkt über`MCM_SolarCheck_THERMAL_RGB_VERGLEICH.py --source <ursprünglicher Thermal-Lauf mit job.json>` öffnen. Dort heißt der Knopf **„PV-Modulgrenzen und Entwurfs-IDs prüfen“**. Dieser Weg ist kein Menüpunkt des MCM-Hauptfensters. Neue Quellfassung unter eigenem festen Versionspfad verwenden; alte festgeheftete MicMac-Startdateien öffnen einen anderen Programmstand.

Technisch geprüft:69gezielteFälle einschließlich16neuerFälle, beide tatsächlichen Gewichte aufsynthetischenGeoTIFFs, Nullerkennung/Filterverwerfung/Speicherung/Wiederöffnung und Altberichte. Öffentliche033-Kontrollansicht mit beiden echten Modellen: Polygone und Scores vor/nach der Zählung exakt gleich(n8/s7); dies ist eine Verhaltensgegenprobe auf einer bereits verwendeten Entwicklungsansicht, keine neue Genauigkeitsmessung. [Beleg](evidence/pv-yolo-counts-2026-12-11.json). Neue feste Quellfassung: [`c85463f1`](https://codeload.github.com/multicoptermedia-ship-it/MCM-SolarCheck/zip/c85463f1b17c57bc7d2f505f2d6b8fccb10be2ae), 4100140Bytes, SHA256`c523625ad9ebe56117da2b548c731b3bcd102ce0d21e0b203a45370264bc2750`; alle1807Git-Dateien/736Runtime-Dateien remote bytegleich. Nachfolgende Übergabeänderung nur Dokumentation; abschließende exakteHEAD-CI sieheDraftPR9.


Die veröffentlichten **CVUT-YOLOv8n- und -s-Instanzmodelle** sind jetzt mit dem vorhandenen lokalen KI-Modellvergleich verbunden. Das ist eine technische Einbindung, noch kein Nachweis besserer Erkennung auf dem Kundendach. Modelle und Ergebnisse bleiben getrennt; kein Zusammenführen von Gewichten, kein Training, keine automatische Übernahme von Vorschlägen.

## Bestandskorrektur zur Recherche

PV-Hawk wurde für Videos entwickelt; seine Einzelbildsegmentierung ist jedoch bereits seitNovember inSolarCheck eingebunden. RGB-Gewichte, offizielle720/1280-Vorverarbeitung und isolierterCPU-Pilot sind vorhanden. Der lokale19.11.-Befund lieferte18Vorschläge und traf3von8gespeicherten Teilreferenzen; die Qualität war unzureichend. Derselbe unveränderte Test wird nicht als neue Entwicklung oder notwendige Nutzerwiederholung angeboten. Es wird keine Video-/Tracking-/SfM-Kette übernommen. [Bisheriger PV-Hawk-Weg](PV_HAWK_CPU_PILOT_WINDOWS10.md).

Der bisher im lokalen Vergleich als„CVUT-Kandidat“ angebotene Detektor ist ein älterer **U-Net-Kandidat**. Die neueren veröffentlichten **YOLO-Instanzgewichte** waren bisher nur im öffentlichen Forschungsweg angeschlossen. Diese Verbindungslücke ist jetzt geschlossen. Die [vorige Recherche](PV_PRETRAINED_MODELS_2026-12-10.md) hat den vorhandenen PV-Hawk-Stand nicht ausreichend berücksichtigt; dieser Bestandsabgleich hat Vorrang.

## Einmal bereitstellen – vorhandene Umgebung und vorhandenes Paket

1. Neue SolarCheck-Quellfassung mit dem bisherigen ZIP-/Schritt115-Startweg öffnen. Im gespeicherten RGB-/Thermal-Vergleich die **PV-Modul-Entwürfe** öffnen.
2. **„Vortrainierte YOLO-Modelle bereitstellen (ohne Training)“** anklicken. Die vorhandene Datei **`E:\SolarCheck-RGB-Lernversuch\runtime.LOCAL.json`** auswählen. Sie muss zur bereits fertig eingerichteten getrennten RGB-Umgebung gehören; nicht den Thermal-Projektordner wählen.
3. Die bereits gefundene **`PV_module_segmentation_dataset.zip`** auswählen. Nur die beiden bekanntenRGB-Gewichtsmitglieder werden gelesen; kein Bild-/Annotationsimport. Eine einzelne ursprüngliche `.pt`-Datei bereitet nur die dazu passende Variante vor.
4. Nach erfolgreicher technischer Modellprobe liegen neben`runtime.LOCAL.json` die Dateien **`cvut-yolov8n-rgb.LOCAL.json`** und **`cvut-yolov8s-rgb.LOCAL.json`**. Kein neuer Installationslauf, keine neuen Lernmasken und kein Training sind dafür erforderlich. Die eigentliche Inferenz verwendet ausschließlich das vorhandene eigene`env` dieses Ordners.

Wenn dieser Ordner nicht bereit ist, wird keine neue Umgebung automatisch installiert. Der vorhandene[RGB-Umgebungsweg](PV_RGB_LERNTECHNIK_WINDOWS10.md) bleibt erhalten. Der ursprüngliche Fehler mit einer gespeicherten Trainingsregion ist für diesen Erkennungsweg nicht relevant: Hier werden keine Trainingsregionen ausgewählt.

Gleichwertig aus dem neuen Quellordner, ohne weitere Dateiauswahl:

```powershell
& 'F:\MCM-SolarCheck\.venv\Scripts\python.exe' '.\scripts\MCM_SolarCheck_YOLO_MODELLE.py' --runtime-prefix 'E:\SolarCheck-RGB-Lernversuch' --weights 'VOLLSTAENDIGER_PFAD\PV_module_segmentation_dataset.zip'
```

Der Platzhalter ist der tatsächliche Pfad zum bereits vorhandenen Paket. Kein `python -c` und keine komplizierte PowerShell-Anführungszeichenfolge erforderlich.

## Danach denselben gespeicherten Ausschnitt vergleichen

1. Vorhandenen überschaubaren RGB-Ausschnitt wählen. Bereits gespeicherte passende Umrisse verwenden; mindestens einer muss als**„Umriss passt“**gespeichert sein. Es ist keine weitere Pflichtannotation nötig. Nicht zuerst wieder die ganze Dachfläche oder DSM-Suche starten.
2. **„KI-Modellvergleich starten (lokal)“** anklicken und`cvut-yolov8n-rgb.LOCAL.json`auswählen. Der vorhandene Vergleich zeigt gespeicherte Umrisse gelb und KI-Vorschläge grün.
3. Ergebnis schließen, denselben Ausschnitt mit`cvut-yolov8s-rgb.LOCAL.json`prüfen. Beide Ergebnisse werden unter eigenem Dateinamen gespeichert; vorhandene PV-Hawk-, U-Net-, ONNX- und DSM-Berichte sowie manuelle Umrisse bleiben erhalten.
4. **„Gespeicherten KI-Vergleich öffnen“** bietet n und s getrennt an. Wiederöffnung lädt weder Gewichte noch einen neuen Erkennungslauf. **„KI-Kennzahlen kopieren“** enthält die feste Modellkennung`published_yolov8n_rgb`oder`published_yolov8s_rgb`, keine Bilder/Pfade/Koordinaten.

Für die nächste Bewertung zählen ganze passende Grenzen, fehlende Module, verschobene/zu kleine/geteilte Umrisse und Laufzeit. Zusätzliche Vorschläge sind bei einer unvollständigen Teilreferenz nicht automatisch Fehlfunde. Höhere Konfidenz oder mehr Vorschläge bestätigen keine bessere Erkennung. Die eigentliche Kundendachprüfung ist noch offen und bleibt auf dem Windows10-Rechner.

## Technischer Umfang und Beleg

Die alten vortrainierten RGB-Gewichte bleiben unverändert: n6806691Bytes/SHA`e464ffde55d91727b19c8690706d79b70a3deb2398d7d564bb7a0a2656fea6e6`, s23896931Bytes/SHA`549c6d78ba9e44cfd3936062fa74510468ae57bdb91c5fa9116a5662d999674f`. Sie werden über den bestehenden passiven Tensorimport in die qualifizierte Standardarchitektur geladen, nicht als beliebige serialisierte Python-Modelle ausgeführt. Publikation einer Modellbeschreibung erst nach erfolgreicher Qualifikation aller angeforderten Modelle; fremde bestehende Gewichte/Beschreibungen werden nicht überschrieben.

Vorhandene Torch2.15.0+cpu/Ultralytics8.1.29-Umgebung, RGB-Kachelplanung1024→256mit50%Überlappung, Decoder, Projektionsvierecke, Originalpixel-Zuordnung und globale Dublettenprüfung werden wiederverwendet. Maximal2048×2048Originalpixel/neunKacheln pro Vergleich. Dieses ausdrücklich benannte Eingabeprofil ist noch keine qualifizierte optimale Maßstabswahl. Keine neue Modellarchitektur, Schwellenoptimierung, Photogrammetrie oder DSM-Voraussetzung.

20neue Vertrags-/GUI-/echteGewichtsfälle innerhalb128gezielten erfolgreichenTests; darunter beide veröffentlichtenModelle im echtenUnterprozess aufsynthetischenGeoTIFFs, Speicherung/Wiederöffnung ohneModell, Fehlererhalt, unveränderte Quellen undReviews. Zusätzliche Sichtprobe1200×820 zeigt alleBedienelemente lesbar. Windows-CI am endgültigenHEAD wird separat belegt; Linux-/Windows-Server-Tests ersetzen keine Windows10-Feldabnahme. [Prüfbeleg](evidence/pv-pretrained-local-2026-12-10.json).

YOLO11- und Gruppenflächenmodelle aus der Recherche bleiben bis zur passenden Einzelmodul-/Quellenqualifikation zurückgestellt. Modell-/Daten-/Code-/Ultralyticsrechte sind getrennt zu behandeln. Kundendaten bleiben lokal, Modelle gehen nicht inGit. **Unvollständig:280von287Bildern**, GeoTIFF-Tags, Paarimport-Sperre und alle Fachfreigaben bleiben erhalten.

## Feste Quellfassung des ersten Vergleichs ohne Zwischenzähler

Quelle **`8f3e9274910cc272cfe8b66c8e64dd884e9c5b4c`**: [SolarCheck-Quell-ZIP](https://codeload.github.com/multicoptermedia-ship-it/MCM-SolarCheck/zip/8f3e9274910cc272cfe8b66c8e64dd884e9c5b4c), 4091806Bytes, SHA256`7849d3e376dffdcaea5b887c5f006b5c4e8c3675422985d338eb5828afa481ed`. Alle1806Git-Dateien einschließlich736Runtime-Python-Dateien nach Download bytegleich geprüft. Nachfolgende Übergabeänderung nur Dokumentation; abschließende exakteHEAD-CI inDraftPR9 separat belegt.
