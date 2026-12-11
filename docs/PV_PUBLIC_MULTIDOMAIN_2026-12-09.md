# Öffentlicher Mehranlagen-Lernversuch – SolarCheck

09.12.2026 · PV-PUBLIC-MULTIDOMAIN-01

**Der öffentliche Lernweg wurde durchgängig ausgeführt. Dieser kurze Nachlernversuch bringt noch keinen belastbaren Erkennungsgewinn; der neue Kandidat wird deshalb nicht übernommen.**

Der Nutzer priorisiert breiteres öffentliches Bildmaterial und eine vertikale Entwicklung: Daten → Training → Modulerkennung → Vergleich → Speichern → Wiederöffnen. Die Korrekturschleife um die drei privaten Lernmodule ist zurückgestellt. Kundenbilder wurden hier nicht geöffnet oder trainiert. Keine Änderung an der vorhandenen Anwendung, ihren Modellen, DSM-Suche, Quellen oder Installationen.

## Datenbasis und Aussage

| Öffentliche Trainingsquelle | Bildkontexte | Beschriftete Modulbeobachtungen |
| --- | ---: | ---: |
| PVIS Dachanlage009 | 80 | 250 |
| PVIS Dachanlage018 | 75 | 291 |
| PVIS Dachanlage029 | 77 | 293 |
| Geprüfte CVUT-Freiflächenansichten | 13 | 354 |
| Gesamt | 245 | 1188 |

Die PVIS-Kontexte stammen aus je20 Quellbildern pro Anlage. Die CVUT-Ansichten bilden weiterhin eine einzige Trainingsgruppe; ihre 13 Kontexte sind nicht als13 unabhängige Anlagen deklariert. Wiederholte Ansichten derselben Module sind Beobachtungen, keine eindeutigen physischen Modul-IDs. Unterschiedliche Zellbilder, Rahmen und Perspektiven sind sichtbar; Hersteller, Alter, Modellnamen, physische Abmessungen sowie vollständige Altmodul-/Großformat-/Halbzellenabdeckung sind nicht bestätigt.

Die gespeicherten öffentlichen Teilbestände werden wiederverwendet:009 vollständiger ZIP-SHA;018/029 durch den vorhandenen Prüfer erneut verifizierte, beim vollständigen SHA-geprüften Intake erzeugte Kontexte. CVUT-NPZ samt zuvor geprüften Ganzmodul-/Ignore-Referenzen an den gespeicherten SHA gebunden. Keine privaten sichtbaren Eckenumrisse beigemischt und keine neue YOLO-Textannotation aus den beschädigten CVUT-Exporten verwendet.

## Ein festgelegter Lernlauf

Vorab gespeichertes `protocol.json`: zwei Epochen, vier Trainingsgruppen im Rundlauf, maximal640Schritte, vorhandener YOLO-n-Forschungskandidat als Ausgangspunkt. Nur Vorhersagekopf; Backbone, BatchNorm und DFL eingefroren. Vorhandene Standardreferenz, SGD1e-4/kein Momentum, Gültigkeitsverlust und Ganzobjekt-/Ankerhilfen wiederverwendet. Keine neue Modellarchitektur, keine Suche über Lernraten oder Schwellen. Ganze angeschnittene/nicht gestützte Instanzen bleiben ignoriert.

639Updates abgeschlossen; ein vorgesehener Schritt hatte keine geeigneten Ziele und wurde protokolliert ausgelassen. Trainingsphase43,5Sekunden auf der vorhandenen CPU-Umgebung; Quellenprüfung, Auswertung und Netzwerkübertragung sind darin nicht enthalten. Direkte Ignoriergradienten null und eingefrorener Zustand unverändert geprüft. Kandidat vor jedem030-JPEG-Zugriff eingefroren:

- Ausgang `d80be7a0629da05e4f315e3a8ead0fb2438649c191a123a33e14403a334cdc27`
- Kandidat `06cf3063a2131a7f9ac017ca5c649cb6950ef3a88293be919629948a731d5630`

Das ist ein begrenzter Nachlernversuch, kein konvergiertes Training über sämtliche öffentlichen Daten.

## Ergebnisse mit festen Schwellen

Jeweils höchstens eine Zuordnung pro Referenz und Vorschlag, Masken-IoU75 als strenge Ganzmodulprüfung. Diese Kennzahl ist keine KI-Wahrscheinlichkeit oder Vermessungsfreigabe. Referenz sind die jeweiligen veröffentlichten projizierten ganzen Module.

| Vergleich | Beschriftete Beobachtungen | Vorher: passend / zusätzlich / fehlend | Nachher: passend / zusätzlich / fehlend |
| --- | ---: | --- | --- |
| Bisherige24Entwicklungskontexte033 | 117 | 53 / 94 / 64 | 55 / 96 / 62 |
| Zurückgehaltene Anlage030,8Quellbilder/16Kontexte | 45 | 29 / 25 / 16 | 29 / 25 / 16 |

Bei IoU50 auf030: vorher34/20/11, nachher33/21/12. Größere Fundzahl oder sinkender Trainingsverlust allein rechtfertigen keine Modellübernahme. Beide vorab festgelegten Qualitätsbedingungen – höhere strenge F1 ohne mehr zusätzliche Vorschläge – verfehlt. Keine weiteren Versuche oder Schwellenänderungen auf030.

