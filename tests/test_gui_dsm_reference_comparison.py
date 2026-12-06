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
    dialog.selection.setCurrentIndex(2)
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


@pytest.mark.parametrize('stop',['button','timeout'])
@pytest.mark.parametrize('limit',[900,1800,3600,7200])
def test_stopped_search_copies_current_run_diagnosis_instead_of_the_previous_count(saved_reference,qapp,stop,limit):
    _,value,_,key,identity=saved_reference
    output,record=run(saved_reference)
    before=output.read_bytes(),(value.folder/pv.STATE).read_bytes()
    dialog=DSMReferenceDialog(value,key,identity);dialog.show();dialog._load(output)
    dialog.scope.setCurrentIndex(1)
    assert dialog.whole_limit.currentData()==3600 and dialog.whole_limit.isEnabled()
    dialog.whole_limit.setCurrentIndex(dialog.whole_limit.findData(limit))
    dialog.run.click()
    assert dialog.process is not None and dialog.process.waitForStarted(1000)
    assert dialog.timer.interval()==limit*1000 and not dialog.whole_limit.isEnabled()
    assert not dialog.copy.isEnabled()
    if stop=='button':dialog.run.click()
    else:
        dialog.timer.stop();dialog.timer.setInterval(1);dialog.timer.start()
    deadline=time.monotonic()+10
    while dialog.process is not None and time.monotonic()<deadline:
        QTest.qWait(20);qapp.processEvents()
    assert dialog.process is None
    dialog.copy.click();shared=json.loads(qapp.clipboard().text())
    assert shared['check']=='solarcheck-dsm-run-failure-1'
    assert shared['error_code']==('USER_CANCELLED' if stop=='button' else 'SEARCH_TIMEOUT')
    assert shared['scope']=='whole_rgb' and shared['time_limit_seconds']==limit
    assert dialog.whole_limit.isEnabled()
    assert shared['previous_result_displayed'] is True and shared['result_loaded'] is False
    assert 'counts' not in shared and str(value.rgb_path) not in qapp.clipboard().text()
    assert dialog.report==record and before==(output.read_bytes(),(value.folder/pv.STATE).read_bytes())
    dialog.close()


def test_loading_a_small_report_preserves_the_explicit_next_whole_roof_scope(saved_reference,qapp):
    _,value,_,key,identity=saved_reference
    output,_=run(saved_reference)
    dialog=DSMReferenceDialog(value,key,identity);dialog.show()
    dialog.scope.setCurrentIndex(1)
    dialog.whole_limit.setCurrentIndex(dialog.whole_limit.findData(7200))
    dialog._load(output)
    assert dialog.scope.currentData() is True
    assert dialog.whole_limit.currentData()==7200 and dialog.whole_limit.isEnabled()
    assert 'gespeicherter Ausschnitt' in dialog.status.text()
    assert 'Suchbereich für die nächste Suche' in ' '.join(x.text() for x in dialog.findChildren(QLabel))
    dialog.close()


def test_small_search_keeps_five_minutes_after_selecting_a_larger_whole_limit(saved_reference,qapp):
    _,value,dsm,key,identity=saved_reference
    dialog=DSMReferenceDialog(value,key,identity);dialog.show()
    assert not dialog.whole_limit.isEnabled()
    dialog.scope.setCurrentIndex(1)
    dialog.whole_limit.setCurrentIndex(dialog.whole_limit.findData(7200))
    dialog.scope.setCurrentIndex(0)
    assert not dialog.whole_limit.isEnabled()
    dialog.dsm.setText(str(dsm));dialog.units.setCurrentIndex(1)
    dialog.run.click()
    assert dialog.process.waitForStarted(1000)
    assert dialog.timer.interval()==300000 and '5 Minuten' in dialog.status.text()
    dialog.run.click()
    deadline=time.monotonic()+10
    while dialog.process is not None and time.monotonic()<deadline:
        QTest.qWait(20);qapp.processEvents()
    dialog.copy.click();shared=json.loads(qapp.clipboard().text())
    assert shared['scope']=='saved_region' and shared['time_limit_seconds']==300
    assert not dialog.whole_limit.isEnabled()
    dialog.close()


