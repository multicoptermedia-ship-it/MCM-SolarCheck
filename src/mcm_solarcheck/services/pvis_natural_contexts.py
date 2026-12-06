"""Natural foreshortened PUBLIC train009 contexts, never validation aliases.

Source verification stays with the existing public archive auditor. Selection
uses training annotations only; all annotations remain present when rasterizing.
"""
import math
from hashlib import sha256

import numpy as np

from . import pvis_image_adapter as original
from .pvis_public_training_data import fingerprint
from ..vision.polygon_geometry import is_valid_module_polygon

PROFILE = 'pvis-rgb-native256-whole-ignore-1'


def contexts(image, annotations, *, station, maximum=4):
    if station != '009':
        raise PermissionError('Only declared public training009 metadata allowed')
    if type(maximum) is not int or not 1 <= maximum <= 4:
        raise ValueError('At most four native contexts per image')
    if any(a.get('image_id') != image['id'] for a in annotations):
        raise ValueError('Source image and annotations differ')
    width, height = image['width'], image['height']
    if (type(width) is not int or type(height) is not int or min(width, height) < 256
            or width*height > original.MAX_PIXELS):
        raise ValueError('Bounded native public image required')
    choices = set()
    for annotation in annotations:
        polygons = annotation.get('segmentation')
        if (not isinstance(polygons, list) or len(polygons) != 1
                or not isinstance(polygons[0], list) or len(polygons[0]) != 8):
            continue
        if any(type(n) not in (int, float) or not math.isfinite(n) for n in polygons[0]):
            continue
        polygon = list(zip(polygons[0][::2], polygons[0][1::2]))
        if not is_valid_module_polygon(polygon):
            continue
        x, y = zip(*polygon)
        if original._source_boundary((min(x), min(y), max(x), max(y)), width, height):
            continue
        longest = max(math.dist(polygon[i], polygon[(i+1) % 4]) for i in range(4))
        area = abs(sum(polygon[i][0]*polygon[(i+1) % 4][1]
                       - polygon[(i+1) % 4][0]*polygon[i][1] for i in range(4)))/2
        if not 32 <= longest <= 240 or area < 256 or area/longest**2 > .2:
            continue
        left = max(0, min(int((min(x)+max(x))/2-128), width-256))
        top = max(0, min(int((min(y)+max(y))/2-128), height-256))
        choices.add((round(area/longest**2, 5), left, top))
    result = []
    for ratio, left, top in sorted(choices):
        if all((left-a)**2+(top-b)**2 >= 128**2 for a, b, _, _ in result):
            result.append((left, top, 256, 256))
        if len(result) == maximum:
            break
    return tuple(result)


def native_sample(jpeg, image, annotations, *, station, window, should_cancel=lambda: False):
    """Existing native256 adapter plus whole-instance ambiguity exclusion.

    The caller first verifies the public archive and annotation associations.
    No resizing, image modification, label-policy translation or model occurs.
    """
    if station != '009':
        raise PermissionError('Only public train009 pixels allowed')
    if any(a.get('image_id') != image['id'] for a in annotations):
        raise ValueError('Source image and annotations differ')
    sample = original.load_sample(jpeg, image, annotations, station='009', split='train',
        size=256, window=window, should_cancel=should_cancel)
    by_id = {a['id']: a for a in annotations}
    if len(by_id) != len(annotations):
        raise ValueError('Unique source annotation associations required')
    labels = sample.instances.copy()
    unsafe = labels < 0
    removed = np.zeros_like(unsafe)
    removed_ids = []
    left, top, _, _ = window
    for identity, source_id in sample.record['source_annotation_ids'].items():
        if should_cancel():
            raise KeyboardInterrupt
        annotation = by_id[source_id]
        mask = original._polygons_mask(original._polygons(annotation), width=256,
            height=256, left=left+.5, top=top+.5)
        if np.any(mask & unsafe):
            removed |= mask
            removed_ids.append(int(identity))
    labels[removed] = -1
    if not np.any(labels > 0) or not np.any(labels == 0):
        raise ValueError('Foreground/background lost after whole-instance exclusion')
    retained = set(int(i) for i in np.unique(labels) if i > 0)
    record = dict(sample.record)
    record.pop('record_sha256')
    record.update(profile=PROFILE, original_record_sha256=sample.record['record_sha256'],
        instances_sha256=sha256(labels.astype('<i4').tobytes()).hexdigest(),
        whole_ambiguous_instances_ignored=len(removed_ids), retained_instances=len(retained),
        source_annotation_ids={i: a for i, a in sample.record['source_annotation_ids'].items() if int(i) in retained},
        pixels=dict(background=int((labels == 0).sum()), pv=int((labels > 0).sum()),
                    ignored=int((labels < 0).sum())))
    record['record_sha256'] = fingerprint(record)
    return sample.rgb, labels, record
