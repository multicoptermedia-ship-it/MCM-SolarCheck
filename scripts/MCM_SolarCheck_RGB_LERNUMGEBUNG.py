"""Explicit isolated local RGB trainer setup, reusing an existing Torch CPU.

Never pip-install into the selected source/app environment. The child venv
has its own packages; a path-only .pth permits read-only reuse of source Torch.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from mcm_solarcheck.services.pv_synthetic_training import _local
from mcm_solarcheck.services.local_rgb_learning_data import atomic_json

MARKER = 'solarcheck-local-rgb-runtime-1'
PROBE = '''import hashlib,importlib.metadata as m,json,sys,sysconfig
from pathlib import Path
rows=sorted((d.metadata.get('Name',''),d.version) for d in m.distributions())
versions={}
for name in ('torch','torchvision','ultralytics'):
 try: versions[name]=m.version(name)
 except m.PackageNotFoundError: versions[name]=None
print(json.dumps(dict(python=list(sys.version_info[:2]),site=sysconfig.get_path('purelib'),sites=[p for p in sys.path if Path(p).name in ('site-packages','dist-packages') and Path(p).is_dir()],versions=versions,metadata_sha256=hashlib.sha256(json.dumps(rows).encode()).hexdigest())))
'''
VERIFY = '''import os
os.environ['YOLO_AUTOINSTALL']='false'
import json,torch,torchvision,ultralytics
assert torch.__version__=='2.15.0+cpu' and torch.version.cuda is None
assert ultralytics.__version__=='8.1.29'
from torchvision.ops import nms
nms(torch.tensor([[0.,0.,4.,4.]]),torch.tensor([.9]),.7)
print(json.dumps(dict(torch=torch.__version__,torchvision=torchvision.__version__,ultralytics=ultralytics.__version__)))
'''


def probe(python, code, root, env):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=root, suffix='.py', delete=False) as stream:
            temporary = Path(stream.name); stream.write(code.encode())
        value = subprocess.run([str(python), '-I', str(temporary)], env=env,
            capture_output=True, text=True, timeout=120, check=True)
        return json.loads(value.stdout.strip().splitlines()[-1])
    finally:
        if temporary is not None: temporary.unlink(missing_ok=True)


def prepare(prefix, source_python):
    from MCM_SolarCheck_CVUT_PAKETPRUEFUNG import package_lock
    root = _local(Path(prefix).absolute())
    root.mkdir(parents=True, exist_ok=True)
    # The lock itself is a permitted new file in an otherwise empty own prefix.
    if not (root/'runtime.LOCAL.json').exists() and any(p.name != 'rgb-runtime.lock' for p in root.iterdir()):
        raise ValueError('OWN_EMPTY_RUNTIME_FOLDER_REQUIRED')
    with package_lock(root, 'rgb-runtime.lock'):
        return _prepare(prefix, source_python)


def _prepare(prefix, source_python):
    root, source_python = _local(Path(prefix).absolute()), Path(source_python).absolute()
    # Venv interpreters are normally leaf symlinks on Linux. Preserve the venv
    # path instead of resolving it to an unrelated base environment.
    _local(source_python.parent)
    if not source_python.is_file(): raise ValueError('EXISTING_TORCH_PYTHON_REQUIRED')
    marker = root/'runtime.LOCAL.json'
    if root.exists() and not marker.exists() and any(p.name != 'rgb-runtime.lock' for p in root.iterdir()):
        raise ValueError('OWN_EMPTY_RUNTIME_FOLDER_REQUIRED')
    root.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1', PYTHONPATH='', YOLO_AUTOINSTALL='false',
        YOLO_CONFIG_DIR=str(root/'yolo-settings'), MPLCONFIGDIR=str(root/'matplotlib'), PIP_DISABLE_PIP_VERSION_CHECK='1')
    before = probe(source_python, PROBE, root, env)
    if before['versions']['torch'] != '2.15.0+cpu' or before['python'] not in ([3,11], [3,12]):
        raise ValueError('EXISTING_QUALIFIED_TORCH_CPU_REQUIRED')
    if marker.exists():
        old = json.loads(marker.read_text(encoding='utf-8'))
        if old.get('check') != MARKER or old.get('source_site') != before['site']:
            raise ValueError('RUNTIME_SOURCE_CHANGED')
    else:
        atomic_json(marker, dict(check=MARKER, source_site=before['site'], status='preparing'))
    folder = root/'env'
    executable = folder/('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    log = root/'setup.LOCAL.log'
    def command(args):
        with log.open('ab') as stream:
            subprocess.run([str(a) for a in args], env=env, stdout=stream, stderr=subprocess.STDOUT,
                timeout=1200, check=True)
    if not executable.exists():
        print('Eigene RGB-Lernumgebung wird angelegt; bestehendes Python bleibt erhalten.', flush=True)
        command([source_python, '-I', '-m', 'venv', folder])
    child = probe(executable, PROBE, root, env)
    site = _local(Path(child['site']))
    if not site.is_relative_to(folder) or site == Path(before['site']):
        raise ValueError('ISOLATED_CHILD_SITE_REQUIRED')
    source_sites = before.get('sites', [before['site']])
    for existing in source_sites:
        _local(Path(existing))
    (site/'solarcheck-existing-cpu.pth').write_text('\n'.join(source_sites)+'\n', encoding='utf-8')
    current = probe(executable, PROBE, root, env)
    if current['versions']['torch'] != before['versions']['torch']:
        raise ValueError('EXISTING_TORCH_REUSE_FAILED')
    if before['versions']['torchvision'] not in ('0.29.2', '0.29.2+cpu'):
        print('Passende CPU-Torchvision-Ergaenzung nur in der neuen Lernumgebung.', flush=True)
        command([executable, '-I', '-m', 'pip', 'install', '--no-deps', 'torchvision==0.29.2',
            '--index-url', 'https://download.pytorch.org/whl/cpu'])
    # Install into child only. The existing pinned requirements are an external
    # reference, not an installer for the application. No automatic model fetch.
    requirements = Path(__file__).resolve().parents[1]/'requirements-rgb-learning-cpu.txt'
    print('Trainingspakete werden ausschliesslich in der getrennten Umgebung eingerichtet.', flush=True)
    command([executable, '-I', '-m', 'pip', 'install', '-r', requirements])
    command([executable, '-I', '-m', 'pip', 'install', '--no-deps', 'ultralytics==8.1.29'])
    runtime = probe(executable, VERIFY, root, env)
    after = probe(source_python, PROBE, root, env)
    if after != before:
        raise ValueError('SOURCE_RUNTIME_METADATA_CHANGED')
    result = dict(check=MARKER, source_site=before['site'], status='ready',
        source_metadata_sha256=before['metadata_sha256'], source_metadata_unchanged=True,
        runtime=runtime, requirements_sha256=hashlib.sha256(requirements.read_bytes()).hexdigest(),
        training_started=False, model_updated=False, production_approved=False)
    atomic_json(marker, result)
    return {k:v for k,v in result.items() if k != 'source_site'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix', required=True)
    parser.add_argument('--reuse-python', required=True)
    parser.add_argument('--prepare-local-runtime', action='store_true', required=True,
        help='Explicitly install packages in a NEW separate local environment')
    args = parser.parse_args(argv)
    try:
        print(json.dumps(prepare(args.prefix, args.reuse_python), indent=2)); return 0
    except (Exception, KeyboardInterrupt) as exc:
        code = str(exc) if isinstance(exc, ValueError) and str(exc).replace('_','').isalnum() else 'LOCAL_RUNTIME_SETUP_FAILED'
        print(json.dumps(dict(check=MARKER, status='not_ready', error_code=code,
            training_started=False, model_updated=False, production_approved=False))); return 2


if __name__ == '__main__': raise SystemExit(main())
