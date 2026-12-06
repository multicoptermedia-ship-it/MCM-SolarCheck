"""Read-only native-frame check of a completed DSM report, no new roof search."""
from copy import deepcopy
from pathlib import Path
import json
import re
import os
import tempfile
from hashlib import sha256

import cv2
import numpy as np
import rasterio

from . import dsm_reference_comparison as base
from . import thermal_partial_pv as pv
from .thermal_partial_comparison import _local, open_partial_comparison, verify_partial_comparison
from .opensfm_dense_continuation import _digest
from .dsm_reference_failure import SearchFailure
from .dsm_reference_roof import merge_proposals
from ..vision.dsm_reference_modules import prepare_reference, surface_size, _quad, _rails, _boundary_profile, _profile_similarity
from ..vision.module_frames import refine_frames
from ..vision.detection import ModuleDetection
from ..vision.polygon_geometry import convex_polygon_iou
from ..vision.module_tiles import _supported

CHECK = 'solarcheck-dsm-frame-alignment-1'
PROFILE = 'rgb-example-dsm-native-frame-alignment-1'
COUNTERS = ('input_proposals','moved','unchanged','rejected_internal','excluded_reference',
            'duplicates','output_proposals','ambiguous_outlines','resolved_warnings')


def boundary_evidence(gray, polygon, context, valid):
    profiles=context.profiles
    if not profiles['available']:
        return False,False
    p=np.asarray(polygon,float);differences=[];outer_scores=[]
    for i in profiles['ends']:
        sample=_boundary_profile(gray,p[i],p[(i+1)%4],p.mean(0),valid)
        outer=_profile_similarity(sample,profiles['outer']);inner=_profile_similarity(sample,profiles['inner'])
        if outer is None or inner is None:return False,False
        differences.append(outer-inner);outer_scores.append(outer)
    # Both ends must independently favour real outer rails. A single doubtful
    # end remains unknown; only two clearly internal ends reject the proposal.
    return (min(differences)>.1 and min(outer_scores)>.5,
            max(differences)<-.1)


def align_candidate(rgb, heights, valid, transform, polygon, context, confidence, should_cancel):
    old=ModuleDetection(tuple(map(tuple,polygon)),confidence)
    refined,_=refine_frames(rgb,(old,),valid_pixels=valid,should_cancel=should_cancel)
    gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    def checked(p):
        p=_quad(p,rgb.shape[:2])
        if not _supported(tuple(map(tuple,p)),valid) or not _rails(gray,p):return False
        size,_=surface_size(p,heights,valid,transform)
        return max(abs(a/b-1) for a,b in zip(size,context.size))<=.15
    chosen=old.polygon_px
    if refined[0].polygon_px!=old.polygon_px:
        try:
            if checked(refined[0].polygon_px):
                before=boundary_evidence(gray,old.polygon_px,context,valid)
                after=boundary_evidence(gray,refined[0].polygon_px,context,valid)
                if after[0] and not after[1] and (not before[0] or _rails(gray,old.polygon_px)):
                    chosen=refined[0].polygon_px
        except ValueError:
            pass
    try:
        supported=checked(chosen)
    except ValueError:
        supported=False
    strong,internal=boundary_evidence(gray,chosen,context,valid)
    return chosen, supported and strong, supported and internal


def _write(comparison, record, token, should_cancel):
    if should_cancel():raise KeyboardInterrupt
    record['report_sha256']=base._seal(record)
    target=comparison.folder/f'dsm-reference-{token}.LOCAL.json'
    fd,name=tempfile.mkstemp(prefix='.dsm-frame-',suffix='.tmp',dir=comparison.folder)
    temporary=Path(name)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as stream:
            json.dump(record,stream,ensure_ascii=False,allow_nan=False)
        if should_cancel():raise KeyboardInterrupt
        if os.name=='nt':temporary.rename(target)
        else:os.link(temporary,target)
    finally:temporary.unlink(missing_ok=True)
    return target,record


