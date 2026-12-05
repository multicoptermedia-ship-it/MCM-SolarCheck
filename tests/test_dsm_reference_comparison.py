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


@pytest.fixture
def saved_roof(module_scene, tmp_path):
    from test_dsm_reference_modules import half_cell_scene
    source,old = module_scene
    rgb,heights,_,polygons = half_cell_scene(cols=16)
    transform = from_origin(350020,5650000,.02,.02)
    with rasterio.open(old.rgb_path,'w',driver='GTiff',width=rgb.shape[1],height=rgb.shape[0],
            count=3,dtype='uint8',crs='EPSG:25832',transform=transform) as dst:
        dst.write(np.moveaxis(rgb,-1,0))
    value = comparison.open_partial_comparison(source,old.rgb_path)
    comparison.save_partial_comparison(value,opacity=50,zoom=1,verdict='looks_aligned',note='Generated roof only')
    window = (0,0,700,rgb.shape[0])
    region = pv.make_region(value,OrthophotoPVWindowResult((),window,'synthetic-only'))
    region = pv.manual_module_outline(value,region,polygons[0])
    region['entries'][0]['status'] = 'outline_ok'
    key = pv.region_key(window)
    pv.save_module_review(value,{key:region},key)
    dsm = tmp_path/'generated-roof-dsm.tif'
    with rasterio.open(dsm,'w',driver='GTiff',width=rgb.shape[1],height=rgb.shape[0],
            count=1,dtype='float32',crs='EPSG:25832',transform=transform,nodata=np.nan) as dst:
        dst.write(heights,1);dst.set_band_unit(1,'m')
    return source,value,dsm,key,region['entries'][0]['module_id']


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


def test_current_run_diagnostic_never_serializes_unknown_failure_text_or_locations():
    from mcm_solarcheck.services.dsm_reference_failure import run_failure
    values=dict(scope='whole_rgb',processed_tiles=1,total_tiles=5,elapsed_seconds=3,
        time_limit_seconds=900,previous_result_displayed=True)
    record=run_failure('PRIVATE C:/customer/image.tif',**values)
    text=json.dumps(record)
    assert record['error_code']=='WORKER_FAILURE' and 'PRIVATE' not in text and 'customer' not in text
    assert 'counts' not in record and record['result_loaded'] is False
    assert all(record[k] is False for k in service.FLAGS)
    for key in ('scope','elapsed_seconds'):
        changed=dict(values);changed[key]='PRIVATE C:/customer/image.tif'
        with pytest.raises(ValueError) as error:run_failure('SEARCH_TIMEOUT',**changed)
        assert 'PRIVATE' not in str(error.value) and 'customer' not in str(error.value)
    for scope,limit in [('whole_rgb',300),('saved_region',900),('whole_rgb',1801),
                        ('whole_rgb',86400),('whole_rgb',True),('whole_rgb','PRIVATE')]:
        changed=dict(values,scope=scope,time_limit_seconds=limit)
        with pytest.raises(ValueError) as error:run_failure('SEARCH_TIMEOUT',**changed)
        assert 'PRIVATE' not in str(error.value)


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


