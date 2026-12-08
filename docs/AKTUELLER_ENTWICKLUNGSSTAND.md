# AKTUELLER ENTWICKLUNGSSTAND – MCM-SolarCheck

**Verbindlicher Erstlesepunkt. Zusätzlich [AGENTS.md](../AGENTS.md), [Anforderungen](ANFORDERUNGEN_ORTHOFOTO_CODEX.md) und [GeoTIFF-Ablauf](EXTERNES_RGB_ORTHOFOTO_GEOTIFF.md) lesen. Neueste Nutzeranweisung hat Vorrang.**

## Auftrag und Grenzen
Ziel: **ein RGB-Orthofoto und ein Thermal-Orthofoto**, georeferenzierte2D-GeoTIFFs, danach automatische PV-Modulgrenzen/Zuordnung/Thermalanalyse/gezielter Review/Bericht. Windows 10, offline zuerst/online später, gemeinsamer Fachkern. Repo multicoptermedia-ship-it/MCM-SolarCheck, Branch feature/orthofoto-license-neutral-rgb-first-20261028, Draft **PR #9**, **kein Merge/Push nach main**. main5f2de8fa47c7ece5b721ca46b9a29c8c5b194059/SolarCheck2 erhalten.
**DEV-RGB-ORTHO-ENGINE-001: 3D-Entwicklung bis auf Weiteres einfrieren.** Eigene Photogrammetrie **eingefroren**, **keine neue Photogrammetrie-Engine**/SfM/BA/Stitch-/Orthorektifizierungs-/Nahtentwicklung. Keine ODM/WebODM/ODX-Integration/Prozesse/APIs/Container/Installer; unabhängiges manuelles WebODM erlaubt. MicMac/COLMAP/OpenMVS nach realen Fehlschlägen zurückgestellt. Keine neuen Matching-/SfM-/Dense-/RGB-Läufe, Originalinventuren oder Compiler-/SDK-/GPU-/Cleanup-Diagnosen. F:-Python/SQLite/ZIP-Start/OpenSfM/QGIS erhalten.
Kundendaten/EXIF/GPS/RTK/private Raster/SQLite/Backups lokal, Quellen read-only. Codex nur Code/synthetische Tests und ausdrücklich autorisierte öffentliche PVIS-/CVUT-Forschung. Nutzer installiert lokal selbst. Daten-/Code-/Gewichtsrechte getrennt, keine pauschale Produktfreigabe.

## Vorhanden / real bestätigt
- GeoTIFF-/GIS-Prüfung, Paarimport/Schema22, Übersicht/Overlay/Zoom/PV-/Review-/Berichtskern weiterverwenden; VERT-01 fachlich offen.
- RGB real PASS13.11.:287Bilder/undistorted/depthmaps/ortho.tif laut Nutzer sauber, nicht neu rechnen. Unabhängige Geometrieabnahme offen.
- THERMAL-BASE-01:16-Bit-Parser/Statistik/Anomalien/mittiger Kontrollmesspunkt vorhanden. Pixel-°C-Provider Stub; keine volle Celsiusmatrix/neue Inventur.
- Thermal-Teilvorschau technisch real PASS280/287/sieben ausgeschlossen; eigene gespeicherte Thermalposen, Zusatzabgleich ausgeschöpft/fünf Folgestufen fertig. Dauerlabel **unvollständig: 280 von 287 Bildern**, auch GeoTIFF-Tags. Regulärer Paarimport gesperrt, auch umbenannt/kopiert; lokaler Ausschlussnachweis. failed/595,094s/0raw/0clean sind ursprüngliche Kameralaufhistorie, keine Vorschaukennzahlen/Freigabe.
- Sichtvergleich/PV-Entwurf/Korrektur/Ergänzen/Löschen/Wiederherstellen/Zoom/Speichern/Wiederöffnung begrenzt real PASS. IDs je Ausschnitt, keine bestätigten physischen IDs/volle Abdeckung/Geometrie/Celsiusfreigabe.

