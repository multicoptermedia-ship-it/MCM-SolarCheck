"""One bounded fine pass on completed native-frame results; no new instances."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import re

import cv2
import numpy as np
import rasterio

from . import dsm_reference_comparison as base
from . import dsm_reference_frame_alignment as alignment
from . import thermal_partial_pv as pv
from .dsm_reference_failure import SearchFailure
from .thermal_partial_comparison import _local,open_partial_comparison,verify_partial_comparison
from .opensfm_dense_continuation import _digest
from ..vision.dsm_reference_modules import prepare_reference,surface_size,_quad,_rails,_boundary_profile
from ..vision.module_frames import refine_frames
from ..vision.detection import ModuleDetection
from ..vision.module_tiles import _supported
from ..vision.polygon_geometry import convex_polygon_iou

CHECK='solarcheck-dsm-frame-fine-alignment-1'
LEGACY_PROFILE='rgb-example-dsm-native-frame-fine-1'
PREVIOUS_PROFILE='rgb-example-dsm-native-frame-fine-2'
PROFILE='rgb-example-dsm-native-frame-fine-3'
COUNTERS=('input_proposals','moved','unchanged','overlap_blocked','ambiguous_outlines','resolved_warnings')
GATES=('no_ridge_fit','already_centered','outside_limits','unsupported_frame','dsm_size',
       'outer_profile','uncentered_frame','invalid_local_geometry','outside_report_window','candidate_proposed')


def _ridge_centre(profile,offsets):
    """Two-sided half-prominence centre, including interpolated thin/soft rails."""
    peak=float(profile.max());left_floor=float(profile[:5].mean());right_floor=float(profile[-5:].mean())
    if min(peak-left_floor,peak-right_floor)<=12:return None
    tops=np.flatnonzero(profile>=peak-2)
    index=int(min(tops,key=lambda i:abs(offsets[i])))
    left_level=(peak+left_floor)/2;right_level=(peak+right_floor)/2
    left=right=index
    while left>0 and profile[left]>=left_level:left-=1
    while right<len(profile)-1 and profile[right]>=right_level:right+=1
    if profile[left]>=left_level or profile[right]>=right_level:return None
    a=offsets[left]+(left_level-profile[left])/(profile[left+1]-profile[left])*(offsets[left+1]-offsets[left])
    b=offsets[right-1]+(profile[right-1]-right_level)/(profile[right-1]-profile[right])*(offsets[right]-offsets[right-1])
    if b-a<.75:return None
    return float((a+b)/2)


def _rail_centres(gray,valid,polygon):
    """Fit four local bright ridges with standard OpenCV robust line fitting."""
    p=np.asarray(polygon,float);lines=[]
    radius=min(6.,float(np.linalg.norm(np.roll(p,-1,axis=0)-p,axis=1).min())*.15)
    offsets=np.arange(-radius,radius+.01,.25)
    for a,b in zip(p,np.roll(p,-1,axis=0)):
        u=(b-a)/np.linalg.norm(b-a);normal=np.array([-u[1],u[0]])
        points=a+np.linspace(.12,.88,32)[:,None]*(b-a)
        q=points[None,:,:]+offsets[:,None,None]*normal
        if np.any(q<0) or np.any(q[:,:,0]>gray.shape[1]-1) or np.any(q[:,:,1]>gray.shape[0]-1):return None
        x,y=np.floor(q[:,:,0]).astype(int),np.floor(q[:,:,1]).astype(int)
        nx,ny=np.minimum(x+1,gray.shape[1]-1),np.minimum(y+1,gray.shape[0]-1)
        if not (valid[y,x]&valid[y,nx]&valid[ny,x]&valid[ny,nx]).all():return None
        values=cv2.remap(gray,q[:,:,0].astype(np.float32),q[:,:,1].astype(np.float32),cv2.INTER_LINEAR).astype(float)
        fitted=[]
        for point,profile in zip(points,values.T):
            centre=_ridge_centre(profile,offsets)
            if centre is not None:fitted.append(point+centre*normal)
        if len(fitted)<24:return None
        vx,vy,cx,cy=cv2.fitLine(np.asarray(fitted,np.float32),cv2.DIST_HUBER,0,.01,.01).ravel()
        direction=np.array([vx,vy],float)
        if abs(float(np.dot(direction,u)))<np.cos(np.deg2rad(3)):return None
        n=np.array([-vy,vx],float);lines.append((n,float(np.dot(n,[cx,cy]))))
    corners=[]
    for i in range(4):
        n1,d1=lines[(i-1)%4];n2,d2=lines[i]
        matrix=np.array([n1,n2])
        if abs(np.linalg.det(matrix))<.1:return None
        corners.append(np.linalg.solve(matrix,[d1,d2]))
    return tuple(tuple(map(float,p)) for p in corners)


def bounded_change(old,new):
    old,new=np.asarray(old,float),np.asarray(new,float)
    a,b=np.roll(old,-1,axis=0)-old,np.roll(new,-1,axis=0)-new
    length=np.linalg.norm(a,axis=1);other=np.linalg.norm(b,axis=1)
    radius=min(8.,float(length.min())*.1)
    if np.max(np.linalg.norm(new-old,axis=1))>radius+.001:return False
    ratio=cv2.contourArea(new.astype(np.float32))/max(1e-6,cv2.contourArea(old.astype(np.float32)))
    return .85<=ratio<=1.15 and np.all(np.sum(a*b,axis=1)/(length*other)>=np.cos(np.deg2rad(3)))


def fine_candidate(rgb,heights,valid,transform,polygon,context,confidence,should_cancel,*,gates=None):
    old=ModuleDetection(tuple(map(tuple,polygon)),confidence)
    gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    def checked(seed):
        q=_rail_centres(gray,valid,seed)
        if should_cancel():raise KeyboardInterrupt
        if q is None:return 'no_ridge_fit',old.polygon_px
        if np.max(np.linalg.norm(np.asarray(q)-old.polygon_px,axis=1))<.25:return 'already_centered',old.polygon_px
        if not bounded_change(old.polygon_px,q):return 'outside_limits',old.polygon_px
        try:
            p=_quad(q,rgb.shape[:2])
            if not _supported(q,valid) or not _rails(gray,p):return 'unsupported_frame',old.polygon_px
            size,_=surface_size(p,heights,valid,transform)
            if max(abs(a/b-1) for a,b in zip(size,context.size))>.15:return 'dsm_size',old.polygon_px
            strong,internal=alignment.boundary_evidence(gray,p,context,valid)
            if not strong or internal:return 'outer_profile',old.polygon_px
            # All four lines must sit on ridges, not merely near another rail.
            for a,b in zip(p,np.roll(p,-1,axis=0)):
                sample=_boundary_profile(gray,a,b,p.mean(0),valid)
                if sample is None:return 'unsupported_frame',old.polygon_px
                center=sample[17:20].mean()
                if min(center-sample[12:15].mean(),center-sample[22:25].mean())<=10:return 'uncentered_frame',old.polygon_px
            return 'candidate_proposed',q
        except ValueError:
            return 'invalid_local_geometry',old.polygon_px
    # A wider line search can jump to a brighter neighbour before fine fitting.
    # Prefer the original outline; both starts use the same original-relative gates.
    reason,q=checked(old.polygon_px)
    if reason not in ('candidate_proposed','already_centered'):
        candidates,_=refine_frames(rgb,(old,),valid_pixels=valid,should_cancel=should_cancel,minimum_supported_edges=1)
        reason,q=checked(candidates[0].polygon_px)
    if gates is not None:gates[reason]+=1
    return q


def _conflicts(polygon,original,index,polygons):
    p=np.asarray(polygon);lo,hi=p.min(0),p.max(0)
    blocked=ambiguous=False
    for j,other in enumerate(polygons):
        if j==index:continue
        o=np.asarray(other)
        if np.any(hi<o.min(0)) or np.any(lo>o.max(0)):continue
        iou=convex_polygon_iou(polygon,other)
        a,b=cv2.contourArea(p.astype(np.float32)),cv2.contourArea(o.astype(np.float32))
        overlap=iou*(a+b)/(1+iou)/max(1e-6,min(a,b))
        if overlap>.15:
            ambiguous=True
            previous=convex_polygon_iou(original,other)
            old_area=cv2.contourArea(np.asarray(original,np.float32))
            old_overlap=previous*(old_area+b)/(1+previous)/max(1e-6,min(old_area,b))
            blocked|=old_overlap<=.15 or iou>previous+.02
    return blocked,ambiguous


def _counts(comparison,parent,proposals):
    existing=base._saved_polygons(comparison,pv.load_module_review(comparison)[0][parent['region_key']],parent.get('scope') is not None)
    return dict(candidate_outlines=len(proposals),additional_vs_saved=sum(not any(convex_polygon_iou(p['polygon_px'],old)>.5 for old in existing) for p in proposals),reference_excluded=True)


def fine_saved_report(source,report_path,*,run_token,should_cancel=lambda:False,progress=lambda d,t:None):
    if not isinstance(run_token,str) or not re.fullmatch('[a-f0-9]{32}',run_token):raise SearchFailure('RUN_TOKEN')
    comparison=open_partial_comparison(source);report_path=_local(report_path)
    if report_path.parent!=comparison.folder or report_path.stat().st_size>2_000_000:raise SearchFailure('FRAME_PARENT')
    raw=json.loads(report_path.read_text(encoding='utf-8'))
    if not isinstance(raw,dict) or raw.get('check')!=alignment.CHECK:raise SearchFailure('FRAME_PARENT')
    parent=base.read_result(comparison,report_path);review_hash=pv.module_review_fingerprint(comparison)
    examples=parent.get('references') or [dict(region_key=parent['region_key'],reference_id=parent['reference_id'],polygon_px=parent['reference_polygon_px'])]
    contexts=[];seeds=[]
    for example in examples:
        if should_cancel():raise KeyboardInterrupt
        region,seed=base._reference(comparison,example['region_key'],example['reference_id'])
        inputs=base._read_inputs(comparison.rgb_path,Path(parent['dsm_path']),region['window'],seed,'m')
        contexts.append(prepare_reference(*inputs,should_cancel=should_cancel));seeds.append(seed)
    with rasterio.open(comparison.rgb_path) as raster:width,height=raster.width,raster.height
    proposals=deepcopy(parent['proposals']);polygons=[p['polygon_px'] for p in proposals]
    counters=dict.fromkeys(COUNTERS,0);counters['input_proposals']=len(proposals);gates=dict.fromkeys(GATES,0)
    for index,item in enumerate(proposals):
        if should_cancel():raise KeyboardInterrupt
        old=np.asarray(item['polygon_px'],float);reference=item.get('reference_index',0)
        lo=np.maximum(0,np.floor(old.min(0)-40).astype(int));hi=np.minimum([width,height],np.ceil(old.max(0)+40).astype(int)+1)
        if np.any(hi-lo>2048):raise SearchFailure('RGB_WINDOW')
        window=tuple(map(int,(*lo,*(hi-lo))))
        rgb,z,valid,transform,_=base._read_inputs(comparison.rgb_path,Path(parent['dsm_path']),window,seeds[reference],'m',allow_empty=True)
        q=(np.asarray(fine_candidate(rgb,z,valid,transform,old-lo,contexts[reference],item['similarity'],should_cancel,gates=gates))+lo).tolist()
        moved=not np.allclose(q,old,atol=.01,rtol=0)
        if moved:
            try:_quad(np.asarray(q)-parent['window'][:2],(parent['window'][3],parent['window'][2]))
            except ValueError:
                moved=False;gates['candidate_proposed']-=1;gates['outside_report_window']+=1
        if moved:
            blocked,ambiguous=_conflicts(q,old,index,polygons)
            if blocked or any(convex_polygon_iou(q,e['polygon_px'])>.2 for e in examples):
                counters['overlap_blocked']+=1;moved=False
            else:
                item['polygon_px']=q;item['boundary_review_required']=ambiguous;polygons[index]=q
        counters['moved' if moved else 'unchanged']+=1
        progress(index+1,len(proposals))
    verify_partial_comparison(comparison)
    if (pv.module_review_fingerprint(comparison)!=review_hash or _digest(_local(parent['dsm_path']),should_cancel)[0]!=parent['dsm_sha256']
            or base.read_result(comparison,report_path)['report_sha256']!=parent['report_sha256']):raise SearchFailure('SOURCE_CHANGED')
    counters.update(ambiguous_outlines=sum(p['boundary_review_required'] for p in proposals),
        resolved_warnings=sum(a['boundary_review_required'] and not b['boundary_review_required'] for a,b in zip(parent['proposals'],proposals)))
    record=deepcopy(parent);record.update(check=CHECK,profile=PROFILE,run_id=run_token,proposals=proposals,
        parent_file=report_path.name,parent_report_sha256=parent['report_sha256'],frame_fine_alignment=counters,fine_gate_counts=gates)
    record['counts']=_counts(comparison,parent,proposals)
    record['diagnostics']['boundary_ambiguous_indices']=[i for i,p in enumerate(proposals) if p['boundary_review_required']]
    record['diagnostics']['whole_module_selection']['ambiguous_outlines']=counters['ambiguous_outlines']
    record['runtime']=dict(numpy=np.__version__,opencv=cv2.__version__,rasterio=rasterio.__version__)
    for key,path in [('fine_alignment',Path(__file__)),('fine_frame_lines',Path(__file__).parents[1]/'vision/module_frames.py')]:record['source_sha256'][key]=sha256(path.read_bytes()).hexdigest()
    return alignment._write(comparison,record,run_token,should_cancel)


def read_result(comparison,path,record):
    if (record.get('profile') not in (PROFILE,PREVIOUS_PROFILE,LEGACY_PROFILE) or record.get('report_sha256')!=base._seal(record)
            or not re.fullmatch('[a-f0-9]{32}',str(record.get('run_id')))
            or not re.fullmatch('dsm-reference-[a-f0-9]{32}\\.LOCAL\\.json',str(record.get('parent_file')))):
        raise ValueError('Ungueltige Feinjustierung.')
    parent_path=path.parent/record['parent_file']
    if parent_path==path or parent_path.stat().st_size>2_000_000:raise ValueError('Ungueltiger Ausgangsbericht.')
    raw=json.loads(parent_path.read_text(encoding='utf-8'))
    if not isinstance(raw,dict) or raw.get('check')!=alignment.CHECK:raise ValueError('Nur eine Feinjustierung nach Rahmenpruefung.')
    parent=base.read_result(comparison,parent_path)
    dynamic={'check','profile','run_id','report_sha256','parent_file','parent_report_sha256','proposals','counts','diagnostics','source_sha256','runtime'}
    extra={'frame_fine_alignment'} if record['profile']==LEGACY_PROFILE else {'frame_fine_alignment','fine_gate_counts'}
    if (record.get('parent_report_sha256')!=parent['report_sha256'] or set(record)!=set(parent)|extra
            or any(record[k]!=v for k,v in parent.items() if k not in dynamic)):raise ValueError('Ausgangszuordnung veraendert.')
    if (not isinstance(record['runtime'],dict) or set(record['runtime'])!={'numpy','opencv','rasterio'}
            or any(not isinstance(v,str) or not 1<=len(v)<=64 for v in record['runtime'].values())):raise ValueError('Ungueltige Laufzeitversionen.')
    hashes=record['source_sha256']
    if (not isinstance(hashes,dict) or set(hashes)!=set(parent['source_sha256'])|{'fine_alignment','fine_frame_lines'}
            or any(hashes[k]!=v for k,v in parent['source_sha256'].items())
            or any(not isinstance(v,str) or not re.fullmatch('[a-f0-9]{64}',v) for v in hashes.values())):raise ValueError('Ungueltige Quellbelege.')
    c=record['frame_fine_alignment'];proposals=record['proposals'];window=parent['window'];lo=np.asarray(window[:2]);shape=(window[3],window[2])
    if (not isinstance(c,dict) or set(c)!=set(COUNTERS) or any(type(v) is not int or not 0<=v<=2000 for v in c.values())
            or not isinstance(proposals,list) or len(proposals)!=len(parent['proposals']) or c['input_proposals']!=len(proposals)
            or c['moved']+c['unchanged']!=len(proposals) or c['overlap_blocked']>c['unchanged']):raise ValueError('Ungueltige Feinzaehler.')
    if record['profile']!=LEGACY_PROFILE:
        gates=record['fine_gate_counts']
        if (not isinstance(gates,dict) or set(gates)!=set(GATES) or any(type(v) is not int or not 0<=v<=2000 for v in gates.values())
                or sum(gates.values())!=len(proposals) or gates['candidate_proposed']!=c['moved']+c['overlap_blocked']):raise ValueError('Ungueltige Pruefstufenzaehler.')
    moved=resolved=0;examples=parent.get('references') or [dict(polygon_px=parent['reference_polygon_px'])]
    polygons=[p['polygon_px'] for p in parent['proposals']]
    for index,(original,p) in enumerate(zip(parent['proposals'],proposals)):
        if (not isinstance(p,dict) or set(p)!=set(original) or any(p[k]!=v for k,v in original.items() if k not in ('polygon_px','boundary_review_required'))
                or type(p['boundary_review_required']) is not bool):raise ValueError('Vorschlagsidentitaet veraendert.')
        q=_quad(np.asarray(p['polygon_px'])-lo,shape);old=np.asarray(original['polygon_px'])-lo
        changed=not np.allclose(q,old,atol=.01,rtol=0);moved+=changed
        if changed and (not bounded_change(old,q) or any(convex_polygon_iou(p['polygon_px'],e['polygon_px'])>.2 for e in examples)):raise ValueError('Ungueltige Feinbewegung.')
        if changed:
            blocked,ambiguous=_conflicts(p['polygon_px'],original['polygon_px'],index,polygons)
            if blocked or p['boundary_review_required']!=ambiguous:raise ValueError('Neue Ueberlappung.')
            polygons[index]=p['polygon_px']
        if not changed and p['boundary_review_required']!=original['boundary_review_required']:raise ValueError('Warnung ohne Bildbewegung veraendert.')
        resolved+=original['boundary_review_required'] and not p['boundary_review_required']
    expected=deepcopy(parent['diagnostics']);indices=[i for i,p in enumerate(proposals) if p['boundary_review_required']]
    expected['boundary_ambiguous_indices']=indices;expected['whole_module_selection']['ambiguous_outlines']=len(indices)
    if (record['diagnostics']!=expected or record['counts']!=_counts(comparison,parent,proposals)
            or c['moved']!=moved or c['ambiguous_outlines']!=len(indices) or c['resolved_warnings']!=resolved):raise ValueError('Ungueltiges Feinergebnis.')
    return record
