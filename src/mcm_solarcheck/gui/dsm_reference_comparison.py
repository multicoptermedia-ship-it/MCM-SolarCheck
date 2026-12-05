"""Local reference/DSM experiment; keeps accepted drafts and IDs untouched."""
import json
from pathlib import Path
import sys
import time
from uuid import uuid4

import numpy as np
import rasterio
from rasterio.windows import Window
from PySide6.QtCore import QProcess, QTimer, Qt
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QFileDialog,
    QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout)

from .thermal_partial_exceptions import ProblemLocationView
from .orthophoto_pv_review import _rgb_pixels
from ..services.dsm_reference_failure import parse_failure, run_failure, MESSAGES, RUN_LIMITS
from ..services import dsm_reference_comparison as service
from ..services.orthophoto_layer_alignment import _rgb_band_indices
from ..services.orthophoto_pv_modules import _rgb_valid_pixels

ERRORS = (ValueError, KeyError, TypeError, OSError, RuntimeError)


class DSMReferenceDialog(QDialog):
    def __init__(self, comparison, key, module_id, parent=None):
        super().__init__(parent)
        self.comparison, self.key, self.reference_id = comparison, key, module_id
        self.process = None
        self.report = None
        self.failure = None
        self.pending = None
        self.cancelled = False
        self.output = b''
        self.cancel_code = None
        self.started_at = None
        self.run_scope = 'saved_region'
        self.last_progress = (0,0)
        self.time_limit = 300
        self.setWindowTitle('DSM-Modulsuche – Ausschnitt / Gesamtbild')
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowMaximizeButtonHint)
        self.setSizeGripEnabled(True)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
        self.setObjectName('dsm_reference_dialog')
        layout = QVBoxLayout(self)
        for text in (comparison.label,
                'Ein passendes ganzes Beispielmodul gibt Größe und Richtung vor. '
                'Nur vorhandenes DSM verwenden; keine Neuberechnung. Neue Flächen bleiben Vorschläge.',
                'Zoom vergrößert nur die Ansicht; die Suche verwendet Originalpixel. '
                'Orange: ausgewählte Fläche · Türkis mit dunklem Rand: übrige Vorschläge · V1, V2 …: Vorschlagsnummer im Bericht. '
                'Nur ähnliche Module derselben Ausrichtung suchen; keine Freigabe von Abdeckung, Geometrie oder Celsius.'):
            label = QLabel(text)
            label.setWordWrap(True)
            layout.addWidget(label)
        row = QHBoxLayout()
        self.dsm = QLineEdit()
        self.dsm.setReadOnly(True)
        self.dsm.setPlaceholderText('Vorhandenes DSM-GeoTIFF auswählen')
        browse = QPushButton('DSM auswählen')
        browse.clicked.connect(self._browse)
        self.units = QComboBox()
        self.units.addItem('Höheneinheit wählen', None)
        self.units.addItem('DSM-Höhen in Metern', 'm')
        row.addWidget(self.dsm, 1)
        row.addWidget(browse)
        row.addWidget(self.units)
        layout.addLayout(row)
        layout.addWidget(QLabel('Suchbereich für die nächste Suche'))
        self.scope = QComboBox()
        self.scope.setObjectName('dsm_reference_search_scope')
        self.scope.addItem('Gespeicherten Ausschnitt prüfen',False)
        self.scope.addItem('Gesamtes RGB-Orthofoto abschnittsweise prüfen · gleiche Modulausrichtung',True)
        layout.addWidget(self.scope)
        row = QHBoxLayout()
        row.addWidget(QLabel('Zeitlimit für die Gesamtbildsuche'))
        self.whole_limit = QComboBox()
        self.whole_limit.setObjectName('dsm_reference_whole_time_limit')
        for seconds in RUN_LIMITS['whole_rgb']:
            self.whole_limit.addItem(f'{seconds//60} Minuten', seconds)
        self.whole_limit.setCurrentIndex(self.whole_limit.findData(3600))
        self.whole_limit.setEnabled(False)
        self.scope.currentIndexChanged.connect(self._scope_changed)
        row.addWidget(self.whole_limit, 1)
        layout.addLayout(row)
        row = QHBoxLayout()
        self.run = QPushButton('Ähnliche Module suchen')
        self.run.clicked.connect(self._run)
        self.open = QPushButton('Gespeicherten DSM-Versuch öffnen')
        self.open.clicked.connect(self._open)
        row.addWidget(self.run)
        row.addWidget(self.open)
        layout.addLayout(row)
        self.selection = QComboBox()
        self.selection.setObjectName('dsm_reference_result_selection')
        self.selection.setMaxVisibleItems(20)
        self.selection.currentIndexChanged.connect(self._locate)
        layout.addWidget(self.selection)
        self.view = ProblemLocationView(neighbor_color=(0, 220, 255), neighbor_width=3, neighbor_halo=6)
        layout.addWidget(self.view, 1)
        row = QHBoxLayout()
        for text, action in (('−', lambda: self.view.zoom_by(1/1.5)),
                             ('+', lambda: self.view.zoom_by(1.5)),
                             ('Ausschnittsübersicht', self._overview)):
            button = QPushButton(text)
            button.clicked.connect(action)
            if text == 'Ausschnittsübersicht':
                self.overview_button = button
                button.setObjectName('dsm_reference_overview')
            row.addWidget(button)
        self.copy = QPushButton('Kennzahlen kopieren (ohne Bilder und Pfade)')
        self.copy.setEnabled(False)
        self.copy.clicked.connect(self._copy)
        row.addWidget(self.copy)
        layout.addLayout(row)
        self.status = QLabel('Beispielmodul gewählt. DSM und dessen Höheneinheit auswählen.')
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        close = QPushButton('Schließen')
        close.clicked.connect(self.close)
        layout.addWidget(close)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self._timeout)
        self.region, self.seed = service._reference(comparison, key, module_id)
        with rasterio.open(comparison.rgb_path) as source:
            pixels, valid = _rgb_valid_pixels(source, _rgb_band_indices(source), Window(*self.region['window']))
        self.pixels = np.ascontiguousarray(np.moveaxis(pixels, 0, -1))
        self.pixels[~valid] = 220
        self.rgb_stat = self._source_stamp()
        self.display_window = self.region['window']
        self.whole_display = False
        self.selection.addItem('Beispielmodul', self.seed['proposal']['rgb_polygon_px'])
        available = self.screen().availableGeometry()
        self.resize(min(1200, available.width()-40), min(850, available.height()-40))

    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Vorhandenes DSM des RGB-Laufs auswählen',
            str(self.comparison.rgb_path.parent/'dsm.tif'), 'DSM-GeoTIFF (*.tif *.tiff)')
        if path:
            self.dsm.setText(path)

    def _scope_changed(self):
        self.whole_limit.setEnabled(self.process is None and bool(self.scope.currentData()))

    def _source_stamp(self):
        stat = self.comparison.rgb_path.stat()
        return stat.st_dev,stat.st_ino,stat.st_size,stat.st_mtime_ns

    def _locate(self):
        try:
            self._show_location(False)
        except ERRORS:
            self.view.clear()
            self.status.setText('RGB-Datei verändert oder nicht lesbar; Vergleich erneut bewusst öffnen.')

    def _overview(self):
        try:
            self._show_location(True)
            self.view.set_overview(True)
        except ERRORS:
            self.view.clear()
            self.status.setText('RGB-Datei verändert oder nicht lesbar; Vergleich erneut bewusst öffnen.')

    def _show_location(self, overview):
        if self._source_stamp()!=self.rgb_stat:
            raise ValueError('RGB-Datei verändert.')
        polygon = self.selection.currentData()
        if polygon is not None:
            others = [self.selection.itemData(i) for i in range(self.selection.count())
                      if i != self.selection.currentIndex()]
            labels = [('Beispiel' if i == 0 else
                       ('?' if self.report and self.report['proposals'][i-1].get('boundary_review_required') else '')+f'V{i}')
                      for i in range(self.selection.count())
                      if i != self.selection.currentIndex()]
            pixels,window = self.pixels,self.display_window
            if self.whole_display and not overview:
                p = np.asarray(polygon)
                margin = max(64,float(np.ptp(p,axis=0).max())*.65)
                with rasterio.open(self.comparison.rgb_path) as source:
                    lo = np.maximum(0,np.floor(p.min(0)-margin).astype(int))
                    hi = np.minimum([source.width,source.height],np.ceil(p.max(0)+margin).astype(int)+1)
                    extent = np.minimum(hi-lo,2048)
                    window = tuple(map(int,(*lo,*extent)))
                    pixels = _rgb_pixels(source,_rgb_band_indices(source),window=Window(*window))
            if self._source_stamp()!=self.rgb_stat:
                raise ValueError('RGB-Datei verändert.')
            self.view.show_location(pixels,window,others,polygon,neighbor_labels=labels)

    def _run(self):
        if self.process is not None:
            self._cancel()
            return
        if not self.dsm.text() or self.units.currentData() != 'm':
            self.status.setText('Vorhandenes DSM auswählen und dessen Höheneinheit bewusst als Meter angeben.')
            return
        token = uuid4().hex
        self.pending = self.comparison.folder/f'dsm-reference-{token}.LOCAL.json'
        self.cancelled = False
        self.cancel_code = None
        self.started_at = time.monotonic()
        self.run_scope = 'whole_rgb' if self.scope.currentData() else 'saved_region'
        self.last_progress = (0,0)
        self.time_limit = self.whole_limit.currentData() if self.scope.currentData() else 300
        self.output = b''
        self.copy.setEnabled(self.failure is not None)
        if self.failure is not None:
            self.copy.setText('Letzte Diagnose kopieren (ohne Bilder und Pfade)')
        self.process = QProcess(self)
        self.process.setStandardErrorFile(QProcess.nullDevice())
        self.process.finished.connect(self._done)
        self.process.readyReadStandardOutput.connect(self._progress)
        self.process.errorOccurred.connect(self._error)
        script = Path(__file__).resolve().parents[3]/'scripts/MCM_SolarCheck_DSM_REFERENZ.py'
        arguments = [str(script), '--source', str(self.comparison.source_path),
            '--dsm', self.dsm.text(), '--region', self.key, '--reference', self.reference_id,
            '--height-unit', 'm', '--run-token', token]
        if self.scope.currentData():
            arguments.append('--whole-rgb')
        self.process.start(sys.executable,arguments)
        self.run.setText('Suche abbrechen')
        self.open.setEnabled(False)
        self.scope.setEnabled(False)
        self.whole_limit.setEnabled(False)
        self.timer.start(self.time_limit*1000)
        area = 'Gesamtbild' if self.run_scope=='whole_rgb' else 'gespeicherter Ausschnitt'
        self.status.setText(f'Suche läuft · Suchbereich: {area} · Zeitlimit: {self.time_limit//60} Minuten. '
            'Ein zuvor geladenes Ergebnis gehört zum vorherigen Lauf.')

    def _progress(self):
        if self.process is None:
            return
        self.output = (self.output+bytes(self.process.readAllStandardOutput()))[-4096:]
        for line in self.output.splitlines():
            if line.startswith(b'DSM_PROGRESS '):
                try:
                    _,done,total = line.split()
                    done,total = int(done),int(total)
                    if 1<=done<=total<=1024:
                        self.last_progress = done,total
                        self.status.setText(f'Abschnitt {done} von {total} geprüft. '
                            f'Zeitlimit: {self.time_limit//60} Minuten. Abschluss abwarten oder Suche abbrechen.')
                except ValueError:
                    pass

    def _timeout(self):
        self._cancel(reason='SEARCH_TIMEOUT')

    def _cancel(self, *, reason='USER_CANCELLED'):
        if self.process is None:
            return
        self.cancelled = True
        self.cancel_code = self.cancel_code or reason
        self.process.kill()

    def _run_failure(self, code):
        elapsed = 0 if self.started_at is None else min(86400,max(0,int(time.monotonic()-self.started_at)))
        return run_failure(code,scope=self.run_scope,processed_tiles=self.last_progress[0],
            total_tiles=self.last_progress[1],elapsed_seconds=elapsed,time_limit_seconds=self.time_limit,
            previous_result_displayed=self.report is not None)

    def _diagnose(self, code):
        self.failure = self._run_failure(code)
        code = self.failure['error_code']
        self.copy.setText('Abbruchdiagnose kopieren (ohne Bilder und Pfade)')
        self.copy.setEnabled(True)
        old = 'Das vorherige Ergebnis bleibt sichtbar; seine Zahlen gehören nicht zu diesem Lauf.' if self.report else 'Kein neues Ergebnis geladen.'
        self.status.setText(f'{code}: {MESSAGES[code]} {old} Diagnose über den Kopierknopf mitteilen.')

    def _error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self._done(2, QProcess.ExitStatus.CrashExit)

    def _done(self, code, status):
        if self.process is None:
            return
        self.timer.stop()
        process, self.process = self.process, None
        self.run.setText('Ähnliche Module suchen')
        self.open.setEnabled(True)
        self.scope.setEnabled(True)
        self._scope_changed()
        try:
            if self.cancelled:
                self._diagnose(self.cancel_code or 'USER_CANCELLED')
                return
            if code != 0 or status != QProcess.ExitStatus.NormalExit or self.pending is None:
                data = bytes(process.readAllStandardOutput()) if process is not None else b''
                data = (self.output+data)[-4096:]
                parsed = parse_failure(data.splitlines()[-1] if data.splitlines() else data)
                self._diagnose(parsed['error_code'])
                return
            try:
                self._load(self.pending)
            except ERRORS:
                self._diagnose('RESULT_NOT_LOADED')
        finally:
            if process is not None:
                process.deleteLater()
            self.pending = None

    def _open(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Gespeicherten DSM-Versuch öffnen',
            str(self.comparison.folder), 'Lokaler DSM-Versuch (dsm-reference-*.LOCAL.json)')
        if path:
            try:
                self._load(path)
            except ERRORS:
                self.status.setText('Kein passender DSM-Bericht. Quellen und gespeicherte Referenz müssen unverändert sein.')

    def _load(self, path):
        record = service.read_result(self.comparison, path)
        if record['region_key'] != self.key:
            raise ValueError('DSM-Bericht gehört zu einem anderen Ausschnitt.')
        stamp = self._source_stamp()
        window = record['window']
        with rasterio.open(self.comparison.rgb_path) as source:
            width,height = window[2:]
            scale = min(1.,2048/max(width,height))
            shape = (max(1,round(height*scale)),max(1,round(width*scale)))
            pixels = _rgb_pixels(source,_rgb_band_indices(source),window=Window(*window),out_shape=shape)
        if self._source_stamp()!=stamp:
            raise ValueError('RGB-Datei verändert.')
        self.report = record
        self.failure = None
        self.reference_id = record['reference_id']
        self.rgb_stat = stamp
        self.display_window = window
        self.whole_display = record.get('scope') is not None
        self.pixels = pixels
        self.dsm.setText(record['dsm_path'])
        self.units.setCurrentIndex(1)
        self.selection.blockSignals(True)
        self.selection.clear()
        self.selection.addItem('Beispielmodul', record['reference_polygon_px'])
        for index, p in enumerate(record['proposals'], 1):
            self.selection.addItem(f'Vorschlag {index} von {len(record["proposals"])} · '
                +('Teilung unklar · ' if p.get('boundary_review_required') else '')
                +f'Bildähnlichkeit {p["similarity"]:.2f}', p['polygon_px'])
        self.selection.setCurrentIndex(1 if record['proposals'] else 0)
        self.selection.blockSignals(False)
        self.overview_button.setText(f'Alle {len(record["proposals"])} Vorschläge anzeigen'
            if record['proposals'] else 'Gesamten Ausschnitt anzeigen')
        self._overview()
        counts = record['counts']
        a, b = record['diagnostics']['reference_surface_edges_m']
        kind = 'Gesamtbild' if self.whole_display else 'gespeicherter Ausschnitt'
        self.status.setText(f'Geladenes Ergebnis: {kind} · {counts["candidate_outlines"]} Vorschläge ohne Beispielmodul; '
            f'{counts["additional_vs_saved"]} zusätzlich zu gespeicherten Umrissen. '
            f'Aus Referenz und DSM geschätzt: {a:.2f} × {b:.2f} m. '
            'Keine bestätigten Maße oder vollständige Modulzahl. Versuch separat lokal gespeichert; '
            'keine automatische Übernahme in die Modulprüfung. '
            'Bildähnlichkeit ist kein Zuverlässigkeitswert.')
        if record.get('scope'):
            scope = record['scope']
            self.status.setText(self.status.text()+f" Gesamtbild: {scope['tiles_processed']} Abschnitte geprüft, "
                +f"{scope['tiles_without_support']} ohne RGB-/DSM-Stützung. Keine automatische Dachmaske oder Vollständigkeitsfreigabe.")
        whole = record['diagnostics'].get('whole_module_selection')
        if whole and whole['ambiguous_outlines']:
            self.status.setText(self.status.text()+f" {whole['ambiguous_outlines']} Vorschläge mit unklarer Teilung (?V): lokal prüfen.")
        if record['diagnostics'].get('frame_search_supported') is False:
            self.status.setText(self.status.text()+' Die Rahmenzusatzsuche war für dieses Beispiel nicht ausreichend gestützt.')
        self.copy.setText('Kennzahlen kopieren (ohne Bilder und Pfade)')
        self.copy.setEnabled(True)

    def _copy(self):
        if self.process is not None and self.failure is None:
            return
        QApplication.clipboard().setText(json.dumps(self.failure if self.failure is not None else service.shareable_counts(self.report),
            ensure_ascii=False, indent=2))

    def done(self, result):
        # Escape/reject and window close must stop the same owned worker.
        self.timer.stop()
        self._cancel()
        if self.process is not None:
            self.process.waitForFinished(1000)
        super().done(result)
