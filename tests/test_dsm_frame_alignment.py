"""Image-supported local corrections, never a copied grid or changed source."""
import json
import time
import numpy as np
import pytest
from PySide6.QtTest import QTest
from mcm_solarcheck.services import dsm_reference_comparison as base
from mcm_solarcheck.services import dsm_reference_frame_alignment as alignment
from mcm_solarcheck.services import thermal_partial_pv as pv
from mcm_solarcheck.services.dsm_reference_roof import merge_proposals
from mcm_solarcheck.vision.dsm_reference_modules import prepare_reference
from mcm_solarcheck.vision.polygon_geometry import convex_polygon_iou
from test_dsm_reference_modules import generated_scene, TRANSFORM
from test_dsm_reference_comparison import saved_reference, run
from test_thermal_partial_pv import module_scene
from test_thermal_partial_comparison import scene
from test_opensfm_sparse_bridge import sparse_source
from test_gui_dsm_reference_comparison import qapp,dispose_test_windows


def test_local_frame_correction_improves_offset_without_changing_score_or_pixels():
    rgb,z,valid,polygons=generated_scene();before=[a.copy() for a in (rgb,z,valid)]
    context=prepare_reference(rgb,z,valid,TRANSFORM,polygons[0])
    old=np.asarray(polygons[1])+[3,2]
    corrected,strong,internal=alignment.align_candidate(rgb,z,valid,TRANSFORM,old,context,.8,lambda:False)
    assert convex_polygon_iou(corrected,polygons[1])>.95
    assert convex_polygon_iou(corrected,polygons[1])>convex_polygon_iou(old,polygons[1])
    assert strong and not internal and all(np.array_equal(a,b) for a,b in zip(before,(rgb,z,valid)))


def test_missing_or_nodata_frames_are_not_replaced_by_a_grid():
    rgb,z,valid,polygons=generated_scene();context=prepare_reference(rgb,z,valid,TRANSFORM,polygons[0])
    old=np.asarray(polygons[1])+[3,2];rgb[:]=255
    corrected,strong,internal=alignment.align_candidate(rgb,z,valid,TRANSFORM,old,context,.8,lambda:False)
    assert np.array_equal(corrected,old) and not strong and not internal
    valid[:]=False
    corrected,strong,internal=alignment.align_candidate(rgb,z,valid,TRANSFORM,old,context,.8,lambda:False)
    assert np.array_equal(corrected,old) and not strong and not internal


def test_small_iou_but_large_physical_overlap_is_resolved_by_native_frame_evidence():
    strong=dict(polygon_px=[[0,0],[100,0],[100,50],[0,50]],similarity=.6,boundary_review_required=False)
    weak=dict(polygon_px=[[80,0],[180,0],[180,50],[80,50]],similarity=.9,boundary_review_required=True)
    assert len(merge_proposals([strong,weak],lambda:False)[0])==2
    kept,duplicates=merge_proposals([strong,weak],lambda:False,frame_evidence=True)
    assert len(kept)==1 and kept[0]['similarity']==.6 and not kept[0]['boundary_review_required'] and duplicates==1
    same_quality=dict(weak,boundary_review_required=False)
    assert merge_proposals([strong,same_quality],lambda:False,frame_evidence=True)[0][0]['boundary_review_required']


def offset_parent(saved):
    path,record=run(saved)
    p=record['proposals'][0]
    p['polygon_px']=(np.asarray(p['polygon_px'])+[3,2]).tolist();p['boundary_review_required']=True
    indices=[i for i,p in enumerate(record['proposals']) if p['boundary_review_required']]
    record['diagnostics']['boundary_ambiguous_indices']=indices
    record['diagnostics']['whole_module_selection']['ambiguous_outlines']=len(indices)
    record['report_sha256']=base._seal(record);path.write_text(json.dumps(record),encoding='utf-8')
    return path,record


def test_completed_parent_refinement_preserves_sources_and_reopens_without_analysis(saved_reference,monkeypatch):
    source,value,dsm,_,_=saved_reference;parent,old=offset_parent(saved_reference)
    files=[value.rgb_path,value.thermal_path,dsm,value.folder/pv.STATE,parent];before={p:p.read_bytes() for p in files};ticks=[]
    path,record=alignment.align_saved_report(source,parent,run_token='b'*32,progress=lambda d,t:ticks.append((d,t)))
    assert record['frame_alignment']['moved']>=1 and record['frame_alignment']['resolved_warnings']>=1
    assert ticks[-1]==(11,11) and {p:p.read_bytes() for p in files}==before
    assert all(record[f] is False for f in base.FLAGS)
    monkeypatch.setattr(alignment,'align_candidate',lambda *a,**k:pytest.fail('No analysis on reopen'))
    monkeypatch.setattr(base,'_read_inputs',lambda *a,**k:pytest.fail('No decoding on reopen'))
    assert base.read_result(value,path)==record
    text=json.dumps(base.shareable_counts(record))
    assert 'parent_file' not in text and 'polygon_px' not in text and str(dsm) not in text


