"""Bounded local model evaluation against saved reviewed outlines; no replacement."""
from dataclasses import asdict
from hashlib import sha256
import json
import re

from .thermal_partial_comparison import FLAGS, _local, open_partial_comparison, verify_partial_comparison
from .thermal_partial_pv import STATE as MODULE_STATE, active_entries, load_module_review, detect_partial_pv_window
from .orthophoto_pv_modules import OrthophotoPVWindowResult
from ..vision.onnx_module_detector import OnnxModuleDetector
from ..vision.polygon_geometry import convex_polygon_iou

STATE = 'pv-model-comparison.LOCAL.json'
CVUT_STATE = 'pv-cvut-model-comparison.LOCAL.json'
CHECK = 'solarcheck-pv-model-comparison-1'
EXTRA_FLAGS = ('accuracy_verified', 'automatically_accepted', 'physical_module_ids_confirmed')


def state_for_model(description):
    from ..vision.cvut_module_detector import PROFILE
    from ..vision.cvut_yolo_module_detector import PROFILE as YOLO_PROFILE
    if description.get('profile') == YOLO_PROFILE:
        if description.get('variant') not in ('n', 's'):
            raise ValueError('Ungueltige YOLO-Vergleichsvariante.')
        from ..vision.cvut_yolo_context_detector import MODE
        suffix = '-context' if description.get('comparison_mode') == MODE else ''
        return f"pv-yolov8{description['variant']}{suffix}-model-comparison.LOCAL.json"
    return CVUT_STATE if description.get('profile') == PROFILE else STATE


def _digest(path):
    return sha256(_local(path).read_bytes()).hexdigest()


def _associate(references, proposals):
    # Standard one-to-one greedy IoU association. Saved outlines are a partial
    # reference, not an exhaustive ground-truth inventory of the selected ROI.
    ranked = []
    for i, ref in enumerate(references):
        for j, proposal in enumerate(proposals):
            iou = convex_polygon_iou(ref['proposal']['rgb_polygon_px'], proposal.rgb_polygon_px)
            if iou >= .5:
                ranked.append((iou, i, j))
    used_refs, used_candidates, matches = set(), set(), []
    for iou, i, j in sorted(ranked, reverse=True):
        if i not in used_refs and j not in used_candidates:
            used_refs.add(i)
            used_candidates.add(j)
            matches.append(dict(reference_id=references[i]['module_id'], candidate_index=j, iou=iou))
    return matches


