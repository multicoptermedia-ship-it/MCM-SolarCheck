"""Read-only public grid references. No model, training, split inference or clipping.

The published YOLO text exports are deliberately not inputs. Source grid corners
remain projected annotations, not verified visible corners or physical IDs.
"""
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import PurePosixPath

from PIL import Image
import cv2
import numpy as np

from .pvis_public_training_data import fingerprint, training_arrays
from .orthophoto_pv_modules import _polygons_mask
from ..vision.polygon_geometry import is_valid_module_polygon

SOURCE = 'https://imr.ciirc.cvut.cz/Datasets/PVsegmentation'
PREFIX = 'RGB/yolo_training/modules2_training_data/'
CATALOG_SHA = 'c0977c88e9e548c1a67da930032c60a3be59663e3384c2a03444cbd74636cbd8'
CHECK = 'solarcheck-cvut-grid-reference-1'
GROUP = 'cvut-rgb-unpartitioned-source-1'
FALSE_FLAGS = ('training_started', 'training_ready', 'image_decoding_verified',
    'customer_images_read', 'model_updated', 'test_pixels_read', 'accuracy_verified',
    'automatically_accepted', 'physical_module_ids_confirmed', 'coverage_verified',
    'georeferencing_verified', 'temperature_verified', 'pair_registered',
    'production_approved', 'station_disjoint', 'visible_corner_eligibility_verified')


def sealed(value, key):
    result = dict(value)
    result.pop(key, None)
    result[key] = fingerprint(result)
    return result


def _unique(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError('Duplicate JSON field')
        value[key] = item
    return value


def _name(value):
    if (not isinstance(value, str) or not 1 <= len(value) <= 300
            or PurePosixPath(value).name != value or value in ('.', '..')
            or any(ord(c) < 32 or c in '\\:' for c in value)):
        raise ValueError('Public image basename required')
    return value


class GridGeometryError(ValueError):
    """An entire source image is quarantined when its regions are ambiguous."""
    def __init__(self, reason, source_cells):
        super().__init__(reason)
        self.source_cells = source_cells


def qualify_grid(data, *, image_name, width, height):
    """Keep original coordinates; deduplicate cyclic/reversed exact polygons.

    Boundary/truncated references stay explicit ignore regions. A malformed or
    nonconvex region quarantines the whole image, never an invented background.
    """
    _name(image_name)
    if (type(width) is not int or type(height) is not int or min(width, height) < 2
            or width * height > 25_000_000 or type(data) is not bytes
            or not 0 < len(data) <= 2_000_000):
        raise ValueError('Bounded grid and image dimensions required')
    obj = json.loads(data, object_pairs_hook=_unique,
        parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))
    if not isinstance(obj, dict) or obj.get('image') != image_name:
        raise ValueError('Grid and public image association differs')
    cells = obj.get('grid_cells')
    if not isinstance(cells, list) or not 1 <= len(cells) <= 10_000:
        raise ValueError('Bounded nonempty grid cells required')
    regions, identities = {}, {}
    for ordinal, cell in enumerate(cells, 1):
        if (not isinstance(cell, dict) or type(cell.get('truncated')) is not bool
                or not isinstance(cell.get('corners'), list) or len(cell['corners']) != 4):
            raise GridGeometryError('Invalid grid region structure', len(cells))
        points = []
        for point in cell['corners']:
            if not isinstance(point, dict):
                raise GridGeometryError('Invalid corner', len(cells))
            pair = tuple(point.get(k) for k in ('x', 'y'))
            if any(type(n) not in (int, float) or not math.isfinite(n)
                    or abs(n) > 100_000 for n in pair):
                raise GridGeometryError('Invalid corner coordinates', len(cells))
            points.append(pair)
        polygon = tuple(points)
        if not is_valid_module_polygon(polygon):
            raise GridGeometryError('Invalid whole-module quadrilateral', len(cells))
        keys = [ring[i:] + ring[:i] for ring in (polygon, polygon[::-1]) for i in range(4)]
        key = min(keys)
        # Provider IDs are observations only, but one ID cannot mean two shapes.
        identity = cell.get('id')
        if (not isinstance(identity, str) or not 1 <= len(identity) <= 200
                or identity in identities and identities[identity] != key):
            raise GridGeometryError('Ambiguous annotation observation', len(cells))
        identities[identity] = key
        x, y = zip(*polygon)
        reasons = set()
        if cell['truncated']:
            reasons.add('source_truncated')
        if min(x) <= 1 or min(y) <= 1 or max(x) >= width-1 or max(y) >= height-1:
            reasons.add('source_boundary')
        if key in regions:
            regions[key]['source_ordinals'].append(ordinal)
            regions[key]['ignore_reasons'] = sorted(set(regions[key]['ignore_reasons']) | reasons)
        else:
            regions[key] = dict(polygon=[list(p) for p in polygon],
                source_ordinals=[ordinal], ignore_reasons=sorted(reasons))
    regions = list(regions.values())
    counts = dict(source_cells=len(cells), accepted=sum(not r['ignore_reasons'] for r in regions),
        ignored=sum(bool(r['ignore_reasons']) for r in regions),
        duplicates=len(cells)-len(regions), quarantined=0)
    return sealed(dict(image_name=image_name, width=width, height=height,
        grid_sha256=sha256(data).hexdigest(), counts=counts, regions=regions, geometry_status='qualified',
        label_policy='cvut-original-projected-grid-no-clipping-1'), 'reference_sha256')


