"""Local-trial matching, privacy and literal CLI contracts, no model imports."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import subprocess
import sys
import zipfile

import numpy as np
import pytest
from mcm_solarcheck.services import local_rgb_learning as learning
from mcm_solarcheck.services import local_rgb_learning_data as data

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    path = ROOT/'scripts'/name
    spec = spec_from_file_location('local_script_'+path.stem, path)
    module = module_from_spec(spec); spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize('shift,expected50,expected75', [(0,1,1),(8,1,1),(16,1,0),(50,0,0)])
def test_score_thresholds_and_wholly_unknown_predictions(shift,expected50,expected75):
    target = np.zeros((256,256),np.int32); target[40:104,40:104]=1
    masks = np.zeros((2,256,256),bool)
    masks[0,40:104,40+shift:104+shift]=True
    target[160:200,160:200]=-1; masks[1,160:200,160:200]=True
    assert learning.score(target,masks,.5)['matched_instances']==expected50
    strict = learning.score(target,masks,.75)
    assert strict['matched_instances']==expected75
    assert strict['scored_prediction_instances']==1


def test_one_prediction_cannot_match_two_objects_or_two_predictions_one_object():
    target=np.zeros((256,256),np.int32);target[40:104,40:104]=1
    masks=np.stack([target==1,target==1])
    assert learning.score(target,masks,.75)['matched_instances']==1
    assert learning.score(target,masks,.75)['additional_predictions']==1


def test_shareable_has_no_paths_ids_or_coordinates():
    keys=('check','status','updates','contexts','source_module_outlines','baseline','after',
        'evaluation_kind','independent_test','experimental_weights_changed','frozen_parameters_unchanged',
        'training_started','model_updated','production_approved','accuracy_verified','coverage_verified',
        'georeferencing_verified','temperature_verified','automatically_accepted',
        'physical_module_ids_confirmed','pair_registered','images_uploaded')
    report=dict.fromkeys(keys,False);report.update(private_path='secret',group_id='secret',coordinates=[1,2],reviewer='secret')
    assert set(learning.shareable(report))==set(keys)
    assert 'secret' not in json.dumps(learning.shareable(report))


def test_malformed_or_unknown_foundation_cannot_be_copied(tmp_path):
    script=load('MCM_SolarCheck_RGB_LERNEN.py')
    source=tmp_path/'unknown.pt';source.write_bytes(b'unknown')
    with pytest.raises(ValueError):script.foundation(source,tmp_path/'copy.pt')
    assert not (tmp_path/'copy.pt').exists()
    archive=tmp_path/'unknown.zip'
    with zipfile.ZipFile(archive,'w') as z:z.writestr(script.MEMBER,b'unknown')
    with pytest.raises(ValueError):script.foundation(archive,tmp_path/'copy.pt')
    assert not (tmp_path/'copy.pt').exists()


def test_cli_never_implicitly_trains_and_reports_no_private_exception_details():
    script=ROOT/'scripts/MCM_SolarCheck_RGB_LERNEN.py'
    result=subprocess.run([sys.executable,str(script)],capture_output=True,text=True)
    assert result.returncode==2 and '--train-local' in result.stderr
    result=subprocess.run([sys.executable,str(script),'--show',str(ROOT/'secret-missing')],capture_output=True,text=True)
    assert result.returncode==2 and 'secret-missing' not in result.stdout+result.stderr
    assert 'Traceback' not in result.stderr
    assert json.loads(result.stdout)['training_result_loaded'] is False


def test_runtime_setup_refuses_unrelated_nonempty_prefix_without_calling_python(tmp_path):
    script=load('MCM_SolarCheck_RGB_LERNUMGEBUNG.py')
    sys.path.insert(0,str(ROOT/'scripts'))
    folder=tmp_path/'unrelated';folder.mkdir();(folder/'keep.txt').write_text('keep')
    with pytest.raises(ValueError,match='OWN_EMPTY'):script.prepare(folder,Path(sys.executable))
    assert (folder/'keep.txt').read_text()=='keep'


def test_setup_uses_only_child_pip_and_reuses_source_site(tmp_path,monkeypatch):
    script=load('MCM_SolarCheck_RGB_LERNUMGEBUNG.py');sys.path.insert(0,str(ROOT/'scripts'))
    source=tmp_path/'source-python.exe';source.write_bytes(b'synthetic')
    root=tmp_path/'new-runtime';source_site=tmp_path/'source-site';source_site.mkdir()
    calls=[]
    def probe(python,code,root,env):
        if code==script.VERIFY:return dict(torch='2.15.0+cpu',torchvision='0.29.2+cpu',ultralytics='8.1.29')
        is_source=python==source
        site=source_site if is_source else root/'env'/'lib'/'site-packages'
        site.mkdir(parents=True,exist_ok=True)
        return dict(python=[3,12],site=str(site),versions=dict(torch='2.15.0+cpu',torchvision='0.29.2+cpu',ultralytics=None),metadata_sha256='same')
    def run(command,**kwargs):
        calls.append(command)
        if 'venv' in command:
            python=root/'env'/('Scripts/python.exe' if script.os.name=='nt' else 'bin/python')
            python.parent.mkdir(parents=True);python.write_bytes(b'synthetic')
    monkeypatch.setattr(script,'probe',probe);monkeypatch.setattr(script.subprocess,'run',run)
    result=script.prepare(root,source)
    assert result['source_metadata_unchanged'] and not result['training_started']
    pip=[c for c in calls if 'pip' in c]
    assert pip and all(Path(c[0]).is_relative_to(root/'env') for c in pip)
    assert all(str(source) not in c for c in pip)
    assert any('ultralytics==8.1.29' in c and '--no-deps' in c for c in pip)
