"""Published RGB YOLO instances in the existing local comparison, no training.

Reuses the qualified primitive-tensor loader, reference architecture, decoder,
projective outlines and overlapping native tiles. No serialized model methods,
downloads, label input or replacement of human review.
"""
import json
import os
from pathlib import Path
import sys

import numpy as np

from . import cvut_yolo_research as reference
from . import cvut_yolo_validation as inference
from .cvut_yolo_outlines import projective_outlines
from .module_tiles import detect_tiles
from .pv_hawk_module_detector import checked_bytes
from ..services.pv_synthetic_training import _local

PROFILE = 'cvut-yolov8-rgb-cpu-comparison-1'


def weight_name(variant):
    if variant not in reference.PUBLIC_RGB:
        raise ValueError('PUBLISHED_RGB_YOLO_N_OR_S_REQUIRED')
    return f'cvut-rgb-yolov8{variant}-published.pt'


def runtime_python(root):
    root = _local(Path(root))
    marker = _local(root/'runtime.LOCAL.json')
    if marker.stat().st_size > 32768:
        raise ValueError('SEPARATE_RGB_RUNTIME_REQUIRED')
    data = json.loads(marker.read_text(encoding='utf-8'))
    if (not isinstance(data, dict) or data.get('check') != 'solarcheck-local-rgb-runtime-1'
            or data.get('status') != 'ready' or not isinstance(data.get('runtime'), dict)
            or data['runtime'].get('torch') != '2.15.0+cpu'
            or data['runtime'].get('ultralytics') != '8.1.29'):
        raise ValueError('SEPARATE_RGB_RUNTIME_REQUIRED')
    # Keep the leaf venv symlink on Linux; never accept an arbitrary command.
    python = root/('env/Scripts/python.exe' if sys.platform == 'win32' else 'env/bin/python')
    _local(python.parent)
    if not python.is_file():
        raise ValueError('SEPARATE_RGB_PYTHON_MISSING')
    return str(python)


def validate_manifest(path):
    path = _local(Path(path))
    if path.stat().st_size > 32768:
        raise ValueError('BOUNDED_YOLO_MANIFEST_REQUIRED')
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict):
        raise ValueError('YOLO_MANIFEST_OBJECT_REQUIRED')
    variant = data.get('variant')
    if not isinstance(variant, str) or variant not in reference.PUBLIC_RGB:
        raise ValueError('PUBLISHED_RGB_YOLO_N_OR_S_REQUIRED')
    size, digest, _ = reference.PUBLIC_RGB[variant]
    expected = dict(profile=PROFILE, variant=variant, weights=weight_name(variant),
        weights_bytes=size, weights_sha256=digest, evaluation_allowed=True, production_approved=False)
    if (set(data) != set(expected) or data != expected
            or data['evaluation_allowed'] is not True or data['production_approved'] is not False
            or type(data['weights_bytes']) is not int):
        raise ValueError('QUALIFIED_PUBLISHED_YOLO_MANIFEST_REQUIRED')
    return path.parent, expected


def evaluation_python(path):
    root, _ = validate_manifest(path)
    return runtime_python(root)


class CVUTYoloModuleDetector:
    def __init__(self, path):
        self.root, data = validate_manifest(path)
        runtime_python(self.root)
        self.variant = data['variant']
        self._expected = dict(bytes=data['weights_bytes'], sha256=data['weights_sha256'])
        self._weights = self.root/data['weights']
        raw = checked_bytes(self._weights, self._expected)
        os.environ['YOLO_AUTOINSTALL'] = 'false'
        os.environ['YOLO_CONFIG_DIR'] = str(self.root/'yolo-settings')
        os.environ['MPLCONFIGDIR'] = str(self.root/'matplotlib')
        import torch
        torch.set_num_threads(2)
        self.torch = torch
        # Exact declared bytes -> inert checkpoint aliases -> standard graph.
        state = reference.published_rgb_state(raw, torch, self.variant)
        self.model = reference.reference_model(torch, state, self.variant)
        self.name = f'cvut-published-yolov8{self.variant}-rgb-grid1024'
        self.description = dict(provider='CVUT / published RGB YOLOv8'+self.variant,
            model_version='published-8.1.29-'+self.variant, profile=PROFILE, variant=self.variant,
            weights_sha256=data['weights_sha256'], backend='pytorch-cpu-2.15.0+cpu',
            preprocessing='native1024-area256-overlap-half-rgb-unit',
            input_size=256, native_tile_size=1024, confidence_threshold=.25, nms_iou=.7,
            source='PV_module_segmentation_dataset.zip', evaluation_allowed=True,
            production_approved=False, code_license='AGPL-3.0',
            notice='Veröffentlichte Gewichte unverändert; Einzelmodulqualität und Weitergaberechte offen.')

    def detect_array(self, bgr):
        return self._detect_array_tiles(bgr, native_tile_size=1024)

    def _detect_array_tiles(self, bgr, *, native_tile_size):
        if type(native_tile_size) is not int or native_tile_size not in (1024, 2048):
            raise ValueError('EXPLICIT_YOLO_CONTEXT_REQUIRED')
        if (not isinstance(bgr, np.ndarray) or bgr.dtype != np.uint8 or bgr.ndim != 3
                or bgr.shape[2] != 3 or not 1 <= min(bgr.shape[:2])
                or max(bgr.shape[:2]) > 2048):
            raise ValueError('BOUNDED_NATIVE_RGB_WINDOW_REQUIRED')

        counts = dict(post_nms_instances=0, accepted_outlines=0,
            rejected_empty_or_small=0, rejected_boundary=0, rejected_fill=0,
            rejected_geometry_or_duplicate=0)

        def detector(rgb):
            boxes, masks, confidence = inference.infer(self.torch, self.model, rgb)
            _, kept, stage = projective_outlines(boxes, masks, confidence)
            counts['post_nms_instances'] += stage['input_instances']
            counts['accepted_outlines'] += stage['accepted_outlines']
            for name, value in stage['rejected'].items():
                counts['rejected_'+name] += value
            return kept

        # Existing tile planner/maps: no stretching, source edits or DSM input.
        found, tiles = detect_tiles(np.ascontiguousarray(bgr[:, :, ::-1]), detector,
            sizes=(native_tile_size,), maximum_tiles=9 if native_tile_size == 1024 else 1)
        if len(found) > 2000:
            raise ValueError('YOLO_COMPARISON_PROPOSAL_LIMIT')
        checked_bytes(self._weights, self._expected)
        self.last_yolo_diagnostics = dict(model_score_threshold=.25, box_nms_iou=.7,
            tiles_total=tiles['planned_tiles'], tiles_processed=tiles['processed_tiles'],
            **counts, rejected_internal_edge=tiles['internal_edge'],
            rejected_tile_nodata_or_outside=tiles['nodata_or_outside'],
            rejected_cross_tile_geometry_or_duplicate=tiles['duplicate_or_geometry_suppressed'],
            output_outlines=len(found))
        return found
