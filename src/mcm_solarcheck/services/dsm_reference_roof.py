"""Bounded native RGB/DSM windows using explicitly selected whole examples."""
import numpy as np

from ..vision.dsm_reference_modules import prepare_reference, detect_from_reference
from ..vision.module_tiles import tile_plan
from ..vision.polygon_geometry import convex_polygon_iou
from .dsm_reference_failure import SearchFailure

TILE_SIZE = 2048
MAX_TILES = 1024
MAX_PROPOSALS = 2000
MAX_REFERENCES = 4
SCOPE_KEYS = {'kind', 'tile_size', 'overlap_fraction', 'tiles_total', 'tiles_processed',
              'tiles_without_support', 'tile_edge_discarded', 'cross_tile_duplicates'}


def roof_scope(width, height, reference):
    extent = float(np.ptp(np.asarray(reference,float),axis=0).max())
    size = 512 if extent<=128 else 1024 if extent<=256 else TILE_SIZE
    plan = tile_plan(width, height, sizes=(size,), maximum_tiles=MAX_TILES)
    return plan, dict(kind='whole_rgb', tile_size=size, overlap_fraction=.5,
        tiles_total=len(plan), tiles_processed=0, tiles_without_support=0,
        tile_edge_discarded=0, cross_tile_duplicates=0)


def merge_proposals(rows, should_cancel, *, frame_evidence=False):
    """Spatial NMS of native polygons; confidence is never boosted by repeats."""
    kept, bins = [], {}
    duplicates = 0
    for row in sorted(rows, key=lambda p:(p['boundary_review_required'], -p['similarity'], p['polygon_px'])):
        if should_cancel():
            raise KeyboardInterrupt
        polygon = np.asarray(row['polygon_px'])
        lo, hi = np.floor(polygon.min(0)/256).astype(int), np.floor(polygon.max(0)/256).astype(int)
        cells = [(x,y) for y in range(lo[1],hi[1]+1) for x in range(lo[0],hi[0]+1)]
        nearby = sorted({i for cell in cells for i in bins.get(cell,())})
        conflicts = [(i,convex_polygon_iou(row['polygon_px'],kept[i]['polygon_px'])) for i in nearby]
        def conflict(i,overlap):
            if overlap>.2:return True
            if not frame_evidence:return False
            def area(p):
                p=np.asarray(p,float)
                return abs(float(np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))))/2
            a,b=area(row['polygon_px']),area(kept[i]['polygon_px'])
            return overlap*(a+b)/(1+overlap)>min(a,b)*.15
        conflicts = [(i,v) for i,v in conflicts if conflict(i,v)]
        if conflicts:
            duplicates += 1
            for i, overlap in conflicts:
                if ((not frame_evidence and (overlap < .65 or row['boundary_review_required']))
                        or (frame_evidence and overlap<.65 and (kept[i]['boundary_review_required'] or not row['boundary_review_required']))):
                    kept[i]['boundary_review_required'] = True
            continue
        if len(kept) >= MAX_PROPOSALS:
            raise SearchFailure('SEARCH_BUDGET')
        index = len(kept)
        kept.append(dict(row))
        for cell in cells:
            bins.setdefault(cell,[]).append(index)
    return kept, duplicates


def _compatible_reference(first, other, first_polygon, other_polygon):
    # Compare physical long/short edges and direction, independent of corner order.
    if max(abs(a/b-1) for a,b in zip(sorted(other.size),sorted(first.size)))>.15:
        return False
    def axis(context, polygon):
        p = np.asarray(polygon,float)
        i = int(np.argmax(context.size))
        v = p[(i+1)%4]-p[i]
        return v/np.linalg.norm(v)
    return abs(float(np.dot(axis(first,first_polygon),axis(other,other_polygon))))>=np.cos(np.deg2rad(15))