def test_whole_roof_native_tile_boundaries_preserve_whole_modules_and_saved_review(saved_roof,monkeypatch):
    from test_dsm_reference_modules import half_cell_scene
    from mcm_solarcheck.services import dsm_reference_roof as roof
    from mcm_solarcheck.vision.polygon_geometry import convex_polygon_iou
    source,value,dsm,_,identity = saved_roof
    paths = (value.rgb_path,value.thermal_path,dsm,value.folder/pv.STATE)
    before = {p:p.read_bytes() for p in paths}
    windows,calibrations,progress = [],[],[]
    original,prepare = service._read_inputs,roof.prepare_reference
    def read(*args,**kwargs):
        windows.append(args[2]);return original(*args,**kwargs)
    def prepared(*args,**kwargs):
        calibrations.append(1);return prepare(*args,**kwargs)
    monkeypatch.setattr(service,'_read_inputs',read)
    monkeypatch.setattr(roof,'prepare_reference',prepared)
    output,record = run(saved_roof,whole_rgb=True,progress=lambda done,total:progress.append((done,total)))
    assert record['window']==[0,0,2728,360]
    assert record['counts']['candidate_outlines']==47
    assert len(calibrations)==1 and progress==[(i,5) for i in range(1,6)]
    assert all(max(window[2:])<=2048 for window in windows)
    assert max(window[0] for window in windows)>0
    assert record['scope']['cross_tile_duplicates']>0
    targets = half_cell_scene(cols=16)[3][1:]
    assert all(max(convex_polygon_iou(p['polygon_px'],t) for p in record['proposals'])>.9 for t in targets)
    monkeypatch.setattr(service,'_read_inputs',lambda *a,**k:pytest.fail('Reopen must not decode/search'))
    assert service.read_result(value,output)==record
    assert {p:p.read_bytes() for p in paths}==before
    shared = json.dumps(service.shareable_counts(record))
    assert all(str(p) not in shared for p in paths) and identity not in shared
    assert 'polygon_px' not in shared and 'window' not in shared and 'source_sha256' not in shared
    assert record['label'].startswith('unvollständig:') and all(record[k] is False for k in service.FLAGS)


def test_whole_roof_shadow_and_dsm_hole_are_not_completed_or_written(saved_roof):
    from test_dsm_reference_modules import half_cell_scene
    from mcm_solarcheck.vision.polygon_geometry import convex_polygon_iou
    _,value,dsm,_,_ = saved_roof
    polygons = half_cell_scene(cols=16)[3]
    with rasterio.open(value.rgb_path,'r+') as dst:
        image = dst.read()
        image[:,:,1500:] = image[:,:,1500:]//2
        dst.write(image)
    with rasterio.open(dsm,'r+') as dst:
        z=dst.read(1);x,y=map(int,polygons[-1][0]);z[y-3:y+84,x-3:x+164]=np.nan;dst.write(z,1)
    # Explicitly reselect the changed synthetic RGB before creating its review.
    source = saved_roof[0]
    value2 = comparison.open_partial_comparison(source,value.rgb_path)
    comparison.save_partial_comparison(value2,opacity=50,zoom=1,verdict='looks_aligned',note='Generated only')
    window = (0,0,700,360)
    region = pv.make_region(value2,OrthophotoPVWindowResult((),window,'synthetic-only'))
    region = pv.manual_module_outline(value2,region,polygons[0])
    region['entries'][0]['status']='outline_ok'
    key = pv.region_key(window)
    pv.save_module_review(value2,{key:region},key)
    before = value2.rgb_path.read_bytes(),dsm.read_bytes()
    output,record = run((source,value2,dsm,key,region['entries'][0]['module_id']),whole_rgb=True)
    assert record['scope']['tiles_processed']==5
    assert all(convex_polygon_iou(p['polygon_px'],polygons[-1])<.2 for p in record['proposals'])
    assert before==(value2.rgb_path.read_bytes(),dsm.read_bytes())
    assert service.read_result(value2,output)==record


def test_whole_roof_abort_then_restart_and_reopen_do_not_publish_partial_results(saved_roof):
    _,value,_,_,_ = saved_roof
    first,_ = run(saved_roof)
    before = first.read_bytes()
    ticks=[]
    with pytest.raises(KeyboardInterrupt):
        run(saved_roof,'b'*32,whole_rgb=True,should_cancel=lambda:bool(ticks),
            progress=lambda done,total:ticks.append((done,total)))
    assert ticks==[(1,5)] and not (value.folder/f'dsm-reference-{"b"*32}.LOCAL.json').exists()
    output,record=run(saved_roof,'c'*32,whole_rgb=True)
    assert service.read_result(value,output)==record and first.read_bytes()==before


