"""Synthetic one-edge errors, preserved identities and local fine-pass lifecycle."""
import json
import time

import cv2
import numpy as np
import pytest
from PySide6.QtTest import QTest

from mcm_solarcheck.services import dsm_frame_fine_alignment as fine
from mcm_solarcheck.services import dsm_reference_frame_alignment as alignment
from mcm_solarcheck.services import dsm_reference_comparison as base
from mcm_solarcheck.services import thermal_partial_pv as pv
from mcm_solarcheck.vision.dsm_reference_modules import prepare_reference
from mcm_solarcheck.vision.polygon_geometry import convex_polygon_iou
from test_dsm_reference_modules import generated_scene,TRANSFORM
from test_dsm_reference_comparison import saved_reference,run
from test_thermal_partial_pv import module_scene
from test_thermal_partial_comparison import scene
from test_opensfm_sparse_bridge import sparse_source
from test_gui_dsm_reference_comparison import qapp,dispose_test_windows


@pytest.mark.parametrize('kind',['end','side','angle','size'])
def test_single_edge_or_small_angle_and_size_errors_improve_with_four_real_frames(kind):
    rgb,z,valid,ps=generated_scene();truth=np.asarray(ps[5],float);context=prepare_reference(rgb,z,valid,TRANSFORM,ps[0])
    if kind=='end':old=truth+[[0,0],[3,0],[3,0],[0,0]]
    elif kind=='side':old=truth+[[0,3],[0,3],[0,0],[0,0]]
    elif kind=='angle':
        angle=np.deg2rad(1);rotation=np.array([[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]])
        old=(truth-truth.mean(0))@rotation+truth.mean(0)
    else:old=(truth-truth.mean(0))*[.97,.97]+truth.mean(0)
    before=[a.copy() for a in (rgb,z,valid)]
    result=fine.fine_candidate(rgb,z,valid,TRANSFORM,old,context,.8,lambda:False)
    assert convex_polygon_iou(result,truth)>convex_polygon_iou(old,truth)+.005
    assert convex_polygon_iou(result,truth)>.96
    assert all(np.array_equal(a,b) for a,b in zip(before,(rgb,z,valid)))
    if kind in ('end','side'):
        previous,_,_=alignment.align_candidate(rgb,z,valid,TRANSFORM,old,context,.8,lambda:False)
        assert np.array_equal(previous,old)


def test_correct_frames_remain_exactly_unchanged_and_default_line_policy_remains_two_edges():
    from mcm_solarcheck.vision.module_frames import refine_frames
    from mcm_solarcheck.vision.detection import ModuleDetection
    rgb,z,valid,ps=generated_scene();context=prepare_reference(rgb,z,valid,TRANSFORM,ps[0])
    for polygon in ps:
        assert fine.fine_candidate(rgb,z,valid,TRANSFORM,polygon,context,.8,lambda:False)==polygon
    old=np.asarray(ps[5])+[[0,0],[3,0],[3,0],[0,0]];d=ModuleDetection(tuple(map(tuple,old)),.8)
    assert refine_frames(rgb,(d,))[0]==(d,)
    for bad in (0,3,True):
        with pytest.raises(ValueError):refine_frames(rgb,(d,),minimum_supported_edges=bad)


@pytest.mark.parametrize('kind',['flat','step','nodata','missing_rail'])
def test_unsupported_frames_and_large_errors_are_not_invented(kind):
    rgb,z,valid,ps=generated_scene();context=prepare_reference(rgb,z,valid,TRANSFORM,ps[0]);old=np.asarray(ps[5])+[[0,0],[3,0],[3,0],[0,0]]
    if kind=='flat':rgb[:]=190
    elif kind=='step':rgb[:]=40;rgb[:,160:]=220
    elif kind=='nodata':valid[:,195:205]=False
    else:rgb[85:135,194:207]=110
    result=fine.fine_candidate(rgb,z,valid,TRANSFORM,old,context,.8,lambda:False)
    assert np.array_equal(result,old)
    assert not fine.bounded_change(old,old+[12,0])


