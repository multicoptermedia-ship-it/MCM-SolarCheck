"""Bounded native RGB/DSM windows using one unchanged whole-module example."""
import numpy as np

from ..vision.dsm_reference_modules import prepare_reference, detect_from_reference
from ..vision.module_tiles import tile_plan
from ..vision.polygon_geometry import convex_polygon_iou
from .dsm_reference_failure import SearchFailure

TILE_SIZE = 2048
MAX_TILES = 1024
MAX_PROPOSALS = 2000
SCOPE_KEYS = {'kind', 'tile_size', 'overlap_fraction', 'tiles_total', 'tiles_processed',
              'tiles_without_support', 'tile_edge_discarded', 'cross_tile_duplicates'}


def roof_scope(width, height, reference):
    extent = float(np.ptp(np.asarray(reference,float),axis=0).max())
    size = 512 if extent<=128 else 1024 if extent<=256 else TILE_SIZE
    plan = tile_plan(width, height, sizes=(size,), maximum_tiles=MAX_TILES)
    return plan, dict(kind='whole_rgb', tile_size=size, overlap_fraction=.5,
        tiles_total=len(plan), tiles_processed=0, tiles_without_support=0,
        tile_edge_discarded=0, cross_tile_duplicates=0)


def merge_proposals(rows, should_cancel):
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
        conflicts = [(i,v) for i,v in conflicts if v>.2]
        if conflicts:
            duplicates += 1
            for i, overlap in conflicts:
                if overlap < .65 or row['boundary_review_required']:
                    kept[i]['boundary_review_required'] = True
            continue
        if len(kept) >= MAX_PROPOSALS:
            raise SearchFailure('SEARCH_BUDGET')
        index = len(kept)
        kept.append(dict(row))
        for cell in cells:
            bins.setdefault(cell,[]).append(index)
    return kept, duplicates


def search_roof(width, height, reader, reference_inputs, reference_global, *,
                should_cancel=lambda: False, progress=lambda done,total: None):
    """Reader supplies at most 2048² native RGB/height/support pixels at a time."""
    try:
        plan, scope = roof_scope(width,height,reference_global)
    except ValueError:
        raise SearchFailure('SEARCH_BUDGET') from None
    context = prepare_reference(*reference_inputs, should_cancel=should_cancel)
    rows = []
    total = dict(image_peaks=0, rejected=dict(nodata=0,frame=0,surface=0,reference=0,duplicates=0),
        search_counts=dict(appearance_peaks=0,frame_peaks=0))
    diagnostic = None
    overlaps = 0
    for tile in plan:
        if should_cancel():
            raise KeyboardInterrupt
        window = (tile.left,tile.top,min(tile.size,width-tile.left),min(tile.size,height-tile.top))
        rgb, heights, valid, transform, polygon = reader(window)
        if valid.any():
            found, diagnostic = detect_from_reference(rgb,heights,valid,transform,polygon,
                prepared=context,should_cancel=should_cancel)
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
                # Each module must have real context at internal tile boundaries.
                if ((tile.left>0 and low[0]<24) or (tile.top>0 and low[1]<24)
                        or (tile.left+window[2]<width and high[0]>window[2]-25)
                        or (tile.top+window[3]<height and high[1]>window[3]-25)):
                    scope['tile_edge_discarded'] += 1
                    continue
                global_polygon = (p+[tile.left,tile.top]).tolist()
                if convex_polygon_iou(global_polygon,reference_global)>.2:
                    total['rejected']['reference'] += 1
                    continue
                rows.append(dict(polygon_px=global_polygon,similarity=detection.confidence,
                    boundary_review_required=index in uncertain))
            if len(rows)>20_000:
                raise SearchFailure('SEARCH_BUDGET')
        else:
            scope['tiles_without_support'] += 1
        scope['tiles_processed'] += 1
        progress(scope['tiles_processed'],scope['tiles_total'])
    if should_cancel():
        raise KeyboardInterrupt
    proposals, duplicates = merge_proposals(rows,should_cancel)
    scope['cross_tile_duplicates'] = duplicates
    if diagnostic is None:
        raise SearchFailure('REFERENCE_NODATA')
    diagnostic.update(total)
    diagnostic['rejected']['duplicates'] += duplicates
    diagnostic['candidate_outlines'] = len(proposals)
    diagnostic['boundary_ambiguous_indices'] = [i for i,p in enumerate(proposals) if p['boundary_review_required']]
    diagnostic['whole_module_selection'] = dict(profiles_available=context.profiles['available'],
        overlap_suppressed=overlaps+duplicates, ambiguous_outlines=len(diagnostic['boundary_ambiguous_indices']))
    return proposals,diagnostic,scope
