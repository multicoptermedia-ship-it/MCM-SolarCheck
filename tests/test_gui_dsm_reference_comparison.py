"""Synthetic local DSM UI: selection, native location, worker and reopening."""
import json
import os
import time
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PySide6.QtWidgets import QApplication, QLabel
from PySide6.QtCore import Qt, QCoreApplication, QEvent, QProcess
from PySide6.QtTest import QTest
from mcm_solarcheck.gui.dsm_reference_comparison import DSMReferenceDialog
from mcm_solarcheck.gui.thermal_partial_pv import PartialThermalPVReviewDialog
from mcm_solarcheck.services import dsm_reference_comparison as service
from mcm_solarcheck.services import thermal_partial_pv as pv
from test_dsm_reference_comparison import saved_reference, run
from test_thermal_partial_pv import module_scene
from test_thermal_partial_comparison import scene
from test_opensfm_sparse_bridge import sparse_source


@pytest.fixture(scope='module')
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def dispose_test_windows(qapp):
    yield
    # Complete native deletion while QApplication still exists, including its
    # child dialogs and connected callbacks; exercise normal Qt finalization.
    for window in qapp.topLevelWidgets():
        if isinstance(window, (DSMReferenceDialog, PartialThermalPVReviewDialog)):
            window.close()
            window.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qapp.processEvents()


def test_saved_parent_selection_opens_explicit_dsm_dialog_and_retains_existing_review(saved_reference, qapp):
    _, value, _, key, identity = saved_reference
    before = (value.folder/pv.STATE).read_bytes()
    parent = PartialThermalPVReviewDialog(value)
    parent.show()
    parent.table.selectRow(0)
    assert parent.dsm_reference.isEnabled()
    parent.dsm_reference.click()
    child = parent._dsm_dialog
    assert child is not None and child.isVisible()
    assert child.reference_id == identity and child.view.base is not None
    assert child.units.currentData() is None
    child._run()
    assert child.process is None and 'Höheneinheit' in child.status.text()
    parent.close()
    qapp.processEvents()
    assert (value.folder/pv.STATE).read_bytes() == before


def test_reopen_is_read_only_and_proposal_selection_and_zoom_change_the_view(saved_reference, qapp, monkeypatch):
    _, value, dsm, key, identity = saved_reference
    output, record = run(saved_reference)
    dialog = DSMReferenceDialog(value, key, identity)
    dialog.show()
    monkeypatch.setattr(service, 'detect_from_reference', lambda *a, **k: pytest.fail('Reopen must not search'))
    dialog._load(output)
    assert dialog.selection.count() == 12
    assert value.label in ' '.join(x.text() for x in dialog.findChildren(QLabel))
    seed = dialog.view.polygon
    dialog.selection.setCurrentIndex(1)
    assert dialog.view.polygon != seed
    first, _ = dialog.view.image_rects()
    dialog.view.zoom_by(1.5)
    zoomed, _ = dialog.view.image_rects()
    assert zoomed.width() < first.width()
    dialog.view.set_overview(True)
    overview, _ = dialog.view.image_rects()
    assert overview.width() > zoomed.width()
    dialog.copy.click()
    text = qapp.clipboard().text()
    assert str(dsm) not in text and identity not in text
    assert json.loads(text)['counts']['candidate_outlines'] == 11
    dialog.close()


def test_unsaved_reference_status_cannot_start_a_dsm_experiment(saved_reference, qapp):
    _, value, _, key, identity = saved_reference
    parent = PartialThermalPVReviewDialog(value)
    parent.show()
    parent.table.cellWidget(0, 2).setCurrentIndex(0)
    parent.dsm_reference.click()
    assert parent._dsm_dialog is None
    assert 'speichern' in parent._status.text()
    parent.close()


