"""Synthetic local exception-to-editor/save/reopen/cancel path, no model calls."""
from copy import deepcopy
import json

import pytest
import rasterio
from PySide6.QtWidgets import QDialog, QPushButton

from mcm_solarcheck.gui.thermal_partial_pv import PartialThermalPVReviewDialog
from mcm_solarcheck.services import thermal_partial_pv as pv
from mcm_solarcheck.services import thermal_partial_exceptions as hints
from mcm_solarcheck.services import thermal_partial_comparison as comparison
from mcm_solarcheck.services.orthophoto_pv_modules import OrthophotoPVWindowResult
from test_thermal_partial_pv import module_scene, MANUAL, ADDED
from test_thermal_partial_comparison import scene
from test_opensfm_sparse_bridge import sparse_source
from test_gui_thermal_partial_pv import qapp, dispose_windows, _corners


@pytest.fixture
def saved(module_scene, monkeypatch):
    source,value=module_scene
    result=pv.detect_partial_pv_window(value,window=(20,20,760,560))
    key=pv.region_key(result.rgb_window)
    region=pv.make_region(value,result)
    region['entries'][0]['proposal']['confidence']=.1
    region['entries'][1].update(status='outline_ok',note='Synthetic existing matching outline')
    pv.save_module_review(value,{key:region},key)
    regions,_=pv.load_module_review(value)
    originals={p:p.read_bytes() for p in (value.rgb_path,value.thermal_path,source/'job.json')}
    monkeypatch.setattr(pv,'_detect_orthophoto_pv_pair',lambda *a,**k:pytest.fail('No repeat detection'))
    return source,value,key,regions[key],originals


def open_queue(value,qapp):
    parent=PartialThermalPVReviewDialog(value)
    parent.show()
    parent.findChild(QPushButton,'partial_pv_exceptions').click()
    queue=parent._issues_dialog
    assert queue is not None,parent._status.text()
    qapp.processEvents()
    assert value.label in queue.layout().itemAt(0).widget().text()
    return parent,queue


def select(queue,kind,target=None):
    index=next(i for i,issue in enumerate(queue._rows) if issue.kind==kind and (target is None or issue.target==target))
    queue.table.selectRow(index)
    queue._selected()
    return queue._rows[index]


def click(queue,name):
    queue.findChild(QPushButton,'partial_pv_issue_'+name).click()


def test_problem_to_existing_editor_correct_review_save_and_reopen_without_inference(saved,qapp):
    source,value,key,original,originals=saved
    parent,queue=open_queue(value,qapp)
    issue=select(queue,'module');identity=issue.target
    old_file=(value.folder/pv.STATE).read_bytes()
    click(queue,'correct');editor=queue._editor_dialog
    assert editor.module_id==identity and editor.image.previous
    _corners(editor,MANUAL);editor.apply.click();qapp.processEvents()
    assert (value.folder/pv.STATE).read_bytes()==old_file
    changed=next(e for e in queue.regions[key]['entries'] if e['module_id']==identity)
    assert changed['status']=='pending' and len(changed['history'])==1
    assert tuple(changed['proposal']['rgb_polygon_px'])==MANUAL
    select(queue,'module',identity)
    queue.verdict.setCurrentIndex(queue.verdict.findData('outline_ok'))
    queue.note.setText('Synthetic corner correction checked')
    click(queue,'save')
    assert 'lokal gespeichert' in queue.status.text()
    queue.reject();parent.close();qapp.processEvents()
    reopened=comparison.open_partial_comparison(source)
    regions,last=pv.load_module_review(reopened)
    entry=next(e for e in regions[key]['entries'] if e['module_id']==identity)
    assert last==key and entry['status']=='outline_ok' and entry['note']=='Synthetic corner correction checked'
    assert regions[key]['entries'][1]==original['entries'][1]
    assert all(p.read_bytes()==data for p,data in originals.items())
    stored=json.loads((value.folder/pv.STATE).read_text(encoding='utf-8'))
    assert stored['check']==pv.CHECK and all(stored[k] is False for k in comparison.FLAGS)
    assert stored['physical_module_ids_confirmed'] is False


