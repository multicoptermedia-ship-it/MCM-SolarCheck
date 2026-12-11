"""Explicit local DSM/reference experiment on one saved RGB window.

Reuses partial-preview/source/review gates. No pair registration, draft changes,
DSM generation, reconstruction, training or automatic module acceptance.
"""
from __future__ import annotations

from hashlib import sha256
import json
import math
from .dsm_reference_failure import SearchFailure
import os
from pathlib import Path
import re
import tempfile

import cv2
import numpy as np
import rasterio
from pyproj import CRS
from rasterio.windows import Window
from rasterio.warp import reproject, Resampling

from .thermal_partial_comparison import _local, open_partial_comparison, verify_partial_comparison
from . import thermal_partial_pv as pv
from .opensfm_dense_continuation import _digest
from .orthophoto_layer_alignment import _rgb_band_indices
from .orthophoto_pv_modules import _rgb_valid_pixels, _cancel
from .dsm_reference_roof import MAX_REFERENCES
from ..vision.dsm_reference_modules import detect_from_reference, PROFILE
from ..vision.polygon_geometry import convex_polygon_iou

CHECK = 'solarcheck-dsm-reference-comparison-1'
CHECK_MULTI = 'solarcheck-dsm-reference-comparison-2'
MULTI_PROFILE = 'rgb-multiple-examples-dsm-surface-size-1'
REJECTIONS = ('nodata', 'frame', 'surface', 'reference', 'duplicates')
FLAGS = ('accuracy_verified', 'coverage_verified', 'georeferencing_verified',
         'temperature_verified', 'pair_registered', 'automatically_accepted',
         'physical_module_ids_confirmed', 'model_updated', 'training_started', 'production_approved')


def _seal(record):
    value = {k: v for k, v in record.items() if k != 'report_sha256'}
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
        ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def _reference(comparison, key, module_id):
    regions, _ = pv.load_module_review(comparison)
    region = regions.get(key)
    if region is None:
        raise SearchFailure('SAVED_REGION')
    seed = next((e for e in pv.active_entries(region) if e['module_id'] == module_id), None)
    if seed is None or seed['status'] != 'outline_ok' or len(seed['proposal']['rgb_polygon_px']) != 4:
        raise SearchFailure('SAVED_REFERENCE')
    return region, seed


def available_references(comparison):
    """Local approved whole outlines only; these labels never enter shared counts."""
    regions, _ = pv.load_module_review(comparison)
    return [dict(region_key=key,reference_id=e['module_id'],
                 label=f'Ausschnitt {i} · {e["module_id"].rsplit(":",1)[-1]}')
            for i,(key,region) in enumerate(regions.items(),1)
            for e in pv.active_entries(region)
            if e['status']=='outline_ok' and len(e['proposal']['rgb_polygon_px'])==4]


def _references(comparison, key, module_id, extras):
    if (not isinstance(extras,(tuple,list)) or len(extras)>=MAX_REFERENCES
            or any(not isinstance(p,(tuple,list)) or len(p)!=2
                   or any(not isinstance(s,str) for s in p) for p in extras)):
        raise SearchFailure('REFERENCE_GROUP')
    pairs = [(key,module_id),*(tuple(p) for p in extras)]
    if len(set(pairs))!=len(pairs):
        raise SearchFailure('REFERENCE_GROUP')
    result = []
    for k,identity in pairs:
        region,seed = _reference(comparison,k,identity)
        polygon = seed['proposal']['rgb_polygon_px']
        if any(convex_polygon_iou(polygon,item[3]['proposal']['rgb_polygon_px'])>.5 for item in result):
            raise SearchFailure('REFERENCE_GROUP')
        result.append((k,identity,region,seed))
    return result


def _saved_polygons(comparison, region, whole_rgb):
    regions = pv.load_module_review(comparison)[0].values() if whole_rgb else (region,)
    return [entry['proposal']['rgb_polygon_px'] for item in regions for entry in pv.active_entries(item)]


