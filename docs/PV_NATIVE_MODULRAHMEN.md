# Native RGB-Modulrahmen: gemessene Verbesserung, Zählung weiter offen

Die neue Nachführung verbessert **vorhandene** Viereckvorschläge anhand sichtbarer RGB-Rahmen. Sie ergänzt keine fehlenden Module. Im festen öffentlichen Entwicklungsvergleich gibt es sechs zusätzliche genaue Treffer, jedoch weiterhin keine ausreichende automatische Modulzählung. Keine neue Modell-/GUI-Übernahme oder Qualitätsfreigabe; kein neuer Installations- oder Wiederholungslauf beim Nutzer.

[Checkpoint](AKTUELLER_ENTWICKLUNGSSTAND.md) · [Bisheriger Modellbefund](CVUT_YOLO_PUBLIC_REVIEW.md)

## Was implementiert und geprüft ist

[Modulrahmen-Helfer](../src/mcm_solarcheck/vision/module_frames.py): Standard-OpenCV-Liniensegmente im begrenzten nativen RGB-Umfeld jedes vorhandenen Vierecks. Nur nahe, ähnlich ausgerichtete Linien mit ausreichendem Rahmenkontrast kommen infrage. Linien werden an ihren Schnittpunkten zu einem neuen Viereck verbunden. Suchradius höchstens24Pixel/20Prozent der kürzesten Seite, Winkeldifferenz höchstens12Grad, Fläche70–130Prozent des Ausgangsvierecks, begrenzte Eckbewegung. Nichtkonvexe/ungültige/out-of-bounds Ergebnisse fallen auf den alten Umriss zurück. Fehlende oder zu viele Linien liefern keinen erzwungenen Ersatz.

Reihenfolge, Anzahl, Klassen und Modellwerte bleiben gleich; keine Konfidenzerhöhung. Quellen bleiben unverändert. Kein Resize, CRS-/Thermalversatz, Matching oder neue Orthofotoberechnung. Für Raster mit NoData muss der Aufrufer die bestehende gültige Pixelmaske übergeben; eine dorthin verlagerte Fläche wird verworfen. Abbruch liefert keine fertige Teilliste. Das sind geometrische Vorschläge, keine Bestätigung physischer Modul-IDs oder vermessungstechnischer Genauigkeit.

Der getrennte [öffentliche Vergleich](../src/mcm_solarcheck/services/cvut_yolo_frame_comparison.py) verwendet dieselben drei033-Vollbilder14/17/18, dieselben d80-Gewichte und dasselbe native1024erRaster. COCO-Referenzen gehen ausschließlich in die anschließende Bewertung ein. Die Nachführung sieht nur RGB und vorhandene Vierecke. Kein Test024, keine Kundendaten, keine Gewichtsänderung.

| Masken-IoU75 auf348Referenzbeobachtungen | Treffer | Zusätzlich | Fehlend |
| --- | ---: | ---: | ---: |
| Unveränderte1024er-Ausgangsvorschläge | 166 | 141 | 182 |
| Dieselben Vorschläge mit RGB-Rahmennachführung | **172** | **135** | **176** |

307Vorschläge bleiben307. Bild14:124genaue Treffer unverändert; Bild17:42→48; Bild18:0→0. Bei lockererIoU50 bleibt die Summe225/82/123: Bild14 gewinnt einen Treffer, Bild17 verliert einen. Der Nutzen betrifft genauere Grenzen, keine allgemein nachgewiesene Vollständigkeit. Die wiederholt verwendete Entwicklungsvalidierung ist kein unabhängiger Test und keine Abnahme am RGB-Orthofoto des Nutzers.

[Frisch berechneter vollständiger CLI-Bericht](evidence/cvut-yolo-native-frames-2026-12-01.json), SHA `b2257776f171cd9626c9a3e6fbf6997f92133728bd5b5712dcb3f6a59484e4d8`. Er wurde mit dem implementierten Helfer und neu gerechneter Inferenz erzeugt; historische Vorversuche mit gespeicherten Vorschlägen sind nicht die maßgebliche Abschlussmessung. Laufzeit-/Bibliotheks-/Quell-SHA sind im Bericht gebunden. `pair_registered=false` und sämtliche Fach-/Nutzungsfreigaben bleibenfalse.

## Wiederholbarer Entwicklerweg

Der bestehende Prüfeinstieg hat zusätzlich `--compare-frame-source PUBLIC_PVIS_ORDNER`; bisherige24er-/native-/Rasterberichte bleiben lesbar. Vorhandener öffentlicher Korpus und ursprüngliches RGB-n-Gewicht sind Pflicht; ein eigener Tensorkandidat braucht seine ausdrücklich angegebene SHA. Neuer atomarer Bericht, kein Überschreiben alter Ergebnisse. Bestehende Sperr-/Abbruch-/Quellprüfungen bleiben wirksam. Kein Download/Setup/Trainer durch diesen Aufruf.

Ein gespeicherter öffentlicher Bericht lässt sich ohne Modell, Torch oder Bilddekodierung wieder öffnen:

```powershell
python .\scripts\MCM_SolarCheck_CVUT_YOLO_PRUEFUNG.py --show .\docs\evidence\cvut-yolo-native-frames-2026-12-01.json
```

Das ist eine Textausgabe, kein SolarCheck-GUI-Start und kein neuer notwendiger Nutzerlauf. Die Nachführung wird nicht automatisch auf vorhandene lokale Prüfentscheidungen/Umrisse angewendet.

## Natürliche Schräglagen: Auswahl nutzbar, Lernversuch verworfen