def align_saved_report(source, report_path, *, run_token, should_cancel=lambda:False, progress=lambda d,t:None):
    if not isinstance(run_token,str) or not re.fullmatch('[a-f0-9]{32}',run_token):raise SearchFailure('RUN_TOKEN')
    comparison=open_partial_comparison(source);report_path=_local(report_path)
    if report_path.parent!=comparison.folder or report_path.stat().st_size>2_000_000:raise SearchFailure('FRAME_PARENT')
    raw=json.loads(report_path.read_text(encoding='utf-8'))
    if not isinstance(raw,dict) or raw.get('check')==CHECK:raise SearchFailure('FRAME_PARENT')
    parent=base.read_result(comparison,report_path)
    if not parent['diagnostics'].get('whole_module_selection'):raise SearchFailure('FRAME_PARENT')
    review_hash=pv.module_review_fingerprint(comparison)
    examples=parent.get('references') or [dict(region_key=parent['region_key'],reference_id=parent['reference_id'],polygon_px=parent['reference_polygon_px'])]
    contexts=[];seeds=[]
    for example in examples:
        if should_cancel():raise KeyboardInterrupt
        region,seed=base._reference(comparison,example['region_key'],example['reference_id'])
        inputs=base._read_inputs(comparison.rgb_path,Path(parent['dsm_path']),region['window'],seed,'m')
        contexts.append(prepare_reference(*inputs,should_cancel=should_cancel));seeds.append(seed)
    with rasterio.open(comparison.rgb_path) as dataset:width,height=dataset.width,dataset.height
    counters=dict.fromkeys(COUNTERS,0);counters['input_proposals']=len(parent['proposals']);rows=[]
    for index,item in enumerate(parent['proposals']):
        if should_cancel():raise KeyboardInterrupt
        p=np.asarray(item['polygon_px'],float);reference=item.get('reference_index',0)
        margin=40
        lo=np.maximum(0,np.floor(p.min(0)-margin).astype(int));hi=np.minimum([width,height],np.ceil(p.max(0)+margin).astype(int)+1)
        if np.any(hi-lo>2048):raise SearchFailure('RGB_WINDOW')
        window=tuple(map(int,(*lo,*(hi-lo))))
        rgb,heights,valid,transform,_=base._read_inputs(comparison.rgb_path,Path(parent['dsm_path']),window,seeds[reference],'m',allow_empty=True)
        polygon,strong,internal=align_candidate(rgb,heights,valid,transform,p-lo,contexts[reference],item['similarity'],should_cancel)
        polygon=(np.asarray(polygon)+lo).tolist()
        try:_quad(np.asarray(polygon)-parent['window'][:2],(parent['window'][3],parent['window'][2]))
        except ValueError:polygon=p.tolist();strong=internal=False
        if internal:counters['rejected_internal']+=1
        elif any(convex_polygon_iou(polygon,e['polygon_px'])>.2 for e in examples):counters['excluded_reference']+=1
        else:
            counters['moved' if not np.allclose(polygon,p,atol=.01,rtol=0) else 'unchanged']+=1
            row=dict(item,polygon_px=polygon,boundary_review_required=not strong,source_proposal_index=index)
            rows.append(row)
        progress(index+1,len(parent['proposals']))
    proposals,duplicates=merge_proposals(rows,should_cancel,frame_evidence=True)
    counters.update(duplicates=duplicates,output_proposals=len(proposals),
        ambiguous_outlines=sum(p['boundary_review_required'] for p in proposals),
        resolved_warnings=sum(parent['proposals'][p['source_proposal_index']].get('boundary_review_required',False)
            and not p['boundary_review_required'] for p in proposals))
    verify_partial_comparison(comparison)
    if (pv.module_review_fingerprint(comparison)!=review_hash
            or _digest(_local(parent['dsm_path']),should_cancel)[0]!=parent['dsm_sha256']
            or base.read_result(comparison,report_path)['report_sha256']!=parent['report_sha256']):raise SearchFailure('SOURCE_CHANGED')
    record=deepcopy(parent)
    record.update(check=CHECK,profile=PROFILE,run_id=run_token,proposals=proposals,
        parent_file=report_path.name,parent_report_sha256=parent['report_sha256'],frame_alignment=counters)
    record['runtime']=dict(numpy=np.__version__,opencv=cv2.__version__,rasterio=rasterio.__version__)
    existing=base._saved_polygons(comparison,pv.load_module_review(comparison)[0][parent['region_key']],parent.get('scope') is not None)
    record['counts']=dict(candidate_outlines=len(proposals),additional_vs_saved=sum(not any(convex_polygon_iou(p['polygon_px'],old)>.5 for old in existing) for p in proposals),reference_excluded=True)
    d=record['diagnostics'];d['candidate_outlines']=len(proposals)
    d['boundary_ambiguous_indices']=[i for i,p in enumerate(proposals) if p['boundary_review_required']]
    d['whole_module_selection']['ambiguous_outlines']=counters['ambiguous_outlines']
    d['whole_module_selection']['overlap_suppressed']+=duplicates
    d['rejected']['duplicates']+=duplicates;d['rejected']['frame']+=counters['rejected_internal'];d['rejected']['reference']+=counters['excluded_reference']
    for key,path in [('alignment',Path(__file__)),('frame_lines',Path(__file__).parents[1]/'vision/module_frames.py')]:record['source_sha256'][key]=sha256(path.read_bytes()).hexdigest()
    return _write(comparison,record,run_token,should_cancel)


