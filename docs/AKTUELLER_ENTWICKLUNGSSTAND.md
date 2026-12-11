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

Private RGB-Lerntechnik vorhanden, kein privates Training abgeschlossen. E:-Kindumgebung ready; drei Lernmodule mit veraltetem Review-Hash, aktive Region ohne Vorbereitung. Öffentliche Basis hat Vorrang; [Lerntechnik](PV_RGB_LERNTECHNIK_WINDOWS10.md).

## Vortrainierte Modelle lokal verbunden10./11.12.

PV-PRETRAINED-LOCAL-01 verbindet veröffentlichte YOLOv8n/s über vorhandenen passiven Tensorimport, Standardgraph, Decoder, Projektionsvierecke und native1024→256-Kacheln/50%Überlappung mit dem lokalen Modellvergleich. Vorhandene RGB-Kindumgebung/Torch2.15CPU/Ultralytics8.1.29; getrennte n/s-Berichte und feste Kennzahlenmodellkennung. Nutzer bestätigt Bereitstellung beider Varianten. Keine Paketinstallation/Training/Gewichtsvermischung. PV-Hawk-Einzelbildweg seitNovember vorhanden, real19.11.18Vorschläge/3von8Teilreferenzen/Qualität unzureichend; alter lokaler CVUT-Kandidat ist U-Net, nicht YOLO. Keine Video-/SfM-Kette übernehmen oder unveränderte PV-Hawk-Wiederholung verlangen.


**Wichtiger Einstieg:** Vergleich/PV-Entwürfe sind separate Fenster, kein Punkt im MCM-Hauptmenü. Direkt `scripts/MCM_SolarCheck_THERMAL_RGB_VERGLEICH.py --source <ursprünglicher Thermal-Lauf mit job.json>` mit bisherigem F:-Python starten. Dann **PV-Modulgrenzen und Entwurfs-IDs prüfen**. Keine relative Startanweisung oder alte festgeheftete MicMac-Startdatei verwenden. Bereite Modellbeschreibungen liegen neben runtime.LOCAL.json in der bestehenden RGB-Kindumgebung. Download-/Drive-Problem zurückgestellt; GitHub-Quell-ZIP mit festen Pfaden funktioniert.

## Aktiver Block 11.12.: PV-YOLO-CONTEXT-REPAIR-01

Reales s:9/9 Fenster,15 Instanzen,15 Randverwerfungen,0 weitere Umrisse. Box/Maske am Modellrand; konkrete Bedingung im Kundenbild unbekannt, keine bestätigten15Module/Datensatz-/DSM-Ursache. Letzte freigegebene Zählerquelle c85463f1, AbschlussHEAD7fc34c81 alle9CI grün48793421521/48793421581/48793414626. Nicht denselben unveränderten s-Lauf erneut verlangen.

Größerer Kontext hilft je Ansicht oder verschlechtert sie. Zwei öffentliche Rahmenauswahlansätze verworfen; erster Modellkonsens fügte einen isolierten Fehlvorschlag hinzu. Feste Reparaturregel: Basis1024 unverändert; Basis+Partner n/s zusätzlich2048, gepaarte PolygoneIoU>=.75. Bei vorhandener Basis nur überlappende Hypothesen(IoU>.2) ersetzen, sonst übereinstimmenden Kontext als Nullrückfall. Ecken/Scores unverändert, keine Labels bei Inferenz oder Randschutzlockerung. Wiederverwendete Gewichte/CPU-Umgebung, kein Training/DSM/Installation.

Öffentlich volle033-Bilder14/17/18 streng n86/483/262→106/381/242, s30/411/318→83/299/265(Treffer/zusätzlich/fehlend); Bild18 weiterhin0Treffer. Danach unverändert24mittige2048erAusschnitte/717Referenzbeobachtungen: n248/830/469→257/778/460, s167/644/550→196/579/521; alle24jeVariante ohne Trefferverlust/Zusatzzunahme beiIoU50und75. COCO-Crowd ignoriert Teil-/Außenreferenzen; kein unabhängiger Test/keine eindeutigen physischenModule. Kein öffentlicher Nullbasisfall in24; Rückfall nur synthetisch geprüft, Kundenprobe offen.

Neuer Knopf „KI mit erweitertem Bildkontext vergleichen“→vorhandene s.LOCAL.json wählen(n im selben Ordner)→eigener Kontextbericht/Anzeige/Kennzahlen/Wiederöffnung. Standard n/s-Berichte/Reviews/IDs erhalten.95gezielteFälle/24neu inkl.4echterGewichts-Worker grün; Runtime-Regel gegenForschung6Fälle gleich, Standard n8/s7 vorher/nachher exakt gleich.11geschützteQuellen bytegleich. [Bedienung/Belege](PV_YOLO_CONTEXT_REPAIR_2026-12-11.md). Neue feste Quelle/ZIP-Hash und exakteHEAD-CI sieheDraftPR9; keine Windows10-Feldabnahme behaupten.

Nächster Nutzerweg: neue Quellfassung direkt über THERMAL_RGB_VERGLEICH.py --source ursprünglichemThermal-Job starten→gespeicherterAusschnitt→neuer Kontextknopf→vorhandenes s-Modell→Kennzahlen/Sichtbefund. Keine neue Bereitstellung/Annotation/DSM/volleDachsuche. Kunden/main/DraftPR9/024/030/280von287/Tags/Paarimport-Sperre/Fachflagsfalse erhalten.
