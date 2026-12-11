"""Real reference loss/optimizer/checkpoint tests; generated inputs/weights only."""
from io import BytesIO
import os
import pytest
import numpy as np

from mcm_solarcheck.services import local_rgb_learning as learning
from mcm_solarcheck.services import local_rgb_learning_data as data
from mcm_solarcheck.vision import cvut_yolo_research as reference

pytestmark = pytest.mark.skipif(not os.environ.get('SOLARCHECK_TEST_YOLO_RUNTIME'),
    reason='Explicit isolated YOLO CPU reference only')


def test_head_trial_updates_and_reloads_without_any_customer_or_public_image(tmp_path, monkeypatch):
    import torch
    from ultralytics.cfg import get_cfg
    from ultralytics.nn.tasks import SegmentationModel
    from ultralytics.utils import yaml_load
    import ultralytics
    from pathlib import Path
    torch.set_num_threads(2); torch.manual_seed(6400)
    cfg = yaml_load(Path(ultralytics.__file__).parent/'cfg/models/v8/yolov8-seg.yaml')
    cfg.update(scale='n', nc=1)
    model = SegmentationModel(cfg, ch=3, nc=1, verbose=False).cpu().float().eval()
    model.args = get_cfg(); initial = {k:v.clone() for k,v in model.state_dict().items()}
    # Only the public checkpoint ADMISSION is substituted for generated weights;
    # real architecture, loss, optimizer, masks, save, reload, scoring all execute.
    monkeypatch.setattr(reference, 'published_rgb_state', lambda raw, torch: initial)
    weights = tmp_path/'generated.pt'; weights.write_bytes(b'generated-no-external-checkpoint')
    images = np.full((1,256,256,3),80,np.uint8)
    targets = np.zeros((1,256,256),np.int32)
    targets[:,48:112,48:112] = 1; targets[:,48:112,136:200] = 2
    targets[:,:16] = -1; targets[:,224:] = -1
    package = data.write_package(tmp_path/'input', images, targets,
        dict(split='train', source_module_outlines=2))
    before = {p:p.read_bytes() for p in package.iterdir()}
    # Exercise cancellation -> actual saved0 -> completion with the same config.
    calls = []
    job, stopped = learning.run(package, weights, tmp_path/'runs', should_cancel=lambda: bool(calls),
        progress=lambda value: calls.append(value))
    assert stopped['status'] == 'checkpoint_available' and stopped['updates'] == 4
    job, report = learning.run(package, weights, tmp_path/'runs')
    assert report['updates'] == 16 and report['experimental_weights_changed']
    assert report['frozen_parameters_unchanged'] and not report['independent_test']
    assert report['evaluation_kind'] == 'resubstitution_on_training_contexts'
    assert learning.read_report(job) == report
    assert all(p.read_bytes()==v for p,v in before.items())
    assert learning.run(package, weights, tmp_path/'runs')[1] == report
    # Uninterrupted run is byte-identical in model parameters to resumed SGD.
    other, complete = learning.run(package, weights, tmp_path/'uninterrupted')
    assert report['weights_sha256'] == complete['weights_sha256']
    assert report['after'] == complete['after']
    share = learning.shareable(report)
    assert set(share).isdisjoint({'config','weights_sha256','preview_sha256','rows_after'})
    progress = job/'progress.LOCAL.json'
    assert progress.is_file()
