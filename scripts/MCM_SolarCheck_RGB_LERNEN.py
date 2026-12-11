"""Explicit local RGB training technique trial; no DSM or app model replacement."""
from pathlib import Path
import argparse
import json
import os
import subprocess
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from mcm_solarcheck.services import local_rgb_learning_data as data
from mcm_solarcheck.services.pv_synthetic_training import _local

MEMBER = 'RGB/yolo_training/modules2_trained_YOLOv8n/weights/best.pt'


def foundation(path, destination):
    from mcm_solarcheck.vision.cvut_yolo_research import PUBLIC_RGB
    source = _local(Path(path).absolute()); destination = _local(destination)
    if source.suffix.lower() == '.zip':
        with zipfile.ZipFile(source) as archive:
            info = archive.getinfo(MEMBER)
            if info.file_size != PUBLIC_RGB['n'][0] or info.flag_bits & 1:
                raise ValueError('QUALIFIED_PUBLIC_RGB_N_REQUIRED')
            raw = archive.read(info)
    else:
        if source.stat().st_size != PUBLIC_RGB['n'][0]:
            raise ValueError('QUALIFIED_PUBLIC_RGB_N_REQUIRED')
        raw = source.read_bytes()
    from hashlib import sha256
    if sha256(raw).hexdigest() != PUBLIC_RGB['n'][1]:
        raise ValueError('PUBLIC_RGB_WEIGHTS_DIFFER')
    if destination.exists():
        if destination.read_bytes() != raw:
            raise ValueError('PRESERVE_EXISTING_FOUNDATION')
    else:
        with destination.open('xb') as stream: stream.write(raw)
    return destination


_qt_application = None


def application():
    global _qt_application
    from PySide6.QtWidgets import QApplication
    _qt_application = QApplication.instance() or QApplication([])
    return _qt_application


def choose_weights():
    from PySide6.QtWidgets import QApplication, QFileDialog
    app = application()
    path, _ = QFileDialog.getOpenFileName(None,
        'Vorhandenes CVUT-RGB-YOLO-Paket waehlen (kein Bilddatensatz-Import)', '',
        'CVUT-Paket oder RGB-YOLO-n-Gewichte (*.zip *.pt)')
    if not path: raise InterruptedError('CANCELLED')
    return path


def choose_source():
    from PySide6.QtWidgets import QApplication, QFileDialog
    app = application()
    path = QFileDialog.getExistingDirectory(None,
        'Vorhandenen Thermal-Lauf mit gespeichertem RGB-Vergleich und Lernmustern waehlen', '')
    if not path: raise InterruptedError('CANCELLED')
    return path