@pytest.mark.parametrize('bad',['partial','window','extra','counter'])
def test_whole_roof_reopen_rejects_incomplete_or_forged_scope(saved_roof,bad):
    _,value,_,_,_=saved_roof
    output,record=run(saved_roof,whole_rgb=True)
    if bad=='partial':record['scope']['tiles_processed']=1
    elif bad=='window':record['window'][2]-=1
    elif bad=='extra':record['scope']['private']='PRIVATE DATA'
    else:record['scope']['tiles_without_support']=999
    record['report_sha256']=service._seal(record);output.write_text(json.dumps(record),encoding='utf-8')
    with pytest.raises(ValueError):service.read_result(value,output)


def test_whole_roof_tile_budget_fails_before_reading_windows():
    from mcm_solarcheck.services.dsm_reference_roof import search_roof
    with pytest.raises(ValueError):
        search_roof(1_000_000,1_000_000,lambda _:pytest.fail('No reads for oversized plan'),(),())


def test_whole_roof_example_outside_first_tile_and_other_saved_regions_remain_known(saved_roof):
    from test_dsm_reference_modules import half_cell_scene
    from mcm_solarcheck.vision.polygon_geometry import convex_polygon_iou
    source,value,dsm,_,_=saved_roof
    target=half_cell_scene(cols=16)[3][13]
    window=(2000,0,728,360)
    region=pv.make_region(value,OrthophotoPVWindowResult((),window,'synthetic-only'))
    region=pv.manual_module_outline(value,region,target)
    region['entries'][0]['status']='outline_ok'
    regions,_=pv.load_module_review(value);key=pv.region_key(window);regions[key]=region
    pv.save_module_review(value,regions,key)
    before=(value.folder/pv.STATE).read_bytes()
    output,record=run((source,value,dsm,key,region['entries'][0]['module_id']),whole_rgb=True)
    assert record['counts']==dict(candidate_outlines=47,additional_vs_saved=46,reference_excluded=True)
    assert all(convex_polygon_iou(p['polygon_px'],target)<.2 for p in record['proposals'])
    assert service.read_result(value,output)==record and (value.folder/pv.STATE).read_bytes()==before


def test_whole_roof_source_change_at_tile_boundary_prevents_publication(saved_roof):
    _,value,dsm,_,_=saved_roof
    touched=[]
    def progress(done,total):
        if not touched:
            with dsm.open('ab') as stream:stream.write(b'generated-change')
            touched.append(1)
    with pytest.raises(ValueError,match='Quellen'):
        run(saved_roof,whole_rgb=True,progress=progress)
    assert not list(value.folder.glob('dsm-reference-*.LOCAL.json'))


def test_whole_roof_dense_half_cell_layout_uses_smaller_windows_without_lowering_thresholds():
    from test_dsm_reference_modules import half_cell_scene
    from mcm_solarcheck.services.dsm_reference_roof import search_roof
    from mcm_solarcheck.vision.polygon_geometry import convex_polygon_iou
    rgb,z,valid,polygons=half_cell_scene(cols=11,rows=14)
    windows=[]
    def read(window):
        x,y,w,h=window;windows.append(window)
        return (rgb[y:y+h,x:x+w],z[y:y+h,x:x+w],valid[y:y+h,x:x+w],
            (.02,0,350020+x*.02,0,-.02,5650000-y*.02),np.asarray(polygons[0])-[x,y])
    before=[a.copy() for a in (rgb,z,valid)]
    result,diagnostic,scope=search_roof(rgb.shape[1],rgb.shape[0],read,read((0,0,700,700)),polygons[0])
    assert len(result)==153 and scope['tile_size']==1024 and scope['tiles_processed']==9
    assert all(max(window[2:])<=1024 for window in windows)
    assert all(max(convex_polygon_iou(p['polygon_px'],t) for p in result)>.9 for t in polygons[1:])
    assert diagnostic['image_peaks']>2000 and all(np.array_equal(a,b) for a,b in zip(before,(rgb,z,valid)))


def test_whole_roof_missing_dsm_extent_is_counted_unknown_not_claimed_covered(saved_roof):
    _,value,dsm,_,_=saved_roof
    with rasterio.open(dsm) as src:
        meta=src.profile;z=src.read(1)[:,:500]
    meta['width']=500
    with rasterio.open(dsm,'w',**meta) as dst:
        dst.write(z,1);dst.set_band_unit(1,'m')
    output,record=run(saved_roof,whole_rgb=True)
    assert record['scope']['tiles_without_support']>0
    assert record['scope']['tiles_processed']==record['scope']['tiles_total']
    assert all(max(x for x,_ in p['polygon_px'])<500 for p in record['proposals'])
    assert record['coverage_verified'] is False and service.read_result(value,output)==record


