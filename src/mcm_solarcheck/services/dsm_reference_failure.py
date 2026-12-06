"""Fixed DSM failure protocol: never serialize exceptions, paths or source values."""
import json

RUN_LIMITS = {'saved_region': (300,), 'whole_rgb': (900, 1800, 3600, 7200)}
RUN_LIMITS['proposal_refinement'] = (300,900,1800,3600,7200)

MESSAGES = {'REFERENCE_CORNERS': 'Vier vollstaendige konvexe Ecken innerhalb des Ausschnitts erforderlich.',
 'REFERENCE_GROUP': 'Ein bis vier verschiedene gespeicherte ganze Beispiele gleicher Groesse und Ausrichtung waehlen; Zusatzbeispiele gelten fuer die Gesamtbildsuche.',
 'FRAME_PARENT': 'Einen passenden unveraenderten DSM-Bericht fuer den gewaehlten Pruefschritt laden.',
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
 'USER_CANCELLED': 'Die Suche wurde über Abbrechen oder Schließen beendet.',
 'SEARCH_TIMEOUT': 'Das Zeitlimit dieses Suchlaufs wurde erreicht.',
 'RESULT_NOT_LOADED': 'Der neue Ergebnisbericht konnte nicht gültig geöffnet werden.',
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


def run_failure(code, *, scope, processed_tiles, total_tiles, elapsed_seconds,
                time_limit_seconds, previous_result_displayed):
    """Current GUI attempt only; never mistake an older successful report for it."""
    if (scope not in tuple(RUN_LIMITS)
            or any(type(v) is not int or not 0<=v<=(2000 if scope=='proposal_refinement' else 1024) for v in (processed_tiles,total_tiles))
            or processed_tiles>total_tiles or type(elapsed_seconds) is not int
            or not 0<=elapsed_seconds<=86400 or type(time_limit_seconds) is not int
            or time_limit_seconds not in RUN_LIMITS[scope] or type(previous_result_displayed) is not bool):
        raise ValueError('Nur feste Suchlaufzaehler und bekannte Bereiche sind erlaubt.')
    record = failure_record(code)
    del record['result_created']
    record.update(check='solarcheck-dsm-run-failure-1',result_loaded=False,scope=scope,
        processed_tiles=processed_tiles,total_tiles=total_tiles,elapsed_seconds=elapsed_seconds,
        time_limit_seconds=time_limit_seconds,previous_result_displayed=previous_result_displayed,
        pair_registered=False,physical_module_ids_confirmed=False,training_started=False,
        production_approved=False)
    return record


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