def fine_parent(saved):
    source,value,_,_,_=saved;original,_=run(saved)
    parent,record=alignment.align_saved_report(source,original,run_token='b'*32)
    _,_,_,ps=generated_scene();item=record['proposals'][0]
    truth=np.asarray(max(ps,key=lambda p:convex_polygon_iou(p,item['polygon_px'])),float)
    item['polygon_px']=(truth+[[0,0],[3,0],[3,0],[0,0]]).tolist();item['boundary_review_required']=True
    indices=[i for i,p in enumerate(record['proposals']) if p['boundary_review_required']]
    record['diagnostics']['boundary_ambiguous_indices']=indices;record['diagnostics']['whole_module_selection']['ambiguous_outlines']=len(indices)
    record['frame_alignment']['ambiguous_outlines']=len(indices)
    record['report_sha256']=base._seal(record);parent.write_text(json.dumps(record),encoding='utf-8')
    assert base.read_result(value,parent)==record
    return original,parent,record,truth


def test_completed_fine_result_preserves_count_order_scores_sources_and_reopens_without_analysis(saved_reference,monkeypatch):
    source,value,dsm,_,_=saved_reference;original,parent,old,truth=fine_parent(saved_reference)
    paths=[original,parent,value.rgb_path,value.thermal_path,dsm,value.folder/pv.STATE];before={p:p.read_bytes() for p in paths};ticks=[]
    path,record=fine.fine_saved_report(source,parent,run_token='c'*32,progress=lambda d,t:ticks.append((d,t)))
    assert record['frame_fine_alignment']['moved']>=1 and record['frame_fine_alignment']['resolved_warnings']>=1
    assert convex_polygon_iou(record['proposals'][0]['polygon_px'],truth)>.99
    assert len(record['proposals'])==len(old['proposals']) and ticks[-1]==(11,11)
    assert [(p['source_proposal_index'],p['similarity']) for p in record['proposals']]==[(p['source_proposal_index'],p['similarity']) for p in old['proposals']]
    assert record['frame_alignment']==old['frame_alignment'] and all(record[f] is False for f in base.FLAGS)
    assert {p:p.read_bytes() for p in paths}==before
    monkeypatch.setattr(fine,'fine_candidate',lambda *a,**k:pytest.fail('No analysis on reopen'))
    monkeypatch.setattr(base,'_read_inputs',lambda *a,**k:pytest.fail('No pixels on reopen'))
    assert base.read_result(value,path)==record
    shared=json.dumps(base.shareable_counts(record))
    assert str(dsm) not in shared and 'parent_file' not in shared and 'polygon_px' not in shared
    assert base.shareable_counts(record)['profile']==fine.PROFILE
    with pytest.raises(ValueError):fine.fine_saved_report(source,path,run_token='d'*32)


@pytest.mark.parametrize('bad',['parent','order','score','geometry','counts','approval','hashes'])
def test_tampered_fine_result_rejected_after_resealing(saved_reference,bad):
    source,value,_,_,_=saved_reference;_,parent,_,_=fine_parent(saved_reference)
    path,record=fine.fine_saved_report(source,parent,run_token='c'*32)
    if bad=='parent':record['parent_file']='../private.json'
    elif bad=='order':record['proposals'].reverse()
    elif bad=='score':record['proposals'][0]['similarity']=.99
    elif bad=='geometry':record['proposals'][0]['polygon_px']=(np.asarray(record['proposals'][0]['polygon_px'])+[9,0]).tolist()
    elif bad=='counts':record['frame_fine_alignment']['moved']+=1
    elif bad=='approval':record['accuracy_verified']=True
    else:record['source_sha256']['unexpected']='a'*64
    record['report_sha256']=base._seal(record);path.write_text(json.dumps(record),encoding='utf-8')
    with pytest.raises(ValueError):base.read_result(value,path)


