# CVUT-YOLO: öffentlicher Erkennungsbefund, Stand 30.11.2026

Das bereitgestellte Paket enthält vortrainierte RGB-Modellgewichte. Der Zugriff ist gelöst. Die öffentliche Prüfung belegt einen Fortschritt bei den PV-Flächen, aber noch keine brauchbare automatische Modulzählung. Dafür ist **kein neuer Installations- oder unveränderter Wiederholungslauf beim Nutzer** erforderlich.

## Fortsetzung: ursprüngliche Grid-Referenzen und begrenzte Lernversuche

Der [neue geprüfte Referenzimport](CVUT_GRIDREFERENZEN.md) übernimmt Originalpolygone statt der fehlerhaften YOLO-Texte. Öffentliche Qualifikation:2831geometrisch verwendbare Flächen,589ausgenommene Rand-/beschnittene Flächen und11Flächen eines vollständig zurückgestellten Bildes. Kein Pixel-/Trainingsstart durch den Import und keine rekonstruierte Anbieteraufteilung. Speicherung/Wiederöffnung und Quellenbindung sind geprüft.

13gesondert gesichtete öffentliche Kontexte mit354Modulbeobachtungen wurden für zwei begrenzte Forschungsversuche verwendet. Sie dekodieren ausdrücklich nur öffentliche RGB-Bilder. Alte Gewichte/Berichte und die unzugewiesene globale Referenz bleiben erhalten. Beide Versuche verschlechtern die strengen ganzen Grenzen und werden **nicht übernommen**:

| Dieselben drei033-Entwicklungsbilder, strenge Masken-IoU75 | Treffer | Zusätzliche Vorschläge | Fehlend |
| --- | ---: | ---: | ---: |
| Erhaltener d80-Kandidat | 166 | 141 | 182 |
| 39Updates auf13geprüften CVUT-Kontexten | 151 | 322 | 197 |
| 104Updates nur Kopf, alte009-Kontexte und affine Verkürzung | 156 | 158 | 192 |

Das74erSchrägbild bleibt bei0Treffern. Sinkender Lernfehler und mehr Rohvorschläge sind keine Verbesserung der Modulzählung. Keine Fortsetzung dieser zwei Kandidaten; als nächstes passende verkürzte ganze Modulansichten anhand der **Trainingsmetadaten009/018/029** auswählen und deren native Beschriftung prüfen.033nicht zur Auswahl von Trainingsbildern,024weiter unberührt. Quellgruppen und Projektionspolitiken bleiben ausdrücklich benannt; die mehrfach verwendete033-Auswertung ist keine unabhängige Qualitätsmessung.

## Vorheriger Fortsetzungspunkt: PV-INSTANCE-DIAG-01

Die lokale Zoom-/Modulsuche ist nach Nutzerbestätigung vom30.11. begrenzt bestanden. Der aktuelle Auftrag betrifft wieder die **Erkennung ganzer Module**. Eine neue Variante wurde heute nicht in die Anwendung übernommen: Die öffentlichen Gegenproben zeigen keine allgemeine Verbesserung.

Die unveränderten experimentellen `d80be7a0…cdc27`-Gewichte wurden auf denselben drei vollen033-Bildern14/17/18 mit152/122/74Referenzbeobachtungen geprüft. Allein das1024erRaster liefert zusammen225Treffer/82zusätzliche/123fehlend bei Masken-IoU50 und166/141/182 bei strengerIoU75. Diese Baseline wurde exakt reproduziert. Die mehrfach benutzte Entwicklungsvalidierung ist kein unabhängiger Qualitätstest;024bleibt ungelesen. Quelle/Referenzpolitik/COCO-Bewertung und alte Berichte bleiben unverändert.

| Methode, feste Entwicklungsbilder | IoU75: Treffer / zusätzlich / fehlend, Bild14 | Bild17 | Bild18 |
| --- | ---: | ---: | ---: |
| Baseline, native1024→256 | 124 / 28 / 28 | 42 / 105 / 80 | 0 / 8 / 74 |
| Vereinigung vier Vierteldrehungen | 133 / 60 / 19 | 28 / 221 / 94 | 0 / 35 / 74 |
| Konsens mindestens zweier Drehungen, geometrischer Medoid | 130 / 21 / 22 | 16 / 138 / 106 | 0 / 7 / 74 |
| Baselineumriss nur mit Unterstützung einer weiteren Drehung | 123 / 21 / 29 | 39 / 80 / 83 | 0 / 3 / 74 |

Mehrere Ansichten beheben einzelne Auslassungen, verschlechtern aber andere Bilder oder liefern zusätzliche falsche Umrisse. Der Unterstützungsfilter reduziert zusätzliche Vorschläge und verliert zugleich passende Module; er ist kein Vollständigkeitsnachweis. Keine Auswahl der besten Drehung je Bild anhand seiner Referenz und keine pauschale Aktivierung dieser Heuristiken.

