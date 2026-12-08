"""Explicit private RGB instance inputs; never relabel customer data as PVIS.

Only saved, current, reviewed-area preparations are accepted. Arrays remain in
an operator-selected private folder. No DSM, model, installer or network access.
"""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tempfile
import zipfile

import cv2
import numpy as np
import rasterio
from rasterio.windows import Window

from . import thermal_partial_training as preparation
from .thermal_partial_comparison import verify_partial_comparison
from .orthophoto_pv_modules import _polygon_mask, _rgb_valid_pixels
from .pv_synthetic_training import _local

CHECK = 'solarcheck-local-rgb-instance-input-1'
PROFILE = 'local-rgb-square-context-area256-whole-ignore-1'
MAX_CONTEXTS = 16


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)


def fingerprint(value):
    return sha256(encoded(value).encode('utf-8')).hexdigest()


def file_hash(path):
    h = sha256()
    with _local(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024**2), b''):
            h.update(block)
    return h.hexdigest()


def atomic_json(path, value):
    path = _local(path)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, suffix='.next', delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(encoded(value).encode('utf-8'))
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def context_arrays(rgb, entry, *, should_cancel=lambda: False):
    """Pure bounded conversion, retaining whole instances and conservative ignore.

    This is not a completeness detector. Caller verifies saved source/snapshot.
    Windows centred on annotations form TRAINING data, never independent tests.
    """
    manifest = entry['manifest']
    semantic = preparation.learning_target(entry)
    if (manifest.get('mask_policy') != preparation.AREA_MASK_POLICY
            or manifest.get('complete_annotation') is not True
            or not isinstance(rgb, np.ndarray) or rgb.dtype != np.uint8
            or rgb.shape != (*semantic.shape, 3) or max(semantic.shape) > 2048
            or not 1 <= len(manifest['geometries']) <= MAX_CONTEXTS):
        raise ValueError('CURRENT_BOUNDED_REVIEW_REQUIRED')
    geometries = manifest['geometries']
    labels = np.zeros(semantic.shape, np.int32)
    polygons = []
    for ordinal, geometry in enumerate(geometries, 1):
        p = np.asarray(geometry['polygon_px'], float)
        if p.shape != (4, 2) or not np.isfinite(p).all():
            raise ValueError('WHOLE_QUADRILATERALS_REQUIRED')
        mask = _polygon_mask(p, width=semantic.shape[1], height=semantic.shape[0])
        if np.any(mask & (labels > 0)):
            raise ValueError('OVERLAPPING_INSTANCE_LABELS')
        labels[mask] = ordinal
        polygons.append(p)
    labels[semantic == 255] = -1
    if not np.array_equal(labels > 0, semantic == 1):
        raise ValueError('INSTANCE_SEMANTIC_MISMATCH')
    images, targets, windows, seen, retained = [], [], [], set(), set()
    height, width = semantic.shape
    for seed, p in enumerate(polygons, 1):
        if should_cancel():
            raise InterruptedError('CANCELLED')
        extent = float(np.ptp(p, axis=0).max()) + 32
        side = next((n for n in (512, 1024, 2048) if n >= extent), None)
        if side is None:
            raise ValueError('MODULE_TOO_LARGE_FOR_CONTEXT')
        left, top = np.floor(p.mean(0)-side/2).astype(int)
        left = max(0, min(int(left), max(0, width-side)))
        top = max(0, min(int(top), max(0, height-side)))
        window = (left, top, side, side)
        if window in seen:
            continue
        seen.add(window)
        cw, ch = min(side, width-left), min(side, height-top)
        image = np.zeros((side, side, 3), np.uint8)
        target = np.full((side, side), -1, np.int32)
        image[:ch, :cw] = rgb[top:top+ch, left:left+cw]
        target[:ch, :cw] = labels[top:top+ch, left:left+cw]
        for ordinal, polygon in enumerate(polygons, 1):
            if (np.any(polygon <= [left, top]) or np.any(polygon >= [left+side-1, top+side-1])):
                fragment = _polygon_mask(polygon, width=side, height=side, left=left, top=top)
                fragment = cv2.dilate(fragment.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
                target[fragment] = -1
        # Same half-up area mean / nearest centre / all-contributor validity as
        # the existing native512 adapter, repeated for larger native contexts.
        while len(target) > 256:
            n = len(target)//2
            image = ((image.reshape(n, 2, n, 2, 3).astype(np.uint16).sum((1, 3))+2)//4).astype(np.uint8)
            valid = (target >= 0).reshape(n, 2, n, 2).all((1, 3))
            target = target[1::2, 1::2].copy()
            target[~valid] = -1
        ids = set(map(int, np.unique(target[target > 0])))
        if not ids or not np.any(target == 0):
            raise ValueError('CONTEXT_LOST_FOREGROUND_OR_BACKGROUND')
        # Every selected module must survive at least one context. No silent
        # loss of a source label or conversion of partial modules to background.
        images.append(image); targets.append(target); windows.append(window); retained |= ids
    if retained != set(range(1, len(polygons)+1)):
        raise ValueError('INSTANCE_LOST_IN_REDUCTION')
    return np.stack(images), np.stack(targets), windows


def capture(comparison, key, *, should_cancel=lambda: False):
    """Read only the explicit saved RGB ROI, preserve sources and preparations."""
    verify_partial_comparison(comparison)
    state = preparation.read_learning_preparation(comparison, key)
    entry = state['entry']
    if (not state['current'] or state['needs_mask_review'] or state['problem'] or not entry
            or preparation.prepared_split(entry) != 'train'):
        raise ValueError('SAVED_CURRENT_TRAIN_PREPARATION_REQUIRED')
    window = entry['manifest']['samples'][0]['source_window']
    with rasterio.open(comparison.rgb_path) as raster:
        channels, valid = _rgb_valid_pixels(raster, comparison._pair.rgb_bands, Window(*window))
        rgb = np.moveaxis(channels, 0, -1).copy()
    semantic = preparation.learning_target(entry)
    if not valid[semantic != 255].all():
        raise ValueError('NODATA_IN_KNOWN_TRAINING_AREA')
    images, targets, windows = context_arrays(rgb, entry, should_cancel=should_cancel)
    verify_partial_comparison(comparison)
    current = preparation.read_learning_preparation(comparison, key)
    if not current['current'] or current['entry'] != entry:
        raise ValueError('PREPARATION_CHANGED')
    binding = dict(snapshot_id=entry['snapshot_id'], review_sha256=entry['review_sha256'],
        source_rgb_sha256=comparison.fingerprints['rgb'], region_key=key,
        group_id=state['group_id'], split='train', context_windows=windows,
        source_module_outlines=len(entry['manifest']['labels']),
        geometry_source_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
    return images, targets, binding


def write_package(root, images, targets, binding):
    root = _local(root)
    root.mkdir(parents=True, exist_ok=True)
    if (images.dtype != np.uint8 or targets.dtype != np.int32
            or images.shape != (*targets.shape, 3) or targets.shape[1:] != (256, 256)
            or not 1 <= len(images) <= MAX_CONTEXTS or targets.min() < -1
            or targets.max() > MAX_CONTEXTS or binding.get('split') != 'train'):
        raise ValueError('BOUNDED_LOCAL_INSTANCE_ARRAYS_REQUIRED')
    config = dict(binding=binding, rgb_sha256=sha256(images.tobytes()).hexdigest(),
        instances_sha256=sha256(targets.tobytes()).hexdigest(), profile=PROFILE)
    identity = fingerprint(config)
    folder = _local(root/identity)
    if folder.exists():
        read_package(folder)
        return folder
    temporary = Path(tempfile.mkdtemp(prefix='local-rgb-next-', dir=root))
    try:
        np.savez_compressed(temporary/'arrays.LOCAL.npz', rgb=images, instances=targets)
        manifest = dict(check=CHECK, profile=PROFILE, input_id=identity, config=config,
            contexts=len(images), module_outlines=binding['source_module_outlines'],
            arrays_sha256=file_hash(temporary/'arrays.LOCAL.npz'), local_only=True,
            image_arrays_saved_locally=True, images_exported=True, images_uploaded=False,
            training_started=False, model_updated=False, independent_test=False,
            production_approved=False)
        manifest['manifest_sha256'] = fingerprint(manifest)
        atomic_json(temporary/'input.LOCAL.json', manifest)
        read_package(temporary, _staging=True)
        temporary.replace(folder)
    finally:
        if temporary.exists():
            import shutil
            shutil.rmtree(temporary)
    return folder


def read_package(folder, *, _staging=False):
    folder = _local(folder)
    path = _local(folder/'input.LOCAL.json')
    if path.stat().st_size > 128_000:
        raise ValueError('INPUT_MANIFEST_TOO_LARGE')
    manifest = json.loads(path.read_text(encoding='utf-8'))
    body = dict(manifest); expected = body.pop('manifest_sha256', None)
    if (expected != fingerprint(body) or manifest.get('check') != CHECK
            or manifest.get('profile') != PROFILE or manifest.get('local_only') is not True
            or manifest.get('training_started') is not False or manifest.get('images_uploaded') is not False
            or manifest.get('independent_test') is not False or manifest.get('production_approved') is not False
            or manifest.get('input_id') != fingerprint(manifest['config'])
            or manifest['config']['binding'].get('split') != 'train'
            or (not _staging and folder.name != manifest['input_id'])):
        raise ValueError('LOCAL_INPUT_IDENTITY_CHANGED')
    arrays = _local(folder/'arrays.LOCAL.npz')
    if arrays.stat().st_size > 10_000_000 or file_hash(arrays) != manifest['arrays_sha256']:
        raise ValueError('LOCAL_INPUT_ARRAYS_CHANGED')
    with zipfile.ZipFile(arrays) as archive:
        if (sorted(i.filename for i in archive.infolist()) != ['instances.npy', 'rgb.npy']
                or sum(i.file_size for i in archive.infolist()) > 8_000_000):
            raise ValueError('UNEXPECTED_LOCAL_ARRAY_MEMBERS')
    with np.load(arrays, allow_pickle=False) as values:
        rgb, target = values['rgb'].copy(), values['instances'].copy()
    if (rgb.dtype != np.uint8 or target.dtype != np.int32
            or rgb.shape != (*target.shape, 3) or target.shape != (manifest['contexts'], 256, 256)
            or not 1 <= len(rgb) <= MAX_CONTEXTS or target.min() < -1 or target.max() > MAX_CONTEXTS
            or manifest['config']['rgb_sha256'] != sha256(rgb.tobytes()).hexdigest()
            or manifest['config']['instances_sha256'] != sha256(target.tobytes()).hexdigest()
            or any(not np.any(t > 0) or not np.any(t == 0) for t in target)):
        raise ValueError('INVALID_LOCAL_INSTANCE_ARRAYS')
    return rgb, target, manifest
