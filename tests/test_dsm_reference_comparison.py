"""Synthetic saved-review/DSM path, atomic completion and source preservation."""
import json
import shutil
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from mcm_solarcheck.services import dsm_reference_comparison as service
from mcm_solarcheck.services import thermal_partial_comparison as comparison
from mcm_solarcheck.services import thermal_partial_pv as pv
from mcm_solarcheck.services.orthophoto_pv_modules import OrthophotoPVWindowResult
from test_dsm_reference_modules import generated_scene
from test_thermal_partial_pv import module_scene
from test_thermal_partial_comparison import scene
from test_opensfm_sparse_bridge import sparse_source


@pytest.fixture
def saved_reference(module_scene, tmp_path):
    source, old = module_scene
    rgb, heights, valid, polygons = generated_scene()
    transform = from_origin(350020, 5650000, .02, .02)
    with rasterio.open(old.rgb_path, 'w', driver='GTiff', width=rgb.shape[1], height=rgb.shape[0],
        count=3, dtype='uint8', crs='EPSG:25832', transform=transform) as dst:
        dst.write(np.moveaxis(rgb, -1, 0))
    value = comparison.open_partial_comparison(source, old.rgb_path)
    comparison.save_partial_comparison(value, opacity=50, zoom=1, verdict='looks_aligned', note='Generated only')
    window = (0, 0, rgb.shape[1], rgb.shape[0])
    region = pv.make_region(value, OrthophotoPVWindowResult((), window, 'synthetic-only'))
    region = pv.manual_module_outline(value, region, polygons[0])
    region['entries'][0]['status'] = 'outline_ok'
    key = pv.region_key(window)
    pv.save_module_review(value, {key: region}, key)
    dsm = tmp_path/'generated-dsm.tif'
    with rasterio.open(dsm, 'w', driver='GTiff', width=rgb.shape[1], height=rgb.shape[0],
        count=1, dtype='float32', crs='EPSG:25832', transform=transform, nodata=np.nan) as dst:
        dst.write(heights, 1)
        dst.set_band_unit(1, 'm')
    return source, value, dsm, key, region['entries'][0]['module_id']


def run(value, token='a'*32, **kwargs):
    source, comparison, dsm, key, identity = value
    return service.compare_saved_region(source, dsm, key, identity,
        height_unit='m', run_token=token, **kwargs)


def test_complete_local_path_reopens_without_detection_and_never_changes_sources_or_decisions(saved_reference, monkeypatch):
    source, value, dsm, key, identity = saved_reference
    paths = (value.rgb_path, value.thermal_path, dsm, source/'job.json', value.folder/pv.STATE)
    before = {p: p.read_bytes() for p in paths}
    output, record = run(saved_reference)
    assert record['counts'] == dict(candidate_outlines=11, additional_vs_saved=11, reference_excluded=True)
    monkeypatch.setattr(service, 'detect_from_reference', lambda *a, **k: pytest.fail('No inference on reopen'))
    assert service.read_result(value, output) == record
    assert {p: p.read_bytes() for p in paths} == before
    counts = json.dumps(service.shareable_counts(record))
    assert str(dsm) not in counts and identity not in counts
    assert 'reference_surface_edges_m' not in counts and 'polygon_px' not in counts
    assert all(record[f] is False for f in service.FLAGS)
    assert record['label'] == value.label and record['label'].startswith('unvollständig:')


def test_abort_then_fresh_continuation_then_reopen_preserve_completed_experiments(saved_reference):
    _, value, _, _, _ = saved_reference
    first, _ = run(saved_reference)
    original = first.read_bytes()
    calls = []
    def cancel():
        calls.append(1)
        return len(calls) > 20
    with pytest.raises((RuntimeError, KeyboardInterrupt)):
        run(saved_reference, 'b'*32, should_cancel=cancel)
    assert not (value.folder/f'dsm-reference-{"b"*32}.LOCAL.json').exists()
    second, record = run(saved_reference, 'c'*32)
    assert service.read_result(value, second)['counts'] == record['counts']
    assert first.read_bytes() == original
    with pytest.raises(FileExistsError):
        run(saved_reference)
    assert first.read_bytes() == original


