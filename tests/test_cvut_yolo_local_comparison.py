"""Published instance models -> existing local review -> separate reopenable reports."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
import zipfile

import numpy as np
import pytest

from mcm_solarcheck.vision import cvut_yolo_module_detector as yolo
from mcm_solarcheck.services import thermal_partial_model_comparison as comparison

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
spec = importlib.util.spec_from_file_location('prepare_yolo_models', ROOT/'scripts/MCM_SolarCheck_YOLO_MODELLE.py')
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)


def manifest(root, variant='n'):
    root.mkdir(exist_ok=True)
    (root/'runtime.LOCAL.json').write_text(json.dumps(dict(check='solarcheck-local-rgb-runtime-1',
        status='ready', runtime=dict(torch='2.15.0+cpu', ultralytics='8.1.29'))))
    python = root/('env/Scripts/python.exe' if sys.platform == 'win32' else 'env/bin/python')
    python.parent.mkdir(parents=True, exist_ok=True)
    python.write_bytes(b'Not executed by synthetic contract tests')
    size, digest, _ = yolo.reference.PUBLIC_RGB[variant]
    data = dict(profile=yolo.PROFILE, variant=variant, weights=yolo.weight_name(variant),
        weights_bytes=size, weights_sha256=digest, evaluation_allowed=True, production_approved=False)
    target = root/f'cvut-yolov8{variant}-rgb.LOCAL.json'
    target.write_text(json.dumps(data))
    return target, data, python


@pytest.mark.parametrize('variant', ['n', 's'])
def test_strict_manifest_selects_only_sibling_ready_runtime_and_separate_report(tmp_path, variant):
    path, data, python = manifest(tmp_path, variant)
    assert yolo.evaluation_python(path) == str(python)
    assert comparison.state_for_model(data) == f'pv-yolov8{variant}-model-comparison.LOCAL.json'
    assert comparison.state_for_model(dict(profile='cvut-unet-rgb-cpu-candidate-1')) == comparison.CVUT_STATE
    assert comparison.state_for_model(dict(profile='pv-hawk-rgb-cpu-evaluation-1')) == comparison.STATE
    data['python'] = '/untrusted/command'
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        yolo.evaluation_python(path)


@pytest.mark.parametrize('change', [dict(variant=[]), dict(variant='x'), dict(weights='../other.pt'),
    dict(weights_sha256='0'*64), dict(evaluation_allowed=1), dict(production_approved=True)])
def test_unknown_or_modified_model_description_is_rejected(tmp_path, change):
    path, data, _ = manifest(tmp_path)
    path.write_text(json.dumps(dict(data, **change)))
    with pytest.raises(ValueError):
        yolo.validate_manifest(path)


@pytest.mark.parametrize('runtime', [None, [], 'not a runtime record'])
def test_invalid_runtime_metadata_remains_a_controlled_selection_error(tmp_path, runtime):
    path, _, _ = manifest(tmp_path)
    marker = tmp_path/'runtime.LOCAL.json'
    data = json.loads(marker.read_text())
    data['runtime'] = runtime
    marker.write_text(json.dumps(data))
    with pytest.raises(ValueError, match='SEPARATE_RGB_RUNTIME_REQUIRED'):
        yolo.evaluation_python(path)


def test_native_bgr_tile_projection_and_source_protection(tmp_path, monkeypatch):
    detector = yolo.CVUTYoloModuleDetector.__new__(yolo.CVUTYoloModuleDetector)
    detector.torch = detector.model = None
    detector._weights = tmp_path/'weights.pt'
    detector._weights.write_bytes(b'bounded synthetic model fixture')
    detector._expected = dict(bytes=detector._weights.stat().st_size, sha256=sha256(detector._weights.read_bytes()).hexdigest())
    calls = []
    def infer(torch, model, rgb):
        calls.append(rgb.copy())
        mask = np.zeros((1,256,256), bool)
        mask[0,25:45,30:70] = True
        return np.array([[30.,25.,70.,45.]]), mask, np.array([.9])
    monkeypatch.setattr(yolo.inference, 'infer', infer)
    source = np.full((600,800,3), (10,30,70), np.uint8)
    before = source.copy()
    found = detector.detect_array(source)
    assert len(calls) == 1 and np.array_equal(calls[0][0,0], [70,30,10])
    assert np.array_equal(source, before) and len(found) == 1
    points = np.array(found[0].polygon_px)
    assert np.allclose(points.min(0), [121.5,101.5])
    assert np.allclose(points.max(0), [277.5,177.5])
    assert detector.last_yolo_diagnostics['post_nms_instances'] == 1
    assert detector.last_yolo_diagnostics['accepted_outlines'] == 1
    assert detector.last_yolo_diagnostics['output_outlines'] == 1
    detector._weights.write_bytes(b'changed')
    with pytest.raises(ValueError):
        detector.detect_array(source)


@pytest.mark.parametrize('instances', [0, 2])
def test_zero_model_output_is_distinguished_from_all_masks_rejected(tmp_path, monkeypatch, instances):
    detector = yolo.CVUTYoloModuleDetector.__new__(yolo.CVUTYoloModuleDetector)
    detector.torch = detector.model = None
    detector._weights = tmp_path/'weights.pt'
    detector._weights.write_bytes(b'fixed synthetic fixture')
    detector._expected = dict(bytes=detector._weights.stat().st_size, sha256=sha256(detector._weights.read_bytes()).hexdigest())
    calls = []
    def infer(*args):
        calls.append(1)
        return (np.tile([30.,25.,70.,45.], (instances,1)),
            np.zeros((instances,256,256), bool), np.full(instances,.9))
    monkeypatch.setattr(yolo.inference, 'infer', infer)
    assert detector.detect_array(np.zeros((600,800,3), np.uint8)) == ()
    data = detector.last_yolo_diagnostics
    assert len(calls) == 1 and data['post_nms_instances'] == instances
    assert data['rejected_empty_or_small'] == instances
    assert data['accepted_outlines'] == data['output_outlines'] == 0


def diagnostic_record():
    return dict(model=dict(profile=yolo.PROFILE,variant='s'),counts=dict(candidate_outlines=0),
        diagnostics=dict(check='yolo-comparison-counts-1',
            inference=dict(model_score_threshold=.25,box_nms_iou=.7,tiles_total=1,tiles_processed=1,
                post_nms_instances=3,accepted_outlines=2,rejected_empty_or_small=0,rejected_boundary=1,
                rejected_fill=0,rejected_geometry_or_duplicate=0,rejected_internal_edge=1,
                rejected_tile_nodata_or_outside=0,rejected_cross_tile_geometry_or_duplicate=0,output_outlines=1),
            filtering=dict(input_outlines=1,after_geometry_and_duplicates=0,rejected_rgb_nodata=0,final_outlines=0)))


def test_filtered_empty_result_keeps_reconcilable_stage_counters():
    record = diagnostic_record()
    comparison.validate_diagnostics(record)
    copied = comparison.shareable_counts(record)
    assert copied['candidate_outlines'] == 0
    assert copied['diagnostics']['inference']['post_nms_instances'] == 3
    assert copied['model_kind'] == 'published_yolov8s_rgb'
    assert copied['training_started'] is False


@pytest.mark.parametrize('field,value', [('post_nms_instances',0),('accepted_outlines',3),
    ('tiles_processed',0),('tiles_total',10),('output_outlines',0),('rejected_boundary',True),
    ('rejected_internal_edge',-1),('local_path','not permitted'),('model_score_threshold',.1)])
def test_inconsistent_or_nonaggregate_yolo_diagnostics_are_rejected(field, value):
    record = diagnostic_record()
    record['diagnostics']['inference'][field] = value
    with pytest.raises(ValueError):
        comparison.shareable_counts(record)


def test_unknown_outer_filter_fields_or_false_sums_are_rejected():
    record = diagnostic_record()
    record['diagnostics']['filtering']['final_outlines'] = 1
    with pytest.raises(ValueError):
        comparison.validate_diagnostics(record)
    record = diagnostic_record()
    record['diagnostics']['filtering']['coordinates'] = []
    with pytest.raises(ValueError):
        comparison.validate_diagnostics(record)


def test_old_yolo_report_without_diagnostics_remains_readable():
    record = diagnostic_record()
    record.pop('diagnostics')
    comparison.validate_diagnostics(record)
    assert comparison.shareable_counts(record)['diagnostics'] is None


def test_prepare_qualifies_all_models_before_publishing_and_preserves_existing(tmp_path, monkeypatch):
    root = tmp_path/'runtime'
    path, _, _ = manifest(root)
    path.unlink()
    raws = {'n': b'known synthetic n weights', 's': b'known synthetic s weights'}
    for variant, raw in raws.items():
        monkeypatch.setitem(yolo.reference.PUBLIC_RGB, variant, (len(raw), sha256(raw).hexdigest(), 0))
    archive = tmp_path/'public.zip'
    with zipfile.ZipFile(archive, 'w') as z:
        for variant, raw in raws.items():
            z.writestr(f'RGB/yolo_training/modules2_trained_YOLOv8{variant}/weights/best.pt', raw)
    calls = []
    def probe(command, **kwargs):
        calls.append(command)
        assert not list(root.glob('cvut-yolov8*-rgb.LOCAL.json'))
    monkeypatch.setattr(prepare.subprocess, 'run', probe)
    result = prepare.prepare(root, archive, ('n', 's'))
    assert len(calls) == 2 and result['training_started'] is False
    assert len(list(root.glob('cvut-yolov8*-rgb.LOCAL.json'))) == 2
    assert yolo.validate_manifest(path)[1]['variant'] == 'n'
    original = path.read_bytes()
    weight = root/yolo.weight_name('n')
    weight.write_bytes(b'preserve this unexpected existing file')
    with pytest.raises(ValueError, match='PRESERVE_EXISTING'):
        prepare.prepare(root, archive, ('n',))
    assert path.read_bytes() == original and weight.read_bytes().startswith(b'preserve')


def test_second_probe_failure_publishes_neither_manifest(tmp_path, monkeypatch):
    root = tmp_path/'runtime'
    path, _, _ = manifest(root)
    path.unlink()
    monkeypatch.setattr(prepare, 'import_weight', lambda source, root, v: {'variant': v})
    def fail(command, **kwargs):
        if command[-1] == 's':
            raise RuntimeError('Synthetic failed standard model load')
    monkeypatch.setattr(prepare.subprocess, 'run', fail)
    with pytest.raises(RuntimeError):
        prepare.prepare(root, tmp_path/'not-read.zip', ('n', 's'))
    assert not list(root.glob('cvut-yolov8*-rgb.LOCAL.json'))


def test_package_duplicate_member_is_not_accepted(tmp_path, monkeypatch):
    raw = b'public fixture'
    monkeypatch.setitem(yolo.reference.PUBLIC_RGB, 'n', (len(raw), sha256(raw).hexdigest(), 0))
    archive = tmp_path/'duplicate.zip'
    with pytest.warns(UserWarning):
        with zipfile.ZipFile(archive, 'w') as z:
            for _ in range(2):
                z.writestr('RGB/yolo_training/modules2_trained_YOLOv8n/weights/best.pt', raw)
    with pytest.raises(ValueError):
        prepare.import_weight(archive, tmp_path, 'n')
