"""Targeted local problem review, reusing existing outline and overlay editors."""
from copy import deepcopy
import json
from math import floor, ceil

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QApplication, QAbstractItemView, QComboBox, QDialog, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout,
)

from ..services import thermal_partial_pv as pv
from ..services.thermal_partial_exceptions import add_area, region_issues, review_issue, issue_decision, exception_counts
from ..services.thermal_partial_comparison import verify_partial_comparison
from ..services.orthophoto_layer_alignment import aligned_preview_arrays
from .orthophoto_comparison import OrthophotoComparisonWidget

AREA_STATES = (('open', 'Offen'), ('done', 'Bearbeitet'), ('unresolved', 'Weiter unklar'))
MODULE_STATES = (('pending', 'Offen'), ('outline_ok', 'Umriss passt'), ('rejected', 'Verwerfen'))
ERRORS = (ValueError, TypeError, KeyError, StopIteration, OSError, RuntimeError)


class PartialPVExceptionsDialog(QDialog):
    reviews_saved = Signal(object, object)

    def __init__(self, comparison, regions, last_region, parent=None):
        super().__init__(parent)
        from .thermal_partial_pv import _resizable_dialog
        verify_partial_comparison(comparison)
        self.comparison = comparison
        self.regions = {key: pv.parse_region(comparison, value)[1] for key, value in deepcopy(regions).items()}
        if not self.regions or last_region not in self.regions:
            raise ValueError('Gespeicherten lokalen Modulausschnitt wählen.')
        self.last_region = last_region
        self._expected_sha = pv.module_review_fingerprint(comparison)
        self._editor_dialog = self._detail_dialog = None
        self._loading = False
        self._rows = []
        self.setObjectName('partial_pv_exceptions_dialog')
        self.setWindowTitle('Problemstellen gezielt prüfen – unvollständige Thermal-Teilvorschau')
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        _resizable_dialog(self)
        layout = QVBoxLayout(self)
        notice = QLabel(comparison.label + ' · Lokale Prüfhinweise, keine bestätigten physischen Modul-IDs, '
            'vollständige Abdeckung, geometrische Genauigkeit oder Celsiuswerte. '
            'Eine leere Liste bestätigt keine vollständige Erkennung. Modellwerte und Geometrie sind nur Hinweise.')
        notice.setWordWrap(True)
        notice.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(notice)
        filters = QHBoxLayout()
        self.region_filter = QComboBox()
        self.region_filter.setObjectName('partial_pv_issue_region')
        self.region_filter.addItem('Alle gespeicherten Ausschnitte', None)
        for index, key in enumerate(self.regions, 1):
            self.region_filter.addItem(f'Ausschnitt {index}', key)
        filters.addWidget(self.region_filter, 1)
        self.scope = QComboBox()
        self.scope.setObjectName('partial_pv_issue_scope')
        self.scope.addItems(('Offene und weiterhin unklare Problemstellen', 'Alle Problemstellen einschließlich bearbeiteter Bereiche'))
        filters.addWidget(self.scope, 2)
        layout.addLayout(filters)
        self.summary = QLabel()
        self.summary.setObjectName('partial_pv_issue_summary')
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.table = QTableWidget(0, 4)
        self.table.setObjectName('partial_pv_issue_table')
        self.table.setHorizontalHeaderLabels(('Ausschnitt', 'Ziel', 'Prüfgrund', 'Lokaler Stand'))
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table, 1)
        self.reason = QLabel()
        self.reason.setWordWrap(True)
        self.reason.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.reason)
        actions = QHBoxLayout()
        self.compare = self._button(actions, 'RGB / Thermal anzeigen', 'compare', self._compare)
        self.correct = self._button(actions, 'Umriss korrigieren', 'correct', lambda: self._edit(True))
        self.add = self._button(actions, 'Modul ergänzen', 'add', lambda: self._edit(False))
        self.remove = self._button(actions, 'Umriss löschen', 'delete', self._delete)
        layout.addLayout(actions)
        more = QHBoxLayout()
        self.mark = self._button(more, 'Unklaren Bereich markieren', 'mark', self._mark)
        self._button(more, 'Nächste Problemstelle', 'next', lambda: self._refresh(advance=True))
        self._button(more, 'Liste aktualisieren', 'refresh', self._refresh)
        layout.addLayout(more)
        decision = QHBoxLayout()
        self.verdict = QComboBox()
        self.verdict.setObjectName('partial_pv_issue_verdict')
        decision.addWidget(self.verdict)
        self.note = QLineEdit()
        self.note.setObjectName('partial_pv_issue_note')
        self.note.setMaxLength(1000)
        self.note.setPlaceholderText('Lokale Notiz zur Problemstelle (maximal 1000 Zeichen)')
        decision.addWidget(self.note, 1)
        layout.addLayout(decision)
        self.status = QLabel('Änderungen erst mit „Problemstellen und Modulprüfung lokal speichern“ sichern.')
        self.status.setObjectName('partial_pv_issue_status')
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        counts = QPushButton('Gespeicherte Problemstellen-Kennzahlen kopieren (ohne Bilder und Pfade)')
        counts.setObjectName('partial_pv_issue_counts')
        counts.clicked.connect(self._copy_counts)
        layout.addWidget(counts)
        bottom = QHBoxLayout()
        self._button(bottom, 'Problemstellen und Modulprüfung lokal speichern', 'save', self._save)
        self._button(bottom, 'Schließen ohne weiteres Speichern', 'close', self.reject)
        layout.addLayout(bottom)
        self.table.currentCellChanged.connect(self._selected)
        self.verdict.currentIndexChanged.connect(self._stage)
        self.note.textChanged.connect(self._stage)
        self.scope.currentIndexChanged.connect(self._refresh)
        self.region_filter.currentIndexChanged.connect(self._refresh)
        self._refresh()
        available = self.screen().availableGeometry()
        self.resize(min(1150, available.width()-40), min(800, available.height()-40))

    def _button(self, layout, text, name, action):
        button = QPushButton(text)
        button.setObjectName('partial_pv_issue_' + name)
        button.clicked.connect(action)
        layout.addWidget(button)
        return button

    def _issue(self):
        row = self.table.currentRow()
        return self._rows[row] if 0 <= row < len(self._rows) else None

    def _region(self):
        issue = self._issue()
        return issue.region_key if issue else self.region_filter.currentData() or self.last_region

    def _refresh(self, *_args, advance=False):
        old, old_row = self._issue(), self.table.currentRow()
        try:
            rows = [issue for key, region in self.regions.items() for issue in region_issues(key, region)]
            pending = sum(e['status'] == 'pending' for r in self.regions.values() for e in pv.active_entries(r))
            shown = [r for r in rows if (self.scope.currentIndex() == 1 or r.state != 'done')
                and (self.region_filter.currentData() is None or r.region_key == self.region_filter.currentData())]
            self.table.blockSignals(True)
            self.table.setRowCount(len(shown))
            self._rows = shown
            for index, issue in enumerate(shown):
                label = issue.target.split(':')[-1] if issue.target else 'Gesamter Ausschnitt'
                for column, text in enumerate((f'A{list(self.regions).index(issue.region_key)+1}', label,
                        ' · '.join(issue.reasons), dict(AREA_STATES)[issue.state])):
                    item = QTableWidgetItem(text)
                    item.setToolTip(text)
                    self.table.setItem(index, column, item)
            self.table.blockSignals(False)
            for column in (0, 1, 3):
                self.table.resizeColumnToContents(column)
            self.table.setColumnWidth(2, 400)
            self.summary.setText(f'{len(shown)} angezeigte Problemstellen · Offene Modul-Entwürfe insgesamt: {pending}. '
                'Nicht alle offenen Entwürfe sind auffällig; außerhalb der Liste bleibt ihre Prüfung offen. '
                '„Bearbeitet“ ist nur eine lokale Bereichsbeurteilung, keine Abdeckungsfreigabe.')
            position = next((i for i, r in enumerate(shown) if old and r.key == old.key), max(0, old_row))
            if advance and old and any(r.key == old.key for r in shown):
                position += 1
            if shown:
                self.table.selectRow(min(position, len(shown)-1))
            self._selected()
        except ERRORS as error:
            self.status.setText(f'Problemstellen nicht neu bewertet: {error}')

    def _selected(self, *_args):
        issue = self._issue()
        self._loading = True
        self.verdict.clear()
        for value, title in MODULE_STATES if issue and issue.kind == 'module' else AREA_STATES:
            self.verdict.addItem(title, value)
        status, note = 'open', ''
        if issue:
            status, note = issue_decision(self.regions[issue.region_key], issue)
            self.last_region = issue.region_key
        self.verdict.setCurrentIndex(max(0, self.verdict.findData(status)))
        self.note.setText(note)
        self._loading = False
        self.verdict.setEnabled(issue is not None)
        self.note.setEnabled(issue is not None)
        self.correct.setEnabled(bool(issue and issue.kind == 'module'))
        self.remove.setEnabled(bool(issue and issue.kind == 'module'))
        self.compare.setEnabled(issue is not None)
        self.reason.setText(' · '.join(issue.reasons) if issue else
            'Keine Problemstellen in dieser Ansicht. Das bestätigt keine vollständige Erkennung. '
            'Bei Bedarf Ausschnitt wählen und einen unklaren Bereich markieren.')

    def _stage(self, *_args):
        if self._loading:
            return
        issue = self._issue()
        if issue:
            try:
                self.regions[issue.region_key] = review_issue(self.regions[issue.region_key], issue,
                    self.verdict.currentData(), self.note.text())
                self.table.item(self.table.currentRow(), 3).setText(self.verdict.currentText())
                self.status.setText('Beurteilung geändert; bitte Problemstellen und Modulprüfung lokal speichern.')
            except ERRORS as error:
                self.status.setText(f'Beurteilung nicht übernommen: {error}')

    def _edit(self, correct):
        issue, key = self._issue(), self._region()
        if correct and (issue is None or issue.kind != 'module'):
            return
        self._open_editor(key, module_id=issue.target if correct else None)

    def _mark(self):
        self._open_editor(self._region(), area=True)

    def _delete(self):
        issue = self._issue()
        if issue and issue.kind == 'module':
            try:
                self.regions[issue.region_key] = pv.set_module_deleted(self.comparison,
                    self.regions[issue.region_key], issue.target)
                self._refresh()
                self.status.setText('Umriss aus der Ansicht entfernt; ID bleibt reserviert. Bitte lokal speichern.')
            except ERRORS as error:
                self.status.setText(f'Umriss nicht gelöscht: {error}')

    def _open_editor(self, key, *, module_id=None, area=False):
        try:
            if self._editor_dialog:
                self._editor_dialog.raise_()
                return
            from .thermal_partial_pv import ManualModuleOutlineDialog
            editor = ManualModuleOutlineDialog(self.comparison, deepcopy(self.regions[key]),
                module_id, self, review_area=area)
            if area:
                editor.area_selected.connect(lambda polygon: self._area_added(key, polygon))
            else:
                editor.outline_changed.connect(lambda region, _identity: self._outline_changed(key, region))
            editor.finished.connect(self._editor_closed)
            self._editor_dialog = editor
            editor.show()
        except ERRORS as error:
            self.status.setText(f'Editor nicht geöffnet: {error}')

    def _editor_closed(self):
        self._editor_dialog = None

    def _area_added(self, key, polygon):
        try:
            self.regions[key] = add_area(self.regions[key], polygon)
            self._refresh()
            self.status.setText('Unklarer Bereich übernommen, keine Modulgrenze oder Lernmaske. Bitte lokal speichern.')
        except ERRORS as error:
            self.status.setText(f'Bereich nicht übernommen: {error}')

    def _outline_changed(self, key, region):
        self.regions[key] = pv.parse_region(self.comparison, region)[1]
        self._refresh()
        self.status.setText('Umriss geändert, lokale Beurteilung bleibt offen. Bitte prüfen und lokal speichern.')

    def _compare(self):
        issue = self._issue()
        if issue is None:
            return
        try:
            pair = verify_partial_comparison(self.comparison)
            col, row, width, height = self.regions[issue.region_key]['window']
            window = col, row, width, height
            if issue.polygon:
                xs, ys = zip(*issue.polygon)
                left, top = max(col, floor(min(xs))-8), max(row, floor(min(ys))-8)
                right, bottom = min(col+width, ceil(max(xs))+9), min(row+height, ceil(max(ys))+9)
                window = left, top, right-left, bottom-top
            rgb, thermal = aligned_preview_arrays(pair, rgb_window=window, max_dimension=1024)
            verify_partial_comparison(self.comparison)
            from .thermal_partial_pv import _resizable_dialog
            if self._detail_dialog:
                self._detail_dialog.close()
            dialog = QDialog(self)
            dialog.setWindowTitle('Problemstelle: RGB / Thermal-Sichtvergleich')
            dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            _resizable_dialog(dialog)
            layout = QVBoxLayout(dialog)
            title = QLabel('Umschließender Ausschnitt der ausgewählten Problemstelle; keine Temperaturwerte.')
            title.setWordWrap(True)
            layout.addWidget(title)
            layout.addWidget(OrthophotoComparisonWidget(rgb, thermal, incomplete_label=self.comparison.label), 1)
            close = QPushButton('Schließen')
            close.clicked.connect(dialog.close)
            layout.addWidget(close)
            dialog.finished.connect(self._detail_closed)
            self._detail_dialog = dialog
            dialog.resize(850, 680)
            dialog.show()
        except ERRORS as error:
            self.status.setText(f'Sichtvergleich nicht geöffnet: {error}')

    def _detail_closed(self):
        self._detail_dialog = None

    def _save(self):
        try:
            record = pv.save_module_review(self.comparison, self.regions, self._region(), expected_sha256=self._expected_sha)
            self._expected_sha = pv.module_review_fingerprint(self.comparison)
            self.regions = deepcopy(record['regions'])
            self.reviews_saved.emit(deepcopy(self.regions), record['last_region'])
            self._refresh()
            self.status.setText('Problemstellen und Modulprüfung lokal gespeichert. Keine Fach-, Geometrie- oder Celsiusfreigabe.')
        except ERRORS as error:
            self.status.setText(f'Nicht gespeichert: {error}')

    def _copy_counts(self):
        try:
            saved, _ = pv.load_module_review(self.comparison)
            if saved != self.regions:
                raise ValueError('Zuerst Problemstellen und Modulprüfung lokal speichern.')
            QApplication.clipboard().setText(json.dumps(exception_counts(saved), indent=2, ensure_ascii=False))
            self.status.setText('Gespeicherte Kennzahlen ohne Bilder, Pfade, IDs oder Notizen kopiert.')
        except ERRORS as error:
            self.status.setText(f'Kennzahlen nicht kopiert: {error}')

    def closeEvent(self, event):
        self._close_children()
        super().closeEvent(event)

    def _close_children(self):
        for dialog in (self._editor_dialog, self._detail_dialog):
            if dialog:
                dialog.close()

    def done(self, result):
        self._close_children()
        super().done(result)