def test_cancel_then_restart_publishes_new_whole_scope_and_clears_the_diagnosis(saved_reference,qapp):
    _,value,_,key,identity=saved_reference
    output,_=run(saved_reference);before=output.read_bytes()
    dialog=DSMReferenceDialog(value,key,identity);dialog.show();dialog._load(output)
    dialog.scope.setCurrentIndex(1);dialog.run.click()
    assert dialog.process.waitForStarted(1000)
    dialog.run.click()
    deadline=time.monotonic()+10
    while dialog.process is not None and time.monotonic()<deadline:
        QTest.qWait(20);qapp.processEvents()
    assert dialog.failure['error_code']=='USER_CANCELLED'
    old_failure=dialog.failure.copy()
    dialog.run.click()
    assert dialog.copy.isEnabled() and dialog.failure==old_failure
    deadline=time.monotonic()+30
    while dialog.process is not None and time.monotonic()<deadline:
        QTest.qWait(20);qapp.processEvents()
    assert dialog.process is None and dialog.failure is None,dialog.status.text()
    dialog.copy.click();shared=json.loads(qapp.clipboard().text())
    assert shared['check']=='solarcheck-dsm-reference-counts-1'
    assert shared['scope']['kind']=='whole_rgb' and output.read_bytes()==before
    assert 'Gesamtbild' in dialog.status.text()
    dialog.close()


def test_result_preview_load_failure_retains_the_previous_report_and_redacts_the_exception(saved_reference,qapp,monkeypatch):
    import mcm_solarcheck.gui.dsm_reference_comparison as gui
    _,value,_,key,identity=saved_reference
    output,record=run(saved_reference)
    dialog=DSMReferenceDialog(value,key,identity);dialog.show();dialog._load(output)
    before=output.read_bytes()
    def failed(*args,**kwargs):raise OSError('PRIVATE C:/customer/image.tif')
    monkeypatch.setattr(gui,'_rgb_pixels',failed)
    dialog.scope.setCurrentIndex(1);dialog.run.click()
    deadline=time.monotonic()+30
    while dialog.process is not None and time.monotonic()<deadline:
        QTest.qWait(20);qapp.processEvents()
    assert dialog.process is None and dialog.failure['error_code']=='RESULT_NOT_LOADED',dialog.status.text()
    assert dialog.report==record and output.read_bytes()==before
    dialog.copy.click();shared=qapp.clipboard().text()
    assert 'PRIVATE' not in shared and 'customer' not in shared and 'counts' not in json.loads(shared)
    assert 'PRIVATE' not in dialog.status.text()
    dialog.close()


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


@pytest.fixture
def many_reference(module_scene, tmp_path, monkeypatch):
    import test_dsm_reference_comparison as inputs
    from test_dsm_reference_modules import generated_scene
    monkeypatch.setattr(inputs, 'generated_scene', lambda: generated_scene(columns=16))
    return inputs.saved_reference.__wrapped__(module_scene,tmp_path)


def _has_color(image, point, rgb):
    ratio = image.devicePixelRatio()
    x,y = round(point.x()*ratio),round(point.y()*ratio)
    return any(image.pixelColor(x+dx,y+dy).getRgb()[:3] == rgb
               for dx in range(-3,4) for dy in range(-3,4)
               if 0 <= x+dx < image.width() and 0 <= y+dy < image.height())


def test_47_saved_proposals_are_visibly_rendered_and_selected_on_reopen(many_reference,qapp,monkeypatch):
    _, value, _, key, identity = many_reference
    output,record = run(many_reference)
    assert record['counts']['candidate_outlines'] == 47
    report_before = output.read_bytes()
    review_before = (value.folder/pv.STATE).read_bytes()
    monkeypatch.setattr(service, 'detect_from_reference',lambda *a,**k: pytest.fail('No search when opening results'))
    dialog = DSMReferenceDialog(value,key,identity)
    dialog.resize(1200,780);dialog.show();dialog._load(output);qapp.processEvents()
    assert dialog.selection.count() == 48
    assert dialog.selection.currentIndex() == 1
    assert 'Vorschlag 1 von 47' in dialog.selection.currentText()
    assert dialog.view.overview is True and len(dialog.view.neighbors) == 47
    assert 'Alle 47 Vorschläge' in dialog.overview_button.text()
    assert 'V20' in dialog.view.neighbor_labels
    image = dialog.view.grab().toImage()
    p = record['proposals'][19]['polygon_px']
    midpoint = ((p[0][0]+p[1][0])/2,(p[0][1]+p[1][1])/2)
    assert _has_color(image,dialog.view.display_point(midpoint),(0,220,255))
    p = record['proposals'][0]['polygon_px']
    midpoint = ((p[0][0]+p[1][0])/2,(p[0][1]+p[1][1])/2)
    assert _has_color(image,dialog.view.display_point(midpoint),(255,140,0))
    dialog.selection.setCurrentIndex(20);qapp.processEvents()
    assert dialog.view.polygon == record['proposals'][19]['polygon_px']
    assert not dialog.view.overview
    dialog.view.zoom_by(1.5)
    assert dialog.view.zoom_factor()>1
    dialog.overview_button.click();qapp.processEvents()
    assert dialog.view.overview and len(dialog.view.neighbors)==47
    assert output.read_bytes()==report_before and (value.folder/pv.STATE).read_bytes()==review_before
    dialog.close()