def qualify_catalog(catalog, read_member, *, should_cancel=lambda: False,
                    expected_catalog_sha256=None):
    """Caller supplies immutable public ZIP bytes, not a filesystem directory.

    The default is pinned to observed public member SHA256s. The explicit digest
    argument lets synthetic contracts exercise this code without public data.
    """
    expected_catalog_sha256 = expected_catalog_sha256 or CATALOG_SHA
    if (not isinstance(catalog, dict) or catalog != sealed(catalog, 'catalog_sha256')
            or catalog.get('catalog_sha256') != expected_catalog_sha256
            or catalog.get('check') != 'solarcheck-cvut-grid-source-catalog-1'
            or catalog.get('source_url') != SOURCE
            or catalog.get('checksum_kind') != 'locally_observed_members_not_publisher_verified'
            or catalog.get('license_declared') != 'CC-BY-4.0'
            or catalog.get('image_decoding_verified') is not False):
        raise ValueError('Known public source catalog required')
    members = catalog.get('members')
    if not isinstance(members, list) or not 1 <= len(members) <= 100:
        raise ValueError('Bounded source catalog required')
    rows, seen = [], set()
    for spec in members:
        if should_cancel():
            raise KeyboardInterrupt
        name = _name(spec['image_name'])
        if (spec['image_member'] != PREFIX+'images_all/'+name
                or not spec['grid_member'].startswith(PREFIX+'annotations_grid/')
                or PurePosixPath(spec['grid_member']).suffix != '.json'
                or '..' in PurePosixPath(spec['grid_member']).parts
                or spec['image_member'] in seen):
            raise ValueError('Unique public source associations required')
        seen.add(spec['image_member'])
        payloads = {}
        for kind, limit in (('grid', 2_000_000), ('image', 4_000_000)):
            size = spec[kind+'_bytes']
            if type(size) is not int or not 0 < size <= limit:
                raise ValueError('Public member exceeds limit')
            data = read_member(spec[kind+'_member'], size)
            if type(data) is not bytes or len(data) != size or sha256(data).hexdigest() != spec[kind+'_sha256']:
                raise ValueError('Public member SHA256 or length differs')
            payloads[kind] = data
        with Image.open(BytesIO(payloads['image'])) as image:
            if (image.format not in ('JPEG', 'PNG') or image.format != spec['format']
                    or image.mode != 'RGB' or image.mode != spec['mode']
                    or image.size != (spec['width'], spec['height'])):
                raise ValueError('Public RGB image header differs')
        # Header inspection only: no .load(), conversion or EXIF/pixel export.
        try:
            reference = qualify_grid(payloads['grid'], image_name=name,
                width=spec['width'], height=spec['height'])
        except GridGeometryError as error:
            reference = sealed(dict(image_name=name, width=spec['width'], height=spec['height'],
                grid_sha256=sha256(payloads['grid']).hexdigest(),
                geometry_status='quarantined_ambiguous_geometry', quarantine_reason=str(error),
                counts=dict(source_cells=error.source_cells, accepted=0, ignored=0,
                            duplicates=0, quarantined=error.source_cells), regions=[],
                label_policy='cvut-original-projected-grid-no-clipping-1'), 'reference_sha256')
        rows.append(dict(reference=reference, grid_member=spec['grid_member'],
            image_member=spec['image_member'], image_sha256=spec['image_sha256'],
            group=GROUP, split='unassigned'))
    if should_cancel():
        raise KeyboardInterrupt
    totals = {k: sum(r['reference']['counts'][k] for r in rows)
              for k in ('source_cells', 'accepted', 'ignored', 'duplicates', 'quarantined')}
    return sealed(dict(check=CHECK, status='qualified_geometry_not_training_ready',
        source_url=SOURCE, source_catalog_sha256=expected_catalog_sha256,
        checksum_kind='locally_observed_members_not_publisher_verified',
        label_policy='cvut-original-projected-grid-no-clipping-1',
        license_declared='CC-BY-4.0', license_decision='unreviewed',
        images=len(rows), images_quarantined=sum(bool(r['reference']['counts']['quarantined']) for r in rows), totals=totals, rows=rows,
        notice='Original projected grid references only; no visible-corner, complete-background or site-split claim. Ungrouped source views remain together and unassigned. No training, model or image decoding.',
        **{k: False for k in FALSE_FLAGS}), 'report_sha256')