## Vorhandene Modulerkennung/Gesamtbildsuche
Automatik mit manueller Handlung nur unklarer Fälle bleibt Ziel, keine1000Pflichtreviews. Kachel-/Viereckverfahren vorhanden;033Entwicklung/024reserviert, alterd80-Kandidat bleibt. Gesamtbild: native512/1024/2048erFenster nach Beispielgröße/≥50%Überlappung, Referenz-/Rahmen-/DSM-/Ganzmodulprüfung und globale Dubletten. Max1024Abschnitte/2000Vorschläge, atomarer separater Bericht mit Quellen-/Reviewbindung. Keine Dachmaske/Rasterfüllung/Photogrammetrie oder natürliche Quote. [CVUT-Befund](CVUT_YOLO_PUBLIC_REVIEW.md) · [Ganzmodulbeleg](evidence/pv-dsm-whole-module-synthetic-2026-12-02.json) · [Gesamtbildbeleg](evidence/pv-dsm-whole-roof-synthetic-2026-12-03.json).

## Bauformen/Trainingsrechte
[Bauformkatalog](PV_MODULBAUFORMEN_LERNKATALOG.md) mit älteren/großen Modulen und Zellteilungen vorhanden; kein trainierter Bildkorpus. Hersteller-/Shopbilder bleiben ggf.geschützt, Lizenz oder tatsächlich anwendbare TDM-Schranke prüfen. Produkt-/Drohnenbilder/Labelpolitik und Anlagen-/Quellentrennung erhalten. Lokaler RGB-Lernauftrag08.12. separat.

## Vorherige DSM-Suche und Rahmenprüfung
Abbruchdiagnose USER_CANCELLED/SEARCH_TIMEOUT getrennt von Altzahlen;15/30/60/120Minuten, Standard60/Ausschnitt5. Bis4passende gespeicherte ganze Beispiele, keine Mehrheitsfreigabe. Real4Beispiele:616Vorschläge/205unklar,110/110/18ohneStützung. Rahmenprüfung vierRGB-Rahmen/DSM/NoData/Außenprofile, Parentbindung/Originale erhalten, keine Rasterfüllung. Real616→578:136bewegt/35innereverworfen/3Dubletten/219unklar/139Warnungengeklärt, keine Quote. [Mehrfachbeleg](evidence/pv-dsm-multi-reference-synthetic-2026-12-05.json) · [Rahmenbeleg](evidence/pv-dsm-frame-alignment-synthetic-2026-12-06.json).

## PV-DSM-FINE-SOFT-RAIL-01 technisch fertig / real teilweise wirksam
fine-2 real578/98bewegt/480unverändert/218unklar/1Warnunggeklärt; vierRahmen/DSM/NoData/Außenprofile und unveränderte Grenzen. Quelle9b24c81e/Abschlusscbfe7b79 alle9Jobs grün. Details im [Beleg](evidence/pv-dsm-soft-rail-synthetic-2026-12-07.json).

## PV-MANUAL-CORNER-GRID-01 technisch fertig / Fadenkreuz real positiv
Raster1–100Originalpixel/optionales Fangen/Shift, Fadenkreuz/Vorschau/Eckziehen/Undo; freie Lern-/Problemstellenbereiche und Quellen/IDs/Speichern erhalten. Nutzer bestätigt leichtere manuelle Eingabe, neue Einzelhilfen nicht separat abgenommen. Quelle8929c011/Abschlussf20be350 alle9CI grün. [Beleg](evidence/pv-manual-corner-grid-synthetic-2026-12-07.json).

