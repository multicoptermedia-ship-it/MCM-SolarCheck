"""Opt-in actual published n/s -> isolated worker -> synthetic GeoTIFF -> reopen."""
import os
from pathlib import Path
import subprocess

import pytest

from test_gui_pv_model_comparison import reviewed
from test_thermal_partial_pv import module_scene
from test_thermal_partial_comparison import scene
from test_opensfm_sparse_bridge import sparse_source
from mcm_solarcheck.services import thermal_partial_model_comparison as evaluation
from mcm_solarcheck.services import thermal_partial_pv as pv
from mcm_solarcheck.vision import cvut_yolo_module_detector as yolo

PREFIX = os.environ.get('SOLARCHECK_YOLO_PREFIX')
pytestmark = pytest.mark.skipif(not PREFIX, reason='Explicit isolated published YOLO runtime required')
ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('variant', ['n', 's'])
@pytest.mark.parametrize('context_consensus', [False, True])
def test_actual_published_yolo_worker_preserves_sources_and_reopens_without_model(module_scene, variant, context_consensus):
    source, value = module_scene
    reviewed(value)
    key = pv.region_key((20,20,760,560))
    originals = {p:p.read_bytes() for p in (value.rgb_path,value.thermal_path,value.folder/pv.STATE,source/'job.json')}
    manifest = Path(PREFIX)/f'cvut-yolov8{variant}-rgb.LOCAL.json'
    command = [yolo.evaluation_python(manifest), str(ROOT/'scripts/MCM_SolarCheck_PV_MODELLVERGLEICH.py'),
        '--source', str(source), '--manifest', str(manifest), '--region', key, '--run-token',
        ('a' if variant == 'n' else 'b')*32]
    target = value.folder/f'pv-model-comparison-{command[-1]}.LOCAL.json'
    if context_consensus:
        command.append('--yolo-context-consensus')
    run = subprocess.run(command, capture_output=True, timeout=120)
    assert run.returncode == 0, (run.stdout, run.stderr)
    record, found, refs = evaluation.read_model_comparison(value, target)
    assert record['model']['variant'] == variant
    assert record['model']['weights_sha256'] == yolo.reference.PUBLIC_RGB[variant][1]
    assert record['model']['production_approved'] is False and record['accuracy_verified'] is False
    assert record['counts']['candidate_outlines'] == len(found.proposals) and len(refs) == 2
    if context_consensus:
        assert record['diagnostics']['check'] == 'yolo-context-comparison-counts-1'
        assert record['diagnostics']['inference']['base']['tiles_processed'] == 1
        assert record['diagnostics']['inference']['context']['tiles_processed'] == 1
        assert record['model']['partner_variant'] != variant
        assert evaluation.state_for_model(record['model']) == f'pv-yolov8{variant}-context-model-comparison.LOCAL.json'
    else:
        assert record['diagnostics']['check'] == 'yolo-comparison-counts-1'
        assert record['diagnostics']['inference']['tiles_processed'] == 1
    evaluation.validate_diagnostics(record)
    saved = target.read_bytes()
    # A bad independent model input cannot overwrite the completed report.
    bad = value.folder/'invalid-model.LOCAL.json'
    bad.write_text('{}')
    command[command.index('--manifest')+1] = str(bad)
    run = subprocess.run(command, capture_output=True, timeout=20)
    assert run.returncode == 2 and target.read_bytes() == saved
    assert evaluation.read_model_comparison(value, target)[0] == record
    assert all(p.read_bytes() == raw for p, raw in originals.items())