def verify_report(value):
    if (not isinstance(value, dict) or value != sealed(value, 'report_sha256')
            or value.get('check') != CHECK or value.get('status') != 'qualified_geometry_not_training_ready'
            or value.get('source_catalog_sha256') != CATALOG_SHA
            or value.get('source_url') != SOURCE or value.get('license_declared') != 'CC-BY-4.0'
            or value.get('license_decision') != 'unreviewed'
            or value.get('checksum_kind') != 'locally_observed_members_not_publisher_verified'
            or value.get('label_policy') != 'cvut-original-projected-grid-no-clipping-1'
            or any(value.get(k) is not False for k in FALSE_FLAGS)):
        raise ValueError('Grid reference report identity or scope differs')
    rows = value.get('rows')
    if not isinstance(rows, list) or len(rows) != value.get('images') or len(rows) != 53:
        raise ValueError('Public grid reference population differs')
    for row in rows:
        ref = row['reference']
        counts = ref['counts']
        if (ref != sealed(ref, 'reference_sha256') or row.get('group') != GROUP
                or row.get('split') != 'unassigned'
                or counts['source_cells'] != counts['accepted']+counts['ignored']+counts['duplicates']+counts['quarantined']
                or len(ref['regions']) != counts['accepted']+counts['ignored']
                or sum(len(r['source_ordinals']) for r in ref['regions']) != counts['source_cells']-counts['quarantined']):
            raise ValueError('Grid reference counts or source grouping differs')
        if (any(type(n) is not int or n < 0 for n in counts.values())
                or not 1 <= counts['source_cells'] <= 10_000
                or ref.get('label_policy') != 'cvut-original-projected-grid-no-clipping-1'
                or counts['accepted'] != sum(not r['ignore_reasons'] for r in ref['regions'])
                or counts['ignored'] != sum(bool(r['ignore_reasons']) for r in ref['regions'])):
            raise ValueError('Grid reference semantics differ')
        if counts['quarantined']:
            if (ref.get('geometry_status') != 'quarantined_ambiguous_geometry'
                    or counts['quarantined'] != counts['source_cells'] or ref['regions']):
                raise ValueError('Ambiguous source image must stay entirely quarantined')
        else:
            ordinals = [i for r in ref['regions'] for i in r['source_ordinals']]
            if (ref.get('geometry_status') != 'qualified'
                    or any(type(i) is not int for i in ordinals)
                    or sorted(ordinals) != list(range(1, counts['source_cells']+1))):
                raise ValueError('Grid observation population differs')
        for region in ref['regions']:
            if (len(region['polygon']) != 4
                    or not is_valid_module_polygon(region['polygon'])
                    or any(not math.isfinite(v) for p in region['polygon'] for v in p)
                    or not set(region['ignore_reasons']) <= {'source_boundary', 'source_truncated'}):
                raise ValueError('Stored reference geometry differs')
    if value['totals'] != {k: sum(r['reference']['counts'][k] for r in rows)
                         for k in ('source_cells', 'accepted', 'ignored', 'duplicates', 'quarantined')}:
        raise ValueError('Grid reference totals differ')
    if value.get('images_quarantined') != sum(bool(r['reference']['counts']['quarantined']) for r in rows):
        raise ValueError('Quarantined source population differs')
    return value