def test_cancel_restart_and_changed_sources_never_overwrite_existing_reports(saved_reference):
    source,value,dsm,_,_=saved_reference;original,parent,_,_=fine_parent(saved_reference);before=parent.read_bytes();ticks=[]
    with pytest.raises(KeyboardInterrupt):fine.fine_saved_report(source,parent,run_token='c'*32,should_cancel=lambda:bool(ticks),progress=lambda d,t:ticks.append((d,t)))
    assert not (value.folder/f'dsm-reference-{"c"*32}.LOCAL.json').exists() and parent.read_bytes()==before
    path,record=fine.fine_saved_report(source,parent,run_token='d'*32);assert base.read_result(value,path)==record
    def progress(d,t):
        if d==1:
            with dsm.open('ab') as stream:stream.write(b'generated-change')
    with pytest.raises(ValueError):fine.fine_saved_report(source,parent,run_token='e'*32,progress=progress)
    assert not (value.folder/f'dsm-reference-{"e"*32}.LOCAL.json').exists()


def test_new_collisions_are_blocked_even_for_small_iou_changes():
    old=[[0,0],[100,0],[100,50],[0,50]];other=[[87,0],[187,0],[187,50],[87,50]]
    moved=(np.asarray(old)+[4,0]).tolist()
    assert fine._conflicts(moved,old,0,[old,other])==(True,True)


@pytest.mark.parametrize('kind',['shadow','bright','saturated'])
def test_exposure_changes_need_visible_frames_instead_of_image_retouching(kind):
    rgb,z,valid,ps=generated_scene();context=prepare_reference(rgb,z,valid,TRANSFORM,ps[0]);truth=np.asarray(ps[5],float)
    old=truth+[[0,0],[3,0],[3,0],[0,0]]
    patch=rgb[80:140,110:210]
    if kind=='shadow':patch[:]=np.clip(patch.astype(float)*.6+10,0,255).astype(np.uint8)
    elif kind=='bright':patch[:]=np.clip(patch.astype(float)*1.3+30,0,255).astype(np.uint8)
    else:patch[:]=255
    before=rgb.copy();q=fine.fine_candidate(rgb,z,valid,TRANSFORM,old,context,.8,lambda:False)
    if kind=='saturated':assert np.array_equal(q,old)
    else:assert convex_polygon_iou(q,truth)>.99
    assert np.array_equal(rgb,before)


def test_fine_pass_preserves_all_original_reference_associations(saved_reference):
    from test_dsm_reference_comparison import add_examples
    source,value,_,_,_=saved_reference;extras=add_examples(saved_reference,(1,))
    original,_=run(saved_reference,whole_rgb=True,extra_references=extras)
    parent,old=alignment.align_saved_report(source,original,run_token='b'*32)
    path,record=fine.fine_saved_report(source,parent,run_token='c'*32)
    assert base.read_result(value,path)==record and record['references']==old['references']
    assert [p['reference_index'] for p in record['proposals']]==[p['reference_index'] for p in old['proposals']]


def test_gui_fine_worker_clipboard_and_reopen_use_existing_aligned_report(saved_reference,qapp):
    from mcm_solarcheck.gui.dsm_reference_comparison import DSMReferenceDialog
    _,value,_,key,identity=saved_reference;_,parent,old,_=fine_parent(saved_reference)
    dialog=DSMReferenceDialog(value,key,identity);dialog.show();dialog._load(parent)
    assert dialog.refine_button.isEnabled() and dialog.refine_button.text()=='Umrisse örtlich feinjustieren'
    dialog.refine_button.click();assert dialog.run.text()=='Feinjustierung abbrechen'
    pending=dialog.pending;dialog.run.click()
    deadline=time.monotonic()+15
    while dialog.process is not None and time.monotonic()<deadline:QTest.qWait(20);qapp.processEvents()
    assert dialog.failure['error_code']=='USER_CANCELLED' and not pending.exists()
    dialog.refine_button.click();deadline=time.monotonic()+40
    while dialog.process is not None and time.monotonic()<deadline:QTest.qWait(20);qapp.processEvents()
    assert dialog.process is None and dialog.report['check']==fine.CHECK,dialog.status.text()
    assert not dialog.refine_button.isEnabled() and dialog.report['proposals'][0]['source_proposal_index']==old['proposals'][0]['source_proposal_index']
    dialog.copy.click();shared=json.loads(qapp.clipboard().text())
    assert shared['profile']==fine.PROFILE and shared['frame_fine_alignment']['moved']>=1
    output=dialog.loaded_path;dialog._load(output);assert dialog.report['check']==fine.CHECK
    dialog.close()