def compare_saved_region(source, manifest_path, key, *, run_token=None, context_consensus=False):
    if type(context_consensus) is not bool:
        raise ValueError('Expliziten Bildkontextvergleich waehlen.')
    if run_token is not None and not re.fullmatch('[0-9a-f]{32}', run_token):
        raise ValueError('Ungueltiger lokaler Vergleichslauf.')
    comparison = open_partial_comparison(source)
    regions, _ = load_module_review(comparison)
    if key not in regions:
        raise ValueError('Zuerst den ausgewaehlten Modulausschnitt lokal speichern.')
    references = [e for e in active_entries(regions[key]) if e['status'] == 'outline_ok']
    if not references:
        raise ValueError('Mindestens einen gespeicherten Umriss als passend beurteilen.')
    review_sha = _digest(comparison.folder / MODULE_STATE)
    profile = json.loads(_local(manifest_path).read_text(encoding='utf-8')).get('profile')
    from ..vision.pv_hawk_module_detector import PROFILE, PVHawkModuleDetector
    from ..vision.cvut_module_detector import PROFILE as CVUT_PROFILE, CVUTModuleDetector
    from ..vision.cvut_yolo_module_detector import PROFILE as YOLO_PROFILE, CVUTYoloModuleDetector
    if context_consensus and profile != YOLO_PROFILE:
        raise ValueError('Bildkontextvergleich benoetigt die vorbereiteten YOLO-n/s-Modelle.')
    if profile == PROFILE:
        model = PVHawkModuleDetector(manifest_path)
    elif profile == CVUT_PROFILE:
        model = CVUTModuleDetector(manifest_path)
    elif profile == YOLO_PROFILE:
        if context_consensus:
            from ..vision.cvut_yolo_context_detector import CVUTYoloContextDetector
            model = CVUTYoloContextDetector(manifest_path)
        else:
            model = CVUTYoloModuleDetector(manifest_path)
    else:
        model = OnnxModuleDetector(manifest_path)
    candidate = detect_partial_pv_window(comparison, window=tuple(regions[key]['window']), detector=model)
    matches = _associate(references, candidate.proposals)
    if review_sha != _digest(comparison.folder / MODULE_STATE):
        raise ValueError('Gespeicherte Modulpruefung waehrend des Vergleichs veraendert.')
    verify_partial_comparison(comparison)
    record = dict(check=CHECK, label=comparison.label, fingerprints=comparison.fingerprints,
        review_sha256=review_sha, region=key, window=list(candidate.rgb_window),
        model=model.description, detector=candidate.detector_name,
        references=[dict(module_id=e['module_id'], polygon=e['proposal']['rgb_polygon_px']) for e in references],
        proposals=[asdict(p) for p in candidate.proposals], matches=matches,
        counts=dict(reviewed_outlines=len(references), candidate_outlines=len(candidate.proposals),
            matched_reviewed_outlines=len(matches), unmatched_reviewed_outlines=len(references)-len(matches),
            additional_unreviewed_candidates=len(candidate.proposals)-len(matches)),
        **dict.fromkeys((*FLAGS, *EXTRA_FLAGS), False))
    if hasattr(model, 'last_yolo_context_diagnostics'):
        record['diagnostics'] = dict(check='yolo-context-comparison-counts-1',
            inference=model.last_yolo_context_diagnostics, filtering=candidate.filter_counts)
        validate_diagnostics(record)
    elif hasattr(model, 'last_yolo_diagnostics'):
        record['diagnostics'] = dict(check='yolo-comparison-counts-1', inference=model.last_yolo_diagnostics,
            filtering=candidate.filter_counts)
        validate_diagnostics(record)
    elif hasattr(model, 'last_diagnostics'):
        record['diagnostics'] = dict(check='pv-hawk-counts-1', inference=model.last_diagnostics,
            filtering=candidate.filter_counts)
        validate_diagnostics(record)
    target = comparison.folder / (f'pv-model-comparison-{run_token}.LOCAL.json' if run_token else state_for_model(model.description))
    temporary = target.with_suffix('.next.json')
    if target.is_symlink() or temporary.is_symlink():
        raise ValueError('Vergleichsbericht darf keine Verknuepfung sein.')
    encoded = json.dumps(record, indent=2, ensure_ascii=False)
    if len(encoded.encode('utf-8')) > 16*1024*1024:
        raise ValueError('Vergleichsbericht zu gross; kleineren Ausschnitt verwenden.')
    temporary.write_text(encoded, encoding='utf-8')
    temporary.replace(target)
    return record


