"""Private-input contracts tested with generated RGB/annotations only."""
from copy import deepcopy
import json
from pathlib import Path

import numpy as np
import pytest

from mcm_solarcheck.services import local_rgb_learning_data as data
from mcm_solarcheck.services import thermal_partial_training as preparation
from mcm_solarcheck.services import thermal_partial_pv as pv
from mcm_solarcheck.services import thermal_partial_comparison as comparison
from test_thermal_partial_training import reviewed, save
from test_thermal_partial_pv import module_scene
from test_thermal_partial_comparison import scene
from test_opensfm_sparse_bridge import sparse_source


def generated():
    rgb = np.full((1024, 1536, 3), 80, np.uint8)
    polys = [[(80, 90), (240, 90), (240, 240), (80, 240)],
        [(400, 90), (560, 90), (560, 240), (400, 240)],
        [(720, 90), (880, 90), (880, 240), (720, 240)]]
    entry = dict(manifest=dict(mask_policy=preparation.AREA_MASK_POLICY, complete_annotation=True,
        samples=[dict(source_window=[0, 0, 1536, 1024])], geometries=[dict(polygon_px=p) for p in polys],
        ignore_polygons_px=[], learning_area_px=[(30, 40), (1000, 40), (1000, 400), (30, 400)]))
    return rgb, entry


def binding(count=3):
    return dict(split='train', source_module_outlines=count, snapshot_id='synthetic-only')


def test_three_whole_instances_survive_with_partial_fragments_unknown_and_no_source_changes():
    rgb, entry = generated(); original = rgb.copy(); before = deepcopy(entry)
    images, targets, windows = data.context_arrays(rgb, entry)
    assert images.dtype == np.uint8 and targets.dtype == np.int32
    assert images.shape[1:] == (256, 256, 3)
    assert set(np.unique(targets)) == {-1, 0, 1, 2, 3}
    # First context contains the second module only partially: no positive2.
    assert 2 not in targets[0]
    assert np.any(targets[0, 70:100, 230:250] == -1)
    assert np.all(targets[:, 220:] == -1)
    assert np.array_equal(rgb, original) and entry == before
    assert len(set(windows)) == len(windows)


@pytest.mark.parametrize('change', ['unbounded', 'incomplete', 'overlap', 'many', 'dtype'])
def test_invalid_or_unreviewed_inputs_fail_before_package(change):
    rgb, entry = generated()
    if change == 'unbounded': entry['manifest']['mask_policy'] = preparation.MASK_POLICY
    if change == 'incomplete': entry['manifest']['complete_annotation'] = False
    if change == 'overlap': entry['manifest']['geometries'].append(deepcopy(entry['manifest']['geometries'][0]))
    if change == 'many': entry['manifest']['geometries'] *= 6
    if change == 'dtype': rgb = rgb.astype(float)
    with pytest.raises(ValueError): data.context_arrays(rgb, entry)


def test_cancel_during_context_preparation_cannot_publish_partial_arrays():
    rgb, entry = generated()
    with pytest.raises(InterruptedError): data.context_arrays(rgb, entry, should_cancel=lambda: True)


def test_larger_context_repeated_area_reduction_preserves_unknown_and_instance():
    rgb = np.full((1536, 1536, 3), 80, np.uint8)
    entry = dict(manifest=dict(mask_policy=preparation.AREA_MASK_POLICY, complete_annotation=True,
        samples=[dict(source_window=[0, 0, 1536, 1536])],
        geometries=[dict(polygon_px=[(300, 300), (1000, 300), (1000, 650), (300, 650)])],
        ignore_polygons_px=[], learning_area_px=[(100, 100), (1200, 100), (1200, 900), (100, 900)]))
    images, targets, windows = data.context_arrays(rgb, entry)
    assert windows[0][2:] == (1024, 1024)
    assert set(np.unique(targets)) == {-1, 0, 1}