@pytest.mark.parametrize('width,sigma',[(1,0),(1,.5),(2,1.),(3,1.),(3,1.4)])
def test_thin_or_soft_frame_regression_uses_the_ridge_flanks_without_retouching(width,sigma):
    rgb,z,valid,ps=generated_scene(frame_width=width)
    if sigma:rgb=cv2.GaussianBlur(rgb,(0,0),sigma)
    context=prepare_reference(rgb,z,valid,TRANSFORM,ps[0]);truth=np.asarray(ps[5],float)
    old=truth+[[0,0],[2,0],[2,0],[0,0]];before=rgb.copy();gates=dict.fromkeys(fine.GATES,0)
    q=fine.fine_candidate(rgb,z,valid,TRANSFORM,old,context,.8,lambda:False,gates=gates)
    assert convex_polygon_iou(q,truth)>.99 and convex_polygon_iou(q,truth)>convex_polygon_iou(old,truth)
    assert gates['candidate_proposed']==1 and sum(gates.values())==1
    assert np.array_equal(rgb,before)


@pytest.mark.parametrize('kind',['gaussian','plateau','flat','step','edge_peak'])
def test_ridge_centre_requires_two_real_flanks_and_accepts_a_rounded_peak(kind):
    offsets=np.arange(-6,6.01,.25)
    if kind=='gaussian':profile=40+160*np.exp(-((offsets-.6)/1.2)**2)
    elif kind=='plateau':profile=np.where(abs(offsets-.5)<=2,220,40)
    elif kind=='flat':profile=np.full(offsets.shape,200)
    elif kind=='step':profile=np.where(offsets>=0,220,40)
    else:profile=40+160*np.exp(-((offsets-6)/1.2)**2)
    result=fine._ridge_centre(profile,offsets)
    if kind in ('gaussian','plateau'):assert result==pytest.approx(.6 if kind=='gaussian' else .5,abs=.06)
    else:assert result is None


@pytest.mark.parametrize('bad',['missing','negative','balance','private_key'])
def test_gate_counts_are_bounded_and_bound_to_the_actual_candidate_total(saved_reference,bad):
    source,value,_,_,_=saved_reference;_,parent,_,_=fine_parent(saved_reference)
    path,record=fine.fine_saved_report(source,parent,run_token='c'*32)
    assert sum(record['fine_gate_counts'].values())==len(record['proposals'])
    if bad=='missing':del record['fine_gate_counts']
    elif bad=='negative':record['fine_gate_counts']['no_ridge_fit']=-1
    elif bad=='balance':record['fine_gate_counts']['already_centered']+=1
    else:record['fine_gate_counts']['PRIVATE_path']=1
    record['report_sha256']=base._seal(record);path.write_text(json.dumps(record),encoding='utf-8')
    with pytest.raises(ValueError):base.read_result(value,path)


def legacy_zero_result(saved):
    source,value,_,_,_=saved;_,parent,_,_=fine_parent(saved)
    path,record=fine.fine_saved_report(source,parent,run_token='c'*32)
    previous=base.read_result(value,parent)
    record['profile']=fine.LEGACY_PROFILE;record.pop('fine_gate_counts')
    record['proposals']=previous['proposals'];record['counts']=previous['counts'];record['diagnostics']=previous['diagnostics']
    record['frame_fine_alignment']=dict(input_proposals=len(previous['proposals']),moved=0,unchanged=len(previous['proposals']),
        overlap_blocked=0,ambiguous_outlines=previous['frame_alignment']['ambiguous_outlines'],resolved_warnings=0)
    record['report_sha256']=base._seal(record);path.write_text(json.dumps(record),encoding='utf-8')
    assert base.read_result(value,path)==record
    return parent,path,record


