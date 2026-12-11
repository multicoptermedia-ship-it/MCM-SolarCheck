# Öffentliche Gegenprobe der PV-Modulerkennung

Stand: 08.12.2026. **Auch auf fremden Anlagen erzeugt die untersuchte RGB-Stufe zusätzliche und teils versetzte Modulrechtecke. Die Eignung des privaten Orthofotos bleibt offen.** Aus diesen Versuchen folgt weder dessen Untauglichkeit noch eine bestätigte Qualität der vollständigen RGB/DSM-Suche.

## Was tatsächlich geprüft wurde

Die bisherige Anwendung bleibt auf Commit `c853bf4dc56ab24eb948c0811b53153929de2489`; keine Laufzeitdatei, Modellgewichte oder Einstellung des Nutzers wurden geändert. Kein Training, keine neue Installation, kein Kundenbildzugriff. Die reservierte Testanlage024 wurde weder geöffnet noch gehasht. Frühere öffentliche Daten werden wiederverwendet; dies ist eine Entwicklungsgegenprobe, kein unabhängiger Abschlusstest.

Die aktuelle referenzgestützte Suche benötigt RGB **und ein dazu passend registriertes echtes DSM**. PVIS stellt hier RGB-Einzelbilder und Modulpolygone bereit. Deshalb untersucht dieser Bericht ausdrücklich die RGB-Komponenten mit den bestehenden Schwellen und neun Vorlagenvarianten. Vier-Rahmenprüfung, Vorlagenkorrelation, Rahmenantwort und Ganzmodul-/Dublettenprüfung werden aus dem unveränderten SolarCheck-Code aufgerufen. Die DSM-Oberflächenmaßprüfung und die beiden DSM-gebundenen Nachführungen sind **nicht** Teil dieses Tests. Es wurde kein Ersatz-DSM, kein erfundenes CRS und keine fertige DSM-Ergebnisdatei erzeugt. Die Fundzahlen sind daher **keine Prognose** der endgültigen DSM-Fundzahlen; dessen Größenprüfung kann zusätzliche Kandidaten verwerfen.

Eine einzige Referenz je Bild wird aus einem vollständigen veröffentlichten Modulpolygon abgeleitet, entsprechend einem manuell gewählten Beispiel. Geometrische Auswahl und Reihenfolge sind vor der Erkennung festgelegt. Die übrigen Referenzmasken sieht nur die anschließende Auswertung. Das prüft noch keine automatische Referenzfindung. Maske, Modulbeobachtung und eindeutiges physisches Modul sind unterschiedliche Größen.

## Quellen und Bildauswahl

