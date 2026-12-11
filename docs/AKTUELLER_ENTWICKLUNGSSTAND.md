# AKTUELLER ENTWICKLUNGSSTAND – MCM-SolarCheck

**Verbindlicher Erstlesepunkt. Zusätzlich [AGENTS.md](../AGENTS.md), [Anforderungen](ANFORDERUNGEN_ORTHOFOTO_CODEX.md) und [GeoTIFF-Ablauf](EXTERNES_RGB_ORTHOFOTO_GEOTIFF.md) lesen. Neueste Nutzeranweisung hat Vorrang.**

## Auftrag und Grenzen

Ziel: **ein RGB-Orthofoto und ein Thermal-Orthofoto**, georeferenzierte 2D-GeoTIFFs, danach automatische PV-Modulgrenzen, Zuordnung, Thermalvorschläge, gezielter Review und Bericht. Windows 10, offline zuerst, gemeinsamer Fachkern. Repo multicoptermedia-ship-it/MCM-SolarCheck; Branch feature/orthofoto-license-neutral-rgb-first-20261028; Draft **PR #9**. Kein Merge/Push nach main; main5f2de8fa47c7ece5b721ca46b9a29c8c5b194059/SolarCheck2 erhalten.

**DEV-RGB-ORTHO-ENGINE-001: 3D-Entwicklung bis auf Weiteres einfrieren.** Eigene Photogrammetrie eingefroren: **keine neue Photogrammetrie-Engine**, SfM/BA/Stitch-/Orthorektifizierungs-/Nahtentwicklung. Keine ODM/WebODM/ODX-Integration, Prozesse, APIs, Container oder Installer; unabhängiges manuelles WebODM erlaubt. MicMac/COLMAP/OpenMVS nach realen Fehlschlägen zurückgestellt. Keine neuen Matching-/SfM-/Dense-/RGB-Läufe, Originalinventuren oder Compiler-/SDK-/GPU-/Cleanup-Diagnosen.

Kundenbilder, EXIF/GPS/RTK, private Raster, SQLite und Backups bleiben lokal; Originale read-only. Codex nur Code, synthetische Tests und ausdrücklich autorisierte öffentliche PVIS-/CVUT-Forschung. Nutzer installiert lokal selbst. Daten-/Gewichts-/Code-/Ultralyticsrechte getrennt; keine pauschale Produktfreigabe. F:-Python/SQLite/ZIP-Start/OpenSfM/QGIS erhalten. Automatik bleibt Ziel; keine tausend manuellen Pflichtreviews oder neue Pflichtannotation als Ersatz.

## Bestehende und real bestätigte Wege

GeoTIFF/GIS/Paarimport/Schema22, Rasterübersicht/Overlay/Zoom, PV-/Review-/Berichtskern wiederverwenden. VERT-01 fachlich offen. RGB287 real technisch erfolgreich und laut Nutzer sauber; fertiges ortho.tif nicht neu berechnen. Unabhängige Geometrieabnahme offen.

Thermal-Teilvorschau real technisch fertig280/287, sieben ausgeschlossen, eigene gespeicherte Thermalposen, Zusatzabgleich ausgeschöpft. Dauerlabel **unvollständig: 280 von 287 Bildern**, auch GeoTIFF-Tags. Regulärer Paarimport bleibt auch nach Umbenennen/Kopieren gesperrt. Ursprüngliches failed/595,094s/0raw/0clean ist Erstlaufhistorie, keine neue Vorschaukennzahl. Vorhandener 16-Bit-Parser, Statistik und mittiger Kontrollmesspunkt erhalten; Pixel-°C-Provider noch Stub, keine Celsiusmatrixfreigabe.

Sichtvergleich, lokale PV-Entwürfe, Korrektur/Ergänzung/Löschen/Wiederherstellung, Zoom und Speichern/Wiederöffnung begrenzt real bestätigt. IDs je Ausschnitt, keine bestätigten physischen IDs. Fadenkreuz/manuelle Eingabe vom Nutzer positiv bestätigt. [Thermal-Bedienung](OPENSFM_THERMAL_PILOT_WINDOWS10.md), [Zeichenhilfe](evidence/pv-manual-corner-grid-synthetic-2026-12-07.json).

Gesamtbildsuche/Referenz-/Rahmen-/DSM-/Ganzmodulprüfung und globale Dubletten vorhanden.110/110Kacheln,18ohneStützung; vier Beispiele ergaben616Vorschläge/205unklar, Rahmenprüfung616→578 mit136Bewegungen/35innerenVerwerfungen/3Dubletten/219unklar; fine-3 real578/192bewegt/218unklar, Restlücken/-versätze. Keine kumulative Bewegungszahl oder Genauigkeitsquote. [DSM-Bedienung](PV_DSM_REFERENZ_WINDOWS10.md). Keine neue private Pflichtschleife oder DSM-Neuberechnung.

## Öffentliche Forschung und zurückgestellte Arbeit

[Bauformkatalog](PV_MODULBAUFORMEN_LERNKATALOG.md) vorhanden, aber keine belegte vollständige Hersteller-/Alt-/Großformatabdeckung. Hersteller-/Shopbilder sind nicht pauschal urheberrechtsfrei; tatsächliche Lizenz/TDM prüfen. Drei fremde PVIS-Anlagen zeigen ebenfalls Grenzen-/Teilmodulprobleme; private Datensatzeignung bleibt offen. [Gegenprobe08.12.](PV_PUBLIC_RGB_GEGENPROBE_2026-12-08.md).

