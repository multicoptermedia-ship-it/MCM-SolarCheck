"""New YOLO candidates use the existing Qt comparison and separate saved reports."""
import json

import pytest
from PySide6.QtCore import QProcess
from PySide6.QtWidgets import QFileDialog, QLabel, QInputDialog

from test_gui_pv_model_comparison import reviewed
from test_gui_thermal_partial_pv import qapp, dispose_windows
from test_thermal_partial_pv import module_scene
from test_thermal_partial_comparison import scene
from test_opensfm_sparse_bridge import sparse_source
from test_cvut_yolo_local_comparison import manifest
from mcm_solarcheck.gui.thermal_partial_pv import PartialThermalPVReviewDialog
from mcm_solarcheck.services import thermal_partial_model_comparison as evaluation
from mcm_solarcheck.vision import cvut_yolo_module_detector as yolo
from mcm_solarcheck.vision.detection import ModuleDetection


@pytest.mark.parametrize('variant', ['n', 's'])
def test_gui_routes_yolo_to_own_python_and_setup_does_not_run_training(module_scene, qapp, monkeypatch, tmp_path, variant):
    _, value = module_scene
    reviewed(value)
    path, data, python = manifest(tmp_path, variant)
    calls = []
    monkeypatch.setattr(QFileDialog, 'getOpenFileName', lambda *a, **k: (str(path), ''))
    monkeypatch.setattr(QProcess, 'start', lambda self, program, args: calls.append((program, args)))
    detached = []
    monkeypatch.setattr(QProcess, 'startDetached', lambda program, args: (detached.append((program,args)) or (True,123)))
    dialog = PartialThermalPVReviewDialog(value)
    dialog.model_start.click()
    assert calls[0][0] == str(python) and '--manifest' in calls[0][1]
    assert str(path) in calls[0][1] and '--run-token' in calls[0][1]
    dialog._model_finished(2, QProcess.ExitStatus.CrashExit)
    dialog.yolo_prepare.click()
    assert detached[0][1][0].endswith('MCM_SolarCheck_YOLO_MODELLE.py')
    assert 'Training' not in ' '.join(detached[0][1])
    dialog.close()


def test_both_yolo_results_save_display_reopen_without_model_and_preserve_hawk(module_scene, qapp, monkeypatch, tmp_path):
    source, value = module_scene
    reviewed(value)
    (value.folder/evaluation.STATE).write_bytes(b'preserved old report fixture')
    originals = {p: p.read_bytes() for p in (value.rgb_path, value.thermal_path,
        value.folder/'pv-modules.LOCAL.json', source/'job.json', value.folder/evaluation.STATE)}
    class SyntheticYolo:
        def __init__(self, path):
            _, data = yolo.validate_manifest(path)
            self.name = 'synthetic-yolo-'+data['variant']
            self.description = dict(provider='CVUT / published RGB YOLOv8'+data['variant'],
                model_version='published-test-fixture', profile=yolo.PROFILE,
                variant=data['variant'], production_approved=False)
        def detect_array(self, bgr):
            from test_cvut_yolo_local_comparison import diagnostic_record
            data = diagnostic_record()['diagnostics']['inference']
            data.update(post_nms_instances=1,accepted_outlines=1,rejected_boundary=0,rejected_internal_edge=0)
            self.last_yolo_diagnostics = data
            return (ModuleDetection(((80.,80.),(160.,80.),(160.,130.),(80.,130.)), .9),)
    monkeypatch.setattr(yolo, 'CVUTYoloModuleDetector', SyntheticYolo)
    from mcm_solarcheck.services import thermal_partial_pv as pv
    key = pv.region_key((20,20,760,560))
    saved = {}
    for variant in ('n','s'):
        path, _, _ = manifest(tmp_path, variant)
        record = evaluation.compare_saved_region(source, path, key)
        target = value.folder/evaluation.state_for_model(record['model'])
        saved[variant] = target.read_bytes()
        assert evaluation.read_model_comparison(value, target)[0] == json.loads(json.dumps(record))
    monkeypatch.setattr(yolo, 'CVUTYoloModuleDetector', lambda *a: pytest.fail('Reopen must not load a model'))
    monkeypatch.setattr(QInputDialog, 'getItem', lambda *a, **k: ('YOLOv8s – veröffentlichte RGB-Gewichte', True))
    dialog = PartialThermalPVReviewDialog(value)
    dialog.model_open.click()
    assert dialog._model_dialog is not None
    assert 'YOLOv8s' in dialog._model_dialog._status.text()
    assert 'Modell nach Konfidenzfilter/NMS: 1' in dialog._model_dialog.findChild(QLabel, 'partial_pv_diagnostics').text()
    dialog._model_dialog.copy_counts.click()
    copied = qapp.clipboard().text()
    assert json.loads(copied)['automatically_accepted'] is False
    assert json.loads(copied)['model_kind'] == 'published_yolov8s_rgb'
    assert json.loads(copied)['diagnostics']['inference']['post_nms_instances'] == 1
    assert str(source) not in copied and 'references' not in copied
    dialog._model_dialog.close()
    dialog.close()
    assert all(p.read_bytes() == data for p, data in originals.items())
    assert all((value.folder/f'pv-yolov8{v}-model-comparison.LOCAL.json').read_bytes() == data for v, data in saved.items())


@pytest.mark.parametrize('with_counters', [True, False])
def test_empty_yolo_result_explains_new_counters_and_keeps_old_reports_readable(module_scene, qapp, monkeypatch, tmp_path, with_counters):
    from test_cvut_yolo_local_comparison import diagnostic_record
    from mcm_solarcheck.services import thermal_partial_pv as pv
    from mcm_solarcheck.gui.thermal_partial_model_comparison import ModelComparisonDialog
    source, value = module_scene
    reviewed(value)
    path, _, _ = manifest(tmp_path, 's')
    class EmptyModel:
        def __init__(self, path):
            self.name = 'synthetic-empty-yolo'
            self.description = dict(provider='CVUT / published RGB YOLOv8s',model_version='fixture',
                profile=yolo.PROFILE,variant='s',production_approved=False)
        def detect_array(self, bgr):
            stage = diagnostic_record()['diagnostics']['inference']
            for key, item in stage.items():
                if type(item) is int and key not in ('tiles_total','tiles_processed'):
                    stage[key] = 0
            self.last_yolo_diagnostics = stage
            return ()
    monkeypatch.setattr(yolo, 'CVUTYoloModuleDetector', EmptyModel)
    record = evaluation.compare_saved_region(source,path,pv.region_key((20,20,760,560)))
    target = value.folder/evaluation.state_for_model(record['model'])
    if not with_counters:
        record.pop('diagnostics')
        target.write_text(json.dumps(record))
    original = target.read_bytes()
    monkeypatch.setattr(yolo, 'CVUTYoloModuleDetector', lambda *a: pytest.fail('Read-only reopen'))
    dialog = ModelComparisonDialog(value,report_path=target)
    dialog.show(); qapp.processEvents()
    assert 'Keine KI-Umrisse' in dialog._status.text()
    explanation = dialog.findChild(QLabel,'partial_pv_diagnostics').text()
    assert ('Modell nach Konfidenzfilter/NMS: 0' if with_counters else 'noch keine Zwischenzähler') in explanation
    dialog.copy_counts.click()
    assert (json.loads(qapp.clipboard().text())['diagnostics'] is not None) == with_counters
    assert target.read_bytes() == original
    dialog.close()
