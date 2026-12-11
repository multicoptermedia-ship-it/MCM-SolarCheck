"""Targeted local problem review, reusing existing outline and overlay editors."""
from copy import deepcopy
import json
from math import floor, ceil

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (
    QApplication, QAbstractItemView, QComboBox, QDialog, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from ..services import thermal_partial_pv as pv
from ..services.thermal_partial_exceptions import add_area, region_issues, review_issue, issue_decision, exception_counts
from ..services.thermal_partial_comparison import _local, verify_partial_comparison
from ..services.orthophoto_layer_alignment import aligned_preview_arrays
from .orthophoto_comparison import OrthophotoComparisonWidget, _pixmap_from_rgb

AREA_STATES = (('open', 'Offen'), ('done', 'Bearbeitet'), ('unresolved', 'Weiter unklar'))
MODULE_STATES = (('pending', 'Offen'), ('outline_ok', 'Umriss passt'), ('rejected', 'Verwerfen'))
ERRORS = (ValueError, TypeError, KeyError, StopIteration, OSError, RuntimeError)


class ProblemLocationView(QWidget):
    """Read-only, bounded RGB locator; selection never edits native geometry."""
    view_changed = Signal()

    def __init__(self, *, neighbor_color=(210, 210, 210), neighbor_width=1, neighbor_halo=0, max_zoom=32):
        super().__init__()
        self.max_zoom = max_zoom
        self.neighbor_color = neighbor_color
        self.neighbor_width = neighbor_width
        self.neighbor_halo = neighbor_halo
        self.neighbor_labels = ()
        self.setObjectName('partial_pv_issue_location_image')
        self.setMinimumSize(180, 140)
        self.base = None
        self.overview = False
        self._view = self._pan_origin = None
        self.setToolTip('Vergrößern/Verkleinern mit den Knöpfen oder Strg+Mausrad. '
            'Zum Verschieben im vergrößerten Bild die linke Maustaste gedrückt halten.')

    def show_location(self, pixels, window, neighbors, polygon, *, neighbor_labels=()):
        self.base = _pixmap_from_rgb(pixels)
        self.window, self.neighbors, self.polygon = window, neighbors, polygon
        self.neighbor_labels = tuple(neighbor_labels)
        self.overview = False
        self._view = self._pan_origin = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.update()
        self.view_changed.emit()

    def clear(self):
        self.base = None
        self._view = self._pan_origin = None
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.update()
        self.view_changed.emit()

    def set_overview(self, overview):
        self.overview = overview
        self._view = self._pan_origin = None
        self.update()
        self.view_changed.emit()

    def _bounded_source(self, source):
        width = max(self.base.width()/self.max_zoom, min(self.base.width(), source.width()))
        height = max(self.base.height()/self.max_zoom, min(self.base.height(), source.height()))
        return QRectF(max(0., min(self.base.width()-width, source.left())),
            max(0., min(self.base.height()-height, source.top())), width, height)

    def zoom_factor(self):
        if self.base is None:
            return 1.
        source, _ = self.image_rects()
        return max(self.base.width()/source.width(), self.base.height()/source.height())

    def zoom_by(self, factor, anchor=None):
        if self.base is None:
            return
        source, target = self.image_rects()
        center = source.center()
        rx = ry = .5
        if anchor is not None and target.contains(anchor):
            rx, ry = (anchor.x()-target.left())/target.width(), (anchor.y()-target.top())/target.height()
            center = QPointF(source.left()+rx*source.width(), source.top()+ry*source.height())
        elif self.zoom_factor() <= 1.000001 and self.polygon and factor > 1:
            col, row, width, height = self.window
            x = sum(p[0] for p in self.polygon)/len(self.polygon)
            y = sum(p[1] for p in self.polygon)/len(self.polygon)
            center = QPointF((x-col+.5)*self.base.width()/width, (y-row+.5)*self.base.height()/height)
        if factor > 1:
            factor = min(factor, self.max_zoom/self.zoom_factor())
        width, height = source.width()/factor, source.height()/factor
        self._view = self._bounded_source(QRectF(center.x()-rx*width, center.y()-ry*height, width, height))
        self.update()
        self.view_changed.emit()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.base is not None and self.zoom_factor() > 1.000001:
            self._pan_origin = event.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._pan_origin is not None:
            source, target = self.image_rects()
            delta = event.position()-self._pan_origin
            self._pan_origin = event.position()
            self._view = self._bounded_source(source.translated(
                -delta.x()*source.width()/target.width(), -delta.y()*source.height()/target.height()))
            self.update()
            self.view_changed.emit()
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._pan_origin is not None:
            self._pan_origin = None
            self.setCursor(Qt.CursorShape.OpenHandCursor)
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def wheelEvent(self, event):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier and event.angleDelta().y():
            self.zoom_by(1.5 if event.angleDelta().y() > 0 else 1/1.5, event.position())
            event.accept()
        else:
            super().wheelEvent(event)

    def image_rects(self):
        col, row, width, height = self.window
        left, top, right, bottom = col, row, col+width, row+height
        if self.polygon and not self.overview:
            xs, ys = zip(*self.polygon)
            margin = max(24, max(max(xs)-min(xs), max(ys)-min(ys))*.65)
            left, top = max(col, min(xs)-margin), max(row, min(ys)-margin)
            right, bottom = min(col+width, max(xs)+margin+1), min(row+height, max(ys)+margin+1)
        sx, sy = self.base.width()/width, self.base.height()/height
        source = QRectF((left-col)*sx, (top-row)*sy, (right-left)*sx, (bottom-top)*sy)
        source = self._bounded_source(self._view if self._view is not None else source)
        factor = min(self.width()/source.width(), self.height()/source.height())
        w, h = source.width()*factor, source.height()*factor
        return source, QRectF((self.width()-w)/2, (self.height()-h)/2, w, h)

    def display_point(self, point):
        source, target = self.image_rects()
        col, row, width, height = self.window
        x = (point[0]-col+.5)*self.base.width()/width
        y = (point[1]-row+.5)*self.base.height()/height
        return QPointF(target.left()+(x-source.left())*target.width()/source.width(),
            target.top()+(y-source.top())*target.height()/source.height())

    def paint_image(self, painter, source, target):
        painter.drawPixmap(target, self.base, source)

    def paintEvent(self, event):
        painter = QPainter(self)
        try:
            painter.fillRect(self.rect(), QColor(30, 30, 30))
            if self.base is None:
                painter.setPen(QColor('white'))
                painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, 'Problemstelle in der Liste auswählen')
                return
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            source, target = self.image_rects()
            painter.setClipRect(target)
            if self.paint_image(painter, source, target) is False:
                return
            for index, polygon in enumerate(self.neighbors):
                outline = QPolygonF([self.display_point(p) for p in polygon])
                if self.neighbor_halo:
                    painter.setPen(QPen(QColor('black'), self.neighbor_halo))
                    painter.drawPolygon(outline)
                painter.setPen(QPen(QColor(*self.neighbor_color), self.neighbor_width))
                painter.drawPolygon(outline)
                if index < len(self.neighbor_labels):
                    label = self.neighbor_labels[index]
                    metrics = painter.fontMetrics()
                    box = outline.boundingRect()
                    caption = QRectF(0, 0, metrics.horizontalAdvance(label)+8, metrics.height()+4)
                    # Small modules keep visible outlines; zoom reveals labels.
                    if box.width() >= caption.width() and box.height() >= caption.height():
                        caption.moveCenter(box.center())
                        painter.fillRect(caption, QColor(0, 0, 0, 210))
                        painter.setPen(QColor(*self.neighbor_color))
                        painter.drawText(caption, Qt.AlignmentFlag.AlignCenter, label)
            if self.polygon:
                outline = QPolygonF([self.display_point(p) for p in self.polygon])
                painter.setPen(QPen(QColor('black'), 7))
                painter.drawPolygon(outline)
                painter.setPen(QPen(QColor(255, 140, 0), 4))
                painter.drawPolygon(outline)
        finally:
            painter.end()