def _read_inputs(rgb_path, dsm_path, window, seed, height_unit, *, allow_empty=False):
    """Use GDAL resampling of an existing height raster, not photogrammetry."""
    if height_unit != 'm':
        raise SearchFailure('HEIGHT_UNIT')
    col, row, width, height = window
    native = Window(*window)
    with rasterio.open(rgb_path) as rgb, rasterio.open(dsm_path) as dsm:
        crs = CRS.from_user_input(rgb.crs)
        if (dsm.driver != 'GTiff' or dsm.count != 1 or dsm.crs != rgb.crs
                or not crs.is_projected or len(crs.axis_info) < 2
                or any(abs(a.unit_conversion_factor-1) > 1e-10 for a in crs.axis_info[:2])
                or dsm.units[0] and dsm.units[0].lower() not in ('m', 'metre', 'meter', 'metres', 'meters')
                or dsm.tags().get('SOLARCHECK_INCOMPLETE', '').lower() == 'true'
                or np.dtype(dsm.dtypes[0]).kind not in 'fiu'):
            raise SearchFailure('DSM_FORMAT_CRS_UNIT')
        if not (0 <= col < col+width <= rgb.width and 0 <= row < row+height <= rgb.height):
            raise SearchFailure('RGB_WINDOW')
        bands = _rgb_band_indices(rgb)
        if any(rgb.dtypes[b-1] != 'uint8' for b in bands):
            raise SearchFailure('RGB_FORMAT')
        transform = rgb.window_transform(native)
        channels, valid = _rgb_valid_pixels(rgb, bands, native)
        # Native center-index reference, relative to this unchanged RGB window.
        polygon = np.asarray(seed['proposal']['rgb_polygon_px'])-[col, row]
        edges = np.roll(polygon, -1, axis=0)-polygon
        projected = np.column_stack((transform.a*edges[:, 0]+transform.b*edges[:, 1],
                                     transform.d*edges[:, 0]+transform.e*edges[:, 1]))
        max_dsm_pixel = max(math.hypot(dsm.transform.a, dsm.transform.d),
                            math.hypot(dsm.transform.b, dsm.transform.e))
        if not 0 < max_dsm_pixel <= np.linalg.norm(projected, axis=1).min()/3:
            raise SearchFailure('DSM_RESOLUTION')
        inverse = ~dsm.transform
        points = [inverse*(transform*p) for p in ((0, 0), (width, 0), (width, height), (0, height))]
        xy = np.asarray(points)
        low = np.maximum(0, np.floor(xy.min(0)).astype(int)-2)
        high = np.minimum([dsm.width, dsm.height], np.ceil(xy.max(0)).astype(int)+2)
        extent = high-low
        if np.any(extent <= 0) and allow_empty:
            return (np.ascontiguousarray(np.moveaxis(channels,0,-1)),
                np.full((height,width),np.nan,np.float32),np.zeros((height,width),bool),
                tuple(transform)[:6],polygon)
        if np.any(extent <= 0) or np.any(extent > 4096) or np.prod(extent) > 8_000_000:
            raise SearchFailure('DSM_WINDOW')
        dsm_window = Window(*low, *extent)
        values = dsm.read(1, window=dsm_window).astype(np.float32)
        support = (dsm.read_masks(1, window=dsm_window) > 0)&(dsm.dataset_mask(window=dsm_window) > 0)
        if dsm.nodata is not None:
            support &= values != dsm.nodata
        scale, offset = dsm.scales[0], dsm.offsets[0]
        if not math.isfinite(scale) or not math.isfinite(offset) or scale <= 0:
            raise SearchFailure('DSM_SCALE')
        values = values*scale+offset
        support &= np.isfinite(values)
        values[~support] = np.nan
        heights = np.full((height, width), np.nan, np.float32)
        target_mask = np.zeros((height, width), np.uint8)
        options = dict(src_transform=dsm.window_transform(dsm_window), src_crs=dsm.crs,
                       dst_transform=transform, dst_crs=rgb.crs, num_threads=1)
        reproject(values, heights, src_nodata=np.nan, dst_nodata=np.nan,
                  resampling=Resampling.bilinear, **options)
        reproject(support.astype(np.uint8), target_mask, src_nodata=0, dst_nodata=0,
                  resampling=Resampling.nearest, **options)
        valid &= (target_mask > 0)&np.isfinite(heights)
        return np.ascontiguousarray(np.moveaxis(channels, 0, -1)), heights, valid, tuple(transform)[:6], polygon