def add_examples(saved, indices=(1,2,3)):
    """Explicitly save more synthetic whole outlines before creating any report."""
    _,value,_,key,_=saved
    polygons=generated_scene()[3]
    regions,_=pv.load_module_review(value)
    region=regions[key]
    pairs=[]
    for index in indices:
        region=pv.manual_module_outline(value,region,polygons[index])
        entry=region['entries'][-1];entry['status']='outline_ok'
        pairs.append((key,entry['module_id']))
    regions[key]=region;pv.save_module_review(value,regions,key)
    return pairs


def test_multiple_examples_read_each_tile_once_exclude_all_examples_and_reopen_without_search(saved_reference,monkeypatch):
    extras=add_examples(saved_reference)
    _,value,dsm,key,identity=saved_reference
    files=[value.rgb_path,value.thermal_path,dsm,value.folder/pv.STATE]
    before={p:p.read_bytes() for p in files}
    windows=[];original=service._read_inputs
    def read(*a,**k):
        windows.append(a[2]);return original(*a,**k)
    monkeypatch.setattr(service,'_read_inputs',read)
    output,record=run(saved_reference,whole_rgb=True,extra_references=extras)
    assert len(record['references'])==4 and len(windows)==5  # four calibration windows + one tile
    assert record['counts']['candidate_outlines']==8
    assert record['diagnostics']['reference_search']['references_used']==4
    assert record['diagnostics']['reference_search']['tile_reference_evaluations']==1*4
    assert record['diagnostics']['reference_search']['cross_reference_duplicates']>0
    assert all(0<=p['reference_index']<4 for p in record['proposals'])
    assert {p:p.read_bytes() for p in files}==before
    monkeypatch.setattr(service,'_read_inputs',lambda *a,**k:pytest.fail('No reads/search to reopen'))
    assert service.read_result(value,output)==record
    text=json.dumps(service.shareable_counts(record))
    assert 'reference_id' not in text and 'polygon_px' not in text and identity not in text
    assert all(str(p) not in text for p in files)
    assert all(record[f] is False for f in service.FLAGS)


@pytest.mark.parametrize('bad',['duplicate','too_many','shape','unreviewed','small_scope'])
def test_invalid_additional_reference_choices_never_publish_a_report(saved_reference,bad):
    extras=add_examples(saved_reference)
    _,value,_,key,identity=saved_reference
    if bad=='duplicate':extras=[(key,identity)]
    elif bad=='too_many':extras=extras*2
    elif bad=='shape':extras=['PRIVATE PATH']
    elif bad=='unreviewed':
        regions,_=pv.load_module_review(value);regions[key]['entries'][1]['status']='pending'
        pv.save_module_review(value,regions,key)
    with pytest.raises(ValueError):
        run(saved_reference,whole_rgb=bad!='small_scope',extra_references=extras)
    assert not list(value.folder.glob('dsm-reference-*.LOCAL.json'))


@pytest.mark.parametrize('bad',['duplicate','polygon','index','count','extra_field','missing','scope','legacy_check','legacy_profile'])
def test_forged_multi_reference_reports_are_rejected_after_resealing(saved_reference,bad):
    extras=add_examples(saved_reference,(1,))
    _,value,_,_,_=saved_reference
    output,record=run(saved_reference,whole_rgb=True,extra_references=extras)
    if bad=='duplicate':record['references'][1]=record['references'][0]
    elif bad=='polygon':record['references'][1]['polygon_px'][0][0]+=1
    elif bad=='index':record['proposals'][0]['reference_index']=2
    elif bad=='count':record['diagnostics']['reference_search']['tile_reference_evaluations']+=1
    elif bad=='extra_field':record['diagnostics']['reference_search']['private']='PRIVATE'
    elif bad=='missing':del record['references']
    elif bad=='scope':del record['scope']
    elif bad=='legacy_check':record['check']=service.CHECK
    elif bad=='legacy_profile':record['profile']=service.PROFILE
    record['report_sha256']=service._seal(record);output.write_text(json.dumps(record),encoding='utf-8')
    with pytest.raises(ValueError):service.read_result(value,output)