class PartialPVExceptionsDialog(QDialog):
    reviews_saved = Signal(object, object)

    def __init__(self, comparison, regions, last_region, parent=None):
        super().__init__(parent)
        self._editor_dialog = self._detail_dialog = None
        from .thermal_partial_pv import _resizable_dialog
        self._pair = verify_partial_comparison(comparison)
        self.comparison = comparison
        self._location_cache = None
        self._source_stamps = self._location_stamps()
        self.regions = {key: pv.parse_region(comparison, value)[1] for key, value in deepcopy(regions).items()}
        if not self.regions or last_region not in self.regions:
            raise ValueError('Gespeicherten lokalen Modulausschnitt wählen.')
        self.last_region = last_region
        self._expected_sha = pv.module_review_fingerprint(comparison)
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
        self.panes = QSplitter(Qt.Orientation.Horizontal)
        self.panes.setChildrenCollapsible(False)
        self.panes.addWidget(self.table)
        location_panel = QWidget()
        location_layout = QVBoxLayout(location_panel)
        location_layout.setContentsMargins(0, 0, 0, 0)
        self.location_title = QLabel()
        self.location_title.setObjectName('partial_pv_issue_location_title')
        self.location_title.setWordWrap(True)
        self.location_title.setTextFormat(Qt.TextFormat.PlainText)
        location_layout.addWidget(self.location_title)
        self.location = ProblemLocationView()
        location_layout.addWidget(self.location, 1)
        location_controls = QHBoxLayout()
        self.locate = self._button(location_controls, 'Vergrößern (+)', 'locate', lambda: self.location.zoom_by(1.5))
        self.zoom_out = self._button(location_controls, 'Verkleinern (−)', 'zoom_out', lambda: self.location.zoom_by(1/1.5))
        self.overview_button = self._button(location_controls, 'Ausschnittübersicht', 'overview', lambda: self.location.set_overview(True))
        location_layout.addLayout(location_controls)
        self.location_hint = QLabel()
        self.location_hint.setObjectName('partial_pv_issue_location_hint')
        self.location_hint.setWordWrap(True)
        location_layout.addWidget(self.location_hint)
        self.location.view_changed.connect(self._location_controls)
        self.panes.addWidget(location_panel)
        self.panes.setStretchFactor(0, 2)
        self.panes.setStretchFactor(1, 3)
        self.panes.setSizes([420, 650])
        layout.addWidget(self.panes, 1)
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
        self.resize(min(1300, available.width()-40), min(850, available.height()-40))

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
            self.table.setColumnWidth(2, 190)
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
        self._show_location(issue)

    def _location_stamps(self):
        # Display-only fast check. Editing and saving retain the full SHA checks.
        return tuple((stat.st_size, stat.st_mtime_ns, stat.st_ino)
            for path in (self.comparison.rgb_path, self.comparison.thermal_path)
            for stat in (_local(path).stat(),))

    def _location_controls(self):
        ready = self.location.base is not None
        zoom = self.location.zoom_factor()
        self.locate.setEnabled(ready and zoom < 31.999999)
        self.zoom_out.setEnabled(ready and zoom > 1.000001)
        self.overview_button.setEnabled(ready and zoom > 1.000001)
        if self.location._pan_origin is None:
            self.location.setCursor(Qt.CursorShape.OpenHandCursor if ready and zoom > 1.000001
                else Qt.CursorShape.ArrowCursor)
        hint = ('Zum Verschieben im Bild ziehen; Strg+Mausrad: Zoom.' if zoom > 1.000001
            else 'Gesamter Ausschnitt sichtbar; mit + vergrößern.')
        self.location_hint.setText(f'Zoom {zoom*100:.0f} % · {hint}' if ready else 'Keine Bildansicht verfügbar.')

    def _show_location(self, issue):
        if issue is None:
            self.location.clear()
            self.location_title.setText('Keine Problemstelle ausgewählt.')
            return
        try:
            if self._location_stamps() != self._source_stamps:
                raise ValueError('Quelldateien geändert; Vergleich erneut öffnen.')
            if self._location_cache is None or self._location_cache[0] != issue.region_key:
                import rasterio
                from rasterio.windows import Window
                from .orthophoto_pv_review import _rgb_pixels
                window = self.regions[issue.region_key]['window']
                scale = min(1., 1024/max(window[2:]))
                shape = tuple(max(1, round(size*scale)) for size in (window[3], window[2]))
                with rasterio.open(self._pair.rgb_path) as raster:
                    pixels = _rgb_pixels(raster, self._pair.rgb_bands, window=Window(*window), out_shape=shape)
                if self._location_stamps() != self._source_stamps:
                    raise ValueError('Quelldateien beim Lesen geändert; Vergleich erneut öffnen.')
                self._location_cache = issue.region_key, pixels, window
            _, pixels, window = self._location_cache
            region = self.regions[issue.region_key]
            neighbors = [e['proposal']['rgb_polygon_px'] for e in pv.active_entries(region)
                if e['status'] != 'rejected']
            self.location.show_location(pixels, window, neighbors, issue.polygon)
            target = issue.target.split(':')[-1] if issue.target else 'Gesamter Ausschnitt'
            number = list(self.regions).index(issue.region_key)+1
            selected = 'Orange: ausgewählte Problemstelle. ' if issue.polygon else ''
            self.location_title.setText(f'Ausschnitt {number} · {target} · {selected}'
                'Grau: übrige Entwürfe. RGB zur Orientierung; keine Qualitätsfreigabe.')
        except ERRORS as error:
            self._location_cache = None
            self.location.clear()
            self.location_title.setText(f'Bild nicht angezeigt: {error}')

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