def test_unknown_area_without_candidates_can_be_marked_saved_and_reopened_without_learning(module_scene,qapp,monkeypatch):
    source,value=module_scene
    key=pv.region_key((20,20,760,560))
    region=pv.make_region(value,OrthophotoPVWindowResult((),(20,20,760,560),'manual'))
    pv.save_module_review(value,{key:region},key)
    monkeypatch.setattr(pv,'_detect_orthophoto_pv_pair',lambda *a,**k:pytest.fail('No detection for unknown areas'))
    parent,queue=open_queue(value,qapp)
    assert len(queue._rows)==1 and queue._rows[0].kind=='region'
    click(queue,'mark');editor=queue._editor_dialog
    assert editor.review_area is True and editor.learning_ignore is False
    _corners(editor,MANUAL);editor.apply.click();qapp.processEvents()
    select(queue,'area')
    queue.verdict.setCurrentIndex(queue.verdict.findData('unresolved'))
    queue.note.setText('Synthetic occlusion remains unknown')
    select(queue,'region');select(queue,'area')
    assert queue.verdict.currentData()=='unresolved' and queue.note.text()=='Synthetic occlusion remains unknown'
    click(queue,'save');queue.reject();parent.close();qapp.processEvents()
    regions,_=pv.load_module_review(comparison.open_partial_comparison(source))
    assert regions[key]['entries']==[]
    area=regions[key]['review_areas'][0]
    assert area['status']=='unresolved' and area['note']=='Synthetic occlusion remains unknown'
    assert tuple(area['polygon'])==MANUAL and hints.region_issues(key,regions[key])[0].state=='unresolved'
    parent,queue=open_queue(value,qapp)
    assert any(i.kind=='area' and i.state=='unresolved' for i in queue._rows)
    click(queue,'compare');assert queue._detail_dialog is not None
    queue.reject();parent.close()


def test_close_without_save_discards_new_area_and_preserves_previous_parent_review(saved,qapp):
    _,value,key,original,_=saved
    original_file=(value.folder/pv.STATE).read_bytes()
    parent,queue=open_queue(value,qapp)
    click(queue,'mark');_corners(queue._editor_dialog,MANUAL);queue._editor_dialog.apply.click();qapp.processEvents()
    select(queue,'area');queue.note.setText('Synthetic unsaved area')
    click(queue,'close');qapp.processEvents()
    assert parent._issues_dialog is None
    assert (value.folder/pv.STATE).read_bytes()==original_file and parent.regions[key]==original
    parent.close()


def test_add_and_delete_reserve_ids_and_keep_matching_decisions(saved,qapp):
    _,value,key,original,_=saved
    parent,queue=open_queue(value,qapp)
    removed=select(queue,'module').target
    click(queue,'delete')
    assert queue.regions[key]['entries'][0]['deleted'] is True
    click(queue,'add');editor=queue._editor_dialog
    _corners(editor,ADDED);editor.apply.click();qapp.processEvents()
    new_id=queue.regions[key]['entries'][-1]['module_id']
    assert new_id!=removed and new_id.endswith('M-0003')
    assert queue.regions[key]['entries'][1]==original['entries'][1]
    click(queue,'save');queue.reject();parent.close();qapp.processEvents()
    regions,_=pv.load_module_review(value)
    assert regions[key]['entries'][0]['deleted'] and len(pv.active_entries(regions[key]))==2


def test_saved_decision_reopens_after_outline_change_and_untouched_review_keeps_note(saved,qapp):
    _,value,key,_,_=saved
    parent,queue=open_queue(value,qapp)
    select(queue,'region');queue.verdict.setCurrentIndex(queue.verdict.findData('done'))
    queue.note.setText('Synthetic local region check')
    click(queue,'save')
    assert all(i.kind!='region' for i in queue._rows)
    select(queue,'module');click(queue,'correct')
    _corners(queue._editor_dialog,MANUAL);queue._editor_dialog.apply.click();qapp.processEvents()
    region_issue=select(queue,'region')
    assert region_issue.state=='open' and region_issue.note=='Synthetic local region check'
    click(queue,'save');queue.reject();parent.close()