@pytest.mark.parametrize('bad', ['review', 'dsm', 'rgb', 'seal', 'approval'])
def test_stale_or_altered_experiment_cannot_be_reopened(saved_reference, bad):
    source, value, dsm, key, identity = saved_reference
    output, record = run(saved_reference)
    if bad == 'review':
        data, last = pv.load_module_review(value)
        data[key]['entries'][0]['note'] = 'Changed locally'
        pv.save_module_review(value, data, last)
    elif bad in ('dsm', 'rgb'):
        path = dsm if bad == 'dsm' else value.rgb_path
        with rasterio.open(path, 'r+') as dst:
            a = dst.read(1);a[5, 5] += 1;dst.write(a, 1)
    else:
        record['counts']['candidate_outlines'] += 1
        if bad == 'approval':
            record['accuracy_verified'] = True
            record['report_sha256'] = service._seal(record)
        output.write_text(json.dumps(record), encoding='utf-8')
    with pytest.raises(ValueError):
        service.read_result(value, output)


@pytest.mark.parametrize('bad', ['unit', 'crs', 'coarse', 'nodata', 'reference'])
def test_ambiguous_units_coarse_or_missing_dsm_and_unreviewed_seed_are_rejected(saved_reference, bad):
    source, value, dsm, key, identity = saved_reference
    if bad == 'reference':
        data, last = pv.load_module_review(value)
        data[key]['entries'][0]['status'] = 'pending'
        pv.save_module_review(value, data, last)
    else:
        with rasterio.open(dsm, 'r+') as dst:
            if bad == 'unit':dst.set_band_unit(1, 'ft')
            if bad == 'crs':dst.crs = 'EPSG:4326'
            if bad == 'coarse':dst.transform = from_origin(350020, 5650000, 1, 1)
            if bad == 'nodata':
                a = dst.read(1);a[30, 30] = np.nan;dst.write(a, 1)
    with pytest.raises(ValueError):
        run(saved_reference)
    assert not list(value.folder.glob('dsm-reference-*.LOCAL.json'))


def test_different_dsm_resolution_and_offset_scale_are_resampled_using_declared_grid(saved_reference):
    source, value, dsm, key, identity = saved_reference
    with rasterio.open(dsm, 'w', driver='GTiff', width=210, height=120, count=1,
        dtype='float32', crs='EPSG:25832', transform=from_origin(350020, 5650000, .04, .04), nodata=np.nan) as dst:
        dst.write(np.full((120, 210), 150, np.float32), 1)
        dst.scales = (.5,);dst.offsets = (25.,);dst.set_band_unit(1, 'm')
    rgb, heights, valid, transform, polygon = service._read_inputs(value.rgb_path, dsm,
        (0, 0, 420, 240), service._reference(value, key, identity)[1], 'm')
    assert np.allclose(heights[valid], 100.)
    output, record = run(saved_reference)
    assert record['counts']['candidate_outlines'] == 11


