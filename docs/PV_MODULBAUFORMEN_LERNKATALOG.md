# PV-Modulbauformen als Lernreferenz

Stand: 03.12.2026 · PV-MORPHOLOGY-REFERENCE-01 · Recherche und Versuchsplan.
Aktueller Einstieg: [Entwicklungsstand](AKTUELLER_ENTWICKLUNGSSTAND.md).

Die Nutzeridee ist fachlich sinnvoll: innere Zellteilungen, Zellgruppen und äußere
Modulgrenzen gemeinsam betrachten. Mehr Bilder allein beheben die Aufteilung eines
ganzen Moduls jedoch nicht. Erforderlich sind ganze Instanzmasken, passende
Aufnahmeperspektiven und ein messbarer Vergleich. Dieser Katalog enthält Quellenlinks,
keinen heruntergeladenen oder zum Training freigegebenen Bildkorpus. Kein Modell wurde
hiermit trainiert oder geändert. Herstellerabbildungen können Fotos, Renderings oder
Zeichnungen sein; diese Kategorien bei einer späteren Aufnahme einzeln kennzeichnen.

## Primärquellen mit Abbildungen und Geometrie

Die Maße gehören jeweils zum genannten Modell und Dokument, nicht zur gesamten
Technologiefamilie. Abmessungen vor tatsächlicher Verwendung gegen die konkrete
Datenblattrevision festschreiben. Zellzahl bezeichnet keine Zahl physischer Module.