def test_external_saved_file_change_is_not_overwritten_by_old_problem_window(saved,qapp):
    _,value,key,original,_=saved
    parent,queue=open_queue(value,qapp)
    select(queue,'module');queue.note.setText('This older window must not overwrite')
    current=deepcopy(original);current['entries'][1]['note']='Synthetic separate saved revision'
    pv.save_module_review(value,{key:current},key)
    external=(value.folder/pv.STATE).read_bytes()
    click(queue,'save')
    assert 'außerhalb dieses Fensters geändert' in queue.status.text()
    assert (value.folder/pv.STATE).read_bytes()==external
    queue.reject();parent.close()


def test_changed_source_blocks_save_and_preserves_last_saved_problem_review(saved,qapp):
    _,value,_,_,_=saved
    parent,queue=open_queue(value,qapp)
    select(queue,'module');queue.note.setText('Synthetic staged note')
    before=(value.folder/pv.STATE).read_bytes()
    with rasterio.open(value.rgb_path,'r+') as raster:raster.update_tags(SYNTHETIC_ONLY_CHANGE='true')
    click(queue,'save')
    assert 'Nicht gespeichert' in queue.status.text()
    assert (value.folder/pv.STATE).read_bytes()==before
    queue.reject();parent.close()


@pytest.mark.parametrize('check',[pv.PREVIOUS_CHECK,pv.OLDER_CHECK,pv.LEGACY_CHECK])
def test_legacy_drafts_remain_readable_but_new_problem_fields_cannot_be_hidden_under_old_schema(saved,check):
    _,value,key,original,_=saved
    path=value.folder/pv.STATE;record=json.loads(path.read_text(encoding='utf-8'));record['check']=check
    path.write_text(json.dumps(record),encoding='utf-8')
    regions,_=pv.load_module_review(value);assert regions[key]==original
    record['regions'][key]['review_areas']=[];path.write_text(json.dumps(record),encoding='utf-8')
    with pytest.raises(ValueError,match='aktuelle lokale Modulformat'):pv.load_module_review(value)


def test_unsaved_modular_decision_has_a_visible_instruction_instead_of_a_disabled_button(saved,qapp):
    _,value,_,_,_=saved
    parent=PartialThermalPVReviewDialog(value)
    parent.table.item(0,3).setText('Synthetic not yet saved')
    button=parent.findChild(QPushButton,'partial_pv_exceptions')
    assert button.isEnabled()
    button.click()
    assert parent._issues_dialog is None and 'Zuerst aktuelle Modul-Entwürfe' in parent._status.text()
    parent.close()


def test_regular_module_save_preserves_problem_areas_without_turning_them_into_learning_masks(saved,qapp):
    from mcm_solarcheck.services.thermal_partial_training import learning_selection
    _,value,key,original,_=saved
    region=hints.add_area(original,original['entries'][1]['proposal']['rgb_polygon_px'])
    area=next(i for i in hints.region_issues(key,region) if i.kind=='area')
    region=hints.review_issue(region,area,'unresolved','Synthetic unknown boundary')
    pv.save_module_review(value,{key:region},key)
    before=deepcopy(region['review_areas'])
    parent=PartialThermalPVReviewDialog(value)
    parent.table.item(0,3).setText('Synthetic ordinary module note')
    parent.findChild(QPushButton,'partial_pv_save').click()
    restored,_=pv.load_module_review(value)
    assert restored[key]['review_areas']==before
    selection=learning_selection(value,key)
    assert selection['ignore_areas']==() and selection['ignored_count']==0
    parent.close()