030 war in diesem Lauf vollständig vom Training ausgeschlossen und vor der Gewichtsfixierung wurden nur ZIP-Metadaten/Annotationen gelesen. Acht JPEGs und die Annotation wurden danach einzeln gegen das aktuelle Anbieter-SHA256-Dateiverzeichnis geprüft; vollständiges030-Archiv wurde nicht heruntergeladen oder als vollständig SHA-geprüft behauptet. Keine Test024-Pixel gelesen. PVIS-Anlagenkennungen sind getrennt; physische Überschneidungsfreiheit über die unterschiedlichen PVIS-/CVUT-Anbieter ist nicht unabhängig belegt. Das ist ein neuer zurückgehaltener Quellenvergleich, keine allgemeine unabhängige Anlagenquote. Bei künftiger Entwicklung an030 wäre dieser Satz kein unbenutzter Abschlusstest mehr.

`heldout030-before-after.png` zeigt alle16Kontexte in vier Spalten: RGB, veröffentlichte Referenz, vorher, Kandidat. Magenta bedeutet ignoriert. Verbleibend sichtbar sind verfehlte schräge Module und zu weit gefasste Umrisse; die Bilder beweisen nicht allein, welche Trainings-/Decoderstufe dafür ursächlich ist.

## Vertikaler technischer Nachweis

Der Kandidat wurde zusätzlich mit dem **unveränderten bestehenden SolarCheck-Einstieg** `MCM_SolarCheck_CVUT_YOLO_PRUEFUNG.py --compare-native-source` geladen und auf dem bisherigen033-Korpus geprüft. Sein256er-Projektiv-Ergebnis87/64/30 bei IoU50 stimmt mit dem neuen Versuch überein. Das ist ein zusätzlicher Integrationsnachweis auf Entwicklungsdaten, kein zweiter unabhängiger Test.

Gewichte erneut geladen: identische Vorhersagen. Berichte gespeichert, Prüfsummen/Summen geprüft und JSON wieder geöffnet. Der bestehende CLI-Bericht lässt sich über `--show` ohne Torch/Training/Bilddekodierung wieder öffnen. Kein neues Training beim Wiederlesen und keine automatische Registrierung als Kundenmodell.

Neue030-Auswertergeometrie gegen den vorhandenen auditierten Adapter mit erzeugten Ganz-/Randmodulen geprüft; pixelidentisches Ergebnis. Leere positive Prüffenster werden protokolliert beibehalten, nicht aus einer Erfolgsquote herausgefiltert. Produktionscode/geschützte Altadapter unverändert.

## Konsequenz und nächster Einstieg

Öffentliche, breit zusammengestellte Lernbilder sind ab jetzt der Hauptweg; die private Drei-Modul-Vorbereitung ist kein Entwicklungsengpass mehr. Dieser Versuch schließt den technischen Daten-/Lern-/Prüfkreis, **nicht** die fachliche Fertigstellung der Modulerkennung. Weitere Arbeit muss an einem festen öffentlichen Entwicklungsvergleich messbar ganze Grenzen und zusätzliche/fehlende Umrisse verbessern. Kein unveränderter Nachlauf beim Nutzer, keine neue manuelle Pflichtannotation, keine blinde Verlängerung dieses Trainings oder Optimierung auf030.

Für die vertikale Produktentwicklung bleiben die bestehenden Erkennungs-, Review-, Speicher- und Wiederöffnungswege maßgeblich. Eine neue Lernfassung wird erst nach einem belegten Gewinn damit verbunden und anschließend auf dem privaten Dach lokal beurteilt. Freiflächen-/Alt-/Großformat-Vielfalt gezielt ergänzen; erst echte Daten-/Sichtbelege als Bauformabdeckung zählen.

## Quellen und Nutzung

- Zhang et al.: **PVIS-10K1.0.0**, DOI[10.5281/zenodo.23886365](https://zenodo.org/records/23886365), [CC BY4.0](https://creativecommons.org/licenses/by/4.0/). Metadaten, Lizenztext, Stations- und SHA-Verzeichnisse am09.12.2026 erneut abgerufen und gegen veröffentlichte MD5 geprüft. Namensnennung vollständig in `ATTRIBUTION.txt`.
- Kozák, Košnar, Chudoba, Kulich und Přeučil: **Photovoltaic Module Detection Models and Training Datasets**, [CVUT](https://imr.ciirc.cvut.cz/Datasets/PVsegmentation), [Publikation](https://arxiv.org/abs/2501.14587). Vorhandenes qualifiziertes RGB-Grid-Forschungspaket, keine neue pauschale Hersteller-/Shopfreigabe. Herkunft/Beobachtungs-SHA aus dem früheren Intake erhalten.
- Änderungen an Datenableitungen: begrenzte Kontexte, auditiertes512→256-Flächenmittel, konservative Ignore-Raster, feste Drehung/Spiegelung und vorhandene zielgestützte Lernansichten; eingezeichnete Diagnoseumrisse. Kein behauptetes Original-CVUT-Eingabeprofil und keine Änderung der Quellfotos.
- Externe Ultralytics-Referenz und Modellbedingungen getrennt von Datenrechten; AGPL3-Forschungsweg. Keine Produkt-/Weitergabefreigabe für Gewichte aus Datensatz-CC-BY ableiten.

Die enthaltenen Ausführungsskripte dokumentieren die Forschungsumgebung mit festen Cachepfaden. Sie sind **kein Windows-Installer oder neuer Nutzerstart**. Zum Ansehen des Ergebnispakets genügt das PNG/Markdown. Modellgewichte bleiben getrennt außerhalb Git; sie werden dem Ansichtspaket nicht als freigegebenes Modell beigelegt.

Thermal bleibt unvollständig280/287, Tags und reguläre Paarimport-Sperre erhalten. Keine bestätigten physischen Modul-IDs, Abdeckung, Geometrie, Temperaturen oder Produktionsfreigabe. Kein Main-Merge und keine neue Anwendungsinstallation.