def test_zero_result_keeps_reference_and_does_not_claim_visible_proposals(module_scene,tmp_path,qapp,monkeypatch):
    import test_dsm_reference_comparison as inputs
    from test_dsm_reference_modules import generated_scene
    def only_example():
        rgb,z,valid,polygons = generated_scene()
        rgb[75:,:,:] = 110
        rgb[:75,110:,:] = 110
        return rgb,z,valid,polygons
    monkeypatch.setattr(inputs,'generated_scene',only_example)
    saved = inputs.saved_reference.__wrapped__(module_scene,tmp_path)
    _,value,_,key,identity = saved
    output,record = run(saved)
    assert record['counts']['candidate_outlines']==0
    dialog=DSMReferenceDialog(value,key,identity)
    dialog.show();dialog._load(output);qapp.processEvents()
    assert dialog.selection.count()==1 and dialog.selection.currentIndex()==0
    assert not dialog.view.neighbors and dialog.view.overview
    assert dialog.overview_button.text()=='Gesamten Ausschnitt anzeigen'
    dialog.close()


from test_dsm_reference_comparison import half_reference,ambiguous_reference


def test_true_worker_publishes_whole_modules_and_preserves_saved_manual_outlines(half_reference,qapp):
    _,value,dsm,key,identity=half_reference
    before=(value.folder/pv.STATE).read_bytes()
    dialog=DSMReferenceDialog(value,key,identity);dialog.show()
    dialog.dsm.setText(str(dsm));dialog.units.setCurrentIndex(1);dialog.run.click()
    deadline=time.monotonic()+30
    while dialog.process is not None and time.monotonic()<deadline:
        QTest.qWait(20);qapp.processEvents()
    assert dialog.report is not None,dialog.status.text()
    assert dialog.report['counts']['candidate_outlines']==11
    dialog.copy.click();shared=json.loads(qapp.clipboard().text())
    assert shared['whole_module_selection']['overlap_suppressed']>0
    assert shared['physical_module_ids_confirmed'] is False
    assert (value.folder/pv.STATE).read_bytes()==before
    dialog.close()


def test_ambiguous_internal_dividers_are_explicit_in_selection_labels_and_copied_counts(ambiguous_reference,qapp,monkeypatch):
    _,value,_,key,identity=ambiguous_reference
    output,record=run(ambiguous_reference)
    indices=record['diagnostics']['boundary_ambiguous_indices']
    assert indices
    monkeypatch.setattr(service,'detect_from_reference',lambda *a,**k:pytest.fail('No search when opening'))
    dialog=DSMReferenceDialog(value,key,identity);dialog.show();dialog._load(output)
    assert 'Teilung unklar' in dialog.selection.itemText(indices[0]+1)
    dialog.selection.setCurrentIndex(0)
    assert f'?V{indices[0]+1}' in dialog.view.neighbor_labels
    assert 'unklarer Teilung' in dialog.status.text()
    dialog.copy.click();shared=json.loads(qapp.clipboard().text())
    assert shared['whole_module_selection']['ambiguous_outlines']==len(indices)
    assert 'boundary_ambiguous_indices' not in shared
    dialog.close()


from test_dsm_reference_comparison import saved_roof


def test_cancel_after_real_progress_copies_last_tile_state_not_old_detections(saved_roof,qapp):
    _,value,_,key,identity=saved_roof
    output,_=run(saved_roof);before=output.read_bytes()
    dialog=DSMReferenceDialog(value,key,identity);dialog.show();dialog._load(output)
    dialog.scope.setCurrentIndex(1)
    original=dialog._progress
    def progress():
        original()
        if dialog.last_progress[0]==1:
            dialog._cancel()
    dialog._progress=progress;dialog.run.click()
    deadline=time.monotonic()+60
    while dialog.process is not None and time.monotonic()<deadline:
        QTest.qWait(20);qapp.processEvents()
    assert dialog.process is None and dialog.failure is not None,dialog.status.text()
    dialog.copy.click();shared=json.loads(qapp.clipboard().text())
    assert shared['error_code']=='USER_CANCELLED'
    assert shared['scope']=='whole_rgb' and shared['processed_tiles']==1 and shared['total_tiles']==5
    assert 'counts' not in shared and shared['previous_result_displayed'] is True
    assert len(list(value.folder.glob('dsm-reference-*.LOCAL.json')))==1 and output.read_bytes()==before
    dialog.close()