@pytest.mark.parametrize('bad',['parent','index','confidence','geometry','counts','approval','chain'])
def test_forged_derived_data_cannot_be_loaded_after_resealing(saved_reference,bad):
    source,value,_,_,_=saved_reference;parent,_=offset_parent(saved_reference)
    path,record=alignment.align_saved_report(source,parent,run_token='b'*32)
    if bad=='parent':record['parent_file']='../PRIVATE.json'
    elif bad=='index':record['proposals'][0]['source_proposal_index']=2000
    elif bad=='confidence':record['proposals'][0]['similarity']=.999
    elif bad=='geometry':record['proposals'][0]['polygon_px']=(np.asarray(record['proposals'][0]['polygon_px'])+[25,0]).tolist()
    elif bad=='counts':record['frame_alignment']['moved']+=1
    elif bad=='approval':record['accuracy_verified']=True
    else:record['parent_file']=path.name
    record['report_sha256']=base._seal(record);path.write_text(json.dumps(record),encoding='utf-8')
    with pytest.raises(ValueError):base.read_result(value,path)


def test_cancel_and_source_change_publish_no_derived_report(saved_reference):
    source,value,dsm,_,_=saved_reference;parent,_=offset_parent(saved_reference);before=parent.read_bytes();ticks=[]
    with pytest.raises(KeyboardInterrupt):
        alignment.align_saved_report(source,parent,run_token='b'*32,should_cancel=lambda:bool(ticks),progress=lambda d,t:ticks.append((d,t)))
    assert not (value.folder/f'dsm-reference-{"b"*32}.LOCAL.json').exists() and parent.read_bytes()==before
    def progress(d,t):
        if d==1:
            with dsm.open('ab') as stream:stream.write(b'generated-change')
    with pytest.raises(ValueError):alignment.align_saved_report(source,parent,run_token='c'*32,progress=progress)
    assert not (value.folder/f'dsm-reference-{"c"*32}.LOCAL.json').exists()


def test_gui_saved_report_to_owned_refinement_worker_and_reopen(saved_reference,qapp):
    from mcm_solarcheck.gui.dsm_reference_comparison import DSMReferenceDialog
    source,value,_,key,identity=saved_reference;parent,_=offset_parent(saved_reference)
    dialog=DSMReferenceDialog(value,key,identity);dialog.show();dialog._load(parent)
    assert dialog.refine_button.isEnabled();dialog.refine_button.click()
    assert dialog.run_scope=='proposal_refinement' and not dialog.refine_button.isEnabled()
    deadline=time.monotonic()+40
    while dialog.process is not None and time.monotonic()<deadline:QTest.qWait(20);qapp.processEvents()
    assert dialog.process is None and dialog.report['check']==alignment.CHECK,dialog.status.text()
    assert dialog.refine_button.isEnabled() and 'feinjustieren' in dialog.refine_button.text()
    dialog.copy.click();shared=json.loads(qapp.clipboard().text())
    assert shared['frame_alignment']['moved']>=1 and shared['profile']==alignment.PROFILE
    dialog.close()


def test_derived_multi_reference_geometry_keeps_reference_association(saved_reference):
    from test_dsm_reference_comparison import add_examples
    extras=add_examples(saved_reference,(1,))
    source,value,_,_,_=saved_reference
    parent,original=run(saved_reference,whole_rgb=True,extra_references=extras)
    path,record=alignment.align_saved_report(source,parent,run_token='b'*32)
    assert base.read_result(value,path)==record and record['references']==original['references']
    assert all(p['reference_index']==original['proposals'][p['source_proposal_index']]['reference_index'] for p in record['proposals'])
    with pytest.raises(ValueError):alignment.align_saved_report(source,path,run_token='c'*32)


def test_refinement_abort_can_restart_from_the_unchanged_parent(saved_reference):
    source,value,_,_,_=saved_reference;parent,_=offset_parent(saved_reference)
    ticks=[]
    with pytest.raises(KeyboardInterrupt):
        alignment.align_saved_report(source,parent,run_token='b'*32,should_cancel=lambda:bool(ticks),progress=lambda d,t:ticks.append((d,t)))
    path,record=alignment.align_saved_report(source,parent,run_token='c'*32)
    assert base.read_result(value,path)==record


def test_refinement_diagnosis_accepts_bounded_proposal_progress_and_no_private_text():
    from mcm_solarcheck.services.dsm_reference_failure import run_failure
    values=dict(scope='proposal_refinement',processed_tiles=1500,total_tiles=2000,
        elapsed_seconds=10,time_limit_seconds=3600,previous_result_displayed=True)
    record=run_failure('USER_CANCELLED',**values)
    assert record['processed_tiles']==1500 and record['result_loaded'] is False
    with pytest.raises(ValueError):run_failure('USER_CANCELLED',**dict(values,total_tiles=2001))
