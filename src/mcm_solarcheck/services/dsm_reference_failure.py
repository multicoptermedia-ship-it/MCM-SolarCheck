"""Fixed DSM failure protocol: never serialize exceptions, paths or source values."""
import json

MESSAGES = {'REFERENCE_CORNERS': 'Vier vollstaendige konvexe Ecken innerhalb des Ausschnitts erforderlich.',
 'REFERENCE_NODATA': 'DSM oder RGB im ganzen Modul unvollstaendig.',
 'DSM_SUPPORT': 'Zu wenig DSM-Stuetzung im Modulinneren.',
 'DSM_NONFINITE': 'Ungueltige DSM-Hoehen.',
 'DSM_SLOPE': 'DSM-Neigung nicht ausreichend lokal gestuetzt.',
 'DSM_SURFACE': 'DSM ist hier zu unruhig oder kein ganzes rechteckiges Modul gestuetzt.',
 'REFERENCE_PIXELS': 'Referenzmodul mit mindestens16Pixeln Kantenlaenge und hoechstens768Pixeln '
                     'Ausdehnung waehlen.',
 'INPUT_ARRAYS': 'Begrenzte RGB-/DSM-Kopien mit metrischer Rastertransformation erforderlich.',
 'REFERENCE_FRAME': 'Referenz braucht vier deutlich sichtbare Modulrahmen; andere Referenz '
                    'waehlen.',
 'REFERENCE_TEXTURE': 'Referenzbild hat zu wenig erkennbare Struktur.',
 'SEARCH_BUDGET': 'Zu viele aehnliche Stellen; kleineren Ausschnitt waehlen.',
 'SURFACE_SIZE': 'Abweichende Moduloberflaeche.',
 'SAVED_REGION': 'Gespeicherten RGB-Ausschnitt waehlen.',
 'SAVED_REFERENCE': 'Ein ganzes Modul als Umriss passt beurteilen und lokal speichern.',
 'HEIGHT_UNIT': 'Die DSM-Hoeheneinheit muss bewusst als Meter angegeben sein.',
 'DSM_FORMAT_CRS_UNIT': 'Einband-DSM und RGB im selben projizierten Meter-CRS erforderlich.',
 'RGB_WINDOW': 'RGB-Ausschnitt ausserhalb der Quelle.',
 'RGB_FORMAT': 'Unveraenderte RGB-8Bit-Darstellung erforderlich.',
 'DSM_RESOLUTION': 'DSM zu grob: mindestens drei Hoehenrasterzellen ueber die kurze Modulkante '
                   'erforderlich.',
 'DSM_WINDOW': 'Kein begrenztes ueberlappendes DSM-Fenster vorhanden.',
 'DSM_SCALE': 'Ungueltige DSM-Skalierung.',
 'RUN_TOKEN': 'Eigenstaendige lokale Versuchskennung erforderlich.',
 'THERMAL_DSM': 'Separates vorhandenes DSM des RGB-Laufs waehlen, keine Thermal-Teilvorschau.',
 'SOURCE_CHANGED': 'Quellen oder Modulpruefung beim Versuch veraendert; nichts gespeichert.',
 'DEPENDENCIES': 'Die vorhandene Python-Laufzeit konnte benötigte Bibliotheken nicht laden. Kein '
                 'Modell oder Training gestartet.',
 'LOCAL_IO': 'Eine lokale Quelldatei oder der Berichtsordner konnte nicht gelesen oder geschrieben '
             'werden. Quellen unverändert lassen.',
 'SOURCE_OR_REVIEW': 'Gespeicherte Quellen oder Modulprüfung passen nicht mehr. Gespeicherten '
                     'Vergleich und Beispiel prüfen.',
 'SEARCH_RUNTIME': 'Die Suche konnte technisch nicht abgeschlossen werden. Kein fertiges '
                   'Erkennungsergebnis erstellt.',
 'WORKER_FAILURE': 'Der Suchprozess wurde ohne gültige Diagnose beendet. Kein fertiges Ergebnis '
                   'erstellt.',
 'DSM_PATH': 'Vorhandene lokale DSM-Datei außerhalb Git ohne Verknüpfungen wählen.'}
FLAGS = ('accuracy_verified', 'coverage_verified', 'georeferencing_verified',
         'temperature_verified', 'automatically_accepted', 'model_updated')

class SearchFailure(ValueError):
    def __init__(self, code):
        self.code = code
        super().__init__(MESSAGES[code])


def failure_record(code):
    if code not in MESSAGES:
        code = 'WORKER_FAILURE'
    return dict(check='solarcheck-dsm-reference-failure-1', error_code=code,
                result_created=False, **{key: False for key in FLAGS})


def parse_failure(data):
    try:
        if len(data) > 4096:
            raise ValueError
        record = json.loads(data)
        expected = failure_record(record['error_code'])
        if record != expected:
            raise ValueError
        return expected
    except (ValueError, KeyError, TypeError):
        return failure_record('WORKER_FAILURE')