def test_real_whole_roof_worker_native_detail_overview_and_reopen(saved_roof,qapp,monkeypatch):
    _,value,dsm,key,identity = saved_roof
    before=(value.folder/pv.STATE).read_bytes()
    dialog=DSMReferenceDialog(value,key,identity)
    dialog.resize(1200,780);dialog.show()
    dialog.dsm.setText(str(dsm));dialog.units.setCurrentIndex(1);dialog.scope.setCurrentIndex(1)
    dialog.run.click()
    assert not dialog.scope.isEnabled()
    deadline=time.monotonic()+90
    while dialog.process is not None and time.monotonic()<deadline:
        QTest.qWait(20);qapp.processEvents()
    assert dialog.process is None and dialog.report is not None,dialog.status.text()
    assert dialog.report['counts']['candidate_outlines']==47
    assert dialog.report['scope']['tiles_processed']==5
    assert dialog.scope.isEnabled() and dialog.whole_display
    assert dialog.view.window==[0,0,2728,360] and dialog.view.base.width()==2048
    dialog.selection.setCurrentIndex(dialog.selection.count()-1);qapp.processEvents()
    assert dialog.view.window==[0,0,2728,360] and dialog.view.reader is not None
    assert max(dialog.view._tile.width(),dialog.view._tile.height())<=2048
    assert dialog.view._tile_key[0][0]>0
    dialog.overview_button.click();qapp.processEvents()
    assert dialog.view.window==[0,0,2728,360] and dialog.view.overview
    dialog.copy.click();shared=json.loads(qapp.clipboard().text())
    assert shared['scope']['tiles_processed']==5 and str(dsm) not in qapp.clipboard().text()
    output=value.folder/f"dsm-reference-{dialog.report['run_id']}.LOCAL.json"
    dialog.close()
    monkeypatch.setattr(service,'_read_inputs',lambda *a,**k:pytest.fail('Reopen must not search'))
    again=DSMReferenceDialog(value,key,identity);again.show();again._load(output);qapp.processEvents()
    assert again.report['counts']==shared['counts'] and again.view.window==[0,0,2728,360]
    assert (value.folder/pv.STATE).read_bytes()==before
    with value.rgb_path.open('ab') as stream:stream.write(b'generated-change')
    again.selection.setCurrentIndex(again.selection.count()-1);qapp.processEvents()
    assert again.view.base is None and 'verändert' in again.status.text()
    again.close()


def test_escape_kills_the_owned_whole_roof_worker_without_result(saved_roof,qapp):
    _,value,dsm,key,identity=saved_roof
    before=(value.folder/pv.STATE).read_bytes()
    dialog=DSMReferenceDialog(value,key,identity);dialog.show()
    dialog.dsm.setText(str(dsm));dialog.units.setCurrentIndex(1);dialog.scope.setCurrentIndex(1)
    dialog.run.click();target=dialog.pending
    dialog.reject();qapp.processEvents()
    assert dialog.process is None and not target.exists()
    assert (value.folder/pv.STATE).read_bytes()==before


def test_whole_roof_progress_then_failure_keeps_fixed_private_free_diagnosis(saved_roof,qapp):
    _,value,dsm,key,identity=saved_roof
    dialog=DSMReferenceDialog(value,key,identity);dialog.show()
    dialog.dsm.setText(str(dsm));dialog.units.setCurrentIndex(1);dialog.scope.setCurrentIndex(1)
    original=dialog._progress;touched=[]
    def progress():
        original()
        if b'DSM_PROGRESS 1 ' in dialog.output and not touched:
            with dsm.open('ab') as stream:stream.write(b'generated-change')
            touched.append(1)
    dialog._progress=progress
    dialog.run.click()
    deadline=time.monotonic()+90
    while dialog.process is not None and time.monotonic()<deadline:
        QTest.qWait(20);qapp.processEvents()
    assert touched and dialog.process is None and dialog.report is None,dialog.status.text()
    dialog.copy.click();shared=qapp.clipboard().text()
    assert json.loads(shared)['error_code']=='SOURCE_CHANGED'
    assert str(dsm) not in shared and not list(value.folder.glob('dsm-reference-*.LOCAL.json'))
    dialog.close()