def compare_saved_region(source, dsm_path, key, module_id, *, height_unit, run_token,
                         should_cancel=lambda: False, whole_rgb=False, progress=lambda done,total: None,
                         extra_references=()):
    """Publish a separate completed experiment only; preserve all saved decisions."""
    if type(whole_rgb) is not bool:
        raise SearchFailure('RGB_WINDOW')
    if not isinstance(run_token, str) or not re.fullmatch('[a-f0-9]{32}', run_token):
        raise SearchFailure('RUN_TOKEN')
    _cancel(should_cancel)
    comparison = open_partial_comparison(source)
    pv._ready(comparison)
    review_hash = pv.module_review_fingerprint(comparison)
    references = _references(comparison,key,module_id,extra_references)
    if pv.module_review_fingerprint(comparison)!=review_hash:
        raise SearchFailure('SOURCE_CHANGED')
    if len(references)>1 and not whole_rgb:
        raise SearchFailure('REFERENCE_GROUP')
    _,_,region,seed = references[0]
    try:
        dsm_path = _local(dsm_path)
    except ValueError:
        raise SearchFailure('DSM_PATH') from None
    if dsm_path.suffix.lower() not in ('.tif', '.tiff') or any(dsm_path.samefile(p)
            for p in (comparison.rgb_path, comparison.thermal_path)) or any(
            (parent/'partial-preview.json').is_file() for parent in dsm_path.parents):
        raise SearchFailure('THERMAL_DSM')
    dsm_hash, _ = _digest(dsm_path, should_cancel)
    _cancel(should_cancel)
    rgb, heights, valid, transform, polygon = _read_inputs(comparison.rgb_path, dsm_path,
        tuple(region['window']), seed, height_unit)
    scope = None
    result_window = region['window']
    if whole_rgb:
        from .dsm_reference_roof import search_roof
        with rasterio.open(comparison.rgb_path) as dataset:
            width,height = dataset.width,dataset.height
        result_window = [0,0,width,height]
        extra_inputs = [(_read_inputs(comparison.rgb_path,dsm_path,tuple(r['window']),s,height_unit),
                         s['proposal']['rgb_polygon_px']) for _,_,r,s in references[1:]]
        proposals,diagnostics,scope = search_roof(width,height,
            lambda window: _read_inputs(comparison.rgb_path,dsm_path,window,seed,height_unit,allow_empty=True),
            (rgb,heights,valid,transform,polygon),seed['proposal']['rgb_polygon_px'],
            should_cancel=should_cancel,progress=progress,extra_references=extra_inputs)
    else:
        discoveries, diagnostics = detect_from_reference(rgb, heights, valid, transform, polygon,
            should_cancel=should_cancel)
        col, row, _, _ = region['window']
        proposals = [dict(polygon_px=[[x+col, y+row] for x, y in d.polygon_px],
                          similarity=d.confidence, boundary_review_required=(i in diagnostics['boundary_ambiguous_indices']))
                     for i,d in enumerate(discoveries)]
    existing = _saved_polygons(comparison,region,whole_rgb)
    additional = sum(not any(convex_polygon_iou(p['polygon_px'], old) > .5
                             for old in existing) for p in proposals)
    _cancel(should_cancel)
    verify_partial_comparison(comparison)
    if (pv.module_review_fingerprint(comparison) != review_hash
            or _digest(_local(dsm_path), should_cancel)[0] != dsm_hash):
        raise SearchFailure('SOURCE_CHANGED')
    code = Path(__file__).resolve()
    record = dict(check=CHECK, profile=PROFILE, run_id=run_token, label=comparison.label,
        source_sha256={name: sha256(path.read_bytes()).hexdigest() for name, path in (
            ('adapter', code), ('detector', code.parents[1]/'vision/dsm_reference_modules.py'))},
        runtime=dict(numpy=np.__version__, opencv=cv2.__version__, rasterio=rasterio.__version__),
        fingerprints=comparison.fingerprints, review_sha256=review_hash,
        dsm_path=str(dsm_path), dsm_sha256=dsm_hash, height_unit='m', region_key=key,
        window=result_window, reference_id=module_id,
        reference_polygon_px=[list(p) for p in seed['proposal']['rgb_polygon_px']], proposals=proposals,
        diagnostics=diagnostics, counts=dict(candidate_outlines=len(proposals),
            additional_vs_saved=additional, reference_excluded=True), **{f: False for f in FLAGS})
    if scope is not None:
        record['scope'] = scope
        for name,path in (('roof',code.with_name('dsm_reference_roof.py')),
                          ('tiles',code.parents[1]/'vision/module_tiles.py')):
            record['source_sha256'][name] = sha256(path.read_bytes()).hexdigest()
    if len(references)>1:
        record['check'] = CHECK_MULTI
        record['profile'] = MULTI_PROFILE
        record['references'] = [dict(region_key=k,reference_id=identity,
            polygon_px=[list(p) for p in s['proposal']['rgb_polygon_px']]) for k,identity,_,s in references]
    record['report_sha256'] = _seal(record)
    _cancel(should_cancel)
    target = comparison.folder/f'dsm-reference-{run_token}.LOCAL.json'
    fd, name = tempfile.mkstemp(prefix='.dsm-reference-', suffix='.tmp', dir=comparison.folder)
    temporary = Path(name)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(record, stream, ensure_ascii=False, allow_nan=False)
        _cancel(should_cancel)
        # Windows rename is exclusive and atomic, also on volumes without hard
        # links (e.g. exFAT). POSIX rename could overwrite an existing report.
        if os.name == 'nt':
            temporary.rename(target)
        else:
            os.link(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)
    return target, record