def test_shared_counts_exclude_identifiers_notes_paths_and_unsaved_decisions(saved,qapp):
    _,value,_,original,_=saved
    parent,queue=open_queue(value,qapp)
    button=queue.findChild(QPushButton,'partial_pv_issue_counts')
    button.click();before=qapp.clipboard().text();counts=json.loads(before)
    assert counts['check']=='solarcheck-pv-exception-counts-1'
    assert str(value.rgb_path) not in before and all(e['module_id'] not in before for e in original['entries'])
    assert 'Synthetic existing matching outline' not in before
    select(queue,'module');queue.note.setText('Synthetic private local note')
    button.click()
    assert 'Zuerst Problemstellen' in queue.status.text() and qapp.clipboard().text()==before
    click(queue,'save');button.click();saved_counts=json.loads(qapp.clipboard().text())
    assert 'Synthetic private local note' not in qapp.clipboard().text()
    queue.reject();parent.close();qapp.processEvents()
    parent,queue=open_queue(value,qapp)
    queue.findChild(QPushButton,'partial_pv_issue_counts').click()
    assert json.loads(qapp.clipboard().text())==saved_counts
    assert saved_counts['automatically_accepted'] is saved_counts['coverage_verified'] is False
    queue.reject();parent.close()


def test_failed_source_validation_leaves_a_native_child_that_can_close_safely(qapp):
    from mcm_solarcheck.gui.thermal_partial_exceptions import PartialPVExceptionsDialog
    parent=QDialog()
    with pytest.raises(ValueError):
        PartialPVExceptionsDialog(None,{},None,parent)
    children=parent.findChildren(PartialPVExceptionsDialog)
    assert len(children)==1 and children[0].close()
    parent.close()


def test_selection_locates_the_saved_native_polygon_in_place_without_writing_or_opening_another_window(saved,qapp):
    _,value,key,original,originals=saved
    before=(value.folder/pv.STATE).read_bytes()
    parent,queue=open_queue(value,qapp)
    issue=select(queue,'module')
    locator=queue.location
    assert locator.base is not None and locator.window==original['window']
    assert locator.polygon==issue.polygon and issue.target.split(':')[-1] in queue.location_title.text()
    assert queue._detail_dialog is None and queue._editor_dialog is None
    source,detail=locator.image_rects()
    polygon=tuple(locator.display_point(p) for p in issue.polygon)
    assert all(detail.contains(p) for p in polygon)
    rendered=locator.grab().toImage()
    p=polygon[0]
    assert rendered.pixelColor(round(p.x()),round(p.y())).getRgb()[:3]==(255,140,0)
    click(queue,'overview')
    overview,_=locator.image_rects()
    assert overview.width()>=source.width() and overview.height()>=source.height()
    assert overview.width()>source.width() or overview.height()>source.height()
    click(queue,'locate');assert locator.image_rects()[0].width()<overview.width()
    locator.resize(353,217)
    _,resized=locator.image_rects()
    assert all(resized.contains(locator.display_point(p)) for p in issue.polygon)
    assert (value.folder/pv.STATE).read_bytes()==before and queue.regions[key]==original
    assert all(p.read_bytes()==data for p,data in originals.items())
    queue.reject();parent.close()


def test_locator_reuses_one_bounded_rgb_region_while_selection_and_local_geometry_change(saved,qapp,monkeypatch):
    from mcm_solarcheck.gui import orthophoto_pv_review
    _,value,key,_,_=saved
    parent,queue=open_queue(value,qapp)
    issue=select(queue,'module')
    cached=queue._location_cache
    monkeypatch.setattr(orthophoto_pv_review,'_rgb_pixels',lambda *a,**k:pytest.fail('Same region must reuse bounded RGB'))
    monkeypatch.setattr('mcm_solarcheck.gui.thermal_partial_exceptions.verify_partial_comparison',
        lambda *a:pytest.fail('Selection must not hash full GeoTIFFs again'))
    select(queue,'region');select(queue,'module',issue.target)
    assert queue._location_cache is cached
    queue._outline_changed(key,pv.manual_module_outline(value,queue.regions[key],MANUAL,module_id=issue.target))
    select(queue,'module',issue.target)
    assert queue.location.polygon==MANUAL and queue._location_cache is cached
    queue.reject();parent.close()


