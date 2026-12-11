"""Context repair preserves provenance, old reports and the local worker route."""
from copy import deepcopy
import json
from pathlib import Path

import numpy as np
import pytest
from PySide6.QtCore import QProcess
from PySide6.QtWidgets import QFileDialog, QLabel, QInputDialog

from test_cvut_yolo_local_comparison import manifest
from test_gui_pv_model_comparison import reviewed
from test_gui_thermal_partial_pv import qapp, dispose_windows
from test_thermal_partial_pv import module_scene
from test_thermal_partial_comparison import scene
from test_opensfm_sparse_bridge import sparse_source
from mcm_solarcheck.vision import cvut_yolo_context_detector as context
from mcm_solarcheck.vision import cvut_yolo_module_detector as yolo
from mcm_solarcheck.vision.detection import ModuleDetection
from mcm_solarcheck.services import thermal_partial_model_comparison as evaluation
from mcm_solarcheck.services import thermal_partial_pv as pv
from mcm_solarcheck.gui.thermal_partial_pv import PartialThermalPVReviewDialog


def box(left, top, width, height, confidence=.8):
    return ModuleDetection(((left,top),(left+width,top),(left+width,top+height),(left,top+height)),confidence)


def stage(count):
    return dict(model_score_threshold=.25,box_nms_iou=.7,tiles_total=1,tiles_processed=1,
        post_nms_instances=count,accepted_outlines=count,rejected_empty_or_small=0,
        rejected_boundary=0,rejected_fill=0,rejected_geometry_or_duplicate=0,
        rejected_internal_edge=0,rejected_tile_nodata_or_outside=0,
        rejected_cross_tile_geometry_or_duplicate=0,output_outlines=count)


def description(variant='s'):
    other='n' if variant=='s' else 's'
    return dict(provider='CVUT / published RGB YOLOv8'+variant,model_version='fixture-context',
        profile=yolo.PROFILE,variant=variant,comparison_mode=context.MODE,
        preprocessing=context.INPUT_PROFILE,production_approved=False,
        weights_sha256=yolo.reference.PUBLIC_RGB[variant][1],partner_variant=other,
        partner_weights_sha256=yolo.reference.PUBLIC_RGB[other][1])


def record():
    own=(box(80.,80.,80.,50.),)
    found,selection=context.repair_context((),own,own,760,560)
    data=dict(base=stage(0),context=stage(1),partner_context=stage(1),selection=selection)
    data['base'].update(post_nms_instances=15,rejected_boundary=15)
    return dict(model=description(),counts=dict(candidate_outlines=1),
        diagnostics=dict(check='yolo-context-comparison-counts-1',inference=data,
            filtering=dict(input_outlines=1,after_geometry_and_duplicates=1,rejected_rgb_nodata=0,final_outlines=1)))


def test_context_replaces_overlapping_fragments_and_keeps_unconflicted_base_without_boost():
    partial=box(20.,20.,50.,80.,.99)
    untouched=box(220.,220.,40.,40.,.85)
    whole=box(20.,20.,100.,80.,.6)
    isolated=box(220.,20.,40.,40.,.7)
    found,counts=context.repair_context((partial,untouched),(whole,isolated),
        (box(21.,20.,100.,80.,.95),isolated),300,300)
    assert len(found)==2 and any(d is whole for d in found) and any(d is untouched for d in found)
    assert whole.confidence==.6 and found[1].polygon_px==whole.polygon_px
    assert counts['paired_context']==2 and counts['context_selected']==1
    assert counts['base_replaced']==1 and counts['base_retained']==1
    assert counts['empty_base_fallback'] is False


def test_empty_result_recovers_only_paired_context_and_never_averages_corners():
    own=box(20.,20.,100.,80.,.6)
    found,counts=context.repair_context((),(own,),(box(21.,20.,100.,80.,.95),),300,300)
    assert len(found)==1 and found[0] is own and counts['empty_base_fallback'] is True
    assert context.repair_context((),(own,),(box(180.,180.,30.,30.),),300,300)[0]==()


def test_one_partner_confirms_at_most_one_context_polygon():
    a,b=box(20.,20.,100.,80.),box(22.,20.,100.,80.)
    found,counts=context.repair_context((),(a,b),(a,),300,300)
    assert counts['paired_context']==1 and len(found)==1 and found[0] is a


@pytest.mark.parametrize('bad', [dict(width=True),dict(height=0),dict(base=[]),
    dict(own_context=(box(-1.,20.,100.,80.),)),dict(partner_context=(object(),))])
def test_unbounded_or_invalid_context_input_is_rejected(bad):
    args=dict(base=(),own_context=(),partner_context=(),width=300,height=300)
    args.update(bad)
    with pytest.raises(ValueError):context.repair_context(**args)