def crop_grid(rgb, reference, window, *, reviewed_background=False):
    """Explicitly reviewed public native512 context -> existing256 contract.

    The caller must bind decoded public RGB to its catalog SHA first. Background
    review concerns this exact crop, never the complete source image or dataset.
    Partial/source-boundary/overlapping targets become whole ignore regions.
    """
    if reviewed_background is not True:
        raise ValueError('Explicit review of this public crop background required')
    if (reference != sealed(reference, 'reference_sha256')
            or reference.get('geometry_status') != 'qualified'
            or reference.get('label_policy') != 'cvut-original-projected-grid-no-clipping-1'
            or not isinstance(rgb, np.ndarray) or rgb.dtype != np.uint8
            or rgb.shape != (reference['height'], reference['width'], 3)
            or type(window) is not tuple or len(window) != 4
            or any(type(v) is not int for v in window) or window[2:] != (512, 512)
            or not 0 <= window[0] < rgb.shape[1] or not 0 <= window[1] < rgb.shape[0]):
        raise ValueError('Verified public RGB reference and native512 window required')
    left, top, _, _ = window
    height, width = min(512, rgb.shape[0]-top), min(512, rgb.shape[1]-left)
    native = np.zeros((512, 512, 3), np.uint8)
    native[:height, :width] = rgb[top:top+height, left:left+width]
    ignored = np.ones((512, 512), bool)
    ignored[:height, :width] = False
    labels = np.zeros((512, 512), np.int32)
    candidates, overlap = [], np.zeros((512, 512), bool)
    for ordinal, region in enumerate(reference['regions'], 1):
        polygon = region['polygon']
        x, y = zip(*polygon)
        if max(x) <= left or max(y) <= top or min(x) >= left+512 or min(y) >= top+512:
            continue
        mask = _polygons_mask([polygon], width=512, height=512, left=left+.5, top=top+.5)
        if (region['ignore_reasons'] or min(x) < left or min(y) < top
                or max(x) > left+512 or max(y) > top+512):
            ignored |= mask
        else:
            overlap |= mask & (labels > 0)
            labels[mask] = ordinal
            candidates.append((ordinal, mask))
    # No half-module positives from ambiguity or overlap. Inspect against one
    # fixed ignore mask so a removed neighbor cannot cascade through an array.
    ignored |= overlap
    unsafe = cv2.dilate(ignored.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    labels[:] = 0
    retained, excluded = 0, 0
    for ordinal, mask in candidates:
        if np.any(mask & unsafe):
            ignored |= mask
            excluded += 1
        else:
            labels[mask] = ordinal
            retained += int(mask.any())
    labels[ignored | unsafe] = -1
    pixels, targets = training_arrays(native, labels)
    record = dict(profile='cvut-grid-public-native512-area256-whole-ignore-1',
        reference_sha256=reference['reference_sha256'], window=list(window),
        decoded_public_rgb_sha256=sha256(rgb.tobytes()).hexdigest(),
        rgb_sha256=sha256(pixels.tobytes()).hexdigest(),
        instances_sha256=sha256(targets.astype('<i4').tobytes()).hexdigest(),
        reviewed_crop_background=True, retained_whole_instances=retained,
        ambiguous_whole_instances_ignored=excluded,
        pixels=dict(background=int((targets == 0).sum()), pv=int((targets > 0).sum()),
                    ignored=int((targets < 0).sum())))
    return pixels, targets, sealed(record, 'record_sha256')
