# RGB-Lerntechnikversuch unter Windows10

Stand08.12.2026 · PV-LOCAL-RGB-LEARNING-01. **Eigener begrenzter Trainingslauf ohne DSM**, keine automatische Modellübernahme. Die vorhandenen drei geprüften Module genügen für diesen Technikversuch. Eine unabhängige Prüfung der Dach-/Anlagenerkennung ist das noch nicht.

## Was hinzugekommen ist

Der bestätigte lokale Stand enthält PyTorch2.15.0+cpu im CVUT-Pilot, dort aber kein Ultralytics. Die neue Vorbereitung erstellt deshalb eine **zusätzliche eigene Lernumgebung**, die vorhandene CPU-Pakete lesend verwendet und zusätzliche Trainingspakete nur im neuen Ordner installiert. SolarCheck/F:-Python, CVUT-Pilot, PV-Hawk, SQLite und bisherige Gewichte bleiben erhalten. Die Quellumgebung wird vorher/nachher anhand ihrer installierten Paketmetadaten geprüft. Diese Metadatenprüfung ist kein vollständiger Dateisystemvergleich.

Aus der aktuell gespeicherten begrenzten Lernvorbereitung werden getrennte ganze Modulinstanzen erzeugt. Außenbereich, ausgenommene und in einem Kontext angeschnittene Module bleiben ignoriert. Dieselben konservativen2×Reduktionsregeln wie im vorhandenen Zahlenadapter werden verwendet, bei größeren Kontexten mehrfach. Die private Vorbereitung erhält keinen falschen PVIS-/Öffentlichkeitsstatus. Abgeleitete RGB-/Maskenarrays werden ausschließlich im neuen lokalen Versuchsordner gespeichert; keine Bild-/Gewichtsübertragung.

Ausgangspunkt sind die bereits bereitgestellten **öffentlichen CVUT-RGB-YOLOv8n-Gewichte**, nicht ein neu initialisiertes Netz oder eine Wiederholung des gescheiterten Vierkanal-U-Net-Laufs. Nur der Vorhersagekopf wird mit16SGD-Updates bearbeitet; Backbone, BatchNorm und DFL bleiben eingefroren. Direkte Gradienten aus ignorierten Ausgaben werden geprüft. Die kleine Sitzung hat höchstens20Minuten Trainingsbudget zuzüglich Datenprüfung, Vorher-/Nachher-Auswertung und Speicherung. Kein automatischer Nacht- oder Wiederholungslauf.

## Feste Startfassung

Quelle `f9c0b2482134d858efe4e634152a865f690d62bd`, ZIP3942826Bytes, SHA256 `a262693ea8a068836ed415a0c28c651160837e0cc01615028332051eedd50eed`. Alle1793Git-Dateien einschließlich734Runtime-Python-Dateien gegen die veröffentlichte ZIP bytegleich geprüft. Abschließende exakte HEAD-CI separat im Checkpoint; Windows10-Nutzerprobe noch offen.

Diesen Block einmal in PowerShell ausführen. Er lädt nur den Quellcode, richtet anschließend ausdrücklich die eigene Lernumgebung ein und öffnet den lokalen Trainingsstart. Die beiden Dateiauswahlen sind unten erklärt.

```powershell
$ErrorActionPreference = 'Stop'
$rgbCommit = 'f9c0b2482134d858efe4e634152a865f690d62bd'
$rgbStart = Join-Path 'E:\SolarCheck-RGB-Lernstart' $rgbCommit
New-Item -ItemType Directory -Force -Path $rgbStart | Out-Null
$rgbZip = Join-Path $rgbStart 'SolarCheck-source.zip'
Invoke-WebRequest -UseBasicParsing -Uri "https://codeload.github.com/multicoptermedia-ship-it/MCM-SolarCheck/zip/$rgbCommit" -OutFile $rgbZip
if ((Get-FileHash -Algorithm SHA256 $rgbZip).Hash.ToLowerInvariant() -ne 'a262693ea8a068836ed415a0c28c651160837e0cc01615028332051eedd50eed') { throw 'QuellZIP-Pruefsumme stimmt nicht.' }
Expand-Archive -LiteralPath $rgbZip -DestinationPath $rgbStart -Force
$rgbSource = Join-Path $rgbStart "MCM-SolarCheck-$rgbCommit"
& 'F:\MCM-SolarCheck\.venv\Scripts\python.exe' (Join-Path $rgbSource 'scripts\MCM_SolarCheck_RGB_LERNUMGEBUNG.py') --prepare-local-runtime --prefix 'E:\SolarCheck-RGB-Lernversuch' --reuse-python 'E:\SolarCheck-CVUT-KI-Pilot\env\Scripts\python.exe'
if ($LASTEXITCODE -ne 0) { throw 'Lernumgebung noch nicht bereit; Diagnoseblock mitteilen.' }
& 'F:\MCM-SolarCheck\.venv\Scripts\python.exe' (Join-Path $rgbSource 'scripts\MCM_SolarCheck_RGB_LERNEN.py') --train-local --runtime-prefix 'E:\SolarCheck-RGB-Lernversuch'
```