PV-PUBLIC-MULTIDOMAIN-01:245öffentliche Kontexte/1188Modulbeobachtungen,639Kopf-Updates/43,5s. Kandidat06cf3063…5630 vor030-Testpixeln eingefroren, beide Qualitätsbedingungen verfehlt und verworfen.033Entwicklung streng53/94/64→55/96/62;030Quelle8Bilder/16Kontexte/45Beobachtungen29/25/16 unverändert, IoU50 leicht schlechter. Keine Übernahme/Verlängerung; [Befund](PV_PUBLIC_MULTIDOMAIN_2026-12-09.md).030ist benutzter Prüfstand,024Pixel bleiben reserviert. Anbieterübergreifende physische Trennung nicht unabhängig bestätigt. Frühere konservative Maskenprototypen ohne belastbaren gemeinsamen Gewinn nicht übernommen. d80 bleibt öffentliche Forschungsbaseline; lokale veröffentlichte n/s sind andere Gewichte.

Private RGB-Lerntechnik Quellef9c0b248/AbschlussHEAD ea405639 mit9CI grün vorhanden, aber kein privates Training abgeschlossen. E:-Kindumgebung laut Nutzer ready. Zwei gespeicherte Regionen:1mit3Lernmodulen/train und veraltetem Review-Hash,2aktiv ohneVorbereitung; Ursache SELECT_ONE_SAVED_TRAINING_REGION. Zugunsten öffentlicher Basis zurückgestellt, nicht wieder als Pflichtaufgabe anfordern. [Lerntechnik](PV_RGB_LERNTECHNIK_WINDOWS10.md).

## Vortrainierte Modelle lokal verbunden10./11.12.

PV-PRETRAINED-LOCAL-01 verbindet veröffentlichte YOLOv8n/s über vorhandenen passiven Tensorimport, Standardgraph, Decoder, Projektionsvierecke und native1024→256-Kacheln/50%Überlappung mit dem lokalen Modellvergleich. Vorhandene RGB-Kindumgebung/Torch2.15CPU/Ultralytics8.1.29; getrennte n/s-Berichte und feste Kennzahlenmodellkennung. Nutzer bestätigt Bereitstellung beider Varianten. Keine Paketinstallation/Training/Gewichtsvermischung. PV-Hawk-Einzelbildweg seitNovember vorhanden, real19.11.18Vorschläge/3von8Teilreferenzen/Qualität unzureichend; alter lokaler CVUT-Kandidat ist U-Net, nicht YOLO. Keine Video-/SfM-Kette übernehmen oder unveränderte PV-Hawk-Wiederholung verlangen.

Quelle8f3e9274910cc272cfe8b66c8e64dd884e9c5b4c/ZIP4091806/SHA7849d3e3,736Runtime/1806Git-Dateien remote bytegleich. AbschlussHEAD35ac28164048803cf7f063bfdaf24d0674692d61 alle9CI grün48521181426/48521181434/48521167422.128gezielteFälle/20neu/2echteGewichts-Worker; keine Feldqualität. [Bedienung](PV_PRETRAINED_MODELS_LOCAL_WINDOWS10.md).

**Wichtiger Einstieg:** Vergleich/PV-Entwürfe sind separate Fenster, kein Punkt im MCM-Hauptmenü. Direkt `scripts/MCM_SolarCheck_THERMAL_RGB_VERGLEICH.py --source <ursprünglicher Thermal-Lauf mit job.json>` mit bisherigem F:-Python starten. Dann **PV-Modulgrenzen und Entwurfs-IDs prüfen**. Keine relative Startanweisung oder alte festgeheftete MicMac-Startdatei verwenden. Bereite Modellbeschreibungen liegen neben runtime.LOCAL.json in der bestehenden RGB-Kindumgebung. Download-/Drive-Problem zurückgestellt; GitHub-Quell-ZIP mit festen Pfaden funktioniert.

## Aktiver Block11.12.: PV-YOLO-COUNTS-01 – leere Erkennung unterscheiden

Feldbefund: n8Vorschläge/0von11Teilreferenzen, Screenshot querliegender Umrisse; s0Vorschläge. Nutzer bestätigt **nur gelbe Vergleichsumrisse**, keine grünen KI-Funde. Keine belegte Verbesserung. Alte Berichte haben diagnostics=null: Rohinstanz-/Filterursache unbekannt; keine bewiesene Datensatz-, Schwellen- oder DSM-Ursache.

Neue aggregate Zähler aus bereits berechneter Konfidenz/NMS-, Umriss-, Kachel-, Dubletten-, äußerer Geometrie- und RGB-Prüfung im selben atomaren Bericht, Ergebnisfenster und Clipboard. Integer-/Summen-/Grenzenprüfung, Altberichte ohne Zähler weiter lesbar. Keine zusätzliche Inferenz, keine Schwellen-/Geometrie-/Modell-/Trainingsänderung.69gezielteFälle/16neu inkl.2echteGewichts-Worker, Null-/Filter-/Altberichtsfälle grün. Öffentliche033-Kontrollansicht n8/s7 vorher/nachher: Polygone und Scores exakt gleich; keine Labels/Kundenbilder/024 gelesen, kein Qualitätsvergleich. Quellec85463f1/ZIP4100140/SHA c523625a;736Runtime/1807Git-Dateien remote bytegleich. Abschließende exakteHEAD-CI sieheDraftPR9.

Nächster Nutzerweg: neue Zählerfassung direkt über THERMAL_RGB_VERGLEICH.py öffnen→gespeicherter Ausschnitt→einmal s-Vergleich→neue KI-Kennzahlen. Vorhandene Umgebung/Modelle/Reviews/IDs weiterverwenden. Keine neue Lernvorbereitung/Annotation/DSM-Voraussetzung/volle Dachsuche. Kunden/main/DraftPR9/024/280von287/Tags/Paarimport-Sperre/Fachflagsfalse erhalten.
