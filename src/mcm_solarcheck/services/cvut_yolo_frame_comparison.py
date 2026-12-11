"""Separate public native-frame comparison, preserving previous report schemas."""
from io import BytesIO
import json
import zipfile
import numpy as np
from .pvis_public_training_data import fingerprint
from .cvut_yolo_tiled_comparison import CASES, COUNTS, score_coco
from ..vision import cvut_yolo_validation as inference, module_frames
from ..vision.cvut_yolo_outlines import projective_outlines
from ..vision.module_tiles import detect_tiles

CHECK = 'solarcheck-cvut-yolo-native-frame-comparison-1'
METHODS = ('baseline1024', 'frame_refined1024')
PROFILE = dict(id='public033-native-rgb-frame-comparison-1', cases=CASES,
    frame_profile=module_frames.PROFILE, evaluation='COCO_mask_IoU50_75_maxdet5000',
    reference_labels_used_for_refinement=False, independent_test=False)


def compare(torch, model, source, manifest, audit, *, should_cancel=lambda: False):
    from PIL import Image
    if should_cancel(): raise KeyboardInterrupt
    archive_path=source/audit.VALIDATION.name
    audit.inspect_station(archive_path,audit.VALIDATION)
    selected={r['sample_id']:i+1 for i,r in enumerate(
        [r for r in manifest['samples'] if r['split']=='validation'])}
    rows=[]
    with zipfile.ZipFile(archive_path) as archive:
        coco=json.loads(archive.read(audit.VALIDATION.prefix+'instances.json'))
        images=sorted((selected[fingerprint(dict(station='033',image_id=im['id']))],im)
            for im in coco['images'] if selected.get(fingerprint(dict(station='033',image_id=im['id']))) in CASES)
        if [case for case,_ in images]!=list(CASES):raise ValueError('Fixed033 population differs')
        for case,image in images:
            if should_cancel():raise KeyboardInterrupt
            if (image['width'],image['height'])!=(5280,3956):raise ValueError('Native033 dimensions differ')
            name=image['file_name'];name=name if name.startswith('images/') else 'images/'+name
            if '..' in name.split('/') or '\\' in name:raise ValueError('Unexpected public member')
            with Image.open(BytesIO(archive.read(audit.VALIDATION.prefix+name))) as photo:
                if photo.mode!='RGB' or photo.size!=(5280,3956):raise ValueError('Public RGB differs')
                rgb=np.array(photo)
            def detector(pixels):
                boxes,masks,scores=inference.infer(torch,model,pixels)
                return projective_outlines(boxes,masks,scores)[1]
            baseline,_=detect_tiles(rgb,detector,sizes=(1024,),should_cancel=should_cancel)
            refined,diagnostics=module_frames.refine_frames(rgb,baseline,should_cancel=should_cancel)
            annotations=[a for a in coco['annotations'] if a['image_id']==image['id']]
            metrics={name:score_coco(image,coco['categories'],annotations,detections)
                for name,detections in zip(METHODS,(baseline,refined))}
            rows.append(dict(public_case=case,width=5280,height=3956,metrics=metrics,frame_diagnostics=diagnostics))
    if should_cancel():raise KeyboardInterrupt
    return dict(check=CHECK,profile=PROFILE,images=rows,totals=totals(rows),pair_registered=False)


def totals(rows):
    return {method:{threshold:{k:sum(r['metrics'][method][threshold][k] for r in rows)
        for k in COUNTS} for threshold in ('iou050','iou075')} for method in METHODS}


def verify_report(value):
    rows=value.get('images')
    if (value.get('profile')!=json.loads(json.dumps(PROFILE)) or value.get('pair_registered') is not False or not isinstance(rows,list)
            or [r.get('public_case') for r in rows]!=list(CASES)):
        raise ValueError('Native frame comparison identity differs')
    for row in rows:
        if (row.get('width'),row.get('height'))!=(5280,3956) or set(row.get('metrics',{}))!=set(METHODS):
            raise ValueError('Native frame dimensions or methods differ')
        diag=row.get('frame_diagnostics',{})
        if (diag.get('profile')!=module_frames.PROFILE or diag.get('confidence_changed') is not False
                or diag.get('source_pixels_changed') is not False
                or any(type(diag.get(k)) is not int or not 0<=diag[k]<=5000
                    for k in ('input_proposals','refined','unchanged','rejected_nodata'))
                or diag['refined']+diag['unchanged']!=diag['input_proposals']):
            raise ValueError('Native frame diagnostics differ')
        for threshold in ('iou050','iou075'):
            for method in METHODS:
                m=row['metrics'][method][threshold]
                if (any(type(m.get(k)) is not int or not 0<=m[k]<=5000 for k in COUNTS)
                        or m['matched_instances']+m['missed_references']!=m['reference_instances']
                        or m['matched_instances']+m['additional_predictions']!=m['predictions']
                        or m['predictions']!=diag['input_proposals']
                        or m['reference_instances']!=row['metrics'][METHODS[0]][threshold]['reference_instances']
                        or m.get('AP') is not None and (not isinstance(m['AP'],(int,float)) or not 0<=m['AP']<=1)):
                    raise ValueError('Native frame population differs')
    if value.get('totals')!=totals(rows):raise ValueError('Native frame totals differ')
    return value