def test_real_worker_script_uses_existing_python_and_writes_only_separate_local_result(saved_reference):
    source, value, dsm, key, identity = saved_reference
    script = Path(__file__).resolve().parents[1]/'scripts/MCM_SolarCheck_DSM_REFERENZ.py'
    result = subprocess.run([sys.executable, str(script), '--source', str(source), '--dsm', str(dsm),
        '--region', key, '--reference', identity, '--height-unit', 'm', '--run-token', 'd'*32],
        capture_output=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert not result.stdout and not result.stderr
    report = service.read_result(value, value.folder/f'dsm-reference-{"d"*32}.LOCAL.json')
    assert report['counts']['additional_vs_saved'] == 11


def test_thermal_partial_dsm_cannot_be_substituted_for_the_rgb_surface(saved_reference):
    source, value, dsm, key, identity = saved_reference
    partial_dsm = value.folder/'dsm.tif'
    shutil.copyfile(dsm, partial_dsm)
    with pytest.raises(ValueError, match='Thermal'):
        service.compare_saved_region(source, partial_dsm, key, identity,
            height_unit='m', run_token='f'*32)
    assert not list(value.folder.glob('dsm-reference-*.LOCAL.json'))


def test_shareable_diagnostics_reject_free_text_even_in_a_resealed_local_record(saved_reference):
    _, value, dsm, _, _ = saved_reference
    output, record = run(saved_reference)
    record['diagnostics']['rejected']['private_text'] = str(dsm)
    assert str(dsm) not in json.dumps(service.shareable_counts(record))
    record['report_sha256'] = service._seal(record)
    output.write_text(json.dumps(record), encoding='utf-8')
    with pytest.raises(ValueError, match='Zaehler'):
        service.read_result(value, output)


@pytest.mark.parametrize('bad,expected', [('unit','DSM_FORMAT_CRS_UNIT'), ('missing','DSM_PATH')])
def test_worker_returns_only_fixed_diagnosis_without_private_exception_text(saved_reference, bad, expected):
    source, value, dsm, key, identity = saved_reference
    if bad == 'unit':
        with rasterio.open(dsm, 'r+') as dst:
            dst.set_band_unit(1, 'ft')
    else:
        dsm = dsm.parent/'PRIVATE_CUSTOMER_NAME.tif'
    result = subprocess.run([sys.executable, str(Path(__file__).parents[1]/'scripts/MCM_SolarCheck_DSM_REFERENZ.py'),
        '--source', str(source), '--dsm', str(dsm), '--region', key, '--reference', identity,
        '--height-unit', 'm', '--run-token', 'd'*32], capture_output=True, text=True, timeout=30)
    assert result.returncode == 2
    record = json.loads(result.stdout)
    assert record['error_code'] == expected and record['result_created'] is False
    assert str(dsm) not in result.stdout and 'PRIVATE_CUSTOMER' not in result.stdout
    assert not list(value.folder.glob('dsm-reference-*.LOCAL.json'))


@pytest.mark.parametrize('data', [b'private failure C:/customer/image.tif', b'{}',
    b'{"error_code":"C:/customer/image.tif"}', b'x'*5000])
def test_invalid_worker_diagnosis_never_reaches_display_or_clipboard(data):
    from mcm_solarcheck.services.dsm_reference_failure import parse_failure, failure_record
    assert parse_failure(data) == failure_record('WORKER_FAILURE')


def test_failure_protocol_rejects_extra_free_text():
    from mcm_solarcheck.services.dsm_reference_failure import parse_failure, failure_record
    record = failure_record('DSM_RESOLUTION')
    record['message'] = 'PRIVATE PATH'
    assert parse_failure(json.dumps(record)) == failure_record('WORKER_FAILURE')


@pytest.fixture
def shape_reference(module_scene, tmp_path, monkeypatch):
    from test_dsm_reference_modules import textured_scene
    monkeypatch.setattr(sys.modules[__name__], 'generated_scene', lambda: textured_scene('noise'))
    return saved_reference.__wrapped__(module_scene,tmp_path)


def test_texture_independent_search_is_saved_and_reopens_without_any_search(shape_reference, monkeypatch):
    _, value, _, _, _ = shape_reference
    before = (value.folder/pv.STATE).read_bytes()
    output, record = run(shape_reference)
    assert record['counts']['candidate_outlines'] == 11
    assert record['diagnostics']['search_counts']['frame_peaks'] > 0
    monkeypatch.setattr(service, 'detect_from_reference',lambda *a,**k: pytest.fail('Must reopen without search'))
    assert service.read_result(value,output) == record
    assert (value.folder/pv.STATE).read_bytes() == before
    shared = service.shareable_counts(record)
    assert shared['search_counts'] == record['diagnostics']['search_counts']
    assert sum(shared['search_counts'].values()) == shared['image_peaks']


def test_legacy_reports_without_new_search_counts_stay_readable(saved_reference):
    _, value, _, _, _ = saved_reference
    output,record = run(saved_reference)
    del record['diagnostics']['search_counts']
    record['report_sha256'] = service._seal(record)
    output.write_text(json.dumps(record),encoding='utf-8')
    assert service.read_result(value,output) == record
    assert 'search_counts' not in service.shareable_counts(record)


@pytest.mark.parametrize('bad', ['free_text','bool','sum','extra'])
def test_invalid_search_counters_in_resealed_reports_are_rejected(saved_reference,bad):
    _, value, _, _, _ = saved_reference
    output,record = run(saved_reference)
    counters = record['diagnostics']['search_counts']
    if bad == 'free_text': counters['frame_peaks'] = 'PRIVATE PATH'
    elif bad == 'bool': counters['frame_peaks'] = True
    elif bad == 'sum': counters['frame_peaks'] += 1
    else: counters['private'] = 'PRIVATE PATH'
    record['report_sha256'] = service._seal(record)
    output.write_text(json.dumps(record),encoding='utf-8')
    with pytest.raises(ValueError,match='Suchzaehler'):
        service.read_result(value,output)


@pytest.fixture
def half_reference(module_scene,tmp_path,monkeypatch):
    from test_dsm_reference_modules import half_cell_scene
    monkeypatch.setattr(sys.modules[__name__],'generated_scene',lambda:half_cell_scene(6))
    return saved_reference.__wrapped__(module_scene,tmp_path)


@pytest.fixture
def ambiguous_reference(module_scene,tmp_path,monkeypatch):
    from test_dsm_reference_modules import half_cell_scene
    monkeypatch.setattr(sys.modules[__name__],'generated_scene',lambda:half_cell_scene(0))
    return saved_reference.__wrapped__(module_scene,tmp_path)


def test_whole_module_decisions_are_saved_and_reopened_without_search(half_reference,monkeypatch):
    _,value,_,_,_=half_reference
    before=(value.folder/pv.STATE).read_bytes()
    output,record=run(half_reference)
    assert record['counts']['candidate_outlines']==11
    assert record['diagnostics']['whole_module_selection']['overlap_suppressed']>0
    assert sum(p['boundary_review_required'] for p in record['proposals'])==record['diagnostics']['whole_module_selection']['ambiguous_outlines']
    monkeypatch.setattr(service,'detect_from_reference',lambda *a,**k:pytest.fail('No search on reopen'))
    assert service.read_result(value,output)==record
    assert (value.folder/pv.STATE).read_bytes()==before
    shared=service.shareable_counts(record)
    assert 'boundary_ambiguous_indices' not in shared
    assert 'polygon_px' not in json.dumps(shared)


def test_older_reports_without_whole_module_decisions_stay_readable(saved_reference):
    _,value,_,_,_=saved_reference
    output,record=run(saved_reference)
    del record['diagnostics']['whole_module_selection']
    del record['diagnostics']['boundary_ambiguous_indices']
    for p in record['proposals']:del p['boundary_review_required']
    record['report_sha256']=service._seal(record)
    output.write_text(json.dumps(record),encoding='utf-8')
    assert service.read_result(value,output)==record
    assert 'whole_module_selection' not in service.shareable_counts(record)


@pytest.mark.parametrize('bad',['indices','flag','count','extra','type'])
def test_malformed_whole_module_metadata_cannot_claim_a_review_decision(saved_reference,bad):
    _,value,_,_,_=saved_reference
    output,record=run(saved_reference)
    if bad=='indices':record['diagnostics']['boundary_ambiguous_indices']=[0,0]
    elif bad=='flag':record['proposals'][0]['boundary_review_required']='PRIVATE PATH'
    elif bad=='count':record['diagnostics']['whole_module_selection']['ambiguous_outlines']+=1
    elif bad=='extra':record['diagnostics']['whole_module_selection']['private']='PRIVATE PATH'
    else:record['diagnostics']['whole_module_selection']['profiles_available']='PRIVATE PATH'
    record['report_sha256']=service._seal(record)
    output.write_text(json.dumps(record),encoding='utf-8')
    with pytest.raises(ValueError,match='Ganzmodul'):
        service.read_result(value,output)