## PV-DSM-FINE-LOCAL-ORIGIN-01 technisch fertig / real teilweise wirksam
Originalumriss-Fit vor breiterem Linienstart, unveränderte Grenzen/Prüfungen; fine-1/2 aus ursprünglichem Rahmenbericht neu prüfbar, fine-3 einmalig, keine kumulative Bewegung.230Regressionen/7neue Fälle und47Feinfälle grün; [Beleg](evidence/pv-dsm-fine-local-origin-synthetic-2026-12-07.json). Quelle9cf69a765563994a170d68223e1e4ce8c23f8663/ZIP3852827/SHAe784a86ce6574153e86b7793e6141b77212a2b7c56203e43eae774dfcb74e766;730Runtime/1776Git-Dateien remote bytegleich. Abschlussc853bf4d alle9CI-Jobs grün47876759775/47876740968/47876754599, Linux5301/99/Windows-Vergleich337. Realfine-3:578/192bewegt/386unverändert/0Überlappungssperren/218unklar/1Warnunggeklärt;106keinFit/0naheNull/237Grenzen/1Rahmen/0DSM/40Außenprofile/1Zentrierung/1Geometrie/0Berichtsfenster/192Kandidaten. Gegenüberfine-2 mehr Nachführungen, keine Genauigkeitsquote oder kumulative192+98. Screenshots zeigen Restversätze/Überlappungen und Lücken. Kein pauschaler Referenzfehler belegt.

## Öffentliche RGB-Gegenprobe08.12. abgeschlossen
DreiPVIS-Anlagen/zwölf256erKontexte, vier009-Bilder zusätzlich native1024. Native009:1Referenzsperre, drei fertige Fälle24Vorschläge/12Referenzen; strengIoU75 9Treffer/15zusätzlich/3fehlend. Ähnliche Fehler auf fremden Originalpixeln; private Eignung offen. Keine vollständige DSM-Kette. [Befund/Belege](PV_PUBLIC_RGB_GEGENPROBE_2026-12-08.md).

## Aktiver Block08.12.: PV-LOCAL-RGB-LEARNING-01 technisch verbunden / real offen
Nutzer3Lernmodule/8ausgenommen/Begrenzungtrue/train;130885PV/1099282Hintergrund/2526055Ignore. CVUT-Torch2.15.0+cpu vorhanden/keinUltralytics, Appohnebeide. Forschung autorisiert, private Bilder lokal, DSM-Höhenauflösung Hypothese/kein Trainingsinput.
Neue explizite Kind-Lernumgebung nutzt vorhandene CPU-Pakete lesend/Zusatzpakete nur dort; Quell-Paketmetadaten gleich. Aktuelle gespeicherte ganze Geometrien/Ignore/NoData/Snapshots→private Instanzarrays. Vorhandenes öffentliches RGB-YOLO-n-ZIP/PT mitHash/Passivtensorprüfung→16Kopf-SGD-Updates/≤20Minuten plusAuswerten/Speichern; Backbone/BN/DFL fest. CLI-Unterprozess/OS-Sperren/versionierte4erCheckpoints/Fortsetzung/Wiederöffnung/VorherNachherbild, alte Modelle/Reviews/IDs erhalten. Nur Trainingsbild-Rückprüfung, keine unabhängige Quote/Übernahme.
98gezielte Verträge/Regressionen+9echteCPU-Fälle grün; komplette Eltern-/Kindprobe mit veröffentlichten Gewichten+3synthetischenModulen/Quellschutz/Wiederladen grün, künstlicheTrefferzahl unverändert. [Beleg](evidence/pv-local-rgb-technique-synthetic-2026-12-08.json). [Windows10-Startweg](PV_RGB_LERNTECHNIK_WINDOWS10.md): festeQuelle remote prüfen/pinnen, finale exakte9CI noch prüfen; dann eigeneEinrichtung→Lernvorbereitung speichern→Trial/Ordner+öffentlichesGewicht wählen→Kennzahlen/Sichtbefund. Keine weitere Pflichtannotation/alteU-Net-Wiederholung. main/DraftPR9/024/280von287/Tags/Paarimport-Sperre/Fachflagsfalse erhalten. Letzter abgeschlossenerReleasec853bf4d.
