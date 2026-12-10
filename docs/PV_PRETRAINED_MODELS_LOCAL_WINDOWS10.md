# Vortrainierte RGB-Modelle im lokalen SolarCheck-Vergleich

Stand10.12.2026 · PV-PRETRAINED-LOCAL-01 · [Checkpoint](AKTUELLER_ENTWICKLUNGSSTAND.md)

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

## Feste Quellfassung

Quelle **`8f3e9274910cc272cfe8b66c8e64dd884e9c5b4c`**: [SolarCheck-Quell-ZIP](https://codeload.github.com/multicoptermedia-ship-it/MCM-SolarCheck/zip/8f3e9274910cc272cfe8b66c8e64dd884e9c5b4c), 4091806Bytes, SHA256`7849d3e376dffdcaea5b887c5f006b5c4e8c3675422985d338eb5828afa481ed`. Alle1806Git-Dateien einschließlich736Runtime-Python-Dateien nach Download bytegleich geprüft. Nachfolgende Übergabeänderung nur Dokumentation; abschließende exakteHEAD-CI inDraftPR9 separat belegt.