Für das schwierigeBild18 liefern native256-Kacheln0Treffer/61zusätzliche/74fehlend, mit Vierteldrehung0/105/74. Rechteckige512×128-Fenster ergeben bei1220Fenstern0/84/74. Die Eigenvorlagenprobe ergänzt auf allen drei Bildern keinen Vorschlag. Die Methoden sind getrennte Forschungsprofile; unveränderte Originalbilder/Koordinaten und alte Gewichte bleiben erhalten.

Eine **gezielt anhand der Referenz lokalisierte Diagnose** zeigt, dass die vorhandene Instanzvorhersage auf dem Schrägbild kleine Blöcke innerhalb stark verkürzter ganzer Module abgrenzt. Die Referenzpolygone stimmen dort visuell mit den ganzen Modulstreifen überein. Gamma/CLAHE erhöhen stellenweise Werte und Vorschlagszahlen, belegen aber keine korrekten ganzen Module; die affine Sichtprobe liefert ebenfalls keine Lösung. Diese Fenster wurden mithilfe der Referenz gefunden und sind ausdrücklich **keine unabhängigen Qualitätsmessungen**. Sie fließen nicht als verbesserte Vollbildtreffer in die Tabelle ein. Unterschiedliche Instanzen nicht blind morphologisch zusammenfügen: Das kann benachbarte Module verschmelzen.

### Öffentliche CVUT-RGB-Referenzen: Beschriftungsfehler vor Training klären

