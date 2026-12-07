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
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout)

from .thermal_partial_exceptions import ProblemLocationView
from .dsm_result_view import DSMResultView
from .orthophoto_pv_review import _rgb_pixels
from ..services.dsm_reference_failure import parse_failure, run_failure, MESSAGES, RUN_LIMITS
from ..services import dsm_reference_comparison as service
from ..services.orthophoto_layer_alignment import _rgb_band_indices
from ..services.orthophoto_pv_modules import _rgb_valid_pixels

ERRORS = (ValueError, KeyError, TypeError, OSError, RuntimeError)


def _raster_stamp(path):
    stat = path.stat()
    return stat.st_dev,stat.st_ino,stat.st_size,stat.st_mtime_ns


class ReferencePicker(QDialog):
    """Explicit saved-example selection with the same bounded native RGB viewer."""
    def __init__(self, comparison, primary, chosen, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Zusätzliche ganze Referenzmodule wählen')
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowMaximizeButtonHint)
        self.comparison = comparison
        self.rgb_stamp = _raster_stamp(comparison.rgb_path)
        layout = QVBoxLayout(self)
        label = QLabel(comparison.label+' · Bis zu drei zusätzliche, als „Umriss passt“ gespeicherte '
            'ganze Module gleicher Größe und Ausrichtung wählen. Unterschiedliche Beleuchtung darf vorkommen. '
            'Eintrag anklicken zeigt das Beispiel; Häkchen wählt es für die nächste Gesamtbildsuche.')
        label.setWordWrap(True);layout.addWidget(label)
        row = QHBoxLayout()
        self.items = QListWidget();self.items.setMaximumWidth(330)
        self.view = ProblemLocationView()
        row.addWidget(self.items);row.addWidget(self.view,1);layout.addLayout(row,1)
        for item in service.available_references(comparison):
            pair = (item['region_key'],item['reference_id'])
            if pair==primary:
                continue
            entry = QListWidgetItem(item['label'])
            entry.setData(Qt.ItemDataRole.UserRole,pair)
            entry.setCheckState(Qt.CheckState.Checked if pair in chosen else Qt.CheckState.Unchecked)
            self.items.addItem(entry)
        self.status = QLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        row = QHBoxLayout()
        for text,action in (('−',lambda:self.view.zoom_by(1/1.5)),
                            ('+',lambda:self.view.zoom_by(1.5)),
                            ('Ausschnittsübersicht',lambda:self.view.set_overview(True))):
            button=QPushButton(text);button.clicked.connect(action);row.addWidget(button)
        layout.addLayout(row)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setText('Beispiele übernehmen')
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Abbrechen')
        self.buttons.accepted.connect(self.accept);self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.items.itemChanged.connect(self._selection_changed)
        self.items.currentItemChanged.connect(self._preview)
        self._selection_changed()
        self.items.setCurrentRow(0)
        available=self.screen().availableGeometry()
        self.resize(min(1000,available.width()-40),min(650,available.height()-40))

    def selected(self):
        return [tuple(self.items.item(i).data(Qt.ItemDataRole.UserRole)) for i in range(self.items.count())
                if self.items.item(i).checkState()==Qt.CheckState.Checked]

    def _selection_changed(self):
        count = len(self.selected())
        valid = count<service.MAX_REFERENCES
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(valid)
        self.status.setText(f'{count} zusätzliche Beispiele gewählt. Das ursprüngliche Beispiel bleibt dabei.'
            if valid else 'Höchstens drei zusätzliche Beispiele wählen.')
        if self.items.count()==0:
            self.status.setText('Keine zusätzlichen passenden Beispiele gespeichert. Weitere ganze Module '
                'in der Modulprüfung als „Umriss passt“ lokal speichern.')

    def _preview(self, item, previous=None):
        if item is None:
            return
        try:
            if _raster_stamp(self.comparison.rgb_path)!=self.rgb_stamp:
                raise ValueError('RGB veraendert.')
            key,identity = item.data(Qt.ItemDataRole.UserRole)
            region,seed = service._reference(self.comparison,key,identity)
            with rasterio.open(self.comparison.rgb_path) as source:
                pixels = _rgb_pixels(source,_rgb_band_indices(source),window=Window(*region['window']))
            if _raster_stamp(self.comparison.rgb_path)!=self.rgb_stamp:
                raise ValueError('RGB veraendert.')
            self.view.show_location(pixels,region['window'],[],seed['proposal']['rgb_polygon_px'])
        except ERRORS:
            self.view.clear()
            self.status.setText('Gespeichertes Beispiel nicht lesbar; Modulprüfung erneut öffnen.')


