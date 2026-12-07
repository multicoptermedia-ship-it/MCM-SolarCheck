# Module mit Beispielumriss und vorhandenem RGB-DSM suchen


**07.12.2026 · Feinjustierung am ursprünglichen Umriss beginnen (PV-DSM-FINE-LOCAL-ORIGIN-01).**
Der reale fine-2-Lauf hat98von578Vorschlägen nachgeführt;480blieben unverändert,218Teilungswarnungen.
325Fälle endeten an Bewegungs-/Winkel-/Flächengrenzen,112ohne Rahmenfit,40an Außenprofilen.
Das sind keine bestätigten richtigen beziehungsweise falschen Module. Zwei synthetische Fälle zeigen
einen vermeidbaren Umweg: die Liniennachführung springt zu einer helleren Nachbarkante, obwohl eine
zulässige Feinbewegung am ursprünglichen Umriss möglich ist. Die neue Fassung prüft deshalb zuerst
den ursprünglichen Umriss und nutzt den bisherigen Linienstart bei Bedarf. Alle bisherigen Prüfungen
und Bewegungsgrenzen bleiben erhalten. Kein Beleg, dass dies alle325realen Ablehnungen erklärt.
230gezielte Regressionen/7neue Fälle grün, einschließlich47Feinfällen; [synthetischer Beleg](evidence/pv-dsm-fine-local-origin-synthetic-2026-12-07.json).



