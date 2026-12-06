"""Synthetic numeric reopening; no Torch, JPEG decode or real model required."""
from copy import deepcopy
import json
from pathlib import Path
import importlib.util
import sys
import pytest
from PIL import Image
from mcm_solarcheck.services import cvut_yolo_frame_comparison as frames


def runner():
    p=Path(__file__).resolve().parents[1]/'scripts/MCM_SolarCheck_CVUT_YOLO_PRUEFUNG.py'
    spec=importlib.util.spec_from_file_location('frame_runner',p)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    return module


def report():
    entry=runner();rows=[]
    for case in frames.CASES:
        metrics={method:{threshold:dict(reference_instances=2,predictions=1,
            matched_instances=1,additional_predictions=0,missed_references=1,AP=.5)
            for threshold in ('iou050','iou075')} for method in frames.METHODS}
        diag=dict(profile=frames.module_frames.PROFILE,input_proposals=1,refined=1,
            unchanged=0,rejected_nodata=0,confidence_changed=False,source_pixels_changed=False)
        rows.append(dict(public_case=case,width=5280,height=3956,metrics=metrics,frame_diagnostics=diag))
    return entry.sealed(dict(check=frames.CHECK,status='finished_public_research_not_production',
        profile=frames.PROFILE,images=rows,totals=frames.totals(rows),pair_registered=False,**{k:False for k in entry.FALSE_FLAGS}))


def test_saved_frame_comparison_reopens_identically_without_decoder_or_inference(tmp_path,monkeypatch):
    entry=runner();value=report();path=tmp_path/'public-frame.json';path.write_text(json.dumps(value),encoding='utf-8')
    monkeypatch.setattr(Image,'open',lambda *a,**kw:pytest.fail('Reopened pixels'))
    monkeypatch.setattr(frames.inference,'infer',lambda *a,**kw:pytest.fail('Repeated inference'))
    assert entry.show(path)==json.loads(json.dumps(value))


@pytest.mark.parametrize('change', ['population','totals','confidence','references','registration'])
def test_resealed_report_cannot_change_comparison_population_or_claim_confidence(change,tmp_path):
    entry=runner();value=deepcopy(report())
    if change=='population':value['images'][0]['metrics'][frames.METHODS[1]]['iou075']['predictions']+=1
    if change=='totals':value['totals'][frames.METHODS[0]]['iou075']['matched_instances']+=1
    if change=='confidence':value['images'][0]['frame_diagnostics']['confidence_changed']=True
    if change=='references':value['images'][0]['metrics'][frames.METHODS[1]]['iou075']['reference_instances']+=1
    if change=='registration':value['pair_registered']=True
    path=tmp_path/'bad.json';path.write_text(json.dumps(entry.sealed(value)),encoding='utf-8')
    with pytest.raises(ValueError):entry.show(path)