def read_result(comparison, path):
    """Reopen without detection; source/reference edits invalidate old experiments."""
    path = _local(path)
    if path.parent != comparison.folder or path.stat().st_size > 2_000_000:
        raise ValueError('Begrenzten lokalen DSM-Bericht dieses Vergleichs waehlen.')
    record = json.loads(path.read_text(encoding='utf-8'))
    if isinstance(record,dict) and record.get('check')=='solarcheck-dsm-frame-fine-alignment-1':
        from .dsm_frame_fine_alignment import read_result as read_fine
        return read_fine(comparison,path,record)
    if isinstance(record,dict) and record.get('check')=='solarcheck-dsm-frame-alignment-1':
        from .dsm_reference_frame_alignment import read_result as read_aligned
        return read_aligned(comparison,path,record)
    multi = isinstance(record,dict) and record.get('check')==CHECK_MULTI
    if (not isinstance(record, dict) or record.get('check') not in (CHECK,CHECK_MULTI)
            or record.get('profile') != (MULTI_PROFILE if multi else PROFILE)
            or record.get('report_sha256') != _seal(record) or record.get('label') != comparison.label
            or record.get('fingerprints') != comparison.fingerprints
            or any(record.get(f) is not False for f in FLAGS)
            or record.get('height_unit') != 'm'):
        raise ValueError('DSM-Bericht passt nicht zur unvollstaendigen Vorschau.')
    scope = record.get('scope')
    code_hashes = record.get('source_sha256')
    if (not isinstance(record.get('run_id'), str) or not re.fullmatch('[a-f0-9]{32}', record['run_id'])
            or not isinstance(code_hashes, dict) or set(code_hashes) != ({'adapter','detector','roof','tiles'} if scope is not None else {'adapter','detector'})
            or any(not isinstance(v, str) or not re.fullmatch('[a-f0-9]{64}', v) for v in code_hashes.values())
            or not isinstance(record.get('runtime'), dict)
            or set(record['runtime']) != {'numpy', 'opencv', 'rasterio'}
            or any(not isinstance(v, str) or not 1 <= len(v) <= 64 for v in record['runtime'].values())):
        raise ValueError('DSM-Bericht ohne gueltige Quell-/Laufzuordnung.')
    pv._ready(comparison)
    region, seed = _reference(comparison, record['region_key'], record['reference_id'])
    examples = record.get('references')
    if multi!=(examples is not None):
        raise ValueError('Referenzauswahl und Berichtsversion passen nicht zusammen.')
    if examples is not None:
        if (scope is None or not isinstance(examples,list) or not 2<=len(examples)<=MAX_REFERENCES
                or any(not isinstance(p,dict) or set(p)!={'region_key','reference_id','polygon_px'} for p in examples)
                or examples[0]!=dict(region_key=record['region_key'],reference_id=record['reference_id'],
                    polygon_px=record['reference_polygon_px'])):
            raise ValueError('Ungueltige gemeinsame Referenzauswahl.')
        selected = _references(comparison,record['region_key'],record['reference_id'],
            [(p['region_key'],p['reference_id']) for p in examples[1:]])
        if any(not np.array_equal(p['polygon_px'],s['proposal']['rgb_polygon_px'])
               for p,(_,_,_,s) in zip(examples,selected)):
            raise ValueError('Gespeicherte Referenzen veraendert.')
    expected_window = region['window']
    limit = 2000
    if scope is not None:
        from .dsm_reference_roof import roof_scope, SCOPE_KEYS, MAX_TILES
        with rasterio.open(comparison.rgb_path) as dataset:
            expected_window = [0,0,dataset.width,dataset.height]
        reference_polygon = (max((p['polygon_px'] for p in examples),
            key=lambda p:float(np.ptp(np.asarray(p,float),axis=0).max()))
            if examples else seed['proposal']['rgb_polygon_px'])
        _, expected_scope = roof_scope(*expected_window[2:],reference_polygon)
        if (not isinstance(scope,dict) or set(scope)!=SCOPE_KEYS
                or any(scope.get(k)!=expected_scope[k] for k in ('kind','tile_size','overlap_fraction','tiles_total'))
                or any(type(scope[k]) is not int or not 0<=scope[k]<=2000*MAX_TILES*(len(examples) if examples else 1)
                       for k in SCOPE_KEYS-{'kind','overlap_fraction'})
                or scope['tiles_processed']!=scope['tiles_total']
                or scope['tiles_without_support']>scope['tiles_total']
                or scope['cross_tile_duplicates']>20_000):
            raise ValueError('Unvollstaendiger oder ungueltiger Gesamtbildversuch.')
        limit *= MAX_TILES*(len(examples) if examples else 1)
    if (record.get('review_sha256') != pv.module_review_fingerprint(comparison)
            or record.get('window') != expected_window
            or not np.array_equal(record.get('reference_polygon_px'), seed['proposal']['rgb_polygon_px'])
            or _digest(_local(record['dsm_path']), lambda: False)[0] != record.get('dsm_sha256')):
        raise ValueError('DSM, RGB oder gespeicherte Modulpruefung seit dem Versuch veraendert.')
    proposals = record.get('proposals')
    if not isinstance(proposals, list) or len(proposals) > 2000:
        raise ValueError('Ungueltige begrenzte DSM-Vorschlaege.')
    from ..vision.dsm_reference_modules import _quad
    col, row, width, height = expected_window
    for item in proposals:
        _quad(np.asarray(item['polygon_px'])-[col, row], (height, width))
        score = item['similarity']
        if (type(score) not in (int, float) or not math.isfinite(score) or not 0 <= score <= 1
                or convex_polygon_iou(item['polygon_px'], record['reference_polygon_px']) > .5):
            raise ValueError('Ungueltige DSM-Vorschlagszuordnung.')
        if examples is not None:
            if (type(item.get('reference_index')) is not int or not 0<=item['reference_index']<len(examples)
                    or any(convex_polygon_iou(item['polygon_px'],p['polygon_px'])>.2 for p in examples)):
                raise ValueError('Ungueltige gemeinsame Vorschlagszuordnung.')
        elif 'reference_index' in item:
            raise ValueError('Referenzauswahl fehlt.')
    existing = _saved_polygons(comparison,region,scope is not None)
    expected = dict(candidate_outlines=len(proposals), additional_vs_saved=sum(not any(
        convex_polygon_iou(p['polygon_px'], old) > .5 for old in existing) for p in proposals),
        reference_excluded=True)
    diagnostic = record.get('diagnostics', {})
    if not isinstance(diagnostic, dict):
        raise ValueError('Ungueltige DSM-Diagnose.')
    rejections = diagnostic.get('rejected')
    reference_search = diagnostic.get('reference_search')
    if examples is not None:
        if (not isinstance(reference_search,dict)
                or set(reference_search)!={'references_used','tile_reference_evaluations','cross_reference_duplicates'}
                or any(type(v) is not int for v in reference_search.values())
                or reference_search['references_used']!=len(examples)
                or reference_search['tile_reference_evaluations']!=(scope['tiles_processed']-scope['tiles_without_support'])*len(examples)
                or not 0<=reference_search['cross_reference_duplicates']<=20_000
                or not isinstance(rejections,dict)
                or type(rejections.get('duplicates')) is not int
                or reference_search['cross_reference_duplicates']>rejections['duplicates']):
            raise ValueError('Ungueltige feste Mehrfachreferenz-Zaehler.')
    elif reference_search is not None:
        raise ValueError('Referenzauswahl fehlt.')
    if (type(diagnostic.get('image_peaks')) is not int or not 0 <= diagnostic['image_peaks'] <= limit
            or diagnostic.get('template_variants') != 9 or not isinstance(rejections, dict)
            or set(rejections) != set(REJECTIONS)
            or any(type(rejections[k]) is not int or not 0 <= rejections[k] <= limit for k in REJECTIONS)):
        raise ValueError('Ungueltige feste DSM-Zaehler.')
    searches = diagnostic.get('search_counts')
    if searches is not None and (type(diagnostic.get('frame_search_supported')) is not bool
            or not isinstance(searches, dict)
            or set(searches) != {'appearance_peaks', 'frame_peaks'}
            or any(type(v) is not int or not 0 <= v <= limit for v in searches.values())
            or sum(searches.values()) != diagnostic['image_peaks']):
        raise ValueError('Ungueltige feste DSM-Suchzaehler.')
    whole = diagnostic.get('whole_module_selection')
    if whole is not None:
        indices = diagnostic.get('boundary_ambiguous_indices')
        if (not isinstance(whole,dict)
                or set(whole) != {'profiles_available','overlap_suppressed','ambiguous_outlines'}
                or type(whole['profiles_available']) is not bool
                or any(type(whole[k]) is not int or not 0 <= whole[k] <= limit
                       for k in ('overlap_suppressed','ambiguous_outlines'))
                or not isinstance(indices,list) or any(type(i) is not int or not 0 <= i < len(proposals) for i in indices)
                or indices != sorted(set(indices)) or whole['ambiguous_outlines'] != len(indices)
                or whole['overlap_suppressed'] > rejections['duplicates']
                or any(p.get('boundary_review_required') is not (i in indices) for i,p in enumerate(proposals))):
            raise ValueError('Ungueltige Ganzmodul-/Teilungspruefung.')
    elif any('boundary_review_required' in p for p in proposals):
        raise ValueError('Ganzmodul-Pruefzuordnung fehlt.')
    dimensions = diagnostic.get('reference_surface_edges_m')
    if (record.get('counts') != expected or diagnostic.get('profile') != PROFILE
            or diagnostic.get('candidate_outlines') != len(proposals)
            or not isinstance(dimensions, list) or len(dimensions) != 2
            or any(type(v) not in (int, float) or not math.isfinite(v) or v <= 0 for v in dimensions)
            or any(diagnostic.get(f) is not False for f in ('accuracy_verified', 'coverage_verified',
                'georeferencing_verified', 'temperature_verified', 'automatically_accepted',
                'physical_module_ids_confirmed', 'source_pixels_modified', 'model_updated'))):
        raise ValueError('Ungueltige DSM-Kennzahlen oder Freigaben.')
    return record