def read_model_comparison(comparison, path=None):
    """Reopen the saved result without loading a model or running inference."""
    path = _local(path or comparison.folder / STATE)
    if path.stat().st_size > 16*1024*1024:
        raise ValueError('Vergleichsbericht zu gross.')
    data = json.loads(path.read_text(encoding='utf-8'))
    if (data.get('check') != CHECK or data.get('fingerprints') != comparison.fingerprints
            or data.get('label') != comparison.label
            or data.get('review_sha256') != _digest(comparison.folder / MODULE_STATE)
            or any(data.get(k) is not False for k in (*FLAGS, *EXTRA_FLAGS))
            or data.get('model', {}).get('production_approved') is not False):
        raise ValueError('Vergleich passt nicht mehr zu Quellen oder gespeicherten Umrissen.')
    regions, _ = load_module_review(comparison)
    key = data['region']
    if key not in regions or data['window'] != regions[key]['window'] or len(data['proposals']) > 2000:
        raise ValueError('Ungueltiger Vergleichsausschnitt.')
    from .thermal_partial_pv import _snapshot
    proposals = []
    for p in data['proposals']:
        proposal, _ = _snapshot(dict(proposal=p, status='pending', note=''), tuple(data['window']))
        proposals.append(proposal)
    # Rebuild the visual reference from the verified review, not report polygons.
    references = [e for e in active_entries(regions[key]) if e['status'] == 'outline_ok']
    matches = _associate(references, proposals)
    counts = dict(reviewed_outlines=len(references), candidate_outlines=len(proposals),
        matched_reviewed_outlines=len(matches), unmatched_reviewed_outlines=len(references)-len(matches),
        additional_unreviewed_candidates=len(proposals)-len(matches))
    if data['counts'] != counts or data['matches'] != matches:
        raise ValueError('Gespeicherte Vergleichszaehler stimmen nicht mit den Umrissen ueberein.')
    validate_diagnostics(data)
    return data, OrthophotoPVWindowResult(tuple(proposals), tuple(data['window']), data['detector']), references


def validate_diagnostics(record):
    """Optional old reports remain readable; new counters must reconcile."""
    data = record.get('diagnostics')
    if data is None:
        return
    if isinstance(data, dict) and data.get('check') == 'yolo-context-comparison-counts-1':
        _validate_context_diagnostics(record, data)
        return
    if isinstance(data, dict) and data.get('check') == 'yolo-comparison-counts-1':
        _validate_yolo_diagnostics(record, data)
        return
    if not isinstance(data, dict) or set(data) != {'check', 'inference', 'filtering'} or data['check'] != 'pv-hawk-counts-1':
        raise ValueError('Ungueltige KI-Kennzahlen.')
    inference, filtering = data['inference'], data['filtering']
    if not isinstance(inference, dict) or set(inference) != {'model_score_threshold', 'network', 'masks'} or inference['model_score_threshold'] != .7:
        raise ValueError('Ungueltige KI-Modellkennzahlen.')
    masks = inference['masks']
    expected = {'returned_instances', 'rejected_class_or_score', 'rejected_fragmented_mask',
        'rejected_empty_or_small_mask', 'rejected_boundary', 'accepted_outlines'}
    def integers(values, keys, maximum):
        return isinstance(values, dict) and set(values) == keys and all(type(v) is int and 0 <= v <= maximum for v in values.values())
    if (not integers(masks, expected, 200)
            or masks['returned_instances'] != sum(v for k,v in masks.items() if k != 'returned_instances')
            or not integers(filtering, {'input_outlines','after_geometry_and_duplicates','rejected_rgb_nodata','final_outlines'}, 200)
            or filtering['input_outlines'] != masks['accepted_outlines']
            or not filtering['input_outlines'] >= filtering['after_geometry_and_duplicates'] >= filtering['final_outlines']
            or filtering['after_geometry_and_duplicates'] != filtering['rejected_rgb_nodata']+filtering['final_outlines']
            or filtering['final_outlines'] != record['counts']['candidate_outlines']):
        raise ValueError('KI-Filterzaehler stimmen nicht ueberein.')
    network = inference['network']
    if network is not None:
        keys = {'region_proposals','foreground_regions','regions_at_070','regions_at_090','post_nms_instances'}
        if (not isinstance(network,dict) or set(network) != keys|{'maximum_region_score'}
                or not integers({k:network[k] for k in keys},keys,2000)
                or not network['region_proposals'] >= network['foreground_regions'] >= network['regions_at_070'] >= network['regions_at_090']
                or not 200 >= network['post_nms_instances'] >= masks['returned_instances']
                or (network['maximum_region_score'] is not None and (type(network['maximum_region_score']) not in (int,float) or not 0 <= network['maximum_region_score'] <= 1))
                or (network['maximum_region_score'] is None) != (network['region_proposals'] == 0)):
            raise ValueError('Ungueltige KI-Regionenkennzahlen.')