Später nur denselben Versuch fortsetzen/wiederöffnen, ohne Quell- oder Paketeinrichtung:

```powershell
& 'F:\MCM-SolarCheck\.venv\Scripts\python.exe' 'E:\SolarCheck-RGB-Lernstart\f9c0b2482134d858efe4e634152a865f690d62bd\MCM-SolarCheck-f9c0b2482134d858efe4e634152a865f690d62bd\scripts\MCM_SolarCheck_RGB_LERNEN.py' --train-local --runtime-prefix 'E:\SolarCheck-RGB-Lernversuch'
```

## Einmalige getrennte Einrichtung

Eine fest geprüfte Quellfassung wird mit ihrem Download-/Startblock im Projekt-Checkpoint und in der Übergabe genannt. Die Python-Dateien aus dieser Fassung verwenden, ohne die bestehende Anwendung neu zu installieren.

In PowerShell mit dem vorhandenen F:-App-Python aus dem Ordner der neuen Quellfassung:

```powershell
& 'F:\MCM-SolarCheck\.venv\Scripts\python.exe' '.\scripts\MCM_SolarCheck_RGB_LERNUMGEBUNG.py' --prepare-local-runtime --prefix 'E:\SolarCheck-RGB-Lernversuch' --reuse-python 'E:\SolarCheck-CVUT-KI-Pilot\env\Scripts\python.exe'
```

Dieser ausdrücklich gestartete Schritt benötigt Internet für zusätzliche Bibliotheken. Er lädt keine Modellgewichte oder Bilder. Die bestehende Torch-CPU-Installation wird wiederverwendet; eine eventuell fehlende passende Torchvision-CPU-Bibliothek und die festgelegten Trainingsabhängigkeiten/Ultralytics8.1.29 werden nur im neuen Kind-Python ergänzt. Der vorhandene Pilot ist kein Installationsziel. Bei einem Fehler endet die Einrichtung mit einem festen Diagnoseblock, beginnt kein Training und entfernt keine alten Umgebungen. Das ausführliche Installationsprotokoll bleibt lokal unter `E:\SolarCheck-RGB-Lernversuch\setup.LOCAL.log`; nur den Diagnoseblock mitteilen.

Erfolg: `check=solarcheck-local-rgb-runtime-1`, `status=ready`, `source_metadata_unchanged=true`. Die Umgebung ist für den Versuch bereit; `training_started=false` ist an dieser Stelle richtig.

## Den lokalen Versuch starten

Die begrenzte Lernvorbereitung im vorhandenen Fenster zuerst **lokal speichern**. Der aktuelle Bericht mit3Lernmodulen/8ausgenommenenUmrissen und Begrenzungtrue ist der vorgesehene Stand; Kennzahlen allein ersetzen die Speicherung und sichtbare Vollständigkeitsprüfung nicht. Danach andere Lern-/Korrektursitzungen schließen.

```powershell
& 'F:\MCM-SolarCheck\.venv\Scripts\python.exe' '.\scripts\MCM_SolarCheck_RGB_LERNEN.py' --train-local --runtime-prefix 'E:\SolarCheck-RGB-Lernversuch'
```

Es erscheinen zwei vorhandene Windows-Dateiauswahlen:

1. Den **ursprünglichen Thermal-Projektordner mit `job.json`** auswählen, über den der gespeicherte RGB-Vergleich und die Lernvorbereitung geöffnet wurden; nicht den darunterliegenden `thermal-partial-…`-Vorschauordner. Er wird nur als vorhandener Projektverweis genutzt; das Training bekommt ausschließlich RGB-Pixel. Keine Thermal-/DSM-Neuberechnung.
2. Beim ersten Start das bereits vorhandene **`PV_module_segmentation_dataset.zip`** oder daraus die zugehörige RGB-YOLOv8n-`best.pt` wählen. Nicht die ältere U-Net-Datei oder YOLO-s-Variante auswählen. Aus dem ZIP wird nur das feste RGB-n-Mitglied gelesen, keine enthaltenen Fotos importiert oder ausgeführt. Größe/SHA werden gegen die bereits geprüfte Referenz verglichen; serialisierter fremder Modellcode wird nicht ausgeführt. Diese Auswahl entfällt bei späterer Wiederverwendung des korrekt gespeicherten Ausgangsgewichts.

Der zuletzt gewählte gespeicherte Trainingsausschnitt wird verwendet, sofern er eine aktuelle Trainingsvorbereitung hat. Bei genau einer passenden Vorbereitung wird diese gewählt. Bei mehreren ohne passenden aktiven Ausschnitt endet der Start mit `SELECT_ONE_SAVED_TRAINING_REGION`; dann im vorhandenen PV-Fenster den gewünschten Ausschnitt wählen/lokal speichern oder `--region` mit dem bereits lokal bekannten Schlüssel setzen. Ungeprüfte Vorschläge, veraltete Masken, ein Validierungs-/Testdatenteil oder bekannte Pixel mit NoData werden nicht still trainiert.