def test_extra_reference_picker_previews_only_saved_whole_examples_and_cancel_preserves_selection(saved_reference,qapp,monkeypatch):
    from mcm_solarcheck.gui.dsm_reference_comparison import ReferencePicker
    from test_dsm_reference_comparison import add_examples
    from PySide6.QtWidgets import QDialog,QDialogButtonBox
    extras=add_examples(saved_reference)
    _,value,_,key,identity=saved_reference
    before=(value.folder/pv.STATE).read_bytes()
    dialog=DSMReferenceDialog(value,key,identity);dialog.show()
    picker=ReferencePicker(value,(key,identity),extras[:1],dialog);picker.show()
    assert picker.items.count()==3 and picker.selected()==extras[:1]
    assert picker.view.base is not None
    picker.items.setCurrentRow(2);qapp.processEvents()
    assert picker.items.currentItem().data(Qt.ItemDataRole.UserRole)==extras[2]
    picker.reject();picker.deleteLater()
    monkeypatch.setattr(ReferencePicker,'exec',lambda self:QDialog.DialogCode.Rejected)
    dialog.references_button.click()
    assert dialog.extra_references==[] and before==(value.folder/pv.STATE).read_bytes()
    monkeypatch.setattr(ReferencePicker,'exec',lambda self:QDialog.DialogCode.Accepted)
    monkeypatch.setattr(ReferencePicker,'selected',lambda self:extras[:1])
    dialog.references_button.click()
    assert dialog.extra_references==extras[:1] and '2 Beispielmodule' in dialog.reference_status.text()
    dialog.close()


def test_real_multi_example_gui_worker_finishes_and_reopens_without_new_inference(saved_reference,qapp,monkeypatch):
    from test_dsm_reference_comparison import add_examples
    extras=add_examples(saved_reference,(1,))
    _,value,dsm,key,identity=saved_reference
    dialog=DSMReferenceDialog(value,key,identity);dialog.show()
    dialog.dsm.setText(str(dsm));dialog.units.setCurrentIndex(1);dialog.scope.setCurrentIndex(1)
    dialog.extra_references=extras
    dialog.run.click()
    assert not dialog.references_button.isEnabled()
    deadline=time.monotonic()+40
    while dialog.process is not None and time.monotonic()<deadline:
        QTest.qWait(20);qapp.processEvents()
    assert dialog.report is not None and dialog.process is None,dialog.status.text()
    assert len(dialog.report['references'])==2 and dialog.report['counts']['candidate_outlines']==10
    assert dialog.selection.count()==12 and dialog.selection.currentIndex()==2
    assert '10 Vorschläge' in dialog.result_status.text() and '2 Beispielmodule' in dialog.result_status.text()
    for i in range(dialog.selection.count()):
        dialog.selection.setCurrentIndex(i);qapp.processEvents()
        assert dialog.view.base is not None
    dialog.copy.click();shared=json.loads(qapp.clipboard().text())
    assert shared['reference_search']['references_used']==2
    path=next(value.folder.glob('dsm-reference-*.LOCAL.json'))
    dialog.run.click()
    assert '10 Vorschläge' in dialog.result_status.text()  # loaded result is distinct from active progress
    dialog.run.click()
    deadline=time.monotonic()+10
    while dialog.process is not None and time.monotonic()<deadline:
        QTest.qWait(20);qapp.processEvents()
    assert dialog.failure['error_code']=='USER_CANCELLED'
    monkeypatch.setattr(service,'_read_inputs',lambda *a,**k:pytest.fail('No inference on reload'))
    dialog._load(path)
    assert dialog.failure is None and dialog.report['counts']['candidate_outlines']==10
    assert dialog.extra_references==extras
    dialog.close()


def test_reference_picker_limits_selection_and_clears_a_changed_source(saved_reference,qapp):
    from mcm_solarcheck.gui.dsm_reference_comparison import ReferencePicker
    from test_dsm_reference_comparison import add_examples
    from PySide6.QtWidgets import QDialogButtonBox
    add_examples(saved_reference,(1,2,3,4))
    _,value,_,key,identity=saved_reference
    parent=DSMReferenceDialog(value,key,identity)
    picker=ReferencePicker(value,(key,identity),[],parent);picker.show()
    for i in range(4):picker.items.item(i).setCheckState(Qt.CheckState.Checked)
    assert not picker.buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled()
    picker.items.item(0).setCheckState(Qt.CheckState.Unchecked)
    assert picker.buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled()
    with value.rgb_path.open('ab') as stream:stream.write(b'generated-change')
    picker.items.setCurrentRow(1);qapp.processEvents()
    assert picker.view.base is None and str(value.rgb_path) not in picker.status.text()
    picker.close();parent.close()