def _validate_yolo_diagnostics(record, data):
    """Fixed aggregate counters only, including successful zero-output runs."""
    model = record.get('model', {})
    fields = {'tiles_total','tiles_processed','post_nms_instances','accepted_outlines',
        'rejected_empty_or_small','rejected_boundary','rejected_fill',
        'rejected_geometry_or_duplicate','rejected_internal_edge',
        'rejected_tile_nodata_or_outside','rejected_cross_tile_geometry_or_duplicate','output_outlines'}
    filtering_fields = {'input_outlines','after_geometry_and_duplicates','rejected_rgb_nodata','final_outlines'}
    def integers(values, keys, maximum):
        return (isinstance(values, dict) and set(values) == keys
            and all(type(v) is int and 0 <= v <= maximum for v in values.values()))
    if (set(data) != {'check','inference','filtering'} or not isinstance(model, dict)
            or model.get('profile') != 'cvut-yolov8-rgb-cpu-comparison-1'
            or model.get('variant') not in ('n','s')):
        raise ValueError('Ungueltige YOLO-Kennzahlen.')
    stage, final = data['inference'], data['filtering']
    if (not isinstance(stage, dict) or set(stage) != fields|{'model_score_threshold','box_nms_iou'}
            or stage['model_score_threshold'] != .25 or stage['box_nms_iou'] != .7
            or not integers({k:stage[k] for k in fields}, fields, 2700)
            or not integers(final, filtering_fields, 2000)):
        raise ValueError('Ungueltige YOLO-Filterkennzahlen.')
    if (not 1 <= stage['tiles_processed'] == stage['tiles_total'] <= 9
            or stage['post_nms_instances'] > 300*stage['tiles_processed']
            or stage['post_nms_instances'] != stage['accepted_outlines'] + sum(stage[k] for k in (
                'rejected_empty_or_small','rejected_boundary','rejected_fill','rejected_geometry_or_duplicate'))
            or stage['accepted_outlines'] != stage['output_outlines'] + sum(stage[k] for k in (
                'rejected_internal_edge','rejected_tile_nodata_or_outside','rejected_cross_tile_geometry_or_duplicate'))
            or stage['output_outlines'] != final['input_outlines']
            or not final['input_outlines'] >= final['after_geometry_and_duplicates'] >= final['final_outlines']
            or final['after_geometry_and_duplicates'] != final['rejected_rgb_nodata']+final['final_outlines']
            or final['final_outlines'] != record['counts']['candidate_outlines']):
        raise ValueError('YOLO-Filterzaehler stimmen nicht ueberein.')