Im Terminal erscheinen „Lernspeicherpunkt“ und ein Abschluss-JSON. Die Auswertung nennt echte Modellvorhersagen vor und nach dem Training. Ganze Modulmasken werden bei IoU50/75 einmalig zugeordnet. **Dieselben Trainingsbilder werden erneut betrachtet** (`evaluation_kind=resubstitution_on_training_contexts`, `independent_test=false`). Überlappende Lernkontexte können dasselbe Modul mehrfach als Beobachtung enthalten; die Summen sind keine physische Modulzahl. `source_module_outlines` nennt die Zahl der ursprünglichen geprüften Umrisse.

## Ergebnis ansehen und wiederöffnen

Ergebnisse bleiben unter `E:\SolarCheck-RGB-Lernversuch\local-runs` lokal. Es gibt eigene Ausgangsgewichte, Eingabearrays, versionierte Speicherpunkte und einen als nicht freigegeben gekennzeichneten Kandidaten. Bestehende Modelle werden nicht ersetzt (`model_updated=false`).

Den fertigen Vergleich öffnen:

```powershell
$rgbActive = Get-Content -LiteralPath 'E:\SolarCheck-RGB-Lernversuch\local-runs\active.LOCAL.json' -Raw -Encoding UTF8 | ConvertFrom-Json
Invoke-Item -LiteralPath (Join-Path $rgbActive.job 'comparison.LOCAL.png')
```

Vier Spalten: **RGB**, **geprüfte Referenz**, **Vorher**, **Nachher**. Magenta ist ignoriert. Die Referenzspalte ist keine KI-Vorhersage. Bitte den Abschluss-JSON und zunächst eine kurze Sichtbeurteilung mitteilen; keine privaten Dateien hochladen.

Gespeicherten Kennzahlenbericht erneut lesen, ohne Torch, Training oder neue Inferenz:

```powershell
$rgbActive = Get-Content -LiteralPath 'E:\SolarCheck-RGB-Lernversuch\local-runs\active.LOCAL.json' -Raw -Encoding UTF8 | ConvertFrom-Json
& 'F:\MCM-SolarCheck\.venv\Scripts\python.exe' '.\scripts\MCM_SolarCheck_RGB_LERNEN.py' --show $rgbActive.job
```

## Abbruch und Fortsetzung

Strg+C beendet den eigenen Versuch; der letzte vollständig veröffentlichte Speicherpunkt bleibt erhalten. Alle4Updates werden Gewichte und RNG-Zustand geschrieben. Ein während eines Updates unterbrochener Teil wird verworfen; neu gestartet wird vom letzten vollständigen Stand. Derselbe Startbefehl mit demselben gespeicherten Ausschnitt und Ausgangsgewicht setzt ihn fort. Ein fertiger Versuch wird nur wieder geöffnet und nicht erneut trainiert. Parallele Einrichtung/Trainingsstarts werden durch die vorhandene OS-Prozesssperre abgewehrt. Quelldateien/Lernvorbereitung während des Laufs nicht verändern; geänderte Snapshots werden abgewiesen, alte Resultate nicht überschrieben.

## Aussage und Nachweise

16Updates mit3Modulen prüfen zuerst Datenfluss, Ignore-Vertrag, Optimierung und Speichern/Wiederladen. Eine bessere Anlagenzählung ist damit nicht zugesichert. Getrennte Prüfbilder und anschließend fremde Anlagen bleiben für eine Qualitätsaussage erforderlich. Ein erfolgreiches RGB-Nachtraining beweist nicht, dass die DSM-Auflösung die bisherige Fehlerursache war.

Die fremde Ultralytics-Referenz steht unter AGPL3, die ursprünglichen Gewichts-/Datenbedingungen sind gesondert behandelt. Dieser lokale Forschungsversuch ist keine Produkt-/Weitergabefreigabe. Kundenbilder bleiben lokal, reservierte öffentliche Testanlage024 bleibt ungelesen. Thermal weiterhin **unvollständig:280von287**, Tags und reguläre Paarimport-Sperre unverändert.

Nachgewiesen:98gezielte Vertrags-/Regressionsfälle grün;9echte CPU-Referenzfälle einschließlich neuer16-Update-Abbruch/Fortsetzung und identischem Endzustand wie beim ununterbrochenen Lauf grün. Getrennte Laufzeiteinrichtung mit unveränderten Quell-Paketmetadaten geprüft. Voller Eltern-/Kind-CLI-Weg mit veröffentlichten RGB-PV-Gewichten und drei **synthetischen** Modulen bestanden; Kandidatengewichte verändert, eingefrorene Parameter erhalten, nach Laden dieselben Vorhersagen. Auf diesem künstlichen Bildsatz blieb die Trefferzahl unverändert; keine Feldverbesserung behaupten. Quellen/Reviews blieben bytegleich. Abschließende exakte HEAD-CI und Quell-ZIP-Pin separat im Checkpoint, reale Windows10-Nutzerprobe noch offen.