class DSMReferenceDialog(QDialog):
    def __init__(self, comparison, key, module_id, parent=None):
        super().__init__(parent)
        self.comparison, self.key, self.reference_id = comparison, key, module_id
        self.process = None
        self.report = None
        self.loaded_path = None
        self.failure = None
        self.pending = None
        self.cancelled = False
        self.output = b''
        self.cancel_code = None
        self.started_at = None
        self.run_scope = 'saved_region'
        self.last_progress = (0,0)
        self.time_limit = 300
        self.extra_references = []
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
        row = QHBoxLayout()
        self.references_button = QPushButton('Weitere Referenzmodule wählen …')
        self.references_button.setObjectName('dsm_reference_examples')
        self.references_button.clicked.connect(self._choose_references)
        self.reference_status = QLabel('Nächste Gesamtbildsuche: 1 Beispielmodul')
        self.reference_status.setWordWrap(True)
        row.addWidget(self.references_button);row.addWidget(self.reference_status,1)
        self.refine_button = QPushButton('Gespeicherte Vorschläge an Rahmen prüfen')
        self.refine_button.setEnabled(False)
        self.refine_button.clicked.connect(lambda:self._run(refine_report=True))
        row.addWidget(self.refine_button)
        layout.addLayout(row)
        self.selection = QComboBox()
        self.selection.setObjectName('dsm_reference_result_selection')
        self.selection.setMaxVisibleItems(20)
        self.selection.currentIndexChanged.connect(self._locate)
        layout.addWidget(self.selection)
        self.result_status = QLabel('Angezeigtes Ergebnis: Beispielmodul · noch kein Suchbericht geladen')
        self.result_status.setWordWrap(True)
        layout.addWidget(self.result_status)
        self.view = DSMResultView()
        self.view.source_failed.connect(lambda:self.status.setText('RGB-Datei verändert oder nicht lesbar; Vergleich erneut bewusst öffnen.'))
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

    def _choose_references(self):
        if self.process is not None:
            return
        picker = ReferencePicker(self.comparison,(self.key,self.reference_id),self.extra_references,self)
        if picker.exec()==QDialog.DialogCode.Accepted:
            self.extra_references = picker.selected()
            self.reference_status.setText(f'Nächste Gesamtbildsuche: {1+len(self.extra_references)} Beispielmodule')
        picker.deleteLater()

    def _source_stamp(self):
        return _raster_stamp(self.comparison.rgb_path)

    def _check_display_source(self):
        if self._source_stamp()!=self.rgb_stat:
            raise ValueError('RGB-Datei verändert.')

    def _read_viewport(self, window, shape):
        self._check_display_source()
        if max(shape)>2048:
            raise ValueError('Begrenzte Bildansicht erforderlich.')
        with rasterio.open(self.comparison.rgb_path) as source:
            pixels = _rgb_pixels(source,_rgb_band_indices(source),window=Window(*window),out_shape=shape)
        self._check_display_source()
        return pixels

    def _refinement_state(self):
        fine = self.report is not None and self.report['check'] in ('solarcheck-dsm-frame-alignment-1','solarcheck-dsm-frame-fine-alignment-1')
        legacy = self.report is not None and self.report.get('profile') in ('rgb-example-dsm-native-frame-fine-1','rgb-example-dsm-native-frame-fine-2')
        self.refine_button.setText('Umrisse örtlich feinjustieren' if fine else 'Gespeicherte Vorschläge an Rahmen prüfen')
        self.refine_button.setToolTip('Erneute Prüfung aus dem ursprünglichen Rahmenbericht; das angezeigte Ergebnis bleibt erhalten.' if legacy else '')
        self.refine_button.setEnabled(self.process is None and self.report is not None
            and (self.report['check']!='solarcheck-dsm-frame-fine-alignment-1' or legacy)
            and bool(self.report['diagnostics'].get('whole_module_selection')))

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
            reference_count = len(self.report.get('references',[])) if self.report else 0
            reference_count = reference_count or 1
            others = [self.selection.itemData(i) for i in range(self.selection.count())
                      if i != self.selection.currentIndex()]
            labels = [(('Beispiel' if reference_count==1 else f'Beispiel {i+1}') if i < reference_count else
                       ('?' if self.report and self.report['proposals'][i-reference_count].get('boundary_review_required') else '')
                       +f'V{i-reference_count+1}')
                      for i in range(self.selection.count())
                      if i != self.selection.currentIndex()]
            pixels,window = self.pixels,self.display_window
            self.view.configure_raster(self._read_viewport if self.whole_display else None,
                self._check_display_source if self.whole_display else None)
            if self._source_stamp()!=self.rgb_stat:
                raise ValueError('RGB-Datei verändert.')
            self.view.show_location(pixels,window,others,polygon,neighbor_labels=labels)

    def _run(self, *, refine_report=False):
        if self.process is not None:
            self._cancel()
            return
        if not self.dsm.text() or self.units.currentData() != 'm':
            self.status.setText('Vorhandenes DSM auswählen und dessen Höheneinheit bewusst als Meter angeben.')
            return
        legacy = refine_report and self.report is not None and self.report.get('profile') in ('rgb-example-dsm-native-frame-fine-1','rgb-example-dsm-native-frame-fine-2')
        if refine_report and (self.report is None or self.loaded_path is None
                or (self.report['check']=='solarcheck-dsm-frame-fine-alignment-1' and not legacy)
                or self.dsm.text()!=self.report['dsm_path']):
            self.status.setText('Einen ursprünglichen Suchbericht oder dessen Rahmenprüfung mit passendem DSM laden.')
            return
        fine = refine_report and (self.report['check']=='solarcheck-dsm-frame-alignment-1' or legacy)
        token = uuid4().hex
        self.pending = self.comparison.folder/f'dsm-reference-{token}.LOCAL.json'
        self.cancelled = False
        self.cancel_code = None
        self.started_at = time.monotonic()
        self.run_scope = 'whole_rgb' if self.scope.currentData() else 'saved_region'
        if refine_report:self.run_scope='proposal_refinement'
        self.last_progress = (0,0)
        self.time_limit = self.whole_limit.currentData() if self.scope.currentData() else 300
        if refine_report:self.time_limit=self.whole_limit.currentData() if self.report.get('scope') else 300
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
        if refine_report:
            input_path=self.loaded_path.parent/self.report['parent_file'] if legacy else self.loaded_path
            arguments.extend(['--fine-report' if fine else '--refine-report',str(input_path)])
        elif self.scope.currentData():
            arguments.append('--whole-rgb')
            for key,identity in self.extra_references:
                arguments.extend(['--extra-reference',key,identity])
        self.process.start(sys.executable,arguments)
        self.run.setText('Feinjustierung abbrechen' if fine else 'Rahmenprüfung abbrechen' if refine_report else 'Suche abbrechen')
        self.refine_button.setEnabled(False)
        self.open.setEnabled(False)
        self.scope.setEnabled(False)
        self.whole_limit.setEnabled(False)
        self.references_button.setEnabled(False)
        self.timer.start(self.time_limit*1000)
        area = 'Gesamtbild' if self.run_scope=='whole_rgb' else 'gespeicherter Ausschnitt'
        if refine_report:area='gespeicherte Vorschläge · keine neue Dachsuche'
        self.status.setText(f'{"Feinjustierung" if fine else "Rahmenprüfung" if refine_report else "Suche"} läuft · Bereich: {area} · Zeitlimit: {self.time_limit//60} Minuten. '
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
                    if 1<=done<=total<=(2000 if self.run_scope=='proposal_refinement' else 1024):
                        self.last_progress = done,total
                        self.status.setText(f'{"Vorschlag" if self.run_scope=="proposal_refinement" else "Abschnitt"} {done} von {total} geprüft. '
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
        self.references_button.setEnabled(True)
        self._refinement_state()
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
        self.loaded_path = Path(path)
        self.failure = None
        self.reference_id = record['reference_id']
        self.extra_references = [p for p in self.extra_references if p!=(self.key,self.reference_id)]
        self.reference_status.setText(f'Nächste Gesamtbildsuche: {1+len(self.extra_references)} Beispielmodule')
        self.rgb_stat = stamp
        self.display_window = window
        self.whole_display = record.get('scope') is not None
        self.pixels = pixels
        self.dsm.setText(record['dsm_path'])
        self.units.setCurrentIndex(1)
        self.selection.blockSignals(True)
        self.selection.clear()
        examples = record.get('references') or [dict(polygon_px=record['reference_polygon_px'])]
        for i,example in enumerate(examples,1):
            self.selection.addItem('Beispielmodul' if len(examples)==1 else f'Beispielmodul {i}',example['polygon_px'])
        for index, p in enumerate(record['proposals'], 1):
            self.selection.addItem(f'Vorschlag {index} von {len(record["proposals"])} · '
                +(f'Ausgangs-V{p["source_proposal_index"]+1} · ' if record.get('frame_alignment') else '')
                +('Teilung unklar · ' if p.get('boundary_review_required') else '')
                +f'{"Ursprüngliche Bildähnlichkeit" if record.get("frame_alignment") else "Bildähnlichkeit"} {p["similarity"]:.2f}', p['polygon_px'])
        self.selection.setCurrentIndex(len(examples) if record['proposals'] else 0)
        self.selection.blockSignals(False)
        self.overview_button.setText(f'Alle {len(record["proposals"])} Vorschläge anzeigen'
            if record['proposals'] else 'Gesamten Ausschnitt anzeigen')
        self._overview()
        counts = record['counts']
        a, b = record['diagnostics']['reference_surface_edges_m']
        kind = 'Gesamtbild' if self.whole_display else 'gespeicherter Ausschnitt'
        self.result_status.setText(f'Angezeigtes gespeichertes Ergebnis: {kind} · '
            f'{counts["candidate_outlines"]} Vorschläge · {len(examples)} Beispielmodule')
        example_word = 'Beispielmodule' if len(examples)>1 else 'Beispielmodul'
        self.status.setText(f'Geladenes Ergebnis: {kind} · {counts["candidate_outlines"]} Vorschläge ohne {example_word}; '
            f'{counts["additional_vs_saved"]} zusätzlich zu gespeicherten Umrissen. '
            f'Aus erster Referenz und DSM geschätzt: {a:.2f} × {b:.2f} m. '
            'Keine bestätigten Maße oder vollständige Modulzahl. Versuch separat lokal gespeichert; '
            'keine automatische Übernahme in die Modulprüfung. '
            'Bildähnlichkeit ist kein Zuverlässigkeitswert.')
        if record.get('scope'):
            scope = record['scope']
            self.status.setText(self.status.text()+f" Gesamtbild: {scope['tiles_processed']} Abschnitte geprüft, "
                +f"{scope['tiles_without_support']} ohne RGB-/DSM-Stützung. Keine automatische Dachmaske oder Vollständigkeitsfreigabe.")
        if record.get('references'):
            self.status.setText(self.status.text()+f' Gemeinsames Ergebnis aus {len(examples)} Beispielmodulen. '
                'Dubletten zusammengeführt; übereinstimmende Beispiele sind keine unabhängige Qualitätsbestätigung.')
        whole = record['diagnostics'].get('whole_module_selection')
        if whole and whole['ambiguous_outlines']:
            self.status.setText(self.status.text()+f" {whole['ambiguous_outlines']} Vorschläge mit unklarer Teilung (?V): lokal prüfen.")
        if record['diagnostics'].get('frame_search_supported') is False:
            self.status.setText(self.status.text()+(' Die Rahmenzusatzsuche war nicht für alle gewählten Beispiele ausreichend gestützt.'
                if len(examples)>1 else ' Die Rahmenzusatzsuche war für dieses Beispiel nicht ausreichend gestützt.'))
        self.copy.setText('Kennzahlen kopieren (ohne Bilder und Pfade)')
        self.copy.setEnabled(True)
        self._refinement_state()
        if record.get('frame_alignment'):
            c=record['frame_alignment']
            self.status.setText(self.status.text()+f' Rahmenprüfung: {c["moved"]} Umrisse nachgeführt, '
                f'{c["rejected_internal"]} innere Teilungen verworfen, {c["duplicates"]} Überlappungen bereinigt. '
                'Ursprünglicher Bericht und Modulprüfung bleiben erhalten.')
        if record.get('frame_fine_alignment'):
            c=record['frame_fine_alignment']
            self.status.setText(self.status.text()+f' Örtliche Feinjustierung: {c["moved"]} Umrisse nachgeführt, '
                f'{c["overlap_blocked"]} Bewegungen wegen Überlappung gesperrt. Vorschlagsnummern und Anzahl bleiben erhalten.')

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