def shareable_counts(record):
    """Fixed counters only: omit paths, coordinates, heights, dimensions and IDs."""
    result = dict(check='solarcheck-dsm-reference-counts-1',
        profile=(('rgb-example-dsm-native-frame-fine-3' if record.get('profile')=='rgb-example-dsm-native-frame-fine-3'
                  else 'rgb-example-dsm-native-frame-fine-2' if record.get('profile')=='rgb-example-dsm-native-frame-fine-2'
                  else 'rgb-example-dsm-native-frame-fine-1') if record.get('check')=='solarcheck-dsm-frame-fine-alignment-1'
                 else 'rgb-example-dsm-native-frame-alignment-1' if record.get('check')=='solarcheck-dsm-frame-alignment-1'
                 else MULTI_PROFILE if record.get('check')==CHECK_MULTI else PROFILE),
        counts=record['counts'], image_peaks=record['diagnostics']['image_peaks'],
        rejected={k: int(record['diagnostics']['rejected'][k]) for k in REJECTIONS},
        similarity_kind='template_correlation_not_probability', **{f: False for f in FLAGS})
    searches = record['diagnostics'].get('search_counts')
    if searches is not None:
        result['search_counts'] = {k: int(searches[k]) for k in ('appearance_peaks', 'frame_peaks')}
        result['frame_search_supported'] = record['diagnostics']['frame_search_supported']
    whole = record['diagnostics'].get('whole_module_selection')
    if whole is not None:
        result['whole_module_selection'] = dict(profiles_available=whole['profiles_available'] is True,
            overlap_suppressed=int(whole['overlap_suppressed']),
            ambiguous_outlines=int(whole['ambiguous_outlines']))
    if record.get('scope') is not None:
        result['scope'] = {k:record['scope'][k] for k in ('kind','tiles_total','tiles_processed',
            'tiles_without_support','tile_edge_discarded','cross_tile_duplicates')}
    if record.get('references') is not None:
        result['reference_search'] = {k:int(record['diagnostics']['reference_search'][k])
            for k in ('references_used','tile_reference_evaluations','cross_reference_duplicates')}
    if record.get('check') in ('solarcheck-dsm-frame-alignment-1','solarcheck-dsm-frame-fine-alignment-1'):
        from .dsm_reference_frame_alignment import COUNTERS
        result['frame_alignment']={k:int(record['frame_alignment'][k]) for k in COUNTERS}
    if record.get('check')=='solarcheck-dsm-frame-fine-alignment-1':
        from .dsm_frame_fine_alignment import COUNTERS as FINE_COUNTERS
        result['frame_fine_alignment']={k:int(record['frame_fine_alignment'][k]) for k in FINE_COUNTERS}
        if record.get('fine_gate_counts') is not None:
            from .dsm_frame_fine_alignment import GATES
            result['fine_gate_counts']={k:int(record['fine_gate_counts'][k]) for k in GATES}
    return result