def test_legacy_zero_result_reopens_without_pixels_and_keeps_legacy_share_profile(saved_reference,monkeypatch):
    _,value,_,_,_=saved_reference;_,path,record=legacy_zero_result(saved_reference)
    monkeypatch.setattr(base,'_read_inputs',lambda *a,**k:pytest.fail('No decoder on old reopen'))
    assert base.read_result(value,path)==record
    shared=base.shareable_counts(record)
    assert shared['profile']==fine.LEGACY_PROFILE and 'fine_gate_counts' not in shared


def test_gui_reruns_legacy_zero_result_from_its_original_frame_parent(saved_reference,qapp):
    from mcm_solarcheck.gui.dsm_reference_comparison import DSMReferenceDialog
    _,value,_,key,identity=saved_reference;parent,path,record=legacy_zero_result(saved_reference);before=path.read_bytes()
    dialog=DSMReferenceDialog(value,key,identity);dialog.show();dialog._load(path)
    assert dialog.refine_button.isEnabled() and 'ursprünglichen Rahmenbericht' in dialog.refine_button.toolTip()
    dialog.refine_button.click();deadline=time.monotonic()+40
    while dialog.process is not None and time.monotonic()<deadline:QTest.qWait(20);qapp.processEvents()
    assert dialog.process is None and dialog.report['profile']==fine.PROFILE,dialog.status.text()
    assert dialog.report['parent_file']==parent.name and dialog.report['parent_file']!=path.name
    assert dialog.report['frame_fine_alignment']['moved']>=1 and path.read_bytes()==before
    assert not dialog.refine_button.isEnabled()
    dialog.copy.click();shared=json.loads(qapp.clipboard().text())
    assert shared['profile']==fine.PROFILE and sum(shared['fine_gate_counts'].values())==len(record['proposals'])
    assert 'parent_file' not in json.dumps(shared) and str(value.rgb_path) not in json.dumps(shared)
    dialog.close()


@pytest.mark.parametrize('distance,error',[(8,1),(9,2)])
def test_original_outline_fit_avoids_a_brighter_neighbour_before_line_search(distance,error,monkeypatch):
    rgb,z,valid,ps=generated_scene();truth=np.asarray(ps[5],float)
    cv2.line(rgb,(200,91),(200,129),(130,)*3,3)
    cv2.line(rgb,(200+distance,85),(200+distance,135),(255,)*3,1)
    context=prepare_reference(rgb,z,valid,TRANSFORM,ps[0]);old=truth+[[0,0],[error,0],[error,0],[0,0]]
    from mcm_solarcheck.vision.detection import ModuleDetection
    broad,_=fine.refine_frames(rgb,(ModuleDetection(tuple(map(tuple,old)),.8),),valid_pixels=valid,minimum_supported_edges=1)
    old_fit=fine._rail_centres(cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY),valid,broad[0].polygon_px)
    assert old_fit is not None and not fine.bounded_change(old,old_fit)
    monkeypatch.setattr(fine,'refine_frames',lambda *a,**kw:pytest.fail('A fully validated original-local fit needs no broader line search'))
    before=[a.copy() for a in (rgb,z,valid)];gates=dict.fromkeys(fine.GATES,0)
    q=fine.fine_candidate(rgb,z,valid,TRANSFORM,old,context,.8,lambda:False,gates=gates)
    assert convex_polygon_iou(q,truth)>.999 and convex_polygon_iou(q,truth)>convex_polygon_iou(old,truth)
    assert fine.bounded_change(old,q) and gates['candidate_proposed']==1 and sum(gates.values())==1
    assert all(np.array_equal(a,b) for a,b in zip(before,(rgb,z,valid)))