[PVIS-10K 1.0.0, DOI10.5281/zenodo.23886365](https://zenodo.org/records/23886365): drei getrennte öffentliche Dachanlagen009/018/029 aus Ningbo. Die heute erneut abgerufenen Anbietermetadaten erklären [CC BY4.0](https://creativecommons.org/licenses/by/4.0/); der heute abgerufene konkrete Lizenztext stimmt mit der veröffentlichten MD5 überein. Bilder und Annotationen sind damit unter den genannten Bedingungen für diese Gegenprobe verwendbar. Das ist keine pauschale Rechtefreigabe für fremden Programmcode oder Modellgewichte.

Zuerst zwölf Ausschnitte: vier verschiedene Quellbilder je Anlage, bestehende512→256-Reduktion, keine weitere Bildbearbeitung. Auswahl:009 erste vier Bild-IDs/erstes vorhandenes Kontextfenster;018/029 erste vier verfügbare Bild-IDs/lexikografisch erstes gespeichertes Fenster. Die Quellen der beiden Ergänzungsanlagen wurden bei der früheren Aufnahme vollständig SHA-geprüft; ihre gespeicherten Teilmengen werden durch den vorhandenen Prüfer erneut verifiziert.58 beschriftete Modulbeobachtungen, keine58 eindeutig verschiedenen physischen Module. Die häufig ähnlichen Ansichten derselben Anlage sind kein Nachweis breiter Anlagen-/Kameravielfalt.

Danach dieselben vier009-Quellbilder zusätzlich mit1024×1024 **Originalpixeln**, ohne Verkleinerung. Das sind vier weitere Bildfenster, keine vier neuen unabhängigen Bilder. Die COCO-Polygone bleiben in nativen Pixelkoordinaten; angeschnittene und überlappende Referenzen folgen der vorhandenen Ignore-Politik. Aus dem ersten512erFenster wird vorab ein zentriert erweitertes1024erFenster gebildet. Die größte geometrisch passende ganze Referenz wird ohne Prüfung ihres Erkennungserfolgs ausgewählt. Der öffentliche009-Quell-ZIP ist vor und nach dem Test vollständig SHA-identisch.

Die zwei weiteren Originalarchive wurden nur über begrenzte HTTP-Bereiche angefragt. Der statische Abruf lief in einen Timeout; der API-Abruf lieferte keinen lesbaren ZIP-Verzeichnisstand. Es wurden daraus keine unbestätigten Originalbilder verwendet. Native Mehranlagenvergleiche018/029 sind damit noch offen; die intakten vorherigen256erTeilbestände bleiben die Grundlage der ersten Runde.

## Ergebnisse mit Originalpixeln

Grün bezeichnet veröffentlichte ganze Referenzmasken, Türkis Vorschläge der RGB-Komponente, Orange das einzige vorgegebene Beispiel. In Bild2 und3 sind zusätzliche Rechtecke auf inneren Zellstrukturen sichtbar. Die Darstellungen sind zur Prüfung eingezeichnete Ergebnisse, keine manuell korrigierten Erkennungen.

*Vier Originalpixel-Vergleichsbilder sind im separat ausgelieferten lokalen Ergebnispaket enthalten; keine privaten oder öffentlichen Quellfotos werden dafür ins Repository übernommen.*

| Öffentliches Bild009 | Ganze beschriftete Beobachtungen einschließlich Beispiel | Suchstatus | RGB-Vorschläge ohne Beispiel | Passend / zusätzlich / fehlend bei IoU50 | Passend / zusätzlich / fehlend bei IoU75 |
| --- | ---: | --- | ---: | --- | --- |
| 1 | 1 | Referenz-Rahmenprüfung weist Beispiel zurück | – | nicht bewertet | nicht bewertet |
| 2 | 4 | RGB-Komponentensuche abgeschlossen | 6 | 3 / 3 / 0 | 3 / 3 / 0 |
| 3 | 7 | RGB-Komponentensuche abgeschlossen | 11 | 6 / 5 / 0 | 4 / 7 / 2 |
| 4 | 4 | RGB-Komponentensuche abgeschlossen | 7 | 3 / 4 / 0 | 2 / 5 / 1 |

Die drei abgeschlossenen nativen Suchfälle enthalten nach Ausschluss des vorgegebenen Beispiels zusammen12 bewertbare Referenzbeobachtungen. Bei der strengeren75%-Überlappung sind9 zugeordnet,15 Vorschläge zusätzlich und3 Referenzen nicht ausreichend getroffen. Die24 Vorschläge sind daher keine24 richtig erkannten Module. Mehrere Treffer über verschiedene Bilder sind Beobachtungen derselben Anlage. Der erste Fall wird wegen fehlgeschlagener Referenzprüfung nicht still als abgeschlossene Nullsuche gewertet. Ob dort Rahmenkontrast, publizierte Ecklage oder deren Zusammenspiel entscheidend ist, ist noch nicht isoliert.

IoU ist der Flächenanteil von Schnittmenge zu Vereinigungsmenge, keine KI-Wahrscheinlichkeit. Jede Referenz und jeder Vorschlag wird höchstens einmal zugeordnet. Bekannte Pixel werden ausgewertet; vollständig ignorierte Vorschläge zählen nicht. Der50%-Matcher wurde gegen die bestehende SolarCheck-Auswertung auf allen zwölf verkleinerten Fällen verglichen.75% ist eine strengere Zusatzprüfung und entspricht keiner freigegebenen Vermessungstoleranz.

## Vorprüfung auf drei Anlagen

*Zwölf Kontext-Vergleichsbilder sind im lokalen Ergebnispaket enthalten.*

Die fest gewählten zwölf verkleinerten Fälle enden fünfmal mit abgeschlossener RGB-Komponentensuche, viermal mit `REFERENCE_FRAME` und dreimal ohne geometrisch geeignetes ganzes Beispiel. Zwei der fünf abgeschlossenen Fälle enthalten nach Beispielausschluss kein weiteres bewertbares Modul; sie sind keine erfolgreichen Wiedererkennungsbelege. In den drei anderen abgeschlossenen Fällen sind zusammen fünf weitere Referenzbeobachtungen vorhanden: drei Vorschläge treffen bei IoU50 drei davon; bei IoU75 treffen zwei und einer bleibt zusätzlich, drei Referenzen werden verfehlt. Fehlgeschlagene Referenz-/Geometrievorbereitungen gehen nicht als abgeschlossene Nullsuchen in diese Summen ein.

Separat wurde der vorhandene konservative OpenCV-Farbflächen-Fallback ohne Modellgewichte geprüft: auf diesen zwölf256erKontexten0zugeordnete ganze Beobachtungen und25zusätzliche Vorschläge bei58Referenzbeobachtungen/IoU50. Dieser Fallback ist **nicht** die im DSM-Fenster getestete Suchkette; diese Zahlen dürfen ihr nicht zugeschrieben werden.

## Konsequenz für das Projekt

Der Datensatz des Nutzers wird nicht als ungeeignet eingestuft. Die Gegenprobe reproduziert zumindest einen ähnlichen Fehler der RGB-Komponente auf anderem, hoch aufgelöstem Material: innere Linien können zusätzliche oder verschobene ganze Umrisse stützen. Zuerst muss die Erkennung auf einer festen fremden Vergleichsserie verlässlich zwischen Ganzmodulrahmen und Innenstruktur unterscheiden. Ein Wechsel zu weiteren manuell nachgezeichneten Referenzen allein ist kein belegter allgemeiner Lösungsweg.

Für die vollständige Ursachenprüfung sind zwei getrennte Versuche nötig: gleiche RGB-Erkennung auf nativen fremden Bildern sowie gesamte bestehende RGB/DSM-Kette auf einem öffentlich lizenzierten, nachweislich zusammengehörigen RGB/DSM-Paar. Weder ein Ebenen-Ersatz noch ein willkürlich georeferenziertes JPEG ist dafür ein gültiger Ersatz. Bei allen Vergleichen bleiben Suchumfang, Beispielpolitik und Auswertung fest; getrennte Ergebnisse für beleuchtet, beschattet, spiegelnd, unterschiedliche Modulrahmen sowie übersichtliche/schräge Perspektiven. Freiflächen-/Großformat-/Altmodulabdeckung ist in der jetzigen Dreier-Serie noch nicht belegt.

Weitere heute geprüfte Quellen:

| Quelle | Befund / Rolle |
| --- | --- |
| [CVUT PV segmentation](https://imr.ciirc.cvut.cz/Datasets/PVsegmentation) | Geeignete RGB-Modulreferenzen aus früherer Projektforschung bekannt; heutiger Abruf HTTP503. Kein neuer Download-/Unabhängigkeitsnachweis. |
| [Duke Forest UAV dataset](https://figshare.com/articles/dataset/UAV-based_solar_photovoltaic_detection_dataset/18093890) | Zwei andere Aufnahmeorte und Flugparameter fachlich interessant. Heutige API für Datensatz und Version1 liefert aber leere Lizenzfelder; frühere zwischengespeicherte CC-BY-Angabe genügt nicht für eine neue pauschale Bestätigung. Bilder nicht heruntergeladen. |
| [PV-Hawk-Beispiel](https://lukasbommes.github.io/PV-Hawk/tutorial.html) | Offizielle Seite nennt Video-Beispieldaten; kein Nachweis eines fertigen lizenzierten RGB/DSM-Paars. Keine Photogrammetrie oder fremde Pipeline gestartet. |
| [CERTH UAV-Thermaldaten](https://zenodo.org/records/16420123) | Vorhandene Metadaten nennen CC-BY4.0, Thermal-Boxen statt RGB-Ganzmodulpolygone. Kein Ersatz für diese RGB-Prüfung. |
| [Emmen RGB/Höhendaten](https://doi.org/10.5281/zenodo.14860030) | Anbieterpublikation: RGB7,5cm/Pixel und AHN-Höhenraster0,5m; Flächensegmentierung statt sichtbarer einzelner Rahmenecken. Nicht als nachgewiesene modulgenaue DSM-Gegenprobe eingestuft. |

## Nachvollziehbarkeit und Nutzung

[Numerischer Gesamtbeleg](evidence/pv-public-rgb-comparison-2026-12-08.json) und [ausgeführte Quellskripte mit Einzelprotokollen](evidence/pv-public-rgb-comparison-2026-12-08-sources.zip) sichern den Versuch. `protocol.json` und `native009-protocol.json` enthalten die vor der Inferenz fixierten Auswahlen, Quell- und Bildprüfsummen. `results.json` und `native009-results.json` enthalten alle Einzelfälle und False-Fachflags. Beide Ergebnisdateien wurden nach dem Speichern wieder eingelesen. Quellarchive/-Caches und produktive Python-Dateien bleiben bytegleich. Die beiden Python-Skripte sind gesonderte Forschungsskripte mit den vorhandenen lokalen öffentlichen Quellpfaden, kein neuer Windows-Starter oder Datenimporter. Ohne diese vorherigen öffentlichen Bestände sind sie kein vollständiges eigenständiges Downloadpaket. Keine neue Anwendungsversion und kein neuer Suchlauf beim Nutzer nötig.

Namensnennung für die öffentlichen Bild-/Labelableitungen: Zhang, Penglei; Zhang, Wan; Deng, Ruizhe; Chen, Bo; Duan, Wenhao; Zhang, Jinhe; Zhang, Yanzhen; Chen, Qi; Guo, Zhiling; Zhang, Haoran; Chen, Yuntian. **PVIS-10K1.0.0**, DOI10.5281/zenodo.23886365, [CC BY4.0](https://creativecommons.org/licenses/by/4.0/). Änderungen: beschränkte Ausschnitte, in der ersten Runde512→256-Area-Reduktion, getrennt native1024-Fenster, Rasterisierung der Referenzpolygone und eingezeichnete Prüfumrisse. Keine Billigung durch die Urheber behauptet.