**07.12.2026 · Zeichenhilfe für manuelle Modulecken.** Im vorhandenen Umrisseditor gibt es ein
abschaltbares Zeichenraster, optionales Einrasten mit Shift-Umgehung, Fadenkreuz/Kantenvorschau
und einzeln verschiebbare grüne Ecken mit Rückgängig/Strg+Z.
[Bedienung](OPENSFM_THERMAL_PILOT_WINDOWS10.md#ecken-mit-zeichenraster-genauer-setzen--07122026).
Der lokale fine-2-Versuch wurde inzwischen mit98Nachführungen gemeldet; neue Feinprüfung siehe oben.


**07.12.2026 · Dünne und weich abgebildete Rahmen (PV-DSM-FINE-SOFT-RAIL-01).**
Der reale Feinlauf blieb bei578Umrissen/0Bewegungen/219unklarenTeilungen. Eine synthetisch
nachgestellte Schwachstelle war die bisher verlangte flache Rahmenspitze. Die neue Fassung
bestimmt die Rahmenmitte aus beiden Flanken bei halbem Kontrast; die übrigen Prüfungen bleiben.
Das erklärt nicht nachweislich alle realen Ablehnungen. Neue feste Prüfstufenzähler machen den
nächsten Versuch auswertbar. Der alte Feinbericht kann als Einstieg geladen werden; verwendet
wird automatisch dessen ursprüngliche Rahmenprüfung, ohne kumulative Bewegung.
213gezielte Tests/16neue Fälle grün, echter Qt-/CLI-/Abbruch-/Speicher-/Wiederöffnungsweg;
Sichtproben1200×780/900×650 lesbar.
[Synthetischer Beleg](evidence/pv-dsm-soft-rail-synthetic-2026-12-07.json).


**06.12.2026 · Kleine Restabweichungen örtlich feinjustieren (PV-DSM-FRAME-FINE-01).**
Der Nutzer bestätigt den breiten Zoom und allgemein passende Konturen, mit wenigen kleinen
Restversätzen. Eine eigene Feinjustierung arbeitet auf der gespeicherten Rahmenprüfung.
Anzahl, Reihenfolge und Ausgangsnummern bleiben erhalten.197gezielte Tests/24neue Fälle grün,
echter Qt-/CLI-/Abbruch-/Speicherweg; Sichtproben1200×780/900×650 lesbar.
[Synthetischer Beleg](evidence/pv-dsm-frame-fine-synthetic-2026-12-06.json); neue Downloads/CI siehe unten/PR9.


**06.12.2026 · Gesamtübersicht frei und scharf zoomen (PV-DSM-ROOF-ZOOM-01).**
Die Rahmenprüfung liefert lokal578Vorschläge,219unklar; Nutzer allgemein besser/wenige Restversätze.
Die neue Ansicht nutzt beim Zoomen die Fensterbreite und lädt den sichtbaren Bereich aus dem
Original-RGB nach. Die Erkennung und gespeicherten Berichte bleiben unverändert.85gezielte Tests/4neue Fälle grün;
Sichtproben1200×780/900×650 und1200×440 lesbar. [Synthetischer Beleg](evidence/pv-dsm-roof-zoom-synthetic-2026-12-06.json).


**06.12.2026 · Vorhandene Vorschläge an sichtbaren Rahmen prüfen (PV-DSM-FRAME-ALIGN-01).**
Der Vierer-Lauf liefert616Vorschläge/205Teilungswarnungen. Nutzerbeispiele zeigen versetzte
Umrisse und Teilüberlappungen. Die neue Rahmenprüfung arbeitet auf einem gültigen gespeicherten
Suchbericht und dessen Originalpixeln. Sie startet keine erneute Suche über das gesamte Dach.
231gezielte Tests/16neue Fälle grün, einschließlich echtem Qt-/CLI-/Speicher-/Abbruchweg.
Sichtproben1200×780/900×650 lesbar; [synthetischer Beleg](evidence/pv-dsm-frame-alignment-synthetic-2026-12-06.json).
Feste Testquelle und Abschluss-CI siehe Downloadabschnitt/PR9.

**05.12.2026 · Mehrere Referenzmodule für unterschiedliche Beleuchtung (PV-DSM-MULTI-REFERENCE-01).**
Zwei lokale Gesamtbildläufe sind vollständig:404Vorschläge/41unklare Teilungen und574/149.
Das zweite Ergebnis zeigt rechts mehr Umrisse. Mehr Vorschläge belegen keine höhere Genauigkeit.
Die neue gemeinsame Suche verwendet bis zu vier ausdrücklich ausgewählte ganze Beispiele.
Sie ergänzt keine unsichtbaren Grenzen und verändert keine Originalpixel oder Thermalwerte.
Der neue Bedienweg steht unter „Mehrere Referenzen“ am Ende dieser Anleitung; feste Testquelle
und abschließende CI-Belege siehe unten/PR9.205gezielte Tests/26neue Fälle
sind grün; beide Dialoge bei900×650 lesbar geprüft.

**05.12.2026 · Zeitlimit der Gesamtbildsuche wählbar (PV-DSM-WHOLE-TIME-01).**
Der aktuelle Nutzerlauf wurde nach900Sekunden bei72von110Abschnitten automatisch beendet.
Die neue Fassung bietet unter der Bereichswahl **„Zeitlimit für die Gesamtbildsuche“**:
15,30,60oder120Minuten, Standard **60Minuten**. Für den nächsten110erLauf60Minuten verwenden.
Rund23Minuten aus dem bisherigen Tempo sind nur eine Schätzung, keine Laufzeitgarantie.
Eine neue Suche beginnt wieder beim ersten Abschnitt; keine Fortsetzung abAbschnitt73.
Die Zeitwahl bleibt beim Öffnen gespeicherter Berichte erhalten, wird während der Suche
gesperrt und ändert weder Erkennungsschwellen noch die Abschnittsaufteilung. Fortschritt
und Abbruchdiagnose nennen das gewählte Limit. Kleine Ausschnittssuche bleibt5Minuten.
111gezielte synthetische Tests/7zusätzliche Fälle grün: alle vier Limits, echte Qt-Timer,
Stop/Neustart/Diagnose, alte Berichte und unveränderte kleine5Minuten-Suche. Sichtproben
1200×780/900×650 lesbar. Quell-ZIP und abschließende CI siehe unten/PR9.

**03.12.2026 · Abbruchdiagnose korrigiert (PV-DSM-RUN-DIAG-01).** Neuer Fenstertitel
**„DSM-Modulsuche – Ausschnitt / Gesamtbild“** und expliziter „Suchbereich für die nächste
Suche“. Ein alter geladener Ausschnittsbericht verändert diese gewählte Suche nicht mehr.

**03.12.2026 abends · Gesamtbild-Prüfung ergänzt.** Der kleine lokale Versuch liefert laut
Nutzer23Vorschläge/18zusätzlich; ganze Module visuell besser, gespeicherter DSM-Bericht
wie gespeichert wiedergeöffnet. Keine vollständige Erkennungs-/Qualitätsfreigabe.

**02.12.2026 · PV-DSM-REFERENCE-01 · technisch implementierter Versuch, reale Abnahme offen.**

Ein als passend gespeichertes ganzes Modul gibt Größe und Richtung vor. Das bereits vorhandene DSM liefert die örtliche Oberflächenneigung. SolarCheck sucht dazu passende RGB-Flächen und verlangt sichtbare Rahmen sowie passende geschätzte Oberflächenmaße. Dies ergänzt die bisherigen Erkennungsversuche ohne neues Training oder neue Photogrammetrie. [Aktueller Entwicklungsstand](AKTUELLER_ENTWICKLUNGSSTAND.md).

## Welche Datei verwenden?

Das **DSM des bereits fertigen RGB-Laufs** verwenden. Im verwendeten [OpenSfM-Quellstand8b6b77ef](https://github.com/OpenSfM/OpenSfM/blob/8b6b77efddebf4429044d3206c7dc21c4e767e08/opensfm/dataset.py) definiert `dsm_file()` die Datei `dsm.tif` im selben Depthmap-Ordner wie `ortho.tif`; [DSM-/Orthofoto-Zusammenführung](https://github.com/OpenSfM/OpenSfM/blob/8b6b77efddebf4429044d3206c7dc21c4e767e08/opensfm/dense/merge.py).

Üblicher Ort im vorhandenen RGB-Lauf:

```text
<RGB-Laufordner>\undistorted\depthmaps\dsm.tif
```

Der Dateidialog startet neben dem bereits ausgewählten RGB-Orthofoto und schlägt dort `dsm.tif` vor. Wurde nur das Orthofoto an eine andere Stelle kopiert, das DSM bewusst im ursprünglichen RGB-Lauf auswählen. Hier wurde keine private Datei geöffnet und ihr tatsächlicher lokaler Bestand nicht bestätigt. Bei fehlender Datei keine neue Rekonstruktion oder Berechnung starten; zunächst den vorhandenen RGB-Ausgabeordner prüfen. Die getrennte Thermal-Teilvorschau bleibt **unvollständig: 280 von 287 Bildern**.

## Lokal ausprobieren

Die neue Quellfassung verwenden; vorhandenes F:-Python und die bestehenden Datenordner beibehalten. Keine Paketinstallation nötig. Feste Quellfassung: **`8929c01178afe26907156b16b5d3c1bf31904010`**. [Quell-ZIP herunterladen](https://codeload.github.com/multicoptermedia-ship-it/MCM-SolarCheck/zip/8929c01178afe26907156b16b5d3c1bf31904010) und in einen neuen Ordner entpacken; vorhandene Datenordner beibehalten.

- ZIP: **3847780Bytes**.
- SHA256: `7c29a1a581d44be96f2494b1b7c18f6e599c8727db8cb3e0d09f933dc68052f4`.
- Alle1775versionierten Dateien einschließlich730Runtime-Python-Dateien und11Konfigurations-/Paketlisten bytegleich mit dem remote abgerufenen ZIP geprüft.
- Zeichenhilfe:104gezielte Regressionen/10neue Fälle und20Editorfälle nach letzter Vorschaukorrektur grün; vorherige DSM-Feinjustierung213gezielte Tests grün. Abschließende Windows-/Linux-CI des exakten finalen HEAD wird in [Draft-PR9](https://github.com/multicoptermedia-ship-it/MCM-SolarCheck/pull/9) belegt. Windows-Runner sind keine Windows10-Feldabnahme. Spätere reine Übergabedokumentation verändert die Runtime dieser festen Quelle nicht.

Falls die bisher geöffnete Ansicht noch aus einem älteren Quellordner stammt, mit PowerShell die neue entpackte Quelle öffnen:

```powershell
$solarCheckRoot = (Read-Host 'Vollständiger Pfad zum entpackten neuen Quellordner').Trim().Trim('"')
$solarCheckCompare = Join-Path $solarCheckRoot 'scripts\MCM_SolarCheck_THERMAL_RGB_VERGLEICH.py'
if (-not (Test-Path -LiteralPath $solarCheckCompare -PathType Leaf)) { throw 'Entpackten Quellordner prüfen.' }
& 'F:\MCM-SolarCheck\.venv\Scripts\python.exe' $solarCheckCompare --source 'F:\Auswertung1\20261113_185837_OpenSfM_THERMAL_Humintech-gesamt_oh9ptgy5'
```

Dieser Start öffnet den vorhandenen lokalen Vergleich, ohne RGB oder Thermal neu zu berechnen. Bei verschobenen Quelldateien den vorhandenen RGB-Auswahlweg verwenden und die Quellen nicht überschreiben. Der Ausgangslaufpfad muss weiterhin zum gespeicherten Vergleich passen.

1. Gespeicherten RGB-/Thermal-Vergleich und **PV-Modulgrenzen** öffnen.
2. Einen bestehenden kleinen RGB-Ausschnitt wählen. Ein ganzes, scharf umrandetes Modul in der Tabelle auswählen, auf **„Umriss passt“** setzen und **„Modul-Entwürfe und Prüfung lokal speichern“** drücken. Das Beispiel braucht vier sichtbare Rahmen und vollständige Ecken. Keine verdeckten Ecken ergänzen.
3. Das Beispielmodul in der Tabelle ausgewählt lassen und **„Mit ausgewähltem Referenzmodul und DSM suchen“** anklicken.
4. **„DSM auswählen“** → vorhandenes `dsm.tif` des RGB-Laufs. Die tatsächliche Höheneinheit als **„DSM-Höhen in Metern“** angeben. Eine anders deklarierte Einheit wird gesperrt.
5. **„Ähnliche Module suchen“** starten. Der bestehende App-Python läuft separat auf der CPU, mit Abbruchknopf und höchstens fünf Minuten. Keine Modelle, Compiler, SDKs oder GPU-Werkzeuge werden installiert.
6. Im Ergebnis zunächst die Ausschnittsübersicht ansehen. Die Auswahlzeile oberhalb des Bilds enthält das Beispiel und jeden Vorschlag. Auswahl zentriert die Fläche; Plus/Minus, Strg+Mausrad und Ziehen vergrößern/verschieben. Orange ist die ausgewählte Fläche, türkis mit dunklem Rand sind die übrigen Vorschläge. Der Größenwert in Metern ist eine **Schätzung aus Referenz und DSM**, keine geprüfte Vermessung.
7. Ein fertig berechneter Versuch wird automatisch separat lokal gespeichert. **„Gespeicherten DSM-Versuch öffnen“** lädt ihn ohne erneute Suche. Zum Vergleich der Beobachtungen **„Kennzahlen kopieren (ohne Bilder und Pfade)“** verwenden und ausschließlich diesen Text mitteilen; keine Bilder, DSMs oder privaten Pfade hochladen.

Neue Vorschläge werden in diesem Versuch **nicht automatisch in die vorhandenen Modul-Entwürfe übernommen**. Alte IDs, Umrisse, Beurteilungen, Notizen und Lernvorbereitungen bleiben erhalten. Die Zahl der Vorschläge ist keine bestätigte Anlagen-Modulzahl. Nach Abbruch kann mit einem neuen Versuch von vorn begonnen werden; es gibt keine Fortsetzung mitten in einem Korrelationsergebnis und kein Überschreiben des vorherigen abgeschlossenen Berichts.

## Verfahren und Grenzen

- Bestehende native RGB-Fenster bis2048×2048Pixel verwenden; ganze Anlage nicht unkontrolliert in den RAM lesen. DSM-Fenster begrenzt auf4096proAchse/8MillionenZellen, danach vorhandene GDAL-Rasterresampling-Funktionen im Speicher. Quellraster, CRS und Geotags werden nicht geschrieben.
- Das DSM muss ein bestehendes Einband-GeoTIFF im **gleichen projizierten Meter-CRS** wie RGB sein. Skala/Offset, gültige Datenmaske und endliche Höhen werden berücksichtigt. Mindestens drei originale DSM-Zellen über der kurzen Referenzkante; Hochskalieren erfindet keine zusätzlichen Höheninformationen. Thermal-Teilvorschau-DSM ist gesperrt.
- Standard-Numpy-Ausgleich einer örtlichen Ebene schätzt die Neigung im Modulinneren, aus der zwei Oberflächenkantenlängen abgeleitet werden. Absolute Höhe ist kein Modulmaß. NoData, unruhige Oberfläche, starke Nicht-Rechteckigkeit oder unzureichende Stützung sperren die betreffende Fläche. Ein geglättetes Dach-DSM muss nicht die tatsächliche Montageebene jedes aufgeständerten Moduls abbilden; die Größen bleiben ungeprüft.
- Standard-OpenCV-Templatekorrelation sucht neun Größenkombinationen80/100/120Prozent entlang der Referenzrichtungen. Anschließend: vier sichtbare helle Rahmen, vollständige gültige Pixel, DSM-Kantenlängen innerhalb15Prozent des Beispiels, räumliche Polygon-Dublettenprüfung. Keine blinde Vervielfältigung eines Rasters. Referenzüberlappungen werden nicht als neue Funde gezählt.
- Gleiche Bauart und annähernd gleiche Richtung vorausgesetzt. Unterschiedliche Typen/Ausrichtungen benötigen eigene Beispiele. Dieser begrenzte Versuch unterstützt keine beliebigen Perspektiven oder großräumig wechselnden Neigungen und liefert keine unabhängige Gesamtparkquote. Dunkle/fehlende Rahmen, Glanz oder stark andere Zellmuster können gültige Module zurückhalten. Unbekannte Stellen bleiben unbekannt.
- Korrelation ist ein Ähnlichkeitswert, keine Wahrscheinlichkeit und keine Modellfreigabe. Kein neues KI-Training, keine Gewichtsänderung, kein SfM-/Bildpaarabgleich, keine DSM-Erzeugung oder Orthorektifizierungs-Engine.

## Speicherung und Prüfung

Im bestehenden privaten Teilvorschauordner entsteht ein eigener `dsm-reference-<Kennung>.LOCAL.json`-Bericht mit RGB-/Thermal-/DSM-Prüfsummen, Referenz, Ausschnitt, lokalen Vorschlägen, Codehashs und Laufzeitversionen. Quelle/gespeicherte Modulprüfung vor und nach dem Versuch prüfen; parallele Änderungen verhindern die Veröffentlichung. Temporär schreiben und exklusiv atomar veröffentlichen; vorhandene Versuche nicht ersetzen, auch unter Windows auf Datenträgern ohne Hardlinks.

Wiederöffnung prüft Siegel, Datenformat, Quelle, Referenz und gespeicherten Reviewstand; keine Detektion oder Modellladung. Geänderte Quelle/Notiz/Beurteilung/Referenz macht den alten Versuch für diese Ansicht ungültig. Die Datei enthält private Pfade und Geometrie und bleibt lokal. Die Kopierfunktion gibt nur feste Zähler und ausschließlich false-Freigaben aus.

**Synthetischer Befund:** Ein Beispiel aus zwölf vollständig erzeugten Modulen findet elf weitere. Rotierte Module, andere DSM-Neigung mit gleicher Oberflächengröße, abweichende Größe, Belichtungsversatz, leere Position, NoData, fehlende Rahmen, grobes/raues DSM, Höheneinheit, CRS, Abbruch→Neustart→Speicherung→Wiederöffnung, veränderte Quellen und manipulierte Berichte geprüft. Echter CLI- und Qt-Unterprozess mit vorhandener Python-Laufzeit.38neue Fälle und133gezielte Regressionen bestanden, einschließlich Escape-/Fensterabbruch; Windows-/exakte HEAD-CI in PR9 belegen. Qt-Sichtprobe1200×780und900×650 mit erreichbaren Knöpfen geprüft. [Numerische synthetische Belege](evidence/pv-dsm-reference-synthetic-2026-12-02.json) für sechs Fälle, Beispiel von Trefferzählung ausgeschlossen; keine Kundenbilder hier verarbeitet und keine reale Erkennungsquote behauptet.

Die vorhandene Thermal-Kennzeichnung **„unvollständig: 280 von 287 Bildern“**, Quellen und gespeicherte eigene Thermal-Kameralösung bleiben erhalten. Regulärer Paarimport bleibt gesperrt. Keine bestätigte vollständige Abdeckung, geometrische Qualität, Celsiusmatrix oder physische Modul-ID.

## Abbruch ohne Erkennungsergebnis · FAILURE-01

Der erste lokale Versuch wurde vor Erstellung eines Berichts beendet. Das bedeutet nicht null erkannte Module. Der bisherige Worker verwarf die eigentliche Fehlerursache. Die neue Diagnosefassung überträgt ausschließlich feste Fehlercodes und feste Erläuterungen, keine privaten Pfade oder Exceptiontexte. Auch nach einem Fehler ist „Kennzahlen kopieren“ aktiv. Nur diesen Text mitteilen; weder DSM noch Originale hochladen. Zoom verändert nur die Darstellung, nicht die ursprünglichen Suchpixel. Keine weiteren Vergrößerungsversuche oder neue DSM-/Orthofotoberechnung erforderlich.

Beispiele: `DSM_RESOLUTION` zu grobe originale Höhenrasterzellen, `REFERENCE_NODATA` fehlende gültige Stützung, `REFERENCE_FRAME` Rahmenprüfung, `DSM_FORMAT_CRS_UNIT` Rasterformat/CRS/deklarierte Höheneinheit. Ursachen bleiben getrennt von Nulltreffern und technischen Abbrüchen. Die Schutzschwellen bleiben unverändert; die Diagnose ist noch keine Behebung der realen Ursache. Neue feste Quellfassung und Abschluss-CI siehe PR9.

## REFERENCE_FRAME · begrenzte Rahmenabtastung

Der Nutzerbericht lokalisiert den Abbruch in der Rahmenprüfung der Referenz. Die alte Prüfung tastete nur die gespeicherte Linie ab. Fünf synthetische Versätze von drei Pixeln wurden fälschlich abgelehnt. Neue Abtastung sucht jeden der vier hellen Rahmen in einer kleinen nativen Umgebung: Radius höchstens6Pixel und etwa10Prozent der kurzen Kante (mindestens2Pixel), drei Halbbreiten1/2/3Pixel. Ein Grat muss gegenüber **beiden** Nachbarseiten Kontrast und mindestens55Prozent gemeinsame Stützung haben. Fehlender Rahmen oder einfache Helligkeitsstufe genügt nicht. Kein Bildrand wird repliziert.

Gespeicherte Ecken werden nicht verschoben; Originale/Referenz/DSM-/NoData-/Größenprüfung bleiben unverändert. Kein Raster wird aufgefüllt. [Synthetische Vorher-/Nachher-Gegenprobe](evidence/pv-dsm-frame-band-synthetic-2026-12-02.json); die tatsächliche Abweichung im privaten Raster wurde hier nicht gemessen. Mit derselben Referenz und demselben DSM einmal erneut suchen, dann nur Kennzahlen oder Fehlercode mitteilen. Zoom bleibt rein visuell. Keine reale Erkennungs-/Qualitätsfreigabe.

## Nur das Beispiel gefunden · zusätzliche Formsuche

Der lokale Bericht mit0Vorschlägen/einemPeak/einer ausgeschlossenen Referenz bedeutet: Nur das Beispiel bestand den bisherigen Pixelvergleich. Keine weitere Fläche wurde erst durch DSM oder Rahmen verworfen. Zellmuster, Reflexion und Helligkeitsverteilung können den Bildvergleich beeinflussen; die private Ursache ist damit nicht vermessen.

Zusätzlicher Suchweg aus Rahmenform und Beispielgröße: Standard-OpenCV-Weiß-Tophat mit der kleinsten5/7/9/11/15erÖffnung, die die vier Beispielrahmen erhält, anschließend3erÖffnung gegen dünne Zellleitungen. Nur eine RAM-Darstellung, Quellen bleiben unverändert. Vier flach begrenzte Rahmen-/Nachbarschaftskerne, Minimum aller vier Kontraste; Mindestkontrast10 und neun Größen. Dadurch genügt keine starke Dreiseitenform. Die Formsuche verwendet keine kopierten Zellpixel.

Jeder Vorschlag muss anschließend die bisherigen nativen vier Rahmen, DSM-Oberflächenmaße, NoData- und Dublettenprüfung bestehen. Keine blinde Rasterfüllung/gesenkten Korrelationsschwellen. Die Bildähnlichkeit bleibt der auf0bis1begrenzte Pixelkorrelationswert und ist keine Zuverlässigkeitsangabe. Ein anders texturiertes, geometrisch gestütztes Modul kann einen niedrigen Bildähnlichkeitswert haben.

`search_counts.appearance_peaks` zählt Stellen aus dem Bildvergleich, `frame_peaks` aus der Formsuche; ihre Summe ist `image_peaks`, keine Modulzahl. `frame_search_supported` zeigt nur die Verfügbarkeit des Zusatzverfahrens für dieses Beispiel. Bei zu dünnen/schwachen Rahmen kann es ausfallen; der alte Bildvergleich bleibt verfügbar. Breite andere helle Muster oder veränderte Ausrichtung bleiben Einschränkungen. Vorhandene Berichte ohne Zusatzfelder bleiben lesbar, Quelle und Review werden weiter geprüft.

[Synthetischer Vorher-/Nachher-Befund](evidence/pv-dsm-frame-search-synthetic-2026-12-02.json): vier erzeugte Muster0/0/0/6→je11weitere passende Module, Beispiel ausgeschlossen; leere Stelle/DSM-Loch bleiben unbekannt.92gezielte Tests/14neue Fälle grün einschließlich echtem Qt-Unterprozess und Wiederöffnung. Keine reale Trefferquote. Nächster Test: denselben Ausschnitt, dasselbe Beispiel und DSM einmal suchen; ausschließlich neue Kennzahlen mitteilen. Keine Installation oder erneute Orthofotoberechnung.

## Gespeicherte47Vorschläge sichtbar prüfen · RESULT-VIEW-01

Nutzerbericht:47Vorschläge/40zusätzlich, aber nur das Beispiel sichtbar. Die bisherige Ansicht startete auf „Beispielmodul“ und zeichnete übrige Umrisse als dünne graue Linien. Auf hellen Modulrahmen können diese kaum auffallen.

Die neue DSM-Ansicht markiert übrige Vorschläge türkis mit dunkler Unterlage und V-Nummer, sofern die Fläche groß genug dargestellt ist. Zoom zeigt bei kleinen Flächen die Nummer. Nach dem Öffnen ist der erste Vorschlag orange ausgewählt; das Auswahlfeld zeigt etwa „Vorschlag1von47“. „Alle47Vorschläge anzeigen“ zeigt den ganzen Ausschnitt mit allen Umrissen. Eine andere Auswahl zentriert ihren Umriss; Plus/Minus und Verschieben bleiben verfügbar. V-Nummern sind nur Vorschlagsnummern dieses Berichts, keine bestätigten physischen Modul-IDs. Andere Problemstellenfenster behalten ihre bisherige Darstellung.

Vorige Fenster schließen, neue Quellfassung starten → gleicher gespeicherter PV-Ausschnitt/Beispiel → DSM-Fenster → **„Gespeicherten DSM-Versuch öffnen“** → zuletzt gespeicherten `dsm-reference-…LOCAL.json`-Bericht mit47Vorschlägen wählen. Das bestehende Ergebnis wird ohne erneute Suche geöffnet. Die Prüfung liest Quelle/Bericht, ändert jedoch weder gespeicherte Umrisse, Beurteilungen, Koordinaten noch die Erkennung. Die47werden nicht als korrekt oder vollständig bestätigt.

117gezielte Tests grün einschließlich synthetischer47erPixelkontrolle, Auswahl/Zoom/Übersicht, Nullbericht und Wiederöffnung ohne Erkennung. Synthetische Sichtproben1200×780/900×650 mit erreichbaren Knöpfen geprüft. Zunächst Umrisse an verschiedenen Stellen lokal ansehen. Danach nur Sichtbefund mitteilen, ob ganze Module, Teilflächen, Doppelumrisse oder fehlende Module auffallen. Private Berichte/Raster bleiben lokal.

## Innere Teilung und ganze Module · WHOLE-MODULE-01

Der Nutzer sieht Umrisse, die ein ganzes Modul aufteilen. Im synthetischen Gegenbeispiel
liefert die bisherige Suche neben passenden ganzen Modulen auch gleich große, um eine
halbe Modullänge verschobene Rechtecke. Diese überlappen mehrere echte Module. Ein
blindes Zusammenfügen würde das Modulmaß vergrößern und ist keine geeignete Korrektur.

Die neue Auswahl behält das ganze Referenzmaß bei. Nahe deckungsgleiche Varianten
werden zuerst zusammengefasst. Danach werden Profile quer zu den beiden kurzen
Außenrahmen mit der mittleren inneren Teilung des Beispielmoduls verglichen.
Konkurrierende überlappende Ganzmodul-Hypothesen werden unterdrückt; die gespeicherte
Referenz bleibt fest. Es werden keine Nachbarflächen verbunden, Ecken verschoben
oder fehlenden Hälften ergänzt. RGB-/DSM-/NoData-/Rahmenprüfung bleiben erforderlich.

Wenn sich innere und äußere Linien nicht ausreichend unterscheiden, steht bei
betroffenen Vorschlägen **„Teilung unklar“** im Auswahlfeld und **?V** an den übrigen
Bildumrissen. Diese Kennzeichnung fordert eine lokale Sichtprüfung, keine automatische
Korrektur. Ein Vorschlag ohne Kennzeichnung ist ebenfalls keine Qualitätsfreigabe.
Die Bildähnlichkeit bleibt der bisherige Korrelationswert, keine Wahrscheinlichkeit.

Nach Start der neuen festen Quellfassung denselben gespeicherten Ausschnitt und ein
wirklich ganzes Beispielmodul auswählen, dasselbe vorhandene RGB-DSM verwenden und
**einmal „Ähnliche Module suchen“** ausführen. Nur dieser neue Vergleich verwendet die
geänderte Auswahl. Alte47erBerichte bleiben unverändert und lesbar; bloßes Wiederöffnen
verbessert sie nicht. Die neue Ergebnisdatei wird separat lokal gespeichert und kann
anschließend ohne Suche wiedergeöffnet werden. Keine Installation oder erneute
RGB-/Thermal-/DSM-Berechnung erforderlich.

„Kennzahlen kopieren“ ergänzt `whole_module_selection`: `profiles_available` beschreibt
nur die Verfügbarkeit der Referenzprofile, `overlap_suppressed` die unterdrückten
Konflikte und `ambiguous_outlines` die verbliebenen unklaren Teilungen. Keine zusätzlichen
privaten Umrisse, Nummern, Maße oder Pfade werden kopiert. Alle Fachfreigaben bleiben false.

[Synthetischer Vergleich](evidence/pv-dsm-whole-module-synthetic-2026-12-02.json): fünf
kontrollierte Fälle11richtige+9zusätzliche→11richtige/0zusätzliche, Beispiel ausgeschlossen.
Eine fehlende Hälfte bleibt ungeklärt; bildlich ununterscheidbare Grenzen weiter8unklar.
135gezielte Tests einschließlich Abbruch/Speicherung/Altberichten/Wiederöffnung und
echtem Qt-Unterprozess bestanden, synthetische Sichtproben1200×780/900×650 lesbar.
Das ist kein trainiertes neues KI-Modell und keine reale Erkennungsquote. Den nächsten
lokalen Sichtbefund und ausschließlich die neuen Kennzahlen mitteilen.

## Gesamtes Dach inklusive Schatten prüfen · WHOLE-ROOF-01

Im bestehenden DSM-Fenster steht über „Ähnliche Module suchen“ eine Bereichswahl:
**„Gesamtes RGB-Orthofoto abschnittsweise prüfen · gleiche Modulausrichtung“**.
Der bisherige kleine Ausschnitt bleibt als Standard wählbar. Das neue Verfahren prüft
das gesamte ausgewählte RGB-Orthofoto; es erzeugt keine automatische Dachmaske.
Enthält die Datei weitere Dächer oder Gelände, gehört das ebenfalls zum Suchbereich.

1. Gespeicherten RGB-/Thermal-Vergleich und denselben PV-Ausschnitt öffnen. Das bereits
   als passend gespeicherte **ganze** Beispielmodul auswählen.
2. „Mit Referenzmodul und vorhandenem DSM suchen“ öffnen, dasselbe bestehende RGB-DSM
   wählen und dessen Höheneinheit Meter angeben.
3. Die neue Gesamtbild-Option wählen. Unter **„Zeitlimit für die Gesamtbildsuche“**
   **60Minuten** beibehalten, dann einmal „Ähnliche Module suchen“ anklicken.
   „Abschnitt … von … geprüft“ zeigt den Fortschritt. „Suche abbrechen“ beendet den
   eigenen Prozess. Nach Abbruch ist ein neuer Start möglich; halbe Ergebnisdateien
   werden nicht als fertiger Versuch veröffentlicht. Das gewählte Limit gilt für den ganzen
   Lauf, nicht pro Abschnitt; maximal120Minuten, jederzeit manuell abbrechbar.
4. Nach Abschluss zunächst die Übersicht ansehen. Auswahl eines Vorschlags lädt seine
   Umgebung aus begrenzten Originalpixeln. „Alle … Vorschläge anzeigen“ kehrt zur
   Gesamtübersicht zurück. Deren Zoom vergrößert die verkleinerte Darstellung; für
   feine Details einen Vorschlag in der Nähe auswählen bzw. das Original-TIFF ansehen.
5. Helle Bereiche, Schattenränder, dunkle Flächen, Aufbauten und äußere Modulreihen
   vergleichen. Auf geteilte, verschmolzene, doppelte und fehlende Umrisse achten.
   Danach „Kennzahlen kopieren“ als Text mitteilen, Ergebnis schließen und über
   „Gespeicherten DSM-Versuch öffnen“ ohne erneute Suche wieder aufrufen.

Das Referenzmodul wird einmal aus dem unveränderten ursprünglichen Ausschnitt
kalibriert. Danach werden native512/1024/2048Pixel-Fenster abhängig von seiner
Pixelgröße mit mindestens50Prozent Überlappung gelesen. Auch eine Referenz außerhalb
des gerade gelesenen Abschnitts bleibt dieselbe Referenz. Innenränder benötigen
echte Umgebung; globale räumliche Dublettenprüfung führt mehrfach gesehene Vorschläge
zusammen, ohne deren Bildähnlichkeit zu erhöhen. Gespeicherte Umrisse aus allen
Ausschnitten werden bei der zusätzlichen Vorschlagszahl berücksichtigt. Keine
automatische Verschmelzung ihrer IDs oder Übernahme in die Modulprüfung.

Rahmen-/DSM-/Größen- und Ganzmodulprüfung behalten ihre Schwellen. Die Schatten werden
nicht entfernt und die Originalbilder nicht normalisiert oder überschrieben. Ein
unkenntlicher Rahmen oder fehlendes DSM kann echte Module zurückhalten. Unterschiedliche
Modultypen/-richtungen benötigen später eigene Beispiele; ein einziges Beispiel
bestätigt keine Gesamtanlage. Es wird keine neue Photogrammetrie oder KI-Trainingsrunde
gestartet. Bestehende RGB-/Thermal-/DSM-Dateien bleiben erhalten.

Die native Verarbeitung lädt nie das ganze Orthofoto auf einmal. Maximal1024Abschnitte,
2000Endvorschläge und das gewählte Zeitlimit begrenzen diesen CPU-Versuch. Bei ausgeschöpftem Budget
wird kein fertiger Teilbericht als Gesamtergebnis veröffentlicht. Die Übersicht ist
auf maximal2048Pixel pro Achse begrenzt; das Auswahldetail liest maximal2048²Originalpixel.

Im teilbaren Text ergänzt `scope` ausschließlich feste Zähler:
`kind=whole_rgb`, `tiles_total`, `tiles_processed`, `tiles_without_support`,
`tile_edge_discarded`, `cross_tile_duplicates`. Abschnitte ohne RGB-/DSM-Stützung
bleiben unbekannt. Der Zähler erfasst vollständig ungestützte Abschnitte; einzelne
Löcher innerhalb sonst gestützter Abschnitte werden dadurch nicht vollständig beschrieben.
Geprüfte Abschnitte bedeuten **keine bestätigte vollständige
Modulerkennung oder Thermalabdeckung**. Mehrfach gelesene Pixel sind keine unabhängigen
Beobachtungen. Lokale Berichte enthalten zusätzlich Geometrie/Quellbezug und bleiben lokal.

[Synthetische Belege](evidence/pv-dsm-whole-roof-synthetic-2026-12-03.json):47von47weiteren
Modulen über5Abschnitte;46von46gestützten bei Abdunklung/einem DSM-Loch;153von153weiteren
Modulen eines dichten154erFelds über9Abschnitte. Derselbe dichte Einzelblock überschritt
zuvor das kleine Suchbudget.175gezielte Tests einschließlich15neuer Fälle bestanden:
Grenzen, Referenz außerhalb erster Kachel, bestehende Regionen, Quellen unverändert,
Abbruch→Neustart→Speichern→Wiederöffnung, fehlende DSM-Ausdehnung, manipulierter Scope,
echter Qt-Prozess/Fortschritt/Fehler und native Detailauswahl. Sichtproben1200×780/900×650
mit erreichbaren Knöpfen geprüft. Dies belegt die Technik an erzeugten Bildern;
natürliche Schattenrobustheit und reale Gesamtdacherkennung sind noch offen.

## Abbruchhinweis und trotzdem alte Vorschlagszahlen · RUN-DIAG-01

Der Nutzer meldet „Suche abgebrochen; vorheriger Bericht bleibt erhalten“ und kopiert
24Vorschläge ohne Gesamtbild-scope. Die bisherige GUI behandelt manuellen Abbruch und
Zeitlimit gleich. Zudem kann der Kopierknopf nach Abbruch die Zahlen des zuvor
geladenen erfolgreichen Berichts ausgeben. Diese Zahlen erklären den neuen Abbruch
nicht. Dauer, tatsächlicher Suchbereich und Ursache des früheren privaten Laufs sind
damit nicht bestätigt. Kein pauschales Verlängern des Zeitlimits oder blinder neuer
Erkennungslauf daraus ableiten.

Die neue Fassung trennt das **geladene Ergebnis** von dem **Suchbereich für die nächste
Suche**. Letzterer bleibt beim Öffnen eines alten Berichts erhalten. Beim Start nennt
die Statuszeile Bereich und Zeitlimit. Während der Suche können keine alten
Erfolgszahlen als aktuelle Kennzahlen kopiert werden. Eine vorherige Fehlerdiagnose
bleibt als „Letzte Diagnose“ ausdrücklich kopierbar.

Nach einem Abbruch lautet der Knopf **„Abbruchdiagnose kopieren (ohne Bilder und Pfade)“**.
Das Fenster dafür geöffnet lassen und nur diesen Text mitteilen:

- `check: solarcheck-dsm-run-failure-1` bezeichnet den aktuellen fehlgeschlagenen Lauf.
- `USER_CANCELLED`: Abbrechen/Schließen; `SEARCH_TIMEOUT`: Zeitlimit ausgelöst.
  Ausschnitt:300Sekunden. Gesamtbild:gewählte900/1800/3600/7200Sekunden, Standard3600.
- `scope: whole_rgb` oder `saved_region` zeigt den beim Start gewählten Bereich.
- `elapsed_seconds`, `processed_tiles`, `total_tiles` geben Laufzeit und letzte
  gemeldete Abschnittszähler an. `0/0` bedeutet noch keine Abschnittsrückmeldung,
  keine Feststellung über fehlende Module oder Abdeckung.
- `previous_result_displayed: true` bedeutet, dass weiterhin ein vorheriger Bericht
  angezeigt wird. `result_loaded: false`: kein neues Ergebnis in die Ansicht übernommen.
- `RESULT_NOT_LOADED` meldet einen Fehler beim Öffnen einer neuen Ergebnisvorschau;
  bisheriger Bericht und dessen Datei bleiben erhalten. Es kann bereits eine fertige
  neue Berichtsdatei vorhanden sein; daraus wird keine Qualitätsfreigabe abgeleitet.

Die Diagnose enthält keine Bilder, Pfade, Umrisse, Modul-/Lauf-IDs, Notizen oder freien
Exceptiontexte. Fachflags bleiben false. Erfolgreicher Neustart stellt den normalen
Kennzahlenknopf wieder her. Quellen, bestehende Berichte und Modulprüfung werden nicht
verändert. Neue Erkennungsschwellen, Training, Installation oder Neuberechnung sind
nicht Teil dieser Korrektur.

104gezielte synthetische Vergleichs-/GUI-/Speicherregressionen bestanden, davon7neue
Fälle: Stop/Timer getrennt, kein alter Zähler beim Abbruch, Auswahl nach Laden eines
alten Berichts erhalten, tatsächlicher Fortschritt1von5, Neustart mit anschließend
erfolgreichem Gesamtbericht, Vorschau-Ladefehler mit erhaltenem altem Bericht und
Datenschutzprüfung. Die alten Fehler wurden zuvor synthetisch reproduziert.
Sichtproben1200×780/900×650 mit erreichbarem Diagnoseknopf geprüft. Tatsächlicher früherer
privater Abbruchgrund war zunächst offen. Neue Diagnose05.12.bestätigt für den110erLauf
SEARCH_TIMEOUT nach900Sekunden/72Abschnitten; Gesamtdachabnahme bleibt unbestätigt.


## Mehrere Referenzen · MULTI-REFERENCE-01

Das erste Beispiel bleibt der Ausgangspunkt. Bis zu drei zusätzliche Beispiele dürfen aus
anderen gespeicherten Ausschnitten desselben RGB-Vergleichs stammen. Geeignet sind ganze,
als **„Umriss passt“** gespeicherte Module mit vier sichtbaren Außenrahmen, auch unter anderer
Beleuchtung. Die Anwendung erkennt oder bestätigt keine automatische Klasse „Schatten“ oder
„Spiegelung“. Stark überstrahlte, nicht mehr erkennbare Außenkanten sind kein geeignetes Beispiel.

1. Vorhandene passende Beispiele lokal speichern. Es müssen nur die wenigen Beispiele ausgewählt
   werden; keine Pflicht zur Bestätigung sämtlicher404oder574Vorschläge.
2. Mit einem ausgewählten Beispiel das DSM-Fenster öffnen, DSM/Meter und **Gesamtbild** wählen.
3. **„Weitere Referenzmodule wählen …“** anklicken. Ein Eintrag zeigt rechts das betreffende
   Modul vergrößert; mit Häkchen für die gemeinsame Suche auswählen. Ausschnittnummer und kurze
   lokale Modulnummer dienen der Orientierung. Plus/Minus, Übersicht und Strg+Mausrad sind
   verfügbar. **„Beispiele übernehmen“** bestätigt die Auswahl; Abbrechen lässt sie unverändert.
4. Zunächst die zwei bekannten Beispiele gemeinsam prüfen. Bis zu vier sind möglich. Die Beispiele
   müssen dieselbe Ausrichtung und annähernd dieselben DSM-Oberflächenmaße besitzen; andere Typen
   oder Richtungen gehören in einen anderen Versuch. Doppelte Beispiele derselben Fläche werden
   gesperrt. Ungültige gewählte Beispiele brechen den Versuch mit festem Fehlercode ab.
5. Zeitlimit60Minuten prüfen und **„Ähnliche Module suchen“** einmal starten. Mehr Beispiele
   erhöhen den Rechenaufwand; bei drei/vier Beispielen kann ein höheres gewähltes Limit sinnvoll
   sein. Das Limit gilt für den gesamten Lauf. Eine Abschnittsrückmeldung erfolgt, nachdem alle
   Beispiele für diesen Abschnitt geprüft sind. Der Abbruchknopf bleibt verfügbar.
6. Die dauerhafte Zeile **„Angezeigtes gespeichertes Ergebnis …“** beschreibt das bisher geladene
   Ergebnis. Der Fortschritt darunter gehört zur laufenden neuen Suche. Währenddessen sind die
   alten Zahlen kein neues Zwischenergebnis. Nach erfolgreichem Abschluss zeigt die Ergebnisliste
   sämtliche Beispielmodule und danach die zusammengeführten Vorschläge; Auswahl lädt native Details.
7. Normale, schattige und spiegelnde Bereiche auf ganze/geteilte/fehlende Umrisse vergleichen.
   Kennzahlen kopieren, schließen und den gespeicherten Versuch ohne neue Suche wieder öffnen.
   Im Text muss `reference_search.references_used` der gewählten Anzahl entsprechen.

Jede native RGB-/DSM-Kachel wird einmal gelesen. Jedes Beispiel wird einmal aus seinem eigenen
begrenzten Originalausschnitt kalibriert. Danach bleiben die bisherigen Einzelprüfungen aktiv:
vier sichtbare Rahmen, RGB-/DSM-Stützung und Oberflächenmaß innerhalb15Prozent. Zusätzliche
Beispiele derselben Maßgruppe/Richtung werden geprüft, unabhängig vom Startpunkt ihrer vier Ecken.
Die Beispiele selbst werden gemeinsam aus der Fundzählung ausgeschlossen. Ein Vorschlag enthält
lokal die Nummer des dafür ausgewählten Ursprungsbeispiels. Überlappungen werden räumlich
bereinigt; widersprüchliche oder zuvor unklare Umrisse bleiben als Prüfbedarf markiert. Es gibt
keine Erhöhung/Mittelung von Ähnlichkeitswerten und keine Mehrheits- oder Qualitätsfreigabe durch
mehrere Beispiele desselben Bildes.

Die alten404-/574-Berichtsdateien werden nicht überschrieben und ihre Zahlen nicht addiert.
Die gemeinsame Suchrunde braucht einen gleichzeitig gültigen gespeicherten Referenz-/Reviewstand.
Sie erzeugt einen eigenen atomaren Mehrfachbericht (`solarcheck-dsm-reference-comparison-2`,
Profil `rgb-multiple-examples-dsm-surface-size-1`). Die neue Fassung liest auch alte Einzelberichte;
eine alte Anwendung sperrt das neue Format. Wiederöffnung prüft alle Beispiele, Quellen,
Geometriezuordnungen und feste Zähler, startet aber keine neue Suche. Die nächste ausdrücklich
gewählte Suchbereichs-/Zeit-/Zusatzbeispielauswahl bleibt beim Öffnen eines Berichts erhalten.

Teilbare neue Zähler unter `reference_search`: `references_used`, `tile_reference_evaluations`,
`cross_reference_duplicates`. Letztere sind in `rejected.duplicates` enthalten, nicht zusätzlich
zu addieren. `scope.cross_tile_duplicates` zählt weiterhin Dubletten zwischen Kacheln je Beispiel.
Die späteren konfliktbedingten Warnungen sind keine bestätigten Fehlmodule, fehlende Warnungen
keine Fehlerfreiheitsfreigabe. Vier Beispiele können dieselben unbekannten Stellen übersehen.

Diese Erweiterung ist ein referenzgestütztes Suchverfahren mit vorhandenen Standardfunktionen.
Sie trainiert kein neues KI-Modell und führt keinen Belichtungsausgleich oder eine Rekonstruktion
überstrahlter Details durch. Eine spätere Kontrastvariante muss separat gegen zusätzliche Fehler
geprüft werden. Bestehende Quellen, Modul-IDs, Notizen, Lernvorbereitungen,280/287-Kennzeichnung,
Import-Sperre und Fachflags bleiben erhalten. Natürliche Gesamtpark-/Schatten-/Reflexionsqualität
bleibt anhand der lokalen Ergebnisse zu prüfen.


Technischer synthetischer Nachweis:205gezielte Fälle grün, davon26neu. Vier Beispiele unter
zwölf erzeugten Modulen ergeben acht weitere Vorschläge; alle Beispiele ausgeschlossen,
24Dubletten zwischen den Referenzen zusammengeführt. Zwei Beispiele aus getrennten Ausschnitten
finden46weitere unter48erzeugten Modulen über fünf Kacheln/zehn Referenzprüfungen. Beleuchtungs-
und Überstrahlungsgegenprobe sowie Abbruch/Neustart/Quelländerung/Schema-Manipulation/Datenschutz
und tatsächlicher Qt-/CLI-Speicher-/Wiederöffnungsweg geprüft. Dies ist keine natürliche
Erkennungsquote. [Numerischer Beleg](evidence/pv-dsm-multi-reference-synthetic-2026-12-05.json).


## Gespeicherte Vorschläge an Rahmen prüfen · FRAME-ALIGN-01

1. Im DSM-Fenster **„Gespeicherten DSM-Versuch öffnen“** und den ursprünglichen616er-Bericht
   auswählen. Es müssen616Vorschläge und vier Beispielmodule als angezeigtes Ergebnis erscheinen.
2. **„Gespeicherte Vorschläge an Rahmen prüfen“** anklicken. Die Prüfung verwendet das DSM und
   die Referenzen dieses Berichts. Sie liest begrenzte native Umgebungen der vorhandenen Umrisse;
   es werden keine neuen Modulpositionen gesucht oder Rasterplätze aufgefüllt.
3. Fortschritt erfolgt je **Vorschlag**, nicht je Dachabschnitt. Der vorhandene Abbruchknopf und
   die gewählte Zeitgrenze bleiben wirksam. Das bisherige Ergebnis bleibt währenddessen sichtbar.
4. Nach Abschluss bekannte versetzte Stellen vergleichen. Die Auswahl enthält **„Ausgangs-V…“**,
   damit sich beispielsweise der bisherigeV18 wiederfinden lässt. Die Bildähnlichkeit bleibt der
   unveränderte Wert der Ausgangssuche; sie wird durch eine neue Kontur nicht erhöht.
5. Kennzahlen kopieren. Das Profil lautet `rgb-example-dsm-native-frame-alignment-1` und der Text
   enthält `frame_alignment`. Danach schließen und das neue Ergebnis wieder öffnen; Wiederöffnung
   führt keine erneute Analyse aus.

Die vorhandene Standard-OpenCV-Liniennachführung darf eine Kontur nur in begrenzter Umgebung
ändern: Radius höchstens24Pixel bzw.20Prozent der kurzen Kante, Ecke höchstens1,7Radien bewegt,
Flächenverhältnis0,7bis1,3. Neue Positionen brauchen vier sichtbare RGB-Rahmen, vollständige gültige
Pixel, passende DSM-Oberflächenmaße und bildlich gestützte äußere Endprofile. Zwei klar innere
Endprofile können einen falschen Teilumriss ausschließen. Fehlende/überstrahlte Grenzen bleiben
unklar. Es gibt keine blinde Ausrichtung an einem rechnerischen Raster oder Übernahme von
benachbarten Modulpositionen. Die ursprünglichen gespeicherten Referenzumrisse bleiben unverändert.

Nach der Bildprüfung wird auch eine Teilflächenüberlappung von mehr als15Prozent der kleineren
Fläche berücksichtigt. Die frühere alleinigeIoU-Grenze0,2 kann bei gleich großen Rechtecken
Überlappungen bis etwa einem Drittel ihrer Fläche zulassen. Bildlich stark gestützte Konturen
haben Vorrang vor schwächeren versetzten Alternativen; gleichwertige konkurrierende Grenzen
bleiben ausdrücklich unklar. Eine wegfallende Warnung ist keine fachliche Modulfreigabe.

Die festen Zähler unter `frame_alignment` beschreiben Eingabe, bewegte/unveränderte Vorschläge,
verworfene innere Teilungen, ausgeschlossene Referenzüberlappungen, bereinigte Dubletten,
verbleibende Vorschläge/unklare Grenzen und aufgelöste Warnungen. Bewegte/unveränderte Vorschläge
werden vor der anschließenden Dublettenbereinigung gezählt. Die normalen Suchzähler und110Kacheln
stammen weiterhin aus dem ursprünglichen Suchlauf. Sie bedeuten keine neue Dachsuche.

Ein eigener Parent-gebundener Bericht (`solarcheck-dsm-frame-alignment-1`) speichert das Ergebnis.
Ursprünglicher Bericht, RGB/Thermal/DSM, Modulprüfung, IDs und Notizen bleiben erhalten. Parent-
Dateiname und Siegel, Quellen-/Reviewstand, ursprünglicher Vorschlagsindex/Score sowie die begrenzte
Geometriebewegung werden bei Wiederöffnung geprüft. Der Parent muss lokal erhalten bleiben.
Keine verkettete Nachführung bereits nachgeführter Berichte. Eine ältere Anwendung sperrt den neuen
Berichtstyp. Fachflags bleibenfalse; keine neue Photogrammetrie, Installation oder Trainingsrunde.

## Gesamtübersicht zoomen und das Dach verschieben

1. Den gespeicherten578er-Bericht über **„Gespeicherten DSM-Versuch öffnen“** laden.
2. **„Alle578Vorschläge anzeigen“** führt zur vollständigen Übersicht.
3. Mit **+** hineinzoomen oder **Strg+Mausrad** über der gewünschten Stelle verwenden.
   Die vergrößerte Ansicht nutzt die verfügbare Bildfläche; sie bleibt kein schmaler Dachstreifen.
4. Mit gedrückter **linker Maustaste** das Dach verschieben. Auch nach einer Modulauswahl
   bleibt das ganze RGB-Raster erreichbar. Der sichtbare Bereich wird nachgeladen.
5. **−** verkleinert; **„Alle578Vorschläge anzeigen“** stellt die Übersicht wieder her.

Die Gesamtübersicht bleibt eine begrenzte Vorschau. Detailfenster stammen aus dem vorhandenen
RGB-GeoTIFF, mit höchstens2048Ausgabepixeln pro Achse; große Fenster werden durch GDAL verkleinert,
bei genügend Zoom native Pixel verwendet. Weitere Vergrößerung erzeugt keine neuen Bilddetails.
Es bleibt jeweils nur ein Detailfenster im Cache. Vor jeder Anzeige wird die unveränderte Quelle
geprüft, auch beim Cachetreffer. Keine neue Modul-/DSM-Suche, Retusche oder Photogrammetrie.
Gespeicherte Geometrie, Zuordnung, Bildähnlichkeit und Fachflags bleiben unverändert. Die gezeigten
Restversätze sind weiterhin gesondert lokal zu prüfen; der Zoom korrigiert sie nicht.

## Kleine Restabweichungen örtlich feinjustieren

1. Den gespeicherten **578er-Bericht der Rahmenprüfung oder einen vorhandenen fine-1/fine-2-Bericht (auch mit98Nachführungen)** öffnen. Suchbereich und nächste
   Referenzauswahl verändern diesen gespeicherten Bericht nicht.
2. DSM-Höheneinheit **Meter** wählen und **„Umrisse örtlich feinjustieren“** anklicken.
3. Fortschritt je Vorschlag und vorhandenen Abbruchknopf verwenden. Der Prozess arbeitet auf
   vorhandenen RGB-/DSM-Fenstern, ohne erneute Suche über das Dach oder neues Training.
4. Nach Abschluss bekannte kleine Restversätze ansehen. Anzahl, Reihenfolge, ursprüngliche
   Vorschlagsnummern und ursprüngliche Bildähnlichkeit bleiben erhalten. Die Kennzahlen tragen
   das Profil `rgb-example-dsm-native-frame-fine-3` und die Blöcke `frame_fine_alignment` und `fine_gate_counts`.
5. Schließen und den neuen separaten Bericht wieder öffnen. Die ursprüngliche Suche, ihre
   Rahmenprüfung und alle Quellen bleiben lokal erhalten; beide Vorberichte werden zum
   Wiederöffnen benötigt. Ein alter fine-1/fine-2-Bericht wird bei erneuter Prüfung nicht als Geometriequelle genutzt;
   der Knopf verwendet seinen ursprünglichen Rahmenbericht. Ein neues fine-3-Ergebnis bleibt
   gegen wiederholtes Nachführen gesperrt. Alle bisherigen Berichte erhalten.

Die ursprüngliche OpenCV-Liniennachführung verlangt standardmäßig mindestens zwei geänderte
Kanten. Nur in diesem eigenen Feinweg darf eine einzelne bildlich gestützte Kante geändert
werden. Danach werden helle Rahmenmitten aus nativen Pixeln mit Standard-OpenCV-Huber-Linienfit
nachgeführt. Vier zentrierte Rahmen, gültige Originalpixel, passende DSM-Maße sowie äußere statt
innere Endprofile bleiben erforderlich. Bewegung je Ecke höchstens8Pixel bzw.10Prozent der
kurzen Kante, Winkeländerung höchstens3Grad, Flächenverhältnis0,85bis1,15. Neue starke
Überlappungen von mehr als15Prozent der kleineren Fläche werden gesperrt; bestehende
konkurrierende Grenzen bleiben unklar. Es werden keine neuen Instanzen ergänzt oder entfernt.
Fehlende oder überstrahlte Rahmen werden nicht erfunden und Originalpixel nicht retuschiert.

`frame_alignment` bleibt der historische Block der ersten Rahmenprüfung. Der neue Block
`frame_fine_alignment` nennt Eingabe, bewegte/unveränderte Umrisse, wegen Überlappung gesperrte
Bewegungen, verbleibende unklare Umrisse und aufgelöste Warnungen. Die aktuellen Teilungswarnungen
stehen ebenfalls unter `whole_module_selection`. Kachel-/Suchzähler gehören weiterhin zum
ursprünglichen Suchlauf. Eine geringere Warnzahl ist keine Fachfreigabe. Größere Versätze und
sichtbare Module ohne Vorschlag sind separat zu prüfen; dieser Schritt füllt kein Raster.


## Prüfstufen der Feinjustierung · fine-2/fine-3

`fine_gate_counts` zählt für jeden Eingabeumriss genau einen Endpunkt der Prüfung.
`no_ridge_fit`: nicht genügend beidseitig gestützte Rahmenmitten; `already_centered`:
vorgeschlagene Bewegung kleiner0,25Pixel (keine Bestätigung der tatsächlichen Lage);
`outside_limits`: Bewegungs-/Winkel-/Flächengrenze; `unsupported_frame`: fehlende Pixel- oder
Rahmenstützung; `dsm_size`: DSM-Maß abweichend; `outer_profile`: äußere Modulgrenzen nicht
belegt; `uncentered_frame`: vorgeschlagene Linie nicht mittig auf vier Rahmen;
`invalid_local_geometry`: ungültige lokale Geometrie; `outside_report_window`: außerhalb des
Berichtsfensters; `candidate_proposed`: vollständiger Bewegungsvorschlag vor Überlappungsprüfung.
Die Summe entspricht `input_proposals`; `candidate_proposed` entspricht `moved + overlap_blocked`.
Beim Laden werden diese Beziehungen geprüft. Die Zähler enthalten keine Pfade, Bilder oder
Koordinaten. Alte fine-1-Berichte bleiben ohne diese neuen Zähler lesbar.

Die neue Rahmenmitte verwendet beidseitige halbe Kontrasthöhe und lineare Interpolation anstelle
einer breiten flachen Spitze.24von32Abtaststellen, OpenCV-Huber-Linienfit und die bisherigen
Vier-Rahmen-/DSM-/NoData-/Außenprofil-/Überlappungsprüfungen bleiben erforderlich. Vier kontrollierte
dünne/geglättete Rahmenfälle verbessern die Umrissüberdeckung von0,9756 auf0,9977–0,9996;
dies ist eine synthetische Gegenprobe und keine Feldquote. Starke Unschärfe, fehlende Rahmen,
größere Versätze und fehlende Module bleiben gesonderte Aufgaben.


Bei fine-3 läuft zunächst dieselbe örtliche Rahmenmittenprüfung direkt am ursprünglichen Umriss.
Eine Bewegung unter0,25Pixel lässt den Umriss unverändert. Ohne zulässigen direkten Fit folgt der
bisherige Linienstart mit identischen Prüfungen gegen den ursprünglichen Umriss. Ein bereits
nachgeführter fine-2-Bericht wird zum Auffinden der ursprünglichen Rahmenprüfung benutzt; seine
98Bewegungen werden nicht als neue Ausgangsgeometrie aufaddiert. Der eigene neue Bericht trägt
Profilfine-3, Vorgänger und Quellen bleiben erhalten. Fine-1/2 sind weiter lesbar; alte Apps sperren fine-3.

Die Prüfstufenzähler nennen pro Vorschlag einen endgültigen Ausgang, keine Summe beider Versuche.
`already_centered` bezeichnet weiterhin nur eine vorgeschlagene Bewegung unter0,25Pixel und bestätigt
keine physische Modulgrenze. Große Restversätze, vollständig überstrahlte/fehlende Rahmen und Module
ohne Vorschlag werden durch diese Feinjustierung nicht ergänzt. Nach dem nächsten lokalen Versuch
Profilfine-3, `frame_fine_alignment`, `fine_gate_counts` und einen kurzen Sichtbefund vergleichen.
Für diesen Vergleich gespeicherte Referenzen und Modulprüfungen zunächst unverändert lassen.