Das bereits bereitgestellte ursprüngliche Paket `PV_module_segmentation_dataset.zip` wurde erneut nur über begrenzte Archivbereiche gelesen: Verzeichnis und RGB-Annotationsbytes, **keine Bilddekodierung, kein Modell-/Trainingsstart**, keine Vollarchivkopie. Die [offizielle CVUT-Seite](https://imr.ciirc.cvut.cz/Datasets/PVsegmentation) bleibt die fachliche Quelle; der persönliche Übertragungslink gehört nicht in Git.

Im RGB-YOLO-Datenbereich liegen53Bilddateien,53Grid-JSONs und53YOLO-Texte. Die Grid-Dateien enthalten3431Flächen, die YOLO-Texte7768Zeilen. Davon sind4284Zeilen exakte numerische Wiederholungen innerhalb derselben Datei;69Zeilen haben keine gültige Vier-Ecken-Feldzahl(68mit18Tokens, eine mit10 statt9).1269Zeilen enthalten Koordinaten außerhalb0..1. Diese Zähler **überlappen** und dürfen nicht addiert werden. Die Quellroutine schreibt im Anhängemodus und garantiert beim erneuten Durchlauf keinen Zeilenumbruch zwischen altem und neuem Inhalt. Das erklärt ein mögliches Entstehungsmuster, beweist aber nicht, mit welchen Dateien veröffentlichte Gewichte trainiert wurden. Fremdcode wurde nur als Text gelesen und nicht ausgeführt.

Die YAML nennt `images/train`, `images/val`, `images/test`, die entsprechenden Bild-/Labelordner enthalten jedoch keine Dateien. Die veröffentlichte Aufteilung und unabhängige Anlagenzuordnung lassen sich aus diesem Paket daher nicht wiederherstellen. Eine zufällige Bildaufteilung wäre kein Ersatz für getrennte Anlagen/zusammengehörige Ansichten. Alle Grid-Zellen haben `truncated=false`; dennoch liegen teilweise Ecken außerhalb des Bildes. Das Flag bestätigt somit keine sichtbaren ganzen Module. Auch nach bloßer Dublettenentfernung sind die Texte keine geprüfte Trainingsreferenz.

Nächster konkreter Teil ist ein **eigener geprüfter Bezug auf die Grid-Polygone mit sauberer Bild-/Anlagengruppierung und expliziter Rand-/Ignore-Politik**. Keine unsichtbaren Ecken ergänzen, keine ungeprüften Zeilen stillschweigend abschneiden, keine Vermischung mit privaten sichtbaren Eckenumrissen. Der MIT-Text gehört zum Annotationstool und ist keine Lizenzfreigabe aller Bilder oder Gewichte. Daten-/Code-/Gewichtsrechte bleiben getrennt unreviewed. CRC und Mitglied-SHA sind lokal beobachtet; eine vollständige Anbieter-SHA des699176611Byte-Archivs ist nicht geprüft.

[Gesicherte Zahlen und Mitglied-SHA](evidence/cvut-yolo-instance-diagnostics-2026-11-30.json) sowie [elf historische Quellproben](evidence/cvut-yolo-instance-diagnostics-2026-11-30-sources.zip) enthalten keine Bilder, Gewichte oder persönlichen Transferlinks. Bericht-SHA `e44790897c98ce22bc42bb0210fa87616e3f41a530e16aeb5bd844da8024e170`. Der Bereichsabruf im gesicherten Inventarskript verwendet statt des persönlichen Links eine Umgebungsvariable; sein gespeicherter Quell-SHA bezeichnet diese ausdrücklich redigierte Fassung. Die Proben haben feste temporäre Cloudpfade und sind kein neuer Windows-Start oder produktiver Trainer. **Kein neuer unveränderter Nutzerlauf und keine Installation nötig.** Automatische Modulzählung, Feldqualität und Produktintegration sind weiter offen.

## Vorheriger Fortsetzungspunkt: CVUT-YOLO-NATIVE-01

Die nachgelagerte Umrissprüfung enthielt eine unpassende Annahme: Das Seitenverhältnis eines Moduls wurde im Bild auf 1,25 bis 2,8 begrenzt. Bei projizierten, schräg gesehenen Flächen ist dieses Verhältnis kein festes physisches Modulmaß. Schon **60 von 117 Referenzumrissen** fallen außerhalb dieser Grenze. Außerdem kann ein ganzes Modul einen engen gewählten Ausschnitt großteils ausfüllen.

Der eigene Forschungs-Viereckpfad verwendet die Hülle aller Maskenteile derselben vorhergesagten Instanz und eine OpenCV-Polygonannäherung mit zwei Prozent Umfangstoleranz; wenn kein konvexes Viereck entsteht, ein minimales umschließendes Rechteck. Keine Vermischung verschiedener Instanzen und keine Referenzmaske beim Umrissbilden. Mindestfläche/Füllung, Rand-, Geometrie- und Dublettenprüfung bleiben. Die größere erlaubte ROI-Fläche wird ausdrücklich nur für diesen Profilaufruf gewählt; die Standarddetektoren behalten ihre bisherige Maximalfläche von 20 Prozent.

**Gleiche Gewichte, gleiche 24 Ausschnitte, gleiche 117 Referenzbeobachtungen, kein weiteres Training:**

| Auswertung auf dem gespeicherten 256er Referenzraster | Treffer | Zusätzliche Vorschläge | Fehlend |
| --- | ---: | ---: | ---: |
| Bisheriger Umrisspfad, exakt reproduziert | 59 | 45 | 58 |
| Neuer Viereckpfad | **85** | **62** | **32** |

Die Korrektur liefert 26 zusätzliche Treffer und 26 weniger fehlende Module, zugleich 17 zusätzliche Vorschläge mehr. Das ist eine messbare Verbesserung, weiterhin keine ausreichende automatische Anlagenzählung oder unabhängige Genauigkeitsfreigabe.

Der Eingabemaßstab wurde separat geprüft: Das vorhandene öffentliche 033-Archiv wurde vollständig gegen die Anbieter-SHA geprüft. Nur die bisherigen 24 Ausschnitte wurden mit dem unveränderten ursprünglichen Adapter in nativen 512 Pixeln im RAM rekonstruiert. Originalrecord, native RGB-/Instanzhashs und die exakte bisherige 2×2-Reduktion stimmen für jeden Ausschnitt überein. Keine neuen Daten/Splits, kein Download, kein Pixelcache, keine Testanlage 024. Dieselben Gewichte `d80be7a0…cdc27` bleiben erhalten.

| Vergleich auf **gemeinsamem nativen 512er Referenzraster** | Treffer | Zusätzliche Vorschläge | Fehlend |
| --- | ---: | ---: | ---: |
| 256er Eingabe, Viereckmasken per nächstem Nachbarn auf512 | 85 | 66 | 32 |
| Direkte native512-Eingabe, gleicher Viereckpfad | 69 | 136 | 48 |

Die größere Eingabe verschlechtert dieses Modell. Die vier zusätzlichen Vorschläge beim Vergleichsraster512 gegenüber dem gespeicherten Raster256 entstehen durch die dort andere konservative Ignore-Abgrenzung. Diese Zahlen dürfen nicht als vier neu erzeugte Erkennungen oder als zusätzliche Modellverbesserung interpretiert werden.

[Gespeicherter vollständiger Vergleich](evidence/cvut-yolo-native-comparison-2026-11-27.json): Bericht-SHA `c84e6dd16cf324f74d5b832442a4d34b46d296e07cb0b8d1df78ca11ee3c8b8c`, elf zum ausgeführten Quellstand passende SHA, Wiederöffnung im App-Python exakt gleich. Der bestehende Prüfeinstieg bietet dafür optional `--compare-native-source <vorhandener öffentlicher PVIS-Ordner>`. Er schreibt einen neuen Bericht vom Typ `solarcheck-cvut-yolo-native-comparison-1`, überschreibt keine Altberichte und startet weder Training noch Installation. Abbruch und Quellen-/Reduktionsabweichung veröffentlichen keinen fertigen Teilbericht. Die Masken-/Modellberechnung bekommt keine Referenzumrisse oder Referenzanzahl.

Ohne Modell, Torch, Bilddekodierung oder neuen Versuch lässt sich der gespeicherte Vergleich öffnen:

```powershell
python .\scripts\MCM_SolarCheck_CVUT_YOLO_PRUEFUNG.py --show .\docs\evidence\cvut-yolo-native-comparison-2026-11-27.json
```

Dies ist kein notwendiger neuer Nutzerlauf. Der nächste Entwicklungsabschnitt untersucht gezielt die zusätzlichen und fehlenden Instanzen an öffentlichen schwierigen Beispielen. Keine weitere blinde Vergrößerung oder unveränderte Trainingswiederholung. Testanlage024 und alle Kundenbilder bleiben unangetastet; noch keine GUI-Modellübernahme oder neue Windows-10-Feldabnahme.

## Vorlauf: CVUT-YOLO-PUBLIC-01

Die folgenden Eingangsdaten und Versuche dokumentieren den unveränderten Vorlauf. Für die aktuelle Umrissprüfung gelten die beiden Tabellen oben.

## Eingang und kontrolliertes Laden

Die Datei heißt tatsächlich `PV_module_segmentation_dataset.zip` und ist 699176611 Bytes groß. Aus dem ZIP wurden nur Verzeichnis, zwei RGB-Gewichtsdateien und die jeweiligen Trainingsparameter gelesen. Die820enthaltenen Bilddateien wurden damals nicht gelesen oder dekodiert. Auch die Referenzinventur vom30.11.liest nur Annotationen, keine Bildinhalte. Der persönliche Übertragungslink gehört nicht ins Repository.

| Ausgewähltes RGB-Mitglied | Größe | Beobachtete SHA256 |
| --- | ---: | --- |
| `RGB/yolo_training/modules2_trained_YOLOv8n/weights/best.pt` | 6806691 | `e464ffde55d91727b19c8690706d79b70a3deb2398d7d564bb7a0a2656fea6e6` |
| `RGB/yolo_training/modules2_trained_YOLOv8s/weights/best.pt` | 23896931 | `549c6d78ba9e44cfd3936062fa74510468ae57bdb91c5fa9116a5662d999674f` |

CRC und lokal beobachtete Mitglied-SHA stimmen. Dies ist keine Anbieterattestation und keine Prüfung der vollständigen ZIP-SHA. Die Metadaten nennen Ultralytics 8.1.29, Segmentierung, Klasse `module`, 640 Pixel, 200 Trainingsepochen und AGPL-3.0.

Fremde serialisierte Klassen werden beim eingeschränkten `weights_only=True`-Laden zu passiven Datencontainern. Ein erforderlicher `getattr`-Verweis ist auf einen unbenutzbaren bekannten Methodennamen begrenzt. Keine geladene Modellmethode, kein Hook und kein `state_dict()` auf dem Fremdobjekt werden ausgeführt. Nur geprüfte CPU-Tensorwörterbücher gelangen in eine frisch aufgebaute Standardarchitektur. Kein unsicherer Ladefallback.

Die eigene Cloud-Testumgebung nutzt Torch 2.15.0 CPU, torchvision 0.29.2 CPU und Ultralytics 8.1.29. Bestehende App-/Torch-/PV-Hawk-Umgebungen und Nutzerinstallationen wurden erhalten. [Eigene Forschungsabhängigkeiten](../requirements-cvut-yolo-research-cpu.txt) gehören nicht zum App-Setup. Neue CI-Referenztests arbeiten ausschließlich mit erzeugten Bildern und Gewichten.

## Gemessener Befund

Alle folgenden Ergebnisse betreffen **dieselben 24 öffentlichen Validierungsausschnitte der Anlage 033 mit 117 Modulbeobachtungen**. Überlappende Ansichten sind keine 117 unabhängig bestätigten physischen Module. Masken-IoU mindestens 0,5 und eindeutige maximale Trefferzuordnung; unbekannte Pixel werden bei der Bewertung ignoriert. Die Referenzmaske und die Referenzanzahl gehen niemals in die Erkennung ein.

| Versuch | Passende Masken | Zusätzliche Vorschläge | Fehlende Referenzen |
| --- | ---: | ---: | ---: |
| Veröffentlichtes n, Eingabe 640 | 28 | 441 | 89 |
| Veröffentlichtes n, Eingabe 320 | 41 | 377 | 76 |
| Veröffentlichtes s, Eingabe 640 | 34 | 297 | 83 |
| n, Kopf angepasst, 20 Epochen | 49 | 89 | 68 |
| n, zusätzliche 009-Kontexte, weitere Modellteile | 68 | 132 | 49 |
| n, zusätzliche 009-Kontexte, alle trainierbaren Faltungen | 84 | 185 | 33 |
| n, drei Trainingsanlagen, ausgewählte Epoche 8 | 90 | 129 | 27 |
| Derselbe letzte Kandidat, vollständige gefilterte Modul-Umrisse | **59** | **45** | **58** |

Die Eingabegrößen der veröffentlichten Modelle sind ausdrücklich verschiedene Forschungsprofile. Die letzten Anpassungen verwenden den vorhandenen Vertrag: nativer 512er-Ausschnitt, exakte 2×2-RGB-Mittelung auf 256, konservative Gültigkeitsmaske. Die bessere Rohflächen-IoU von 0,89024 bestätigt keine richtige Modultrennung. Auch die endgültige Anzahl 104 statt 117 ist keine nur um 13 Module falsche Erkennung: Es fehlen 58 Referenzen, während 45 andere Umrisse zusätzlich entstehen.

Zunächst wurde nur der Kopf, dann weitere und schließlich alle trainierbaren Faltungen angepasst; BatchNorm-Statistiken und -Parameter sowie die DFL-Projektion bleiben eingefroren. Der zusätzliche Verlustadapter berücksichtigt ausschließlich bekannte Anker und bekannte Maskenpixel im Objektkasten. Direkte Gradienten an unbekannten Klassifikations-, Koeffizienten- und Prototypausgaben sind exakt null. Der Bildkontext eines Faltungsnetzes kann trotzdem von Nachbarpixeln abhängen; eine Nullgradient-Garantie für unbekannte Eingabepixel wird nicht behauptet.

Der letzte begrenzte Versuch verwendet je 20 Bilder aus den öffentlichen Trainingsanlagen 009/018/029 mit 80/75/77 räumlich getrennten Ausschnitten und 250/291/293 Modulbeobachtungen. Die beiden Zusatzarchive wurden vollständig im RAM gegen die Anbieter-SHA geprüft; gespeichert wurden nur ausgewählte numerische RGB-/Instanzdaten. Zehn Epochen, 2320 AdamW-Updates, Lernrate 0,00003, Clip 10, Seed 6400; Auswahl nach Rohmasken-F1 auf 033. Kandidat-SHA: `d80be7a0629da05e4f315e3a8ead0fb2438649c191a123a33e14403a334cdc27`.

Es gab mehrere Entscheidungen anhand derselben Validierungsanlage. Die Tabelle ist ein Entwicklungsbefund, keine unabhängige Genauigkeitsmessung. Testanlage 024 blieb ungelesen. Morphologisches Zusammenführen wurde verworfen, weil es benachbarte Module verschmilzt. Mehrere Maskenteile derselben vorhergesagten Instanz werden gemeinsam betrachtet; Fragmente unterschiedlicher Instanzen werden nicht einfach zusammengefügt. Rand-, Füllungs-, Seitenverhältnis-, Geometrie- und Dublettenprüfung bleiben ausdrücklich Teil des letzten Ergebnisses.

## Gespeicherter Prüfweg

[Prüfskript](../scripts/MCM_SolarCheck_CVUT_YOLO_PRUEFUNG.py), [Gewichts-/Verlusthelfer](../src/mcm_solarcheck/vision/cvut_yolo_research.py) und [Modulbewertung](../src/mcm_solarcheck/vision/cvut_yolo_validation.py) bilden einen getrennten Entwicklerweg. Sie installieren und trainieren nichts. Der Aufruf benötigt den bereits geprüften öffentlichen Korpus und die ursprüngliche n-Gewichtsdatei; ein abweichender experimenteller Tensorkandidat braucht zusätzlich seine ausdrücklich angegebene SHA256. Er erzeugt einen neuen JSON-Bericht und überschreibt keinen vorhandenen Bericht. Abbruch veröffentlicht keinen fertigen Teilbericht.

Der bereits gespeicherte Befund lässt sich aus dem Repository-Hauptordner ohne Torch und ohne Modellaufruf öffnen:

```powershell
python .\scripts\MCM_SolarCheck_CVUT_YOLO_PRUEFUNG.py --show .\docs\evidence\cvut-yolo-module-validation-2026-11-27.json
```

Dies ist eine Textausgabe, kein neuer GUI- oder Trainingsstart. Es ist kein notwendiger nächster Nutzerlauf.

[Gesamtbelege](evidence/cvut-yolo-public-2026-11-27.json) enthalten Zahlen, Hashes, Anpassungshistorien und die technische ONNX-Gegenprobe. [Historische Versuchsquellen](evidence/cvut-yolo-public-2026-11-27-sources.zip) enthalten ausschließlich Quelltexte, keine Bilder/Gewichte oder privaten Links. Die dortigen Einmalskripte dokumentieren die Cloud-Prototypen mit festen temporären Pfaden; sie sind kein produktiver Windows-Trainer. Manche Intake-Helfer wurden nach der Probe verschärft; Erfassungs-SHA ersetzt keinen behaupteten identischen Importzeitpunkt. Das experimentelle Training unterstützt keinen hier behaupteten Optimizer-Resume.

Eine frühere ONNX-Ausgabe wurde mit echten OpenCV-CPU-Aufrufen und Torch verglichen. Sie gehört zum **vorherigen** Kandidaten `0c42dede…b37b8`, nicht zum zuletzt ausgewählten Modell. Technische Exportfähigkeit ist keine Modulqualitätsfreigabe. Der bestehende generische App-ONNX-Import erwartet andere Ausgänge und wurde deshalb nicht durch bloßes Umbenennen umgangen.

## Historischer Abschluss von PUBLIC-01

**Technik vorhanden und geprüft, Erkennungsqualität unzureichend, neue Windows-10-Feldabnahme offen.** Kein Austausch bestehender Modelle oder Ergebnisse, keine automatische Übernahme. Der damals nächste Entwicklungsteil war die Trennung vollständiger Modulinstanzen bei geeignetem nativem Bildmaßstab; zusätzliche blinde Epochen oder eine bloß größere Vorschlagsanzahl ersetzen das nicht. Erst einen tragfähigen Kandidaten einfrieren, dann unabhängige Daten prüfen und einen eigenen lokalen ROI-Bericht anbinden.

PVIS-Daten sind als CC-BY-4.0 deklariert, veröffentlichte Modell-/Referenzmetadaten als AGPL-3.0. Rechteentscheidungen für Produkt/Weitergabe bleiben getrennt und unreviewed; daraus folgt keine Produktfreigabe. Kundendaten wurden weder gelesen, exportiert noch trainiert. Private sichtbare Eckenumrisse werden nicht mit projizierten öffentlichen Ganzflächen vermischt. **Unvollständig: 280 von 287 Bildern**, eigene Thermalposen, GeoTIFF-Tags, reguläre Paarimport-Sperre und alle bisherigen Fachgrenzen bleiben erhalten.

Vorherige Prüfsquelle (PUBLIC-01): `ac87307105e006ef5b303adb4e1c93ff0119779a`, [Quell-ZIP](https://github.com/multicoptermedia-ship-it/MCM-SolarCheck/archive/ac87307105e006ef5b303adb4e1c93ff0119779a.zip), 3402970 Bytes, SHA256 `07e18b14d43513ade78cb2b535cb5cfe6e7734a4c0e21beca0164eacede3aea9`. Alle 708 Runtime-Python-Dateien und zehn Konfigurations-/Paketlisten nach dem Download bytegleich geprüft. Lokal 71 neue synthetische Vertragsfälle und sieben echte CPU-Referenzfälle bestanden; beide Handoff-Tests zusätzlich grün. Vollständige Regression und neue Windows-Referenzprüfung am abschließenden HEAD separat in Draft PR #9 belegen.

Native-Prüfsquelle: `5cda748107cb3f4ff33766034abc88e227f6a8bf`, [Quell-ZIP](https://github.com/multicoptermedia-ship-it/MCM-SolarCheck/archive/5cda748107cb3f4ff33766034abc88e227f6a8bf.zip), 3425736 Bytes, SHA256 `218f75a3bcde2857e82ea618e661e0f46613fa6323edc350d3cce7ec33bdbff2`. Alle 711 Runtime-Dateien und zehn Konfigurations-/Paketlisten remote bytegleich. 30 neue synthetische Fälle plus ein zusätzlicher echter CPU-512-Fall bestanden; acht echte CPU-Referenzfälle insgesamt. Neue exakte HEAD-CI mit vollständiger Regression separat in Draft PR #9 belegen.


## 28.11.2026: festes Raster aus dem gesamten Bildformat

Der Nutzer schlägt Zeilen/Abschnitte statt einer stark verkleinerten Gesamtaufnahme vor und präzisiert feste Bildbreite/-höhe als Rastergrundlage. Dies ist umgesetzt: native Fenster512 oder1024Pixel, jeweils256Pixel Modelleingabe,50%Überlappung, Anker am letzten Bildrand und schwarze Auffüllung ohne Strecken. Originalpixelmitten werden mit `(p+.5)*Fenstergröße/256-.5+Originalversatz` zurückgerechnet. Die Bilder werden nicht neu montiert; GeoTIFF-Transform/CRS bleiben erhalten. Interne8Pixel-Ränder verhindern die direkte Übernahme angeschnittener Kachelobjekte; vollständige Nachbarvorschläge können erhalten bleiben. RGB-Nodata stammt ausschließlich aus tatsächlicher Quellgültigkeit, nie aus Referenzlabels.

Ein Fensterleser liefert nur begrenzte Originalfenster und Gültigkeit; große Orthofotos müssen nicht vollständig im RAM liegen. Max4096Fenster/50000Rohvorschläge, vorab geprüfter Plan, Abbruch auch während räumlicher Dublettenprüfung. Fehler/Budgetüberschreitung erzeugen kein scheinbar fertiges Teilergebnis. Polygon-IoU0,5 entfernt Mehrfachvorschläge ohne Konfidenzaufschlag oder erfundene vereinigte Geometrie. Zusätzlich untersuchtes IoS0,8 ist ausdrücklich optional; enthält ein hoch bewertetes Teilmodul ein kleineres Objekt, ist das weiterhin kein Nachweis einer physischen Identität. Globale Bestandsdetektoren behalten ihre bisherigen Standardgrenzen.

### Vollbildvergleich mit unveränderten d80-Gewichten

Die frühere117erReferenz bestand aus24bereits zugeschnittenen512erFenstern. Der neue Vergleich verwendet **drei feste schwierige ganze Validierungsbilder033**, je5280×3956Pixel; identisches Anbieter-SHA-geprüftes ZIP, keine Testanlage024/Kundendaten. Gegenprobe: gesamte Aufnahme rechts/unten quadratisch auffüllen→256 gegen festes512erRaster(300Fenster) oder1024erRaster(70Fenster). Alle Modellaufrufe erhalten nur RGB; Labels werden erst im getrennten Auswerter verwendet. COCO-Masken-IoU50 und75 mit offizieller pycocotools2.0.10, maxDets5000. Keine stillschweigende100Objekte-Grenze; zu viele Vorschläge machen die Auswertung ungültig. Integer-Ignorewerte werden explizit als Vergleiche/Boolwerte ausgewertet; negative Referenzzahlen aus bitweisem `~` sind ausgeschlossen.

**Die Zählungen gelten nur für diese Entwicklungsbilder. Andere Grundgesamtheit als117erCrop-Test; keine unabhängige Anlagen-/Feldgenauigkeit.** Referenz sind projizierte ganze PVIS-Module einschließlich möglicher Verdeckung; keine manuell bestätigten sichtbaren Ecken.

| Öffentliches Bild | Referenzen | Ganze Aufnahme256: Treffer/zusätzlich/fehlend | Raster512: Treffer/zusätzlich/fehlend | Raster1024: Treffer/zusätzlich/fehlend |
|---|---:|---:|---:|---:|
| 14 | 152 | 0/0/152 | 125/143/27 | 134/18/18 |
| 17 | 122 | 0/0/122 | 110/108/12 | 91/56/31 |
| 18 | 74 | 0/0/74 | 0/36/74 | 0/8/74 |

Die Werte oben sindIoU50. StrengerIoU75, um Teilmodule nicht bereits als gute volle Grenzen zu zählen: Bild14/Raster1024 **124/28/28**, Bild17/Raster512 **68/150/54**, Bild18 weiter0Treffer. Das sehr schräge74erBild bleibt enthalten; keine Auswahl nur leichter Ansichten. Eine größere oder kombinierte Kachelgröße ist nicht pauschal besser: Bild17IoU75 bei1024nur42/105/80; Mehrgrößenraster undIoS reduzieren/erhöhen Fehler je Ansicht verschieden. Vollständige Ergebnismatrix im Bericht. Keine automatische Auswahl anhand der unbekannten Kundenreferenz und keine unverändert wiederholte Nutzerprobe.

**Gespeicherter bedienbarer Forschungsweg:** bestehende `scripts/MCM_SolarCheck_CVUT_YOLO_PRUEFUNG.py`, neue Option `--compare-tiled-source` statt `--compare-native-source`, sonst dieselben `--corpus`, `--published-rgb`, `--candidate`, `--candidate-sha256` und ein **neuer** `--output`. Nur bereits vorhandene öffentliche Quellen/CPU-Umgebung; kein Netzabruf oder Installer im Befehl. Eigener atomarer vollständiger Bericht; vorhandenes Ausgabeziel blockiert. `--show` liest nur JSON, prüft Prüfsumme/Summen/Scope und startet weder Modell noch COCO/JPEG. Abbruch erhält alte Berichte, Wiederstart rechnet frisch; kein behaupteter Raster-/Trainings-Resume und noch kein GUI-/Kundenmodellwechsel. Für den Nutzer ist aktuell keine neue Installation erforderlich. pycocotools2.0.10/FreeBSD liegt ausschließlich in der getrennten Cloud-Forschungsumgebung/deren Entwickler-Requirements; offizielle CP311/312-Windows-Wheels verfügbar, keine Kompilierung eingeführt.

[Ergebnis des gepflegten CLI-Wegs](evidence/cvut-yolo-full-image-grid-2026-11-28.json), reportSHA **e79ac72101624967b45140a4b3ac25e7da1fa4f676de84a8ce29f148fd2483ad**. Alle15Bild-/Methodenkombinationen stimmen exakt mit dem vorherigen öffentlichen Forschungsskript überein. Ganze Pixel/Modelle bleiben außerhalb Git. [Mehrgrößen-/Gewichtsgegenprobe](evidence/cvut-yolo-multiscale-research-2026-11-28.json).

### Begrenzte Trainingsforschung, keine Modellübernahme

Hohe Konfidenz genügt nicht: Teilmodule könnenIoU50 erreichen; alter85/62/32-Stand wird beiIoU75zu53/94/64.23sehr schmale029-Trainingsobjekte haben bei256keinen gültigen Referenz-Ankerpunkt. Neuer isolierter Zahlenhelfer vergrößert nur ganze kleine/nicht gestützte Instanzen; abgeschnittene Instanzen und nicht gestützte Ziele werden vollständig ignoriert einschließlich Rand, niemals als Hintergrund gelehrt. Deterministische kleine Versätze verhindern eine schmale Box genau zwischen den Ankerpunkten. Quellen und unbekannte Labelbereiche erhalten, keine Belichtungsänderung auf Verdacht.

Zwei bereits autorisierte öffentliche Versuche mit denselben232Crops009/018/029,033nurValidierung,024unangetastet:

- Erster breiter Ganzobjekt-Zoomversuch:2774Updates/12Epochen, keine bessere Auswahl(bestEpoch0), keine Gewichtsdatei übernommen.
- Zweiter eng begrenzter Versuch:3788Updates/16Epochen, eingefrorener Backbone/BatchNorm/DFL, AdamW3e-5; AuswahlEpoche10 nach strengerIoU75-F1. Ignoriergradienten in jedem Schritt null und eingefrorener Zustand geprüft. IoU75 **65/96/52** statt53/94/64, aberIoU50 **87/74/30** statt85/62/32. Mehr zusätzliche Vorschläge; Vollbildgegenprobe gemischt und schwierigesBild18 weiterhin ungeeignet. **Nicht als neues Kundenmodell übernehmen.**

Eigener Kandidat13241294Bytes/SHA **538633a36e44d6c3ba7176954a9d3634a2bde9da68fe6e870c1baf972707d87d** bleibt separat außerhalb Git; vorherigesd80Gewicht erhalten. [Erster Versuch](evidence/cvut-yolo-targeted-zoom-2026-11-28.json), [zweiter Versuch](evidence/cvut-yolo-focused-anchor-2026-11-28.json), [historische Forschungsskripte](evidence/cvut-yolo-research-sources-2026-11-28.zip) enthalten nur Quelltext, keine Bilder/Gewichte. ArchivSHA **0a51a017ca8bdae4c5799ea2252ab7d26b0fbe5406c8bda0304936b2ddb237f4**, Einzelquell-SHA im [Belegindex](evidence/cvut-yolo-grid-evidence-2026-11-28.json). Diese historischen Skripte sind kein produktiver Trainer, besitzen keinen behaupteten Optimizer-/RNG-Resume und dürfen nicht unbemerkt auf Kundenbilder umgebogen werden. DatenCCBY4 und Modell/UltralyticsAGPL3 getrennt unreviewed; kommerzielle/Produktfreigabenfalse.

Technischer Nachweis:124gezielte Vertrags-/Regressionstests und5echte Standard-COCO-Fälle bestanden; zusätzliche Windows-/CPU-/exakte HEAD-CI unten separat. Nächster fachlicher Teil: robuste Maßstabswahl, vollständige Grenzen und zusätzliche/fehlende Vorschläge auf diesen festen harten Fällen; anschließend Kandidat einfrieren und unabhängige Prüfung. Keine1000Pflichtreviews als Ersatz für Erkennungsqualität. RGB287/gespeicherte Thermalposen/unvollständig280von287/GeoTIFF-Tags/Paarimport-Sperre/SQLite/main unverändert.

**Historische Raster-Berichtsquelle:** Commit `efd4b0dcd052077c86e946414aba1bd973df89cc`, [Quell-ZIP](https://codeload.github.com/multicoptermedia-ship-it/MCM-SolarCheck/zip/efd4b0dcd052077c86e946414aba1bd973df89cc),3498807Bytes/SHA256 `9a27290cc1c675a1a7983d3bea26ae6b95eff3188a1761112c36c02d7f6e5aa7`. Alle714Runtime-Python-Dateien und10Konfig-/Paketlisten gegen den Remote-ZIP bytegleich geprüft. Anschließende Übergabeänderung nur Dokumentation. Keine neue Nutzerinstallation oder unveränderte Kundenprobe erforderlich; finale exakte HEAD-CI wird separat im DraftPR9 dokumentiert.

Nachträgliche Grenzfallkorrektur: letzte Rasterposition wird bei exakt teilbarer Bildbreite nicht doppelt gegen das Fensterbudget gezählt. Ein zusätzlicher synthetischer Vertragsfall; alle zwölf gespeicherten nativen Rasterpläne bleiben exakt gleich. Der reale Bericht behält die ursprünglichen Quell-SHA aus efd4b0dc; keine neue Modell-/Pixelprobe für diese reine Budgetkorrektur behauptet.

**Aktuelle feste Raster-Prüfquelle einschließlich Budgetkorrektur:** Commit `7eaa820fb9806569b67ba3ce8998facc0389a2c7`, [Quell-ZIP](https://codeload.github.com/multicoptermedia-ship-it/MCM-SolarCheck/zip/7eaa820fb9806569b67ba3ce8998facc0389a2c7),3499496Bytes/SHA256 `ba5de814682cc51d20261500b83a6c206b156070bac749f90786e064ae2a385b`;714Runtime-Dateien+10Konfig-/Paketlisten gegen Remote bytegleich. Nachfolgende Änderung nur Übergabedokumentation; finale exakte HEAD-CI in DraftPR9 separat.