def test_adapter_uses_one_base_and_two_larger_context_views_without_reference_labels(monkeypatch,tmp_path):
    calls=[];own=box(80.,80.,80.,50.)
    class Model:
        def __init__(self,path):
            self.variant='s' if 'yolov8s-' in Path(path).name else 'n'
            self.root=tmp_path;self.description=description(self.variant)
            self._weights=self._expected=None
        def detect_array(self,bgr):
            calls.append((self.variant,1024));self.last_yolo_diagnostics=stage(0);return ()
        def _detect_array_tiles(self,bgr,*,native_tile_size):
            calls.append((self.variant,native_tile_size));self.last_yolo_diagnostics=stage(1);return (own,)
    monkeypatch.setattr(context,'CVUTYoloModuleDetector',Model)
    checks=[]
    monkeypatch.setattr(context,'checked_bytes',lambda *args:checks.append(args))
    model=context.CVUTYoloContextDetector(tmp_path/'cvut-yolov8s-rgb.LOCAL.json')
    source=np.zeros((560,760,3),np.uint8);before=source.copy()
    assert model.detect_array(source)==(own,)
    assert calls==[('s',1024),('s',2048),('n',2048)]
    assert np.array_equal(source,before) and model.last_yolo_context_diagnostics['base']['output_outlines']==0
    assert len(checks)==2
    assert model.description['preprocessing']==context.INPUT_PROFILE


def test_context_counters_explain_boundary_fallback_and_have_own_report_name():
    value=record();copied=evaluation.shareable_counts(value)
    assert copied['model_kind']=='published_yolov8s_rgb_context_consensus'
    assert copied['input_profile']==context.INPUT_PROFILE
    assert copied['diagnostics']['inference']['base']['rejected_boundary']==15
    assert copied['diagnostics']['inference']['selection']['empty_base_fallback'] is True
    assert evaluation.state_for_model(value['model'])=='pv-yolov8s-context-model-comparison.LOCAL.json'
    assert evaluation.state_for_model(dict(profile=yolo.PROFILE,variant='s'))=='pv-yolov8s-model-comparison.LOCAL.json'


@pytest.mark.parametrize('change', ['private_field','false_pair_count','false_output','bool_count',
    'false_fallback','multiple_context_tiles','wrong_final','missing_context','model_mode'])
def test_corrupt_or_private_context_counters_are_rejected(change):
    value=record();data=value['diagnostics'];selection=data['inference']['selection']
    if change=='private_field':selection['source_path']='private'
    elif change=='false_pair_count':selection['paired_context']=2
    elif change=='false_output':selection['output_proposals']=0
    elif change=='bool_count':selection['base_proposals']=False
    elif change=='false_fallback':selection['empty_base_fallback']=False
    elif change=='multiple_context_tiles':data['inference']['context'].update(tiles_total=2,tiles_processed=2)
    elif change=='wrong_final':data['filtering']['final_outlines']=0
    elif change=='missing_context':data['inference'].pop('context')
    elif change=='model_mode':value['model']['comparison_mode']='unknown'
    with pytest.raises(ValueError):evaluation.shareable_counts(value)


@pytest.mark.parametrize('variant',['n','s'])
def test_gui_context_button_routes_to_ready_worker_without_changing_normal_start(module_scene,qapp,monkeypatch,tmp_path,variant):
    _,value=module_scene;reviewed(value);path,_,python=manifest(tmp_path,variant);calls=[]
    monkeypatch.setattr(QFileDialog,'getOpenFileName',lambda *a,**k:(str(path),''))
    monkeypatch.setattr(QProcess,'start',lambda self,program,args:calls.append((program,args)))
    dialog=PartialThermalPVReviewDialog(value)
    dialog.model_context.click()
    assert calls[0][0]==str(python) and '--yolo-context-consensus' in calls[0][1]
    dialog._model_finished(2,QProcess.ExitStatus.CrashExit)
    dialog.model_start.click()
    assert '--yolo-context-consensus' not in calls[1][1]
    dialog._model_finished(2,QProcess.ExitStatus.CrashExit);dialog.close()


def test_context_save_display_copy_and_reopen_preserve_old_results_and_sources(module_scene,qapp,monkeypatch,tmp_path):
    source,value=module_scene;reviewed(value);path,_,_=manifest(tmp_path,'s')
    old=value.folder/'pv-yolov8s-model-comparison.LOCAL.json';old.write_bytes(b'old-standard-result')
    originals={p:p.read_bytes() for p in (old,value.rgb_path,value.thermal_path,value.folder/pv.STATE,source/'job.json')}
    class SyntheticContext:
        def __init__(self,path):self.name='synthetic-context';self.description=description()
        def detect_array(self,bgr):
            self.last_yolo_context_diagnostics=record()['diagnostics']['inference']
            return (box(80.,80.,80.,50.),)
    monkeypatch.setattr(context,'CVUTYoloContextDetector',SyntheticContext)
    report=evaluation.compare_saved_region(source,path,pv.region_key((20,20,760,560)),context_consensus=True)
    target=value.folder/evaluation.state_for_model(report['model']);saved=target.read_bytes()
    assert evaluation.read_model_comparison(value,target)[0]==json.loads(json.dumps(report))
    monkeypatch.setattr(context,'CVUTYoloContextDetector',lambda *a:pytest.fail('Reopen must not infer'))
    monkeypatch.setattr(QInputDialog,'getItem',lambda *a,**k:('YOLOv8s – erweiterter Bildkontext',True))
    dialog=PartialThermalPVReviewDialog(value);dialog.model_open.click()
    result=dialog._model_dialog
    assert 'Erweiterter Bildkontext' in result.findChild(QLabel,'partial_pv_diagnostics').text()
    result.copy_counts.click();copied=json.loads(qapp.clipboard().text())
    assert copied['candidate_outlines']==1 and copied['training_started'] is False
    assert str(source) not in qapp.clipboard().text()
    result.close();dialog.close()
    assert target.read_bytes()==saved and all(p.read_bytes()==raw for p,raw in originals.items())