def test_multiple_examples_abort_then_restart_preserve_sources_and_previous_report(saved_reference):
    extras=add_examples(saved_reference,(1,))
    _,value,_,_,_=saved_reference
    old,_=run(saved_reference);before=old.read_bytes()
    ticks=[]
    with pytest.raises(KeyboardInterrupt):
        run(saved_reference,'b'*32,whole_rgb=True,extra_references=extras,
            should_cancel=lambda:bool(ticks),progress=lambda done,total:ticks.append((done,total)))
    assert ticks and not (value.folder/f'dsm-reference-{"b"*32}.LOCAL.json').exists()
    output,record=run(saved_reference,'c'*32,whole_rgb=True,extra_references=extras)
    assert service.read_result(value,output)==record and old.read_bytes()==before


def test_reference_groups_compare_physical_axes_independent_of_corner_order():
    from types import SimpleNamespace
    from mcm_solarcheck.services.dsm_reference_roof import _compatible_reference
    p=np.asarray([[0,0],[100,0],[100,50],[0,50]])
    first=SimpleNamespace(size=(2.,1.))
    assert _compatible_reference(first,SimpleNamespace(size=(1.,2.)),p,np.roll(p,1,axis=0))
    assert not _compatible_reference(first,SimpleNamespace(size=(2.5,1.)),p,p)
    turned=p[:,::-1]
    assert not _compatible_reference(first,first,p,turned)


def test_multi_reference_shadow_glare_and_clipped_module_preserve_pixels_and_unknowns():
    from mcm_solarcheck.services.dsm_reference_roof import search_roof
    from mcm_solarcheck.vision.polygon_geometry import convex_polygon_iou
    from test_dsm_reference_modules import TRANSFORM
    rgb,z,valid,polygons=generated_scene()
    rgb[:,210:] = rgb[:,210:]//2
    # A bright reflection retains some edges; a clipped patch erases a whole module.
    rgb[90:135,:210]=np.minimum(rgb[90:135,:210].astype(int)+55,255).astype(np.uint8)
    x,y=map(int,polygons[-1][0]);rgb[y-5:y+46,x-5:x+86]=255
    before=[a.copy() for a in (rgb,z,valid)]
    def inputs(p):return rgb,z,valid,TRANSFORM,np.asarray(p)
    def reader(window):
        x,y,w,h=window
        return rgb[y:y+h,x:x+w],z[y:y+h,x:x+w],valid[y:y+h,x:x+w],TRANSFORM,np.asarray(polygons[0])
    found,diagnostic,scope=search_roof(rgb.shape[1],rgb.shape[0],reader,inputs(polygons[0]),polygons[0],
        extra_references=[(inputs(polygons[2]),polygons[2])])
    assert found and diagnostic['reference_search']['references_used']==2
    assert all(max(convex_polygon_iou(p['polygon_px'],t) for t in polygons)>.9 for p in found)
    assert all(convex_polygon_iou(p['polygon_px'],polygons[-1])<.2 for p in found)
    assert all(np.array_equal(a,b) for a,b in zip(before,(rgb,z,valid)))
    assert scope['tiles_processed']==scope['tiles_total']==1
    with pytest.raises(ValueError):
        search_roof(rgb.shape[1],rgb.shape[0],lambda w:pytest.fail('Bad example before tiles'),
            inputs(polygons[0]),polygons[0],extra_references=[(inputs(polygons[-1]),polygons[-1])])