| Bauform / Beispiel | Abbildung und technische Quelle | Lernaufgabe / belegte Geometrie |
| --- | --- | --- |
| Klassisches kristallines Vollzellraster, Kyocera KU270 | [Hersteller-Datenblatt](https://asia.kyocera.com/products/uploads/Spec_Sheet_KU270-6MCA.pdf), [Produktübersicht](https://asia.kyocera.com/products/solar/) | 60 Zellen, 6 × 10; Zellraster bleibt innerhalb einer Modulinstanz. |
| Ältere multikristalline Bauform, Kyocera KK280P-3CD3CG | [Hersteller-Datenblatt, © 2019](https://asia.kyocera.com/products/uploads/Spec_Sheet_KK280P-3CD3CG_3.pdf) | 60 Zellen, 1662 × 990 × 46 mm. Referenz für klassische Bestandsmodule; Baujahr der konkreten Anlage bleibt unbekannt. |
| Halbzellen / großes rechteckiges Modul, JA Solar JAM72D40 MB | [Produktseite mit Ansichten und Maßen](https://www.jasolar.eu/en/products/jam72d40-mb), [Frontabbildung](https://www.jasolar.eu/fileadmin/_processed_/6/5/csm_JAM_72_D40_MB_frontal_vorne_1_afb788481f.webp) | 144 Zellen, 6 × 24; 2278 × 1134 × 30 mm laut Tabelle. Mittlere Teilung erzeugt keine zweite Modulinstanz. Die Seite nennt oben auch „72 cells“: Datenblatt-/Zellzählkonvention prüfen, nicht ungeprüft vereinheitlichen. |
| Schwarzes bifaziales Glas-Glas-Modul, Jinko 54HL4R-BDB | [Hersteller-Datenblatt mit Ansichten](https://jinkosolar.eu/wp-content/uploads/EU-JKM425-445N-54HL4R-BDB-F1-EN.pdf) | 108 Zellen (54 × 2), 1762 × 1134 × 30 mm; schwache Rahmen-/Zellkontraste mit erfassen. Bifazialität ist kein zuverlässig aus dem RGB-Drohnenbild ableitbares Pflichtlabel. |
| Abweichendes Halbzellraster, REC Alpha Pure-RX | [Hersteller-Datenblatt](https://www.recgroup.com/sites/default/files/2025-02/Print_DS_REC%20Alpha%20Pure-RX_EN%20US.pdf), [Produktunterlagen](https://www.recgroup.com/en/documents/products) | 88 Halbzellen, 1728 × 1205 × 30 mm; nicht auf ein einziges Seitenverhältnis oder Zellraster festlegen. |
| Schindelzellen, Maxeon Performance | [Produktabbildungen](https://www.maxeon.com/performance-solar-panels), [technisches Whitepaper Performance 6](https://maxeon.com/us/sites/default/files/2024-07/Maxeon%20Performance%206%20White%20Paper.pdf) | Überlappende Zellstreifen; zahlreiche innere Linien bleiben Teil derselben Instanz. Generationen Performance 6/7 nicht als identisches Produkt behandeln. |
| Rückkontakt, LONGi Hi-MO X10 | [Produktfamilie](https://www.longi.com/en/products/modules-series/hi-mo-x10/), [Herstellerabbildung](https://static.longi.com/Hi_MO_X10_product_home_page_1134x487_951d63c179.jpg) | HPBC 2.0; Beispiele mit anders sichtbarer Kontaktstruktur. Kein zwingendes helles Zellgitter voraussetzen. Maße modellabhängig. |
| CdTe-Dünnschicht, First Solar Series 6 | [Produktseite](https://www.firstsolar.com/en-EMEA/Products/Series-6), [Modulabbildung](https://www.firstsolar.com/-/media/First-Solar/NextGen/series-6-page-panel.png) | Andere innere Streifenstruktur als kristalline Zellen. Keine Übernahme eines kristallinen Zellzählrasters. |
| Großformat für Freiflächenanlagen, Canadian Solar TOPBiHiKu7 CS7N-TB-AG | [Hersteller-Datenblatt, Revision v1.91 F43M L4A TX](https://www.canadiansolar.com/wp-content/uploads/sites/3/2026/05/CS-Datasheet-TOPBiHiKu7_CS7N-TB-AG_v1.91_F43M_L4A_TX.pdf) | 132 Zellen, 2384 × 1303 × 35 mm, 695–730 W laut dieser Revision; ganze Instanz trotz zweier innerer Zellgruppen. Regionale Produktvarianten nicht vermischen. |
| Gebäudeintegrierte Sonderformen, ertex solar | [Form-, Größen- und Zelllayoutvarianten](https://www.ertex-solar.at/unternehmen/unser-ziel/), [Projektbeispiele mit Sonderformen](https://www.ertex-solar.at/en/presenting-our-projects-through-the-years-in-a-video/) | Individuelle Form, Farbe und Zellanordnung; separate Erweiterung jenseits der derzeitigen Viereckverarbeitung. Unbekannte Formen nicht in ein Standardrechteck zwingen. |

Dies sind voneinander teilweise unabhängige Eigenschaften: Halbzelle, Glas-Glas,
bifazial und schwarzer Rahmen können am selben Modul vorkommen. Eine flache Liste
exklusiver Technologieklassen wäre dafür ungeeignet. Ebenso unterscheiden sich mono/
polykristallin, PERC, TOPCon und HJT nicht zwingend zuverlässig im Drohnen-RGB-Bild.

Die Auswahl deckt wichtige Kontrastfälle ab, aber weder alle historischen und aktuellen
Modultypen noch sämtliche Größen. Drittelzellen, rahmenlose Varianten und flexible
Spezialmodule sind noch nicht mit einer konkreten geprüften Quelle in diesem Katalog
belegt. Diese Lücken offen halten, statt eine vollständige Sammlung zu behaupten.

## Ergänzung: Bestandsanlagen, Solarparks und Shopbilder

Der Nutzer erweitert den Auftrag ausdrücklich auf ältere Module, Großformate für
Solarparks sowie Hersteller- und Shopbilder. Beide Größenbereiche gehören in den
Versuchsplan. Ein Datenblatt von 2019 ist ein belegter Anfang für Bestandsbauformen,
keine vollständige historische Sammlung. Weitere ältere 36-/48-/72-Vollzellvarianten
und tatsächlich gealterte Module sind noch gezielt zu belegen. Neu fotografierte
Produkte allein zeigen keine über Jahre entstandene Verschmutzung oder Verwitterung.

Großformate anhand ihrer konkreten Außenmaße und Zellaufteilung erfassen; Wattklasse
ist kein geometrisches Bildlabel. Freiflächenansichten ergänzen um Montageabstände,
lange Reihen, Boden-/Vegetationshintergrund und Schräglagen. Ein aus Dachbildern
gewonnener Erfolg belegt keine Erkennung in Solarparks.

Shopbilder als zusätzliche Fundstellen aufnehmen: Bildurheber und ursprüngliches
Herstellerbild ermitteln. Derselbe Herstellerexport bei zehn Shops zählt nicht als
zehn unabhängige Lernbeispiele. Identische bzw. nur beschnittene, skalierte oder mit
Logo versehene Varianten gruppieren und gemeinsam einem Datenteil zuordnen.
Trainings-/Testtrennung darf nicht durch solche Kopien unterlaufen werden.

## Urheberrecht und möglicher Text-und-Data-Mining-Nutzungsweg

Die Annahme „Hersteller- und Shopfotos sind nach EU-Recht nicht mehr geschützt“ ist
nicht pauschal zutreffend. Die [Richtlinie (EU) 2019/790, Artikel 4](https://eur-lex.europa.eu/legal-content/DE/TXT/?uri=CELEX%3A02019L0790-20190517)
regelt eine Ausnahme für bestimmte Text-und-Data-Mining-Vervielfältigungen und
Entnahmen; sie hebt den Schutz von Produktfotos nicht allgemein auf.
In Deutschland schützt [§ 72 UrhG](https://www.gesetze-im-internet.de/urhg/__72.html)
auch einfache Lichtbilder. Ein älteres Modul ist deshalb kein Beleg dafür, dass ein
Foto dieses Moduls gemeinfrei ist.

[§ 44b UrhG](https://www.gesetze-im-internet.de/urhg/__44b.html) erlaubt unter seinen
Voraussetzungen Vervielfältigungen rechtmäßig zugänglicher Werke für Text und Data
Mining, sofern kein wirksamer Nutzungsvorbehalt besteht; online muss dieser
maschinenlesbar sein. Nicht mehr erforderliche TDM-Kopien sind zu löschen. Das kann
ein Nutzungsweg auch ohne individuelle Herstellerzustimmung sein. Ob das geplante
KI-Training und die konkrete Quelle darunter fallen, ist jeweils zu prüfen.
Die Forschungsregel des Artikels 3 gilt nicht automatisch für ein kommerzielles
Softwareprojekt. TDM gestattet auch nicht pauschal die Weiterveröffentlichung eines
Bilddatensatzes oder die Nutzung der Fotos als Produktabbildungen im Programm.

Deshalb je Quelle dokumentieren: rechtmäßiger Zugang, Rechteinhaber, Lizenz oder
anwendbare gesetzliche Schranke, Fundzeitpunkt, vorgefundene maschinenlesbare
Vorbehalte/Metadaten und Bedingungen, zulässige Nutzung und Aufbewahrung.
Ein fehlender manuell sichtbarer Hinweis belegt allein keinen fehlenden Vorbehalt.
Unklare Quellen bleiben als Referenzlink erfasst; geprüfte Quellen können über eine
geeignete Lizenz **oder** eine tatsächlich anwendbare TDM-Schranke verwendbar sein.
Keine pauschale Pflicht zur Einzelgenehmigung sämtlicher Hersteller einführen.

## Vorhandene Drohnenreferenz weiterverwenden

[PVIS-10K beim Herausgeber](https://zenodo.org/records/23886365) beschreibt
10.065 RGB-Drohnenbilder aus 22 Anlagen. Jede annotierte Instanz steht für eine
physische PV-Komponente, nicht eine Zelle oder das ganze Feld. Das Material enthält
unterschiedliche Maßstäbe, Blickwinkel, Schatten, Reflexionen und Verdeckungen.
Die veröffentlichte Aufteilung erfolgt nach Anlage; CC-BY-4.0 ist angegeben.
Das ist ein bereits im Projekt verwendeter Datensatz, kein neuer Downloadauftrag.

Die dortigen Masken schließen projizierte verdeckte Teile ein. Lokale manuelle
Lernreferenzen verlangen hingegen sichtbare Ecken bzw. Ignorierbereiche. Beide
Labelpolitiken getrennt dokumentieren, nicht stillschweigend mischen. Die mehrfach
verwendete Anlage 033 bleibt Entwicklungsvalidierung; Testanlage 024 bleibt reserviert.

Herstellerbilder ergänzen die Strukturvielfalt, ersetzen aber keine beschrifteten
Drohnenbilder: saubere Frontalansichten haben andere Hintergründe, Perspektiven,
Auflösungen und Beleuchtung. Für jede spätere Bildaufnahme festhalten: URL, Hersteller/
Modell/Revision, Bildart, Lizenz und konkrete Trainings-/Weitergaberechte, Hash,
Herkunftsgruppe, Labelpolitik und Datenteil. Öffentlich sichtbare Herstellerbilder
haben bislang keine hier nachgewiesene Trainingslizenz oder einzeln geprüfte
TDM-Nutzungsgrundlage. Daten-, Code- und
Gewichtsrechte bleiben getrennte Fragen.

## Konkreter Lern- und Prüfplan

1. **Ein ganzes Modul pro Instanz beschriften.** Außenkontur als Hauptziel;
   Zellraster, mittlere Halbzellteilung und Schattenkanten optional als Hilfsmerkmale.
   Bewusst Gegenbeispiele paaren: ein Ganzmodul mit Mittelteilung und zwei wirklich
   benachbarte Module. Auch halbe, verschobene und überlappende Fehlvorschläge prüfen.
2. **Geometrie mit Unsicherheit verwenden.** Modellmaße bzw. ein bestätigtes Ganzmodul
   liefern Länge/Breite, Orientierung und Größenverhältnis als weiche Hinweise.
   Perspektive, geneigte Fläche, Pixelauflösung und DSM-Unsicherheit berücksichtigen.
   Ein Höhenmodell erkennt selbst keine Modulgrenze. Aktuelle DSM-Maße sind Schätzungen,
   keine Vermessungsfreigabe. Unbekannte Größen zulassen; nicht bloß ein Raster füllen.
3. **Zuerst kleine kontrollierte Varianten vergleichen.** Derselbe Ausgangsstand mit
   zusätzlicher Bauformvielfalt, dann separat mit Geometriehinweisen. Ganze Rechtecke
   können trotzdem um eine halbe Modullänge falsch versetzt liegen: Außenrahmenbezug
   und Überlappung gehören daher ausdrücklich in die Prüfung. Der synthetisch geprüfte
   DSM-Versuch hierzu ist eine Referenzheuristik, keine natürlich validierte neue KI.
4. **Schatten systematisch testen.** In Trainingskopien Helligkeit/Gamma, weiche und
   harte Teilverschattung, Reflexionen und Unschärfe kontrolliert variieren. Originale
   unverändert lassen. Normierung als eigene Vergleichsvariante testen; sie entfernt
   weder jede Reflexion noch rekonstruiert sie unsichtbare/überbelichtete Grenzen.
   Thermalwerte und eine Celsiuskonvertierung sind hiervon getrennt.
5. **Nach Anlagen/Befliegungen und Bildherkunft trennen, dann augmentieren.** Ausschnitte,
   Produktbild-Dubletten und deren Abwandlungen bleiben im selben Datenteil. Neue
   Modellwahl auf Entwicklungsvalidierung; unabhängige Testdaten erst nach Einfrieren
   der Auswahl verwenden. Keine Entscheidung anhand nur eines schönen Ausschnitts.
6. **Fehlerarten statt bloßer Kandidatenzahl messen.** Fehlende und zusätzliche Module,
   Aufteilungen eines Ganzmoduls, Verschmelzungen mehrerer Module und Masken-IoU
   getrennt zählen; Ergebnisse nach Bauform, Maßstab, Schräglage und Schatten gliedern.
   Unklare Fälle gezielt zum bestehenden lokalen Review geben. Ein leerer Prüfhinweis
   belegt keine vollständige Abdeckung.

Nächster konkreter Vergleich: gleiche Bilder und Aufteilung, gleicher Ausgangsstand,
dokumentierte Zusatzdaten; Ausgangsmodell / Bauformen / Bauformen+Geometrie /
Bauformen+Geometrie+Schatten jeweils getrennt auswerten. Kein neuer Trainingslauf,
Modellwechsel oder Download/Installer ist durch dieses Dokument ausgeführt worden.
Kundendaten bleiben lokal; main und Draft PR #9 unverändert. Dauerkennzeichnung
„unvollständig: 280 von 287 Bildern“, GeoTIFF-Tags und Paarimport-Sperre bleiben bestehen.