def read_result(comparison, path, record):
    """Strict derived-report provenance; reopening never repeats image analysis."""
    if (record.get('profile')!=PROFILE or record.get('report_sha256')!=base._seal(record)
            or not re.fullmatch('[a-f0-9]{32}',str(record.get('run_id')))
            or not re.fullmatch('dsm-reference-[a-f0-9]{32}\\.LOCAL\\.json',str(record.get('parent_file')))):
        raise ValueError('Ungueltige Rahmenpruefung.')
    parent_path=path.parent/record['parent_file']
    if parent_path==path or parent_path.stat().st_size>2_000_000:raise ValueError('Ungueltiger Ausgangsbericht.')
    parent_raw=json.loads(parent_path.read_text(encoding='utf-8'))
    if not isinstance(parent_raw,dict) or parent_raw.get('check')==CHECK:raise ValueError('Keine verkettete Rahmenpruefung.')
    parent=base.read_result(comparison,parent_path)
    if parent['report_sha256']!=record.get('parent_report_sha256'):raise ValueError('Ausgangsbericht veraendert.')
    dynamic={'check','profile','run_id','report_sha256','proposals','counts','diagnostics','source_sha256','runtime'}
    if (not isinstance(record.get('runtime'),dict) or set(record['runtime'])!={'numpy','opencv','rasterio'}
            or any(not isinstance(v,str) or not 1<=len(v)<=64 for v in record['runtime'].values())):raise ValueError('Ungueltige Laufzeitversionen.')
    if set(record)!=set(parent)|{'parent_file','parent_report_sha256','frame_alignment'} or any(record[k]!=v for k,v in parent.items() if k not in dynamic):raise ValueError('Quellzuordnung veraendert.')
    c=record['frame_alignment'];proposals=record['proposals']
    if (not isinstance(c,dict) or set(c)!=set(COUNTERS) or any(type(v) is not int or not 0<=v<=2000 for v in c.values())
            or c['input_proposals']!=len(parent['proposals']) or not isinstance(proposals,list)
            or len(proposals)!=c['output_proposals'] or c['moved']+c['unchanged']+c['rejected_internal']+c['excluded_reference']!=c['input_proposals']
            or c['output_proposals']+c['duplicates']+c['rejected_internal']+c['excluded_reference']!=c['input_proposals']):raise ValueError('Ungueltige Rahmenzaehler.')
    hashes=record['source_sha256']
    if (not isinstance(hashes,dict) or set(hashes)!=set(parent['source_sha256'])|{'alignment','frame_lines'}
            or any(hashes[k]!=v for k,v in parent['source_sha256'].items())
            or any(not isinstance(v,str) or not re.fullmatch('[a-f0-9]{64}',v) for v in hashes.values())):raise ValueError('Ungueltige Quellbelege.')
    seen=set();window=parent['window'];lo=np.asarray(window[:2]);shape=(window[3],window[2]);examples=parent.get('references') or [dict(polygon_px=parent['reference_polygon_px'])]
    for p in proposals:
        i=p.get('source_proposal_index')
        if type(i) is not int or not 0<=i<len(parent['proposals']) or i in seen:raise ValueError('Ungueltige Vorschlagszuordnung.')
        seen.add(i);original=parent['proposals'][i]
        if set(p)!=set(original)|{'source_proposal_index'} or any(p[k]!=v for k,v in original.items() if k not in ('polygon_px','boundary_review_required')):raise ValueError('Vorschlagseigenschaften veraendert.')
        q=_quad(np.asarray(p['polygon_px'])-lo,shape);old=np.asarray(original['polygon_px'])-lo
        radius=min(24.,float(np.linalg.norm(np.roll(old,-1,axis=0)-old,axis=1).min())*.2)
        ratio=cv2.contourArea(q.astype(np.float32))/max(1e-6,cv2.contourArea(old.astype(np.float32)))
        if (np.max(np.linalg.norm(q-old,axis=1))>radius*1.7+.001 or not .7<=ratio<=1.3
                or type(p['boundary_review_required']) is not bool or any(convex_polygon_iou(p['polygon_px'],e['polygon_px'])>.2 for e in examples)):raise ValueError('Ungueltige Rahmennachfuehrung.')
    expected=deepcopy(parent['diagnostics']);expected['candidate_outlines']=len(proposals);expected['boundary_ambiguous_indices']=[i for i,p in enumerate(proposals) if p['boundary_review_required']]
    expected['whole_module_selection']['ambiguous_outlines']=sum(p['boundary_review_required'] for p in proposals)
    expected['whole_module_selection']['overlap_suppressed']+=c['duplicates'];expected['rejected']['duplicates']+=c['duplicates'];expected['rejected']['frame']+=c['rejected_internal'];expected['rejected']['reference']+=c['excluded_reference']
    existing=base._saved_polygons(comparison,pv.load_module_review(comparison)[0][parent['region_key']],parent.get('scope') is not None)
    counts=dict(candidate_outlines=len(proposals),additional_vs_saved=sum(not any(convex_polygon_iou(p['polygon_px'],old)>.5 for old in existing) for p in proposals),reference_excluded=True)
    if (record['diagnostics']!=expected or record['counts']!=counts or c['ambiguous_outlines']!=expected['whole_module_selection']['ambiguous_outlines']
            or c['resolved_warnings']!=sum(parent['proposals'][p['source_proposal_index']].get('boundary_review_required',False) and not p['boundary_review_required'] for p in proposals)):raise ValueError('Ungueltige Ergebniszuordnung.')
    return record