def test_cross_reference_conflicts_stay_uncertain_and_scores_are_never_boosted():
    from mcm_solarcheck.services.dsm_reference_roof import merge_proposals
    first=dict(polygon_px=[[10,10],[110,10],[110,60],[10,60]],similarity=.8,
        boundary_review_required=False,reference_index=0)
    same=dict(first,similarity=.7,reference_index=1)
    kept,duplicates=merge_proposals([first,same],lambda:False)
    assert len(kept)==1 and kept[0]['similarity']==.8 and duplicates==1
    assert kept[0]['boundary_review_required'] is False
    shifted=dict(same,polygon_px=[[50,10],[150,10],[150,60],[50,60]])
    kept,duplicates=merge_proposals([first,shifted],lambda:False)
    assert len(kept)==1 and kept[0]['boundary_review_required'] is True
    assert kept[0]['similarity']==.8 and first['boundary_review_required'] is False


def test_extra_reference_in_another_saved_region_reuses_tiles_and_preserves_known_geometry(saved_roof):
    from test_dsm_reference_modules import half_cell_scene
    _,value,_,_,_=saved_roof
    polygon=half_cell_scene(cols=16)[3][13]
    window=(2000,0,728,360);key=pv.region_key(window)
    region=pv.make_region(value,OrthophotoPVWindowResult((),window,'synthetic-only'))
    region=pv.manual_module_outline(value,region,polygon);region['entries'][0]['status']='outline_ok'
    regions,_=pv.load_module_review(value);regions[key]=region;pv.save_module_review(value,regions,key)
    ticks=[]
    output,record=run(saved_roof,whole_rgb=True,extra_references=[(key,region['entries'][0]['module_id'])],
        progress=lambda done,total:ticks.append((done,total)))
    assert record['counts']['candidate_outlines']==46
    assert record['diagnostics']['reference_search']['tile_reference_evaluations']==10
    assert ticks==[(i,5) for i in range(1,6)]
    assert service.read_result(value,output)==record


def test_shared_multi_profile_is_fixed_and_never_echoes_arbitrary_source_metadata(saved_reference):
    extras=add_examples(saved_reference,(1,))
    _,record=run(saved_reference,whole_rgb=True,extra_references=extras)
    record['profile']='PRIVATE C:/customer/image.tif'
    shared=service.shareable_counts(record)
    assert shared['profile']==service.MULTI_PROFILE
    assert 'PRIVATE' not in json.dumps(shared) and 'customer' not in json.dumps(shared)


def test_review_change_while_collecting_multiple_examples_never_publishes_a_mixed_snapshot(saved_reference,monkeypatch):
    extras=add_examples(saved_reference,(1,))
    _,value,_,key,_=saved_reference
    original=service._reference;touched=[]
    def reference(*args):
        result=original(*args)
        if not touched:
            regions,last=pv.load_module_review(value);regions[key]['entries'][0]['note']='Generated concurrent edit'
            pv.save_module_review(value,regions,last);touched.append(True)
        return result
    monkeypatch.setattr(service,'_reference',reference)
    with pytest.raises(service.SearchFailure) as error:
        run(saved_reference,whole_rgb=True,extra_references=extras)
    assert error.value.code=='SOURCE_CHANGED' and not list(value.folder.glob('dsm-reference-*.LOCAL.json'))


def test_multi_frame_support_describes_all_examples_not_just_the_last_one(monkeypatch):
    from dataclasses import replace
    from mcm_solarcheck.services import dsm_reference_roof as roof
    from test_dsm_reference_modules import TRANSFORM
    rgb,z,valid,polygons=generated_scene();prepare=roof.prepare_reference;seen=[]
    def prepared(*a,**k):
        context=prepare(*a,**k);seen.append(1)
        return replace(context,kernel=None) if len(seen)==1 else context
    monkeypatch.setattr(roof,'prepare_reference',prepared)
    def inputs(p):return rgb,z,valid,TRANSFORM,np.asarray(p)
    found,diagnostic,_=roof.search_roof(rgb.shape[1],rgb.shape[0],lambda w:inputs(polygons[0]),
        inputs(polygons[0]),polygons[0],extra_references=[(inputs(polygons[1]),polygons[1])])
    assert len(found)==10 and diagnostic['search_counts']['frame_peaks']>0
    assert diagnostic['frame_search_supported'] is False