def test_locator_switches_to_the_selected_region_and_does_not_confuse_local_module_ids(saved,qapp):
    _,value,key,original,_=saved
    result,_=pv.parse_region(value,original)
    second=pv.make_region(value,OrthophotoPVWindowResult(result.proposals,(0,0,800,600),result.detector_name))
    second['entries'][0]['proposal']['confidence']=.1
    second_key=pv.region_key(tuple(second['window']))
    pv.save_module_review(value,{key:original,second_key:second},key)
    parent,queue=open_queue(value,qapp)
    queue.region_filter.setCurrentIndex(queue.region_filter.findData(second_key))
    second_issue=select(queue,'module')
    assert queue.location.window==second['window'] and queue.location.polygon==second_issue.polygon
    assert 'Ausschnitt 2' in queue.location_title.text()
    assert queue._location_cache[0]==second_key
    queue.region_filter.setCurrentIndex(queue.region_filter.findData(key))
    first_issue=select(queue,'module')
    assert queue.location.window==original['window'] and queue.location.polygon==first_issue.polygon
    assert 'Ausschnitt 1' in queue.location_title.text() and queue._location_cache[0]==key
    queue.reject();parent.close()


def test_source_change_clears_the_locator_instead_of_showing_a_stale_module(saved,qapp):
    _,value,_,_,_=saved
    parent,queue=open_queue(value,qapp)
    select(queue,'module');assert queue.location.base is not None
    before=(value.folder/pv.STATE).read_bytes()
    with rasterio.open(value.rgb_path,'r+') as raster:
        raster.update_tags(SYNTHETIC_ONLY_LOCATION_CHANGE='true')
    select(queue,'region')
    assert queue.location.base is None and queue._location_cache is None
    assert 'Quelldateien geändert' in queue.location_title.text()
    assert (value.folder/pv.STATE).read_bytes()==before
    queue.reject();parent.close()


def test_empty_filter_clears_the_selected_picture_and_never_changes_review_decisions(saved,qapp):
    _,value,key,original,_=saved
    region=deepcopy(original)
    for entry in region['entries']:
        entry['status']='outline_ok'
    issue=next(i for i in hints.region_issues(key,region) if i.kind=='region')
    region=hints.review_issue(region,issue,'done','Synthetic region review remains local')
    pv.save_module_review(value,{key:region},key)
    before=(value.folder/pv.STATE).read_bytes()
    parent,queue=open_queue(value,qapp)
    assert queue.table.rowCount()==0 and queue.location.base is None
    queue.scope.setCurrentIndex(1)
    assert queue.location.base is not None
    queue.scope.setCurrentIndex(0)
    assert queue.location.base is None and queue.table.rowCount()==0
    assert (value.folder/pv.STATE).read_bytes()==before
    queue.reject();parent.close()