def search_roof(width, height, reader, reference_inputs, reference_global, *,
                should_cancel=lambda: False, progress=lambda done,total: None, extra_references=()):
    """Read each bounded tile once; apply explicitly chosen whole-module examples."""
    references = [(reference_inputs,reference_global),*extra_references]
    if not 1<=len(references)<=MAX_REFERENCES:
        raise SearchFailure('REFERENCE_GROUP')
    globals_ = [polygon for _,polygon in references]
    largest = max(globals_,key=lambda p:float(np.ptp(np.asarray(p,float),axis=0).max()))
    try:
        plan, scope = roof_scope(width,height,largest)
    except ValueError:
        raise SearchFailure('SEARCH_BUDGET') from None
    contexts = [prepare_reference(*inputs,should_cancel=should_cancel) for inputs,_ in references]
    for context,polygon in zip(contexts[1:],globals_[1:]):
        if not _compatible_reference(contexts[0],context,globals_[0],polygon):
            raise SearchFailure('REFERENCE_GROUP')
    rows = [[] for _ in references]
    total = dict(image_peaks=0, rejected=dict(nodata=0,frame=0,surface=0,reference=0,duplicates=0),
        search_counts=dict(appearance_peaks=0,frame_peaks=0))
    diagnostic = None
    overlaps, evaluations = 0,0
    for tile in plan:
        if should_cancel():
            raise KeyboardInterrupt
        window = (tile.left,tile.top,min(tile.size,width-tile.left),min(tile.size,height-tile.top))
        rgb, heights, valid, transform, _ = reader(window)
        if valid.any():
            for reference_index,(context,reference) in enumerate(zip(contexts,globals_)):
                polygon = np.asarray(reference)-[tile.left,tile.top]
                found, diagnostic = detect_from_reference(rgb,heights,valid,transform,polygon,
                    prepared=context,should_cancel=should_cancel)
                evaluations += 1
                overlaps += diagnostic['whole_module_selection']['overlap_suppressed']
                total['image_peaks'] += diagnostic['image_peaks']
                for key in total['rejected']:
                    total['rejected'][key] += diagnostic['rejected'][key]
                for key in total['search_counts']:
                    total['search_counts'][key] += diagnostic['search_counts'][key]
                uncertain = set(diagnostic['boundary_ambiguous_indices'])
                for index, detection in enumerate(found):
                    p = np.asarray(detection.polygon_px)
                    low,high = p.min(0),p.max(0)
                    if ((tile.left>0 and low[0]<24) or (tile.top>0 and low[1]<24)
                            or (tile.left+window[2]<width and high[0]>window[2]-25)
                            or (tile.top+window[3]<height and high[1]>window[3]-25)):
                        scope['tile_edge_discarded'] += 1
                        continue
                    global_polygon = (p+[tile.left,tile.top]).tolist()
                    if any(convex_polygon_iou(global_polygon,example)>.2 for example in globals_):
                        total['rejected']['reference'] += 1
                        continue
                    row = dict(polygon_px=global_polygon,similarity=detection.confidence,
                        boundary_review_required=index in uncertain)
                    if len(references)>1:
                        row['reference_index'] = reference_index
                    rows[reference_index].append(row)
                if sum(map(len,rows))>20_000:
                    raise SearchFailure('SEARCH_BUDGET')
        else:
            scope['tiles_without_support'] += 1
        scope['tiles_processed'] += 1
        progress(scope['tiles_processed'],scope['tiles_total'])
    if should_cancel():
        raise KeyboardInterrupt
    individual, tile_duplicates = [],0
    for group in rows:
        kept, duplicates = merge_proposals(group,should_cancel)
        individual.extend(kept)
        tile_duplicates += duplicates
    # Preserve the old single-reference path exactly; cross-reference scores are
    # never averaged/boosted and uncertain overlapping hypotheses stay flagged.
    proposals, reference_duplicates = (merge_proposals(individual,should_cancel)
        if len(references)>1 else (individual,0))
    scope['cross_tile_duplicates'] = tile_duplicates
    if diagnostic is None:
        raise SearchFailure('REFERENCE_NODATA')
    diagnostic.update(total)
    diagnostic['reference_surface_edges_m'] = list(contexts[0].size)
    diagnostic['reference_dsm_fit_rmse_m'] = contexts[0].residual
    diagnostic['frame_search_supported'] = all(c.kernel is not None for c in contexts)
    diagnostic['rejected']['duplicates'] += tile_duplicates+reference_duplicates
    diagnostic['candidate_outlines'] = len(proposals)
    diagnostic['boundary_ambiguous_indices'] = [i for i,p in enumerate(proposals) if p['boundary_review_required']]
    diagnostic['whole_module_selection'] = dict(profiles_available=all(c.profiles['available'] for c in contexts),
        overlap_suppressed=overlaps+tile_duplicates+reference_duplicates,
        ambiguous_outlines=len(diagnostic['boundary_ambiguous_indices']))
    if len(references)>1:
        diagnostic['reference_search'] = dict(references_used=len(references),
            tile_reference_evaluations=evaluations, cross_reference_duplicates=reference_duplicates)
    return proposals,diagnostic,scope