def test_centered_outline_is_not_sent_towards_a_brighter_neighbour(monkeypatch):
    rgb,z,valid,ps=generated_scene();truth=ps[5]
    cv2.line(rgb,(200,91),(200,129),(130,)*3,3);cv2.line(rgb,(208,85),(208,135),(255,)*3,1)
    context=prepare_reference(rgb,z,valid,TRANSFORM,ps[0]);gates=dict.fromkeys(fine.GATES,0)
    monkeypatch.setattr(fine,'refine_frames',lambda *a,**kw:pytest.fail('Keep the original centered outline'))
    assert fine.fine_candidate(rgb,z,valid,TRANSFORM,truth,context,.8,lambda:False,gates=gates)==truth
    assert gates['already_centered']==1 and sum(gates.values())==1


@pytest.mark.parametrize('cancel',[False,True])
def test_original_fit_failure_keeps_line_fallback_and_cancellation(monkeypatch,cancel):
    rgb,z,valid,ps=generated_scene();truth=np.asarray(ps[5],float);old=truth+[[0,0],[3,0],[3,0],[0,0]]
    context=prepare_reference(rgb,z,valid,TRANSFORM,ps[0]);original=fine._rail_centres;calls=[]
    def fit(*args):
        calls.append(True)
        return None if len(calls)==1 else original(*args)
    monkeypatch.setattr(fine,'_rail_centres',fit);gates=dict.fromkeys(fine.GATES,0)
    if cancel:
        with pytest.raises(KeyboardInterrupt):fine.fine_candidate(rgb,z,valid,TRANSFORM,old,context,.8,lambda:bool(calls),gates=gates)
        assert sum(gates.values())==0
    else:
        q=fine.fine_candidate(rgb,z,valid,TRANSFORM,old,context,.8,lambda:False,gates=gates)
        assert convex_polygon_iou(q,truth)>.99 and gates['candidate_proposed']==1 and sum(gates.values())==1


def previous_moved_result(saved):
    source,value,_,_,_=saved;_,parent,_,_=fine_parent(saved)
    path,record=fine.fine_saved_report(source,parent,run_token='c'*32)
    assert record['frame_fine_alignment']['moved']>=1
    record['profile']=fine.PREVIOUS_PROFILE;record['report_sha256']=base._seal(record)
    path.write_text(json.dumps(record),encoding='utf-8');assert base.read_result(value,path)==record
    return parent,path,record


def test_previous_nonzero_fine_result_remains_readable_without_new_analysis(saved_reference,monkeypatch):
    _,value,_,_,_=saved_reference;_,path,record=previous_moved_result(saved_reference)
    monkeypatch.setattr(base,'_read_inputs',lambda *a,**kw:pytest.fail('No decoder on old reopen'))
    assert base.read_result(value,path)==record
    shared=base.shareable_counts(record)
    assert shared['profile']==fine.PREVIOUS_PROFILE and shared['fine_gate_counts']==record['fine_gate_counts']


def test_gui_reruns_previous_nonzero_fine_result_from_original_frame_geometry(saved_reference,qapp):
    from mcm_solarcheck.gui.dsm_reference_comparison import DSMReferenceDialog
    _,value,_,key,identity=saved_reference;parent,path,record=previous_moved_result(saved_reference);before=path.read_bytes()
    dialog=DSMReferenceDialog(value,key,identity);dialog.show();dialog._load(path)
    assert dialog.refine_button.isEnabled() and 'ursprünglichen Rahmenbericht' in dialog.refine_button.toolTip()
    dialog.refine_button.click();deadline=time.monotonic()+40
    while dialog.process is not None and time.monotonic()<deadline:QTest.qWait(20);qapp.processEvents()
    assert dialog.process is None and dialog.report['profile']==fine.PROFILE,dialog.status.text()
    assert dialog.report['parent_file']==parent.name and dialog.report['parent_file']!=path.name
    assert dialog.report['proposals']==record['proposals'] and path.read_bytes()==before
    assert not dialog.refine_button.isEnabled()
    dialog.copy.click();shared=json.loads(qapp.clipboard().text())
    assert shared['profile']==fine.PROFILE and sum(shared['fine_gate_counts'].values())==len(record['proposals'])
    dialog._load(dialog.loaded_path);assert dialog.report['profile']==fine.PROFILE
    dialog.close()