def parent(args):
    from mcm_solarcheck.services import thermal_partial_comparison as comparison
    from mcm_solarcheck.services import thermal_partial_training as prep
    from mcm_solarcheck.services.thermal_partial_pv import load_module_review
    runtime = _local(Path(args.runtime_prefix).absolute())
    state = json.loads((runtime/'runtime.LOCAL.json').read_text(encoding='utf-8'))
    if state.get('check') != 'solarcheck-local-rgb-runtime-1' or state.get('status') != 'ready':
        raise ValueError('SEPARATE_RGB_TRAIN_RUNTIME_REQUIRED')
    root = _local(Path(args.output or runtime/'local-runs').absolute())
    root.mkdir(parents=True, exist_ok=True)
    value = comparison.open_partial_comparison(Path(args.source or choose_source()).absolute())
    regions, active = load_module_review(value)
    if args.region:
        key = args.region
    else:
        candidates = [k for k in regions if (s := prep.read_learning_preparation(value,k))['current']
            and s['entry'] and prep.prepared_split(s['entry']) == 'train']
        key = active if active in candidates else candidates[0] if len(candidates) == 1 else None
        if key is None: raise ValueError('SELECT_ONE_SAVED_TRAINING_REGION')
    print('Gespeicherte begrenzte Lernmuster werden gelesen; kein DSM.', flush=True)
    images, targets, binding = data.capture(value, key)
    package = data.write_package(root/'inputs', images, targets, binding)
    existing_foundation = root/'PUBLIC_RGB_N_FOUNDATION.pt'
    weights = foundation(args.weights or (str(existing_foundation) if existing_foundation.exists() else choose_weights()), existing_foundation)
    executable = runtime/('env/Scripts/python.exe' if os.name == 'nt' else 'env/bin/python')
    env = dict(os.environ, PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1', PYTHONPATH='', YOLO_AUTOINSTALL='false', MPLCONFIGDIR=str(runtime/'matplotlib'),
        YOLO_CONFIG_DIR=str(runtime/'yolo-settings'))
    command = [str(executable), str(Path(__file__).resolve()), '--worker', '--input', str(package),
        '--weights', str(weights), '--output', str(root/'runs'), '--seconds', str(args.seconds)]
    process = subprocess.Popen(command, env=env)
    try:
        code = process.wait()
    except KeyboardInterrupt:
        # Console Ctrl+C reaches the worker too. Its last atomic checkpoint is
        # retained, and rerunning the same explicit command resumes that state.
        try: process.wait(timeout=15)
        except subprocess.TimeoutExpired: process.terminate(); process.wait()
        raise InterruptedError('CANCELLED_LAST_CHECKPOINT_RETAINED')
    comparison.verify_partial_comparison(value)
    current = prep.read_learning_preparation(value, key)
    if not current['current'] or current['entry']['snapshot_id'] != binding['snapshot_id']:
        raise ValueError('PREPARATION_CHANGED_DURING_RUN')
    return code


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--train-local', action='store_true')
    parser.add_argument('--source'); parser.add_argument('--region')
    parser.add_argument('--runtime-prefix'); parser.add_argument('--weights'); parser.add_argument('--output')
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--input', help=argparse.SUPPRESS)
    parser.add_argument('--seconds', type=int, default=1200)
    parser.add_argument('--show', help='Read a completed report without importing Torch or training')
    args = parser.parse_args(argv)
    try:
        from mcm_solarcheck.services import local_rgb_learning as learning
        if args.show:
            print(json.dumps(learning.shareable(learning.read_report(Path(args.show).absolute())), indent=2)); return 0
        if args.worker:
            from MCM_SolarCheck_CVUT_PAKETPRUEFUNG import package_lock
            output = _local(Path(args.output)); output.mkdir(parents=True, exist_ok=True)
            with package_lock(output, 'local-rgb-worker.lock'):
                job, result = learning.run(Path(args.input), Path(args.weights), output,
                    seconds=args.seconds, progress=lambda v: print('Lernspeicherpunkt: '+json.dumps(v), flush=True))
            data.atomic_json(Path(args.output).parent/'active.LOCAL.json', dict(job=str(job)))
            print(json.dumps(learning.shareable(result) if result.get('status','').startswith('finished') else result, indent=2)); return 0
        if not args.train_local or not args.runtime_prefix:
            parser.error('--train-local --runtime-prefix are required; no implicit training')
        from MCM_SolarCheck_CVUT_PAKETPRUEFUNG import package_lock
        with package_lock(_local(Path(args.runtime_prefix).absolute()), 'rgb-runtime.lock'):
            return parent(args)
    except (Exception, KeyboardInterrupt) as exc:
        if isinstance(exc, (InterruptedError, KeyboardInterrupt)):
            code = 'CANCELLED_LAST_CHECKPOINT_RETAINED'
        elif isinstance(exc, ValueError) and str(exc).replace('_','').isalnum():
            code = str(exc)
        else: code = 'LOCAL_RGB_TRIAL_FAILED'
        print(json.dumps(dict(check='solarcheck-local-rgb-learning-failure-1', error_code=code,
            training_result_loaded=False, model_updated=False, production_approved=False))); return 2


if __name__ == '__main__': raise SystemExit(main())
