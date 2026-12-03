# Module mit Beispielumriss und vorhandenem RGB-DSM suchen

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

Die neue Quellfassung verwenden; vorhandenes F:-Python und die bestehenden Datenordner beibehalten. Keine Paketinstallation nötig. Feste Quellfassung: **`9052a064c8031ebd73a2928a5cd33e8fbc77f5e0`**. [Quell-ZIP herunterladen](https://codeload.github.com/multicoptermedia-ship-it/MCM-SolarCheck/zip/9052a064c8031ebd73a2928a5cd33e8fbc77f5e0) und in einen neuen Ordner entpacken; vorhandene Datenordner beibehalten.

- ZIP: **3751393Bytes**.
- SHA256: `30c2cb00284f958009f01787779e93438302aea32fb91b82b4b43942bcfe0dec`.
- Alle1759versionierten Dateien einschließlich726Runtime-Python-Dateien und11Konfigurations-/Paketlisten bytegleich mit dem remote abgerufenen ZIP geprüft.
- Diagnosekorrektur:58gezielte Tests einschließlich8neuer Fehlerfälle grün; vorher38neue/133gezielte Tests. Abschließende Windows-/Linux-CI des exakten finalen HEAD wird in [Draft-PR9](https://github.com/multicoptermedia-ship-it/MCM-SolarCheck/pull/9) belegt. Windows-Runner sind keine Windows10-Feldabnahme. Spätere reine Übergabedokumentation verändert die Runtime dieser festen Quelle nicht.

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
