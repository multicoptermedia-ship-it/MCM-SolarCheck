# Öffentliche CVUT-Grid-Referenzen und Lernbefund

Der neue Referenzweg liest die ursprünglichen Grid-Polygone und umgeht die beschädigten YOLO-Textausgaben. Er bewahrt Quellkoordinaten und Beobachtungen, schreibt einen neuen numerischen Bericht und kann diesen ohne Bilddekodierung oder Modell wieder öffnen. Die automatische Modulerkennung ist damit noch nicht fertig; beide begrenzten Lernversuche unten wurden verworfen. Für den Nutzer ist **kein neuer Installations- oder Wiederholungslauf** erforderlich.

[Verbindlicher Checkpoint](AKTUELLER_ENTWICKLUNGSSTAND.md) · [Gesamter Erkennungsbefund](CVUT_YOLO_PUBLIC_REVIEW.md)

## Quelle und gesicherte Eingänge

Quelle: [Photovoltaic Module Detection Models and Training Datasets, CVUT](https://imr.ciirc.cvut.cz/Datasets/PVsegmentation). Bezug: Kozák, Košnar, Chudoba, Kulich und Přeučil, *Visual Localization via Semantic Structures in Autonomous Photovoltaic Power Plant Inspection* (2025), [arXiv2501.14587](https://arxiv.org/abs/2501.14587). Der Anbieter nennt CC-BY-4.0 für den Datensatz; Code-, Gewichts- und Weitergabebedingungen sind getrennt zu beurteilen. Der MIT-Text des Annotationstools ist keine Gewichtsfreigabe.

Das ursprüngliche Paket `PV_module_segmentation_dataset.zip` hat699176611Bytes. Im RGB-YOLO-Datenbereich liegen53Grid-JSONs und53Bilddateien. Der [beobachtete Katalog](../config/cvut_rgb_grid_observed_members.json) bindet genau diese106Mitglieder über Größe/SHA256 sowie Bildformat/RGB-Maße. Katalog-SHA `c0977c88e9e548c1a67da930032c60a3be59663e3384c2a03444cbd74636cbd8`. Das sind lokal beobachtete Mitgliedidentitäten, keine Anbieterattestation oder vollständige Archiv-SHA. Keine persönlichen Transferlinks im Repository. Die53Bilddateien sind40JPEG/13PNG, sämtlich RGB; höchstens3145728Pixel. Die Qualifikation prüft nur Header, dekodiert keine Pixel und liest keine EXIF-Werte aus.

## Ganzen Referenzverband erhalten

[Referenzdienst](../src/mcm_solarcheck/services/cvut_grid_reference.py) und [separater Prüfeinstieg](../scripts/MCM_SolarCheck_CVUT_GRIDREFERENZ.py) verwenden bestehende Hash-/Polygon-/Paket-/Sperr-/JSON-Helfer. Keine Modellbibliothek, Installation oder Netzabfrage. Die vorhandenen PVIS-Adapter/Trainer und bisherigen Erkennungsprofile bleiben unverändert.

- Grid und Bild müssen exakt zusammengehören; Format, RGB-Maße, Größe und Mitglied-SHA werden geprüft.
- Originale vier Ecken bleiben unverändert. Es gibt keine physische Seitenverhältnisgrenze, keine geschätzte Ecke oder stillschweigende Randbeschneidung.
- Exakt gleiche zyklische/umgekehrte Polygone werden als eine Geometrie mit allen ursprünglichen Beobachtungsordinalen geführt. Widersprüchliches `truncated` setzt sich konservativ als Ausnahme durch. Ordinale sind keine physischen Modul-IDs.
- Quellrand innerhalb eines Pixels oder `truncated=true` ergibt eine ausdrückliche Ignore-Region. `truncated=false` beweist keine sichtbaren Ecken; verdeckte Projektionsanteile werden nicht in sichtbare Ecken umgedeutet.
- Nichtkonvexe/selbstkreuzende/degenerierte/mehrdeutige Geometrie stellt das ganze Quellbild zurück. Es werden keine vermeintlichen Hintergrundlabels aus den übrigen Resten erzeugt.
- Die leeren Anbieterordnertrain/val/test werden nicht rekonstruiert. Alle ungruppierten Ansichten bleiben in einem gemeinsamen Quellverband **unassigned**. `training_ready=false`, `station_disjoint=false`; keine automatische Train-/Validierungs-/Testaufteilung.

| Öffentliche Grid-Qualifikation | Flächen |
| --- | ---: |
| Ursprüngliche Beobachtungen | 3431 |
| Geometrisch weiterverwendbar | 2831 |
| Rand-/beschnittene Ignore-Regionen | 589 |
| Ganzes mehrdeutiges Bild zurückgestellt | 11 |
| Exakte Grid-Dubletten | 0 |

Die alten7768YOLO-Zeilen mit4284exakten Wiederholungen und weiteren Fehlern bleiben unangetastet. Ihre Fehler beweisen nicht, welche Dateien zum Training der veröffentlichten Gewichte benutzt wurden. [Numerischer Qualifikationsbeleg](evidence/cvut-grid-reference-2026-11-30.json) enthält nur Zahlen/Hashes, keine Bilder oder Modulpolygone. Vollständiger öffentlicher Referenzbericht: SHA `5acf854a8e6c6fc0d094f69ebcc311ca4e34a0c2e04a27bee50a92094ea3f635`,2040511Bytes. Er liegt außerhalb Git und lässt sich wieder als Eingangsreferenz verwenden.

## Begrenzte native Ausschnitte

`crop_grid` nimmt nur zum Katalog gehörendes, vom Aufrufer SHA-geprüftes öffentliches RGB und einen expliziten nativen512er-Kontext an. Der Hintergrund muss **für genau diesen Ausschnitt** geprüft sein; ohne diese Bestätigung ist die Weitergabe an einen Lernversuch gesperrt. Keine daraus abgeleitete Vollständigkeit des Quellbilds oder Datensatzes.

Vorhandener GDAL-Pixelmitten-Rasterisierer, native Originalversätze, exakte Integer-2×2-RGB-Mittelung auf256 und konservative Gültigkeitsmasken werden wiederverwendet. Auffüllung bleibt ignoriert. Beschnittene Quell-/Ausschnittsziele und überlappende/mehrdeutige positive Ziele werden als ganze Flächen ignoriert, statt halbe Module als positive Ziele zu trainieren. Unbekannte Pixel werden nicht als Hintergrund bestätigt. Quellen bleiben unverändert; dies sind abgeleitete Lernkopien mit eigenem Profil, keine Änderung des Orthofotos oder Georeferenzierung.

16öffentliche Diagnosekontexte wurden visuell gesichtet. Zwei enthielten keine passenden ganzen Ziele; ein weiterer verlor alle ganzen positiven Ziele unter der konservativen Ignore-Prüfung.13geeignete Kontexte mit354Beobachtungen blieben. Beobachtungen über mehrere Ansichten sind keine354unabhängigen physischen Module. Die [separate Forschungszuordnung](evidence/cvut-grid-reviewed-pool-2026-11-30.json) erklärt die ausgewählten CVUT-Ansichten bewusst zu **einer einzigen Trainingsgruppe**; keine CVUT-Validierungs-/Testaufteilung und keine Änderung des globalen unzugewiesenen Referenzberichts. Anlagenüberschneidungen mit fremden Datensätzen sind nicht bestätigt ausgeschlossen.

## Gemessene Gegenproben

Alle Angaben betreffen dieselben drei öffentlichen033-Entwicklungsbilder14/17/18 mit348Referenzbeobachtungen,1024erRaster und unverändertem COCO-Instanzbewerter. Training verwendet keine033-/024-Pixel. Die Datensätze behalten ihre benannten Projektionspolitiken; private manuelle sichtbare Eckenumrisse wurden nicht zugemischt.033ist mehrfach verwendete Entwicklungsvalidierung, keine unabhängige Feldgenauigkeit.

| Strenge Masken-IoU75 | Treffer | Zusätzlich | Fehlend |
| --- | ---: | ---: | ---: |
| Erhaltener Ausgangskandidatd80 | 166 | 141 | 182 |
| Drei Epochen/39AdamW-Updates1e-5 auf13CVUT-Kontexten | 151 | 322 | 197 |
| Zwei Epochen/104Updates3e-6 nur Kopf,13alte009-Kontexte, affine Verkürzung | 156 | 158 | 192 |

Vorabbedingung: mehr strenge Treffer insgesamt, keine steigende Zahl zusätzlicher Vorschläge und kein Bild mit weniger strengen Treffern. **Beide Kandidaten fallen durch und werden nicht übernommen.** Das74erSchrägbild bleibt ohne Treffer. Der erste Versuch liefert bei lockererIoU50 zwar244statt225Treffer, aber229statt82zusätzliche Vorschläge; das rechtfertigt keine Qualitätsfreigabe.

Beim ersten Versuch bleiben BatchNorm/DFL, beim zweiten zusätzlich der bisherige Merkmalsextraktor eingefroren. Die zweite Variante verwendet bestehende009-Trainingskontexte zur Wiederholung und Standard-OpenCV-Affinkopien mit einer auf0,25verkürzten Achse/exakten Vierteldrehungen. RGB linear, Instanz-ID nächster Nachbar, Gültigkeit konservativ; Originaldaten bleiben erhalten. Direkte Gradienten an unbekannten Ausgangsankern/Maskenkoeffizienten/Prototypen sind null. CNN-Kontext kann dennoch von Nachbarpixeln abhängen. Keine absolute Nullgradientgarantie für unbekannte Eingabepixel.

[39er-Versuch](evidence/cvut-grid-bounded-trial-2026-11-30.json) · [104er-Gegenprobe](evidence/cvut-grid-replay-trial-2026-11-30.json) · [historische Forschungsquellen](evidence/cvut-grid-research-sources-2026-11-30.zip) · [Quellindex](evidence/cvut-grid-research-source-index-2026-11-30.json). Gewichte, RGB-/Maskenarrays und Diagnosebilder bleiben außerhalb Git. Die Skripte haben feste öffentliche Cloud-Cachepfade; kein produktiver Windows-Trainer oder neuer Nutzerstart. Spätere zusätzliche Wiederöffnungsprüfungen ändern keine Crop-/Trainingslogik; kein behaupteter identischer voller Importzeitpunkt aller Einmalskripte.

## Speicherung, Wiederöffnung und nächster Schritt

Der Entwickler-Prüfeinstieg benötigt ein ausdrücklich ausgewähltes vorhandenes öffentliches Originalarchiv und einen getrennten absoluten JSON-Ausgabepfad außerhalb eines Checkouts. Er lädt nichts herunter und startet keine Anwendung. Ein bestehender Bericht wird nicht überschrieben. Abbruch veröffentlicht keinen fertigen Teilbericht; erneuter Start beginnt vollständig neu. Quellenänderung und fremde Mitglied-SHA sperren die Veröffentlichung. `--show` öffnet ausschließlich einen versiegelten vollständigen Bericht und prüft Zähler/Quellverband/Scope ohne Bilder oder Modelle. Die kompakte Git-Evidenz ist ein eigener Zusammenfassungsbeleg und kein vollständiger `--show`-Eingang.

```text
python scripts/MCM_SolarCheck_CVUT_GRIDREFERENZ.py --archive /absolute/public/PV_module_segmentation_dataset.zip --output /absolute/research/grid-reference.PUBLIC.json
python scripts/MCM_SolarCheck_CVUT_GRIDREFERENZ.py --show /absolute/research/grid-reference.PUBLIC.json
```

27neue synthetische Fälle/115gezielte Regressionen bestanden, einschließlich echter gespeicherter Wiederöffnung, Abbruch→Neustart, falscher Quellbytes/Quelländerung, Dubletten/mehrdeutiger Geometrie, unveränderter Koordinaten, konservativer ganzer Ignore-Ziele, unbestätigten Hintergrunds sowie geänderter Scope-/Rechtebehauptungen. Öffentliche Qualifikation/Wiederöffnung identisch, ausgewählte Quellbytes unverändert. Windowsprüfungen sind in den vorhandenen Workflow aufgenommen; die exakte Abschluss-HEAD-CI wird separat in DraftPR9 dokumentiert. Keine reale neue Windows-/Feldabnahme oder Modellverbesserung behauptet.

Nächster konkreter Teil: geeignete stark verkürzte **ganze** Modulansichten anhand der Metadaten der Trainingsanlagen009/018/029 auswählen und native Beschriftung/Abdeckung prüfen. Die beiden verworfenen Kandidaten nicht blind weitertrainieren. Erst einen nachweislich besseren Kandidaten einfrieren, dann unabhängige Prüfungen. Test024, Kundenbilder/SQLite, main, die lokalen Entwürfe und **unvollständig:280von287** mit Tags/eigenenThermalposen/Paarimport-Sperre bleiben erhalten.

Feste Forschungsquelle **448fa24ecc77899420240917d5c92875e76673b5**, [Quell-ZIP](https://codeload.github.com/multicoptermedia-ship-it/MCM-SolarCheck/zip/448fa24ecc77899420240917d5c92875e76673b5):3654965Bytes/SHA256 `cf94d7f1ff820f450607593c9f4810b4cd3a40317325d0c0ed577931729f99a5`. Alle718Runtime-Python-Dateien und11Konfigurations-/Paketlisten sind gegen das Remote-ZIP bytegleich geprüft. Folgende Pincommits ändern nur Übergabedokumentation; bestehender lokaler Zoomstart694d88bc kann weiterverwendet werden. Keine neue Nutzerinstallation oder Feldprobe aus diesem Entwicklerpaket ableiten.