[Neuer Kontext-Helfer](../src/mcm_solarcheck/services/pvis_natural_contexts.py) verwendet unverändert den vorhandenen quellgebundenen PVIS-Adapter/Rasterisierer. Nur öffentliche Trainingsanlage009 ist freigegeben;033/024 und unimplementierte Quellstationen werden vor Bilddekodierung abgewiesen. Keine Station-Aliasbildung oder Umdeutung in private sichtbare Ecken.

Train009 enthält996potenziell stark verkürzte Quads in fünf Bildern. Auswahl nur anhand Trainingsmetadaten: vollständiges konvexes Quellviereck, längste Kante32–240Pixel, Fläche mindestens256Pixel, projizierte Fläche/längsteKante² höchstens0,2. Höchstens vier räumlich getrennte native256er-Kontexte je Bild. Diese Auswahlgrenze ist kein physisches Seitenverhältnislimit der allgemeinen Erkennung. Alle übrigen Annotationen desselben Bildes bleiben beim Rasterisieren erhalten, damit sie nicht zu falschem Hintergrund werden. Ein nur teilweise gültiges positives Ziel wird ganz ignoriert. Keine Änderung der ursprünglichen quellgebundenen Adapterdateien.

20Kontexte/67Beobachtungen aus fünf öffentlichen Trainingsbildern wurden nach Prüfung der nativen Ausschnitte genutzt; [Auswahlbeleg](evidence/pvis-natural-contexts-2026-12-01.json). Sie lassen sich mit dem neuen Helfer RGB-/Masken-bytegleich rekonstruieren. Ergänzt um20bisherige009-Kontexte: vier Epochen/160Kopf-Updates, Lernrate3e-5, Backbone/BatchNorm/DFL eingefroren, direkte Ignore-Gradienten geprüft, CPU-Wiederladen und Quellgewichte erhalten. Kein Training auf033 oder024.

Die vorher festgelegte Ergänzungsprobe behält die alten1024er-Vorschläge und nimmt nur hohe Rohwerte/kleine projizierte Formen aus nativen256erFenstern ohne Überdeckung alter Vorschläge hinzu. [Ergebnis](evidence/pvis-natural-thin-trial-2026-12-01.json): kein zusätzlicher korrekter Treffer, ein zusätzlicher Fehlumriss im schwierigen Bild. Streng166/141/182→166/142/182. **Nicht übernommen; nicht blind weitertrainieren.** Sinkender Lernfehler ist kein Erkennungsnachweis. [Historische Quellproben](evidence/pv-native-research-sources-2026-12-01.zip) mit [SHA-Index](evidence/pv-native-research-source-index-2026-12-01.json) enthalten nur Code, keine Bilder/Masken/Gewichte.

## Prüfung weiterer fertiger Modelle

Bei [finloop](https://huggingface.co/finloop/yolov8s-seg-solar-panels) wurden die ursprüngliche Modellkarte und veröffentlichten Trainingslabels geprüft: Die Kontrollbilder umfassen zusammenhängende Anlagenfelder auf Dächern, keine getrennten Einzelmodule. Deshalb keine Gewichte geladen/ausgeführt. [SolarOly](https://github.com/geomatupen/SolarOly) bietet einen Werkzeug-/Trainingsablauf, liefert laut eigenem README keine trainierten Gewichte mit. Daraus folgt kein fertiger Ersatz für unsere Einzelmodulerkennung. Keine neue Nutzerinstallation oder pauschale Lizenzentscheidung.

## Verifikation und Grenze des erreichten Stands

30neue synthetische Fälle und178gezielte Regressionen: Auswahl/Quellzuordnung/Trainings- und Prüftrennung/ganze Ignore-Ziele, native Rahmenschärfung/fehlende Linien/NoData/Drift/Geometrie/Abbruch, unveränderte Pixel/Modellwerte/Reihenfolge sowie versiegelte neue und bestehende Berichte. Öffentlicher CLI-Bericht im App-Python ohne Decoder/Modell wieder geöffnet; Nachführung und Zähler reproduziert. Exakte Abschluss-HEAD-CI in DraftPR9 separat dokumentieren. Keine neue reale Windows-/Feldabnahme behauptet.

**Noch offen:** ein ausreichend zuverlässiger Kern für fehlende ganze Module. Die Nachführung kann diese Lücke nicht schließen. Ein Ansatz mit vorhandenen lokal bestätigten Umrissen als Referenzen muss getrennt qualifiziert werden; private Raster bleiben beim Nutzer. Kein unveränderter Nutzer-/Installations-/Trainingslauf, bis ein konkreter besserer Vorschlagsweg belegt ist. main/DraftPR9, Quellen, **unvollständig:280von287**, Geotags/eigeneThermalposen und Paarimport-Sperre bleiben erhalten.

Feste Forschungsquelle **7a5fdf22f9e756fe1e4e4bbd621e6c402afe7f63**, [Quell-ZIP](https://codeload.github.com/multicoptermedia-ship-it/MCM-SolarCheck/zip/7a5fdf22f9e756fe1e4e4bbd621e6c402afe7f63):3690478Bytes/SHA256 `74a72871077d9cea6fc6f01cbe9d3d32a394c9e22e401d5634c638ccdfaffa8b`.721Runtime-Python-Dateien und11Konfigurations-/Paketlisten bytegleich gegen Remote-ZIP geprüft. Der folgende Übergabepin ändert nur Dokumentation; bestehender lokaler Zoomstart694d88bc bleibt nutzbar. Neue finale HEAD-CI in DraftPR9 separat.