def test_real_gui_worker_finishes_and_completed_result_reopens_without_a_new_process(saved_reference, qapp, monkeypatch):
    _, value, dsm, key, identity = saved_reference
    before = (value.folder/pv.STATE).read_bytes()
    dialog = DSMReferenceDialog(value, key, identity)
    dialog.show()
    dialog.dsm.setText(str(dsm))
    dialog.units.setCurrentIndex(1)
    dialog.run.click()
    assert dialog.process is not None
    deadline = time.monotonic()+30
    while dialog.process is not None and time.monotonic() < deadline:
        QTest.qWait(20)
        qapp.processEvents()
    assert dialog.process is None and dialog.report is not None, dialog.status.text()
    assert dialog.report['counts']['candidate_outlines'] == 11
    assert dialog.view.overview is True
    path = next(value.folder.glob('dsm-reference-*.LOCAL.json'))
    dialog.close()
    qapp.processEvents()
    reopened = DSMReferenceDialog(value, key, identity)
    monkeypatch.setattr(service, 'detect_from_reference', lambda *a, **k: pytest.fail('No inference on reopen'))
    reopened._load(path)
    assert reopened.process is None and reopened.report['counts']['candidate_outlines'] == 11
    assert (value.folder/pv.STATE).read_bytes() == before
    reopened.close()


def test_escape_stops_the_real_owned_worker_and_preserves_a_previous_report(saved_reference, qapp):
    _, value, dsm, key, identity = saved_reference
    output, _ = run(saved_reference)
    before = output.read_bytes()
    review_before = (value.folder/pv.STATE).read_bytes()
    dialog = DSMReferenceDialog(value, key, identity)
    dialog.show()
    dialog._load(output)
    dialog.run.click()
    worker = dialog.process
    assert worker is not None and worker.waitForStarted(1000)
    QTest.keyClick(dialog, Qt.Key.Key_Escape)
    assert dialog.process is None or dialog.process.state() == QProcess.ProcessState.NotRunning
    assert not dialog.isVisible() and output.read_bytes() == before
    assert (value.folder/pv.STATE).read_bytes() == review_before


def test_real_worker_failure_has_specific_reason_and_copyable_redacted_diagnosis(saved_reference, qapp):
    import rasterio
    _, value, dsm, key, identity = saved_reference
    before = (value.folder/pv.STATE).read_bytes()
    with rasterio.open(dsm, 'r+') as dst:
        dst.set_band_unit(1, 'ft')
    dialog = DSMReferenceDialog(value, key, identity)
    dialog.show()
    dialog.dsm.setText(str(dsm))
    dialog.units.setCurrentIndex(1)
    dialog.run.click()
    deadline = time.monotonic()+30
    while dialog.process is not None and time.monotonic() < deadline:
        QTest.qWait(20)
        qapp.processEvents()
    assert dialog.process is None and dialog.report is None
    assert 'DSM_FORMAT_CRS_UNIT' in dialog.status.text()
    assert dialog.copy.isEnabled()
    dialog.copy.click()
    text = qapp.clipboard().text()
    assert json.loads(text)['error_code'] == 'DSM_FORMAT_CRS_UNIT'
    assert str(dsm) not in text and identity not in text
    assert (value.folder/pv.STATE).read_bytes() == before
    previous_failure = dialog.failure.copy()
    dialog.run.click()
    assert dialog.failure == previous_failure
    dialog.copy.click()
    assert json.loads(qapp.clipboard().text()) == previous_failure
    dialog.close()


from test_dsm_reference_comparison import shape_reference


def test_real_worker_with_different_cell_patterns_shows_and_copies_shape_results(shape_reference, qapp):
    _, value, dsm, key, identity = shape_reference
    before = (value.folder/pv.STATE).read_bytes()
    dialog = DSMReferenceDialog(value,key,identity)
    dialog.show()
    dialog.dsm.setText(str(dsm)); dialog.units.setCurrentIndex(1)
    dialog.run.click()
    deadline = time.monotonic()+30
    while dialog.process is not None and time.monotonic()<deadline:
        QTest.qWait(20); qapp.processEvents()
    assert dialog.process is None and dialog.report is not None,dialog.status.text()
    assert dialog.selection.count() == 12
    dialog.copy.click()
    counts = json.loads(qapp.clipboard().text())
    assert counts['counts']['candidate_outlines'] == 11
    assert counts['search_counts']['frame_peaks']>0
    assert str(dsm) not in qapp.clipboard().text()
    assert (value.folder/pv.STATE).read_bytes() == before
    dialog.close()
