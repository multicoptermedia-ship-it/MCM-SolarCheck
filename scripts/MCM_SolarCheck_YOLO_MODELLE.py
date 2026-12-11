"""Prepare published YOLO n/s for local comparison. No images or training."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import os
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from mcm_solarcheck.services.pv_synthetic_training import _local
from mcm_solarcheck.services.local_rgb_learning_data import atomic_json
from mcm_solarcheck.vision import cvut_yolo_module_detector as yolo


def import_weight(source, root, variant):
    size, digest, _ = yolo.reference.PUBLIC_RGB[variant]
    source = _local(Path(source).absolute())
    if source.suffix.lower() == '.zip':
        member = f'RGB/yolo_training/modules2_trained_YOLOv8{variant}/weights/best.pt'
        with zipfile.ZipFile(source) as archive:
            matches = [info for info in archive.infolist() if info.filename == member]
            if len(matches) != 1 or matches[0].file_size != size or matches[0].flag_bits & 1:
                raise ValueError('QUALIFIED_PUBLIC_RGB_PACKAGE_REQUIRED')
            raw = archive.read(matches[0])
    else:
        if source.stat().st_size != size:
            raise ValueError('QUALIFIED_PUBLIC_RGB_WEIGHTS_REQUIRED')
        raw = source.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError('PUBLIC_RGB_WEIGHTS_DIFFER')
    target = _local(root/yolo.weight_name(variant))
    if target.exists():
        if target.read_bytes() != raw:
            raise ValueError('PRESERVE_EXISTING_YOLO_WEIGHTS')
    else:
        with target.open('xb') as stream:
            stream.write(raw)
    return dict(profile=yolo.PROFILE, variant=variant, weights=target.name,
        weights_bytes=size, weights_sha256=digest, evaluation_allowed=True, production_approved=False)


def prepare(runtime, weights, variants):
    from MCM_SolarCheck_CVUT_PAKETPRUEFUNG import package_lock
    root = _local(Path(runtime).absolute())
    executable = yolo.runtime_python(root)
    with package_lock(root, 'rgb-runtime.lock'):
        descriptions = [(v, import_weight(weights, root, v)) for v in variants]
        env = dict(os.environ, PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1',
            PYTHONPATH='', YOLO_AUTOINSTALL='false', MPLCONFIGDIR=str(root/'matplotlib'),
            YOLO_CONFIG_DIR=str(root/'yolo-settings'))
        for variant, _ in descriptions:
            subprocess.run([executable, str(Path(__file__).resolve()), '--probe', '--runtime-prefix', str(root),
                '--variant', variant], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=120, check=True)
        # Publish only after all requested models load and execute successfully.
        for variant, description in descriptions:
            target = root/f'cvut-yolov8{variant}-rgb.LOCAL.json'
            if target.exists() and json.loads(_local(target).read_text(encoding='utf-8')) != description:
                raise ValueError('PRESERVE_EXISTING_YOLO_MANIFEST')
        for variant, description in descriptions:
            atomic_json(root/f'cvut-yolov8{variant}-rgb.LOCAL.json', description)
    return dict(check='solarcheck-published-yolo-models-ready-1', variants=list(variants),
        training_started=False, customer_images_read=False, model_updated=False, production_approved=False)


def probe(runtime, variant):
    import numpy as np
    import torch
    root = _local(Path(runtime).absolute())
    size, digest, _ = yolo.reference.PUBLIC_RGB[variant]
    raw = yolo.checked_bytes(root/yolo.weight_name(variant), dict(bytes=size, sha256=digest))
    torch.set_num_threads(2)
    model = yolo.reference.reference_model(torch,
        yolo.reference.published_rgb_state(raw, torch, variant), variant)
    boxes, masks, confidence = yolo.inference.infer(torch, model, np.zeros((256,256,3), np.uint8))
    yolo.projective_outlines(boxes, masks, confidence)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime-prefix'); parser.add_argument('--weights')
    parser.add_argument('--variant', choices=('n','s','both'), default='both')
    parser.add_argument('--probe', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    app = None
    try:
        if args.probe:
            if args.variant == 'both' or not args.runtime_prefix:
                raise ValueError('EXPLICIT_PROBE_VARIANT_REQUIRED')
            probe(args.runtime_prefix, args.variant)
            return 0
        if not args.runtime_prefix or not args.weights:
            from PySide6.QtWidgets import QApplication, QFileDialog
            app = QApplication.instance() or QApplication([])
            if not args.runtime_prefix:
                marker, _ = QFileDialog.getOpenFileName(None, 'Vorbereitete RGB-Umgebung wählen – runtime.LOCAL.json', '',
                    'RGB-Umgebung (runtime.LOCAL.json)')
                if not marker: return 0
                args.runtime_prefix = str(Path(marker).parent)
            if not args.weights:
                args.weights, _ = QFileDialog.getOpenFileName(None, 'Vorhandenes CVUT-Paket mit veröffentlichten RGB-YOLO-Gewichten wählen', '',
                    'PV-Modul-Paket oder Gewichte (*.zip *.pt)')
                if not args.weights: return 0
        variants = ('n','s') if args.variant == 'both' else (args.variant,)
        if args.variant == 'both' and Path(args.weights).suffix.lower() != '.zip':
            source = _local(Path(args.weights).absolute())
            variants = tuple(v for v, (size, _, _) in yolo.reference.PUBLIC_RGB.items()
                if source.stat().st_size == size)
            if len(variants) != 1:
                raise ValueError('QUALIFIED_PUBLIC_RGB_WEIGHTS_REQUIRED')
        result = prepare(args.runtime_prefix, args.weights, variants)
        print(json.dumps(result), flush=True)
        if app:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.information(None, 'YOLO-Modelle bereit',
                'Die veröffentlichten YOLO-Modelle sind bereit.\nIm PV-Fenster „KI-Modellvergleich starten (lokal)“ wählen.\n'
                'Modellbeschreibung: cvut-yolov8n-rgb.LOCAL.json oder cvut-yolov8s-rgb.LOCAL.json\n'
                'Beide liegen neben der ausgewählten runtime.LOCAL.json. Kein Training gestartet.')
        return 0
    except Exception as error:
        code = str(error) if isinstance(error, ValueError) and str(error).replace('_','').isalnum() else 'YOLO_MODELS_NOT_PREPARED'
        print(json.dumps(dict(check='solarcheck-published-yolo-models-failure-1',
            error_code=code, training_started=False, model_updated=False, production_approved=False)))
        if app:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(None, 'YOLO-Modelle nicht bereit',
                'Vorbereitete RGB-Umgebung und ursprüngliches CVUT-Paket prüfen.\n'
                'Keine neue Installation und kein Training gestartet; vorhandene Ergebnisse bleiben erhalten.')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