@pytest.mark.parametrize('whole_area',[False,True])
def test_whole_region_and_full_size_area_really_zoom_and_reset_without_any_module_polygon_or_new_reads(saved,qapp,monkeypatch,whole_area):
    from mcm_solarcheck.gui import orthophoto_pv_review
    _,value,key,original,originals=saved
    region=deepcopy(original)
    for entry in region['entries']:
        entry['status']='outline_ok'
    if whole_area:
        col,row,width,height=region['window']
        region=hints.add_area(region,((col,row),(col+width-1,row),(col+width-1,row+height-1),(col,row+height-1)))
    pv.save_module_review(value,{key:region},key)
    before=(value.folder/pv.STATE).read_bytes()
    parent,queue=open_queue(value,qapp)
    select(queue,'area' if whole_area else 'region')
    locator=queue.location
    overview,_=locator.image_rects()
    image=locator.grab().toImage()
    cache=queue._location_cache
    assert locator.zoom_factor()==pytest.approx(1)
    assert not queue.overview_button.isEnabled() and not queue.zoom_out.isEnabled()
    assert 'Gesamter Ausschnitt sichtbar' in queue.location_hint.text()
    monkeypatch.setattr(orthophoto_pv_review,'_rgb_pixels',lambda *a,**k:pytest.fail('Zoom uses cached bounded RGB only'))
    click(queue,'locate');qapp.processEvents()
    enlarged,_=locator.image_rects()
    assert enlarged.width()<overview.width() and enlarged.height()<overview.height()
    assert locator.grab().toImage()!=image
    assert queue.overview_button.isEnabled() and queue.zoom_out.isEnabled()
    click(queue,'locate')
    assert locator.image_rects()[0].width()<enlarged.width()
    click(queue,'overview');qapp.processEvents()
    assert locator.image_rects()[0]==overview and locator.grab().toImage()==image
    assert not queue.overview_button.isEnabled() and not queue.zoom_out.isEnabled()
    assert queue._location_cache is cache and (value.folder/pv.STATE).read_bytes()==before
    assert all(p.read_bytes()==data for p,data in originals.items())
    queue.reject();parent.close()


def test_dragging_zoomed_rgb_only_moves_the_view_and_zoom_limits_have_visible_button_states(saved,qapp):
    from PySide6.QtCore import QPoint,Qt
    from PySide6.QtTest import QTest
    _,value,key,original,_=saved
    before=(value.folder/pv.STATE).read_bytes()
    parent,queue=open_queue(value,qapp)
    select(queue,'region');click(queue,'locate')
    locator=queue.location
    source,target=locator.image_rects()
    start=target.center().toPoint()
    QTest.mousePress(locator,Qt.MouseButton.LeftButton,pos=start)
    QTest.mouseMove(locator,start+QPoint(30,15))
    QTest.mouseRelease(locator,Qt.MouseButton.LeftButton,pos=start+QPoint(30,15))
    moved,_=locator.image_rects()
    assert moved.left()<source.left() and moved.top()<source.top()
    assert moved.size()==source.size() and locator._pan_origin is None
    for _ in range(20):click(queue,'locate')
    assert locator.zoom_factor()==pytest.approx(32)
    assert not queue.locate.isEnabled() and queue.zoom_out.isEnabled()
    click(queue,'zoom_out')
    assert locator.zoom_factor()<32 and queue.locate.isEnabled()
    click(queue,'overview')
    assert locator.zoom_factor()==pytest.approx(1)
    assert queue.regions[key]==original and (value.folder/pv.STATE).read_bytes()==before
    queue.reject();parent.close()


def test_control_wheel_keeps_the_native_point_under_the_mouse_while_zooming(saved,qapp):
    from PySide6.QtCore import QPoint,QPointF,Qt
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtWidgets import QApplication
    _,value,_,_,_=saved
    parent,queue=open_queue(value,qapp)
    select(queue,'region');click(queue,'locate')
    locator=queue.location
    source,target=locator.image_rects()
    anchor=target.center()+QPointF(20,10)
    col,row,width,height=locator.window
    x=source.left()+(anchor.x()-target.left())/target.width()*source.width()
    y=source.top()+(anchor.y()-target.top())/target.height()*source.height()
    native=col+x*width/locator.base.width()-.5,row+y*height/locator.base.height()-.5
    event=QWheelEvent(anchor,QPointF(locator.mapToGlobal(anchor.toPoint())),QPoint(),QPoint(0,120),
        Qt.MouseButton.NoButton,Qt.KeyboardModifier.ControlModifier,Qt.ScrollPhase.NoScrollPhase,False)
    QApplication.sendEvent(locator,event)
    assert locator.image_rects()[0].width()<source.width()
    actual=locator.display_point(native)
    assert actual.x()==pytest.approx(anchor.x()) and actual.y()==pytest.approx(anchor.y())
    queue.reject();parent.close()