def _validate_context_diagnostics(record, data):
    from ..vision.cvut_yolo_context_detector import MODE, INPUT_PROFILE
    model = record.get('model', {})
    stages = data.get('inference')
    if (set(data) != {'check','inference','filtering'} or not isinstance(model, dict)
            or model.get('comparison_mode') != MODE or model.get('preprocessing') != INPUT_PROFILE
            or not isinstance(stages, dict) or set(stages) != {'base','context','partner_context','selection'}):
        raise ValueError('Ungueltige Bildkontextkennzahlen.')
    for name in ('base','context','partner_context'):
        stage = stages[name]
        if not isinstance(stage, dict):
            raise ValueError('Ungueltige Bildkontextstufe.')
        count = stage.get('output_outlines')
        proxy = dict(model=model, counts=dict(candidate_outlines=count))
        _validate_yolo_diagnostics(proxy, dict(check='yolo-comparison-counts-1', inference=stage,
            filtering=dict(input_outlines=count, after_geometry_and_duplicates=count,
                rejected_rgb_nodata=0, final_outlines=count)))
        if name != 'base' and stage['tiles_total'] != 1:
            raise ValueError('Bildkontext muss genau ein groesseres Fenster verwenden.')
    selection = stages['selection']
    keys = {'base_proposals','own_context_proposals','partner_context_proposals','paired_context',
        'context_selected','context_unmatched_or_not_replacing','base_retained','base_replaced',
        'duplicate_or_geometry_suppressed','output_proposals'}
    if (not isinstance(selection, dict) or set(selection) != keys|{'empty_base_fallback'}
            or any(type(selection[k]) is not int or not 0 <= selection[k] <= 2300 for k in keys)
            or type(selection['empty_base_fallback']) is not bool):
        raise ValueError('Ungueltige Bildkontextauswahl.')
    s = selection
    if (s['base_proposals'] != stages['base']['output_outlines']
            or s['own_context_proposals'] != stages['context']['output_outlines']
            or s['partner_context_proposals'] != stages['partner_context']['output_outlines']
            or not s['context_selected'] <= s['paired_context'] <= min(s['own_context_proposals'],s['partner_context_proposals'])
            or s['own_context_proposals'] != s['context_selected']+s['context_unmatched_or_not_replacing']
            or s['base_proposals'] != s['base_retained']+s['base_replaced']
            or s['base_retained']+s['context_selected'] != s['output_proposals']+s['duplicate_or_geometry_suppressed']
            or s['empty_base_fallback'] != (s['base_proposals'] == 0)
            or s['empty_base_fallback'] and s['context_selected'] != s['paired_context']
            or not s['empty_base_fallback'] and (s['context_selected'] == 0) != (s['base_replaced'] == 0)):
        raise ValueError('Bildkontextzaehler stimmen nicht ueberein.')
    final = data['filtering']
    final_keys = {'input_outlines','after_geometry_and_duplicates','rejected_rgb_nodata','final_outlines'}
    if (not isinstance(final, dict) or set(final) != final_keys
            or any(type(final[k]) is not int or not 0 <= final[k] <= 2000 for k in final_keys)
            or final['input_outlines'] != s['output_proposals']
            or not final['input_outlines'] >= final['after_geometry_and_duplicates'] >= final['final_outlines']
            or final['after_geometry_and_duplicates'] != final['rejected_rgb_nodata']+final['final_outlines']
            or final['final_outlines'] != record['counts']['candidate_outlines']):
        raise ValueError('Bildkontext-Filterzaehler stimmen nicht ueberein.')


def shareable_counts(record):
    """Allowlisted aggregate-only clipboard data, never private report content."""
    validate_diagnostics(record)
    preprocessing = record['model'].get('preprocessing')
    if not isinstance(preprocessing, str):
        preprocessing = None
    # A fixed enum identifies corrected vs old inputs; never copy free-form
    # model metadata (which could contain operator notes or local paths).
    input_profile = ({'pvconfigrgb-720-1280-1': 'pvconfigrgb-720-1280-1',
        'upstream-PVConfig-RGB-512-640-mean129.4': 'legacy-ir-defaults-512-640',
        'cvut-rgb-unit-480x270-candidate-1': 'cvut-rgb-unit-480x270-candidate-1',
        'native1024-area256-overlap-half-rgb-unit': 'native1024-area256-overlap-half-rgb-unit',
        'native1024-and2048-area256-context-repair-rgb-unit': 'native1024-and2048-area256-context-repair-rgb-unit'}
        .get(preprocessing, 'not_recorded_or_other_model'))
    result = dict(check='solarcheck-pv-counts-1', input_profile=input_profile,
        candidate_outlines=record['counts']['candidate_outlines'],
        diagnostics=record.get('diagnostics'), **dict.fromkeys((*FLAGS,*EXTRA_FLAGS),False))
    if record['model'].get('profile') == 'cvut-yolov8-rgb-cpu-comparison-1':
        variant = record['model'].get('variant')
        if variant not in ('n', 's'):
            raise ValueError('Ungueltige YOLO-Vergleichsvariante.')
        result.update(model_kind=f'published_yolov8{variant}_rgb', training_started=False, model_updated=False)
        if record['model'].get('comparison_mode') == 'cross-model-context-repair-1':
            result['model_kind'] += '_context_consensus'
    return result