def test_local_package_reopen_preserves_arrays_and_rejects_tampering(tmp_path):
    rgb, entry = generated(); images, targets, _ = data.context_arrays(rgb, entry)
    folder = data.write_package(tmp_path/'own-local', images, targets, binding())
    first = {p.name: p.read_bytes() for p in folder.iterdir()}
    a, b, manifest = data.read_package(folder)
    assert np.array_equal(a, images) and np.array_equal(b, targets)
    assert manifest['check'] != 'solarcheck-pvis-public-training-data-1'
    assert manifest['images_exported'] and not manifest['images_uploaded']
    assert not manifest['training_started'] and not manifest['independent_test']
    assert data.write_package(tmp_path/'own-local', images, targets, binding()) == folder
    assert all((folder/n).read_bytes() == v for n, v in first.items())
    path = folder/'arrays.LOCAL.npz'; path.write_bytes(path.read_bytes()+b'changed')
    with pytest.raises(ValueError, match='ARRAYS_CHANGED'): data.read_package(folder)


def test_invalid_manifest_and_nontrain_split_do_not_authorize_customer_training(tmp_path):
    rgb, entry = generated(); images, targets, _ = data.context_arrays(rgb, entry)
    with pytest.raises(ValueError): data.write_package(tmp_path, images, targets, dict(split='test'))
    folder = data.write_package(tmp_path/'own-local', images, targets, binding())
    path = folder/'input.LOCAL.json'; value = json.loads(path.read_text())
    value['training_started'] = True
    value.pop('manifest_sha256'); value['manifest_sha256'] = data.fingerprint(value)
    path.write_text(json.dumps(value))
    with pytest.raises(ValueError, match='IDENTITY_CHANGED'): data.read_package(folder)


def test_no_git_or_linked_private_package(tmp_path):
    (tmp_path/'.git').mkdir(); (tmp_path/'.git/HEAD').write_text('synthetic')
    rgb, entry = generated(); images, targets, _ = data.context_arrays(rgb, entry)
    with pytest.raises(ValueError): data.write_package(tmp_path/'inside-git', images, targets, binding())


def test_real_saved_preparation_capture_reads_only_bounded_rgb_and_preserves_every_source(module_scene, monkeypatch):
    source, value = module_scene
    key, region = reviewed(value)
    # Fixture modules are at opposite corners. Both remain in one reviewed area.
    pv.save_module_review(value, {key: region}, key)
    state = save(value, key, learning_area=((2, 2), (755, 2), (755, 555), (2, 555)))
    originals = {p: p.read_bytes() for p in (value.rgb_path, value.thermal_path,
        value.folder/pv.STATE, value.folder/preparation.STATE, value.folder/comparison.STATE)}
    monkeypatch.setattr(pv, '_detect_orthophoto_pv_pair', lambda *a, **k: pytest.fail('No detector'))
    # Fixture group hashes to a deterministic split; preserve the real group
    # contract and choose a TRAIN group before attempting local training input.
    if preparation.prepared_split(state) != 'train':
        for n in range(30):
            state = preparation.save_learning_preparation(value, key, reviewer='Synthetic reviewer',
                group_id=f'Synthetic training plant {n}', complete_annotation=True,
                expected_review_sha256=preparation.read_learning_preparation(value,key)['review_sha256'],
                learning_area=((2, 2), (755, 2), (755, 555), (2, 555)))
            if preparation.prepared_split(state) == 'train':break
        originals[value.folder/preparation.STATE] = (value.folder/preparation.STATE).read_bytes()
    images, targets, bound = data.capture(value, key)
    assert len(images) and set(np.unique(targets)) >= {-1, 0, 1}
    assert bound['snapshot_id'] == state['snapshot_id'] and bound['split'] == 'train'
    assert all(p.read_bytes() == v for p,v in originals.items())
    region['entries'][0]['note'] = 'Synthetic changed review'
    pv.save_module_review(value, {key: region}, key)
    with pytest.raises(ValueError, match='SAVED_CURRENT'): data.capture(value, key)
