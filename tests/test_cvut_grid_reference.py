"""Only generated RGB/grid bytes: no downloaded images, models or user paths."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import importlib.util
import json
from pathlib import Path
import sys
import zipfile

from PIL import Image
import numpy as np
import pytest

from mcm_solarcheck.services import cvut_grid_reference as grid


def cell(points=((3, 3), (18, 3), (18, 18), (3, 18)), identity='a', truncated=False):
    return dict(id=identity, truncated=truncated, corners=[dict(x=x, y=y) for x, y in points])


def raw(cells, name='sample.png'):
    return json.dumps(dict(image=name, grid_cells=cells), allow_nan=False).encode()


@pytest.fixture
def public_fixture(tmp_path, monkeypatch):
    # 53 synthetic observations satisfy the real population contract, while an
    # explicitly patched expected digest keeps fixtures outside the real pin.
    pixels = BytesIO()
    Image.new('RGB', (32, 32), (30, 50, 80)).save(pixels, format='PNG')
    image = pixels.getvalue()
    members, specs = {}, []
    for i in range(53):
        name = f'generated-{i:02d}.png'
        gm, im = grid.PREFIX+'annotations_grid/'+name[:-4]+'.json', grid.PREFIX+'images_all/'+name
        data = raw([cell()], name)
        members.update({gm: data, im: image})
        specs.append(dict(grid_member=gm, grid_bytes=len(data), grid_sha256=sha256(data).hexdigest(),
            image_member=im, image_bytes=len(image), image_sha256=sha256(image).hexdigest(),
            image_name=name, width=32, height=32, mode='RGB', format='PNG'))
    source = tmp_path/'public-synthetic.zip'
    with zipfile.ZipFile(source, 'w') as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    catalog = grid.sealed(dict(check='solarcheck-cvut-grid-source-catalog-1',
        source_url=grid.SOURCE, archive_bytes=source.stat().st_size,
        checksum_kind='locally_observed_members_not_publisher_verified',
        license_declared='CC-BY-4.0', image_decoding_verified=False,
        members=specs), 'catalog_sha256')
    monkeypatch.setattr(grid, 'CATALOG_SHA', catalog['catalog_sha256'])
    return catalog, members, source


def qualify(cells, **kwargs):
    return grid.qualify_grid(raw(cells), image_name='sample.png', width=32, height=32, **kwargs)


def test_observed_public_catalog_has_the_pinned_digest_and_complete_rgb_population():
    path = Path(__file__).resolve().parents[1]/'config/cvut_rgb_grid_observed_members.json'
    catalog = json.loads(path.read_text(encoding='utf-8'))
    assert catalog == grid.sealed(catalog, 'catalog_sha256')
    assert catalog['catalog_sha256'] == grid.CATALOG_SHA
    assert len(catalog['members']) == 53
    assert len({r['image_member'] for r in catalog['members']}) == 53
    assert {r['mode'] for r in catalog['members']} == {'RGB'}


def test_original_corners_and_slender_projected_module_survive_without_physical_aspect_gate():
    points = ((3.125, 4.5), (28.25, 7.0), (27.5, 8.5), (3.0, 6.0))
    result = qualify([cell(points)])
    assert result['regions'][0]['polygon'] == [list(p) for p in points]
    assert result['counts'] == dict(source_cells=1, accepted=1, ignored=0, duplicates=0, quarantined=0)


def test_cyclic_and_reversed_exact_duplicates_keep_source_observations_and_conservative_ignore():
    first = cell()
    points = [(c['x'], c['y']) for c in first['corners']]
    result = qualify([first, cell(points[2:]+points[:2], 'b'), cell(points[::-1], 'c', True)])
    assert result['counts'] == dict(source_cells=3, accepted=0, ignored=1, duplicates=2, quarantined=0)
    assert result['regions'][0]['source_ordinals'] == [1, 2, 3]
    assert result['regions'][0]['ignore_reasons'] == ['source_truncated']


@pytest.mark.parametrize('points', [((-2, 2), (5, 2), (5, 8), (-2, 8)),
    ((1, 2), (5, 2), (5, 8), (1, 8)), ((28, 4), (31, 4), (31, 9), (28, 9))])
def test_boundary_is_ignored_without_clipping_or_guessing_corners(points):
    result = qualify([cell(points)])
    assert result['counts']['accepted'] == 0 and result['counts']['ignored'] == 1
    assert result['regions'][0]['polygon'] == [list(p) for p in points]


@pytest.mark.parametrize('points', [((3, 3), (18, 18), (3, 18), (18, 3)),
    ((3, 3), (18, 3), (8, 8), (3, 18)), ((3, 3), (4, 4), (5, 5), (6, 6)),
    ((True, 3), (18, 3), (18, 18), (3, 18)), ((-100001, 3), (18, 3), (18, 18), (3, 18))])
def test_ambiguous_geometry_blocks_entire_source_image(points):
    with pytest.raises(grid.GridGeometryError):
        qualify([cell(), cell(points, 'b')])


def test_duplicate_json_names_nonfinite_and_wrong_source_association_fail():
    for data in (b'{"image":"sample.png","image":"sample.png","grid_cells":[]}',
                 b'{"image":"sample.png","grid_cells":NaN}', raw([cell()], 'other.png')):
        with pytest.raises(ValueError):
            grid.qualify_grid(data, image_name='sample.png', width=32, height=32)
    with pytest.raises(grid.GridGeometryError):
        qualify([cell(), cell(((4, 4), (20, 4), (20, 20), (4, 20)), 'a')])


def test_catalog_reads_only_pinned_members_and_no_image_decoding(public_fixture, monkeypatch):
    catalog, members, _ = public_fixture
    reads = []
    monkeypatch.setattr(Image.Image, 'load', lambda *a, **kw: pytest.fail('Pixels decoded'))
    def read(name, size):
        reads.append(name)
        assert '/annotations_yolo/' not in name and not name.endswith(('.pt', '.py'))
        return members[name]
    result = grid.qualify_catalog(catalog, read)
    assert len(reads) == 106 and result['totals']['accepted'] == 53
    assert grid.verify_report(result) == result
    assert all(result[k] is False for k in grid.FALSE_FLAGS)
    assert {r['split'] for r in result['rows']} == {'unassigned'}
    assert {r['group'] for r in result['rows']} == {grid.GROUP}


def test_edited_member_or_catalog_is_rejected_before_image_open(public_fixture, monkeypatch):
    catalog, members, _ = public_fixture
    monkeypatch.setattr(Image, 'open', lambda *a, **kw: pytest.fail('Unverified image opened'))
    changed = deepcopy(catalog)
    changed['members'][0]['width'] += 1
    with pytest.raises(ValueError):
        grid.qualify_catalog(changed, lambda n, s: pytest.fail('Unknown catalog read'))
    with pytest.raises(ValueError, match='SHA256'):
        grid.qualify_catalog(catalog, lambda n, s: members[n]+b'changed')


def test_cancellation_publishes_no_partial_population(public_fixture):
    catalog, members, _ = public_fixture
    checks = iter([False, False, True])
    with pytest.raises(KeyboardInterrupt):
        grid.qualify_catalog(catalog, lambda n, s: members[n], should_cancel=lambda: next(checks))


def test_resealed_scope_split_or_counter_changes_cannot_turn_preparation_into_training(public_fixture):
    catalog, members, _ = public_fixture
    original = grid.qualify_catalog(catalog, lambda n, s: members[n])
    for mutate in (lambda r: r.update(training_ready=True),
                   lambda r: r['rows'][0].update(split='train'),
                   lambda r: r['totals'].update(accepted=1000)):
        changed = deepcopy(original)
        mutate(changed)
        with pytest.raises(ValueError):
            grid.verify_report(grid.sealed(changed, 'report_sha256'))


@pytest.mark.parametrize('field,value', [('source_url', 'https://example.invalid'),
    ('license_decision', 'approved'), ('checksum_kind', 'publisher_verified')])
def test_resealed_report_cannot_claim_other_sources_or_rights(public_fixture, field, value):
    catalog, members, _ = public_fixture
    report = grid.qualify_catalog(catalog, lambda n, s: members[n])
    report[field] = value
    with pytest.raises(ValueError):
        grid.verify_report(grid.sealed(report, 'report_sha256'))


def entrypoint():
    path = Path(__file__).resolve().parents[1]/'scripts/MCM_SolarCheck_CVUT_GRIDREFERENZ.py'
    spec = importlib.util.spec_from_file_location('cvut_grid_entry', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def configured_entrypoint(public_fixture, tmp_path, monkeypatch):
    catalog, members, source = public_fixture
    module = entrypoint()
    config = tmp_path/'catalog.json'
    config.write_text(json.dumps(catalog), encoding='utf-8')
    monkeypatch.setattr(module, 'CATALOG', config)
    return module, source


def test_local_cancel_restart_save_reopen_is_identical_without_decoder(public_fixture, tmp_path, monkeypatch):
    module, source = configured_entrypoint(public_fixture, tmp_path, monkeypatch)
    output = tmp_path/'result.json'
    original = source.read_bytes()
    checks = iter([False, False, True])
    with pytest.raises(KeyboardInterrupt):
        module.qualify(source, output, should_cancel=lambda: next(checks))
    assert not output.exists() and not list(tmp_path.glob('cvut-*.tmp'))
    report = module.qualify(source, output)
    monkeypatch.setattr(Image, 'open', lambda *a, **kw: pytest.fail('Reopened image'))
    assert module.show(output) == report
    assert module.main(['--show', str(output)]) == 0
    assert source.read_bytes() == original
    with pytest.raises(FileExistsError):
        module.qualify(source, output)
    assert module.show(output) == report


def test_source_change_blocks_publication(public_fixture, tmp_path, monkeypatch):
    module, source = configured_entrypoint(public_fixture, tmp_path, monkeypatch)
    initial = module._signature(source)
    signatures = iter([initial, (*initial[:-1], initial[-1]+1)])
    monkeypatch.setattr(module, '_signature', lambda _: next(signatures))
    output = tmp_path/'changed.json'
    with pytest.raises(ValueError, match='changed during'):
        module.qualify(source, output)
    assert not output.exists()


def test_bad_image_geometry_is_quarantined_without_usable_partial_labels(public_fixture, monkeypatch):
    catalog, members, _ = public_fixture
    broken = raw([cell(), cell(((3, 3), (18, 18), (3, 18), (18, 3)), 'b')],
                 catalog['members'][0]['image_name'])
    catalog = deepcopy(catalog)
    spec = catalog['members'][0]
    members = dict(members, **{spec['grid_member']: broken})
    spec.update(grid_bytes=len(broken), grid_sha256=sha256(broken).hexdigest())
    catalog = grid.sealed(catalog, 'catalog_sha256')
    monkeypatch.setattr(grid, 'CATALOG_SHA', catalog['catalog_sha256'])
    report = grid.qualify_catalog(catalog, lambda n, s: members[n])
    assert report['images_quarantined'] == 1
    ref = report['rows'][0]['reference']
    assert not ref['regions'] and ref['counts']['quarantined'] == 2
    assert grid.verify_report(report) == report


def native_reference(cells):
    return grid.qualify_grid(raw(cells), image_name='sample.png', width=640, height=512)


def test_training_crop_requires_explicit_background_review():
    reference = native_reference([cell(((50, 50), (150, 50), (150, 150), (50, 150)))])
    with pytest.raises(ValueError, match='background'):
        grid.crop_grid(np.zeros((512, 640, 3), np.uint8), reference, (0, 0, 512, 512))


def test_native_crop_uses_existing_integer_area_rgb_and_preserves_source():
    reference = native_reference([cell(((50, 50), (150, 50), (150, 150), (50, 150)))])
    rgb = (np.arange(512*640*3, dtype=np.uint32).reshape(512, 640, 3) % 256).astype(np.uint8)
    original = rgb.copy()
    pixels, labels, record = grid.crop_grid(rgb, reference, (0, 0, 512, 512), reviewed_background=True)
    assert pixels.shape == (256, 256, 3) and labels.dtype == np.int32
    assert np.array_equal(pixels, ((rgb[:, :512].reshape(256, 2, 256, 2, 3).astype(np.uint16).sum((1, 3))+2)//4).astype(np.uint8))
    assert labels[40, 40] == 1 and labels[10, 10] == 0
    assert np.array_equal(rgb, original) and record['retained_whole_instances'] == 1


def test_crop_border_module_is_ignored_instead_of_learning_a_partial_positive():
    reference = native_reference([cell(((50, 50), (150, 50), (150, 150), (50, 150))),
        cell(((450, 100), (600, 100), (600, 220), (450, 220)), 'b')])
    _, labels, record = grid.crop_grid(np.zeros((512, 640, 3), np.uint8), reference,
        (0, 0, 512, 512), reviewed_background=True)
    assert np.all(labels[60:100, 230:255] == -1)
    assert set(np.unique(labels)) == {-1, 0, 1}
    assert record['retained_whole_instances'] == 1


def test_overlapping_targets_are_removed_as_whole_instances():
    reference = native_reference([cell(((50, 50), (150, 50), (150, 150), (50, 150))),
        cell(((120, 50), (220, 50), (220, 150), (120, 150)), 'b'),
        cell(((300, 300), (400, 300), (400, 400), (300, 400)), 'c')])
    _, labels, record = grid.crop_grid(np.zeros((512, 640, 3), np.uint8), reference,
        (0, 0, 512, 512), reviewed_background=True)
    assert labels[40, 30] == -1 and labels[40, 100] == -1
    assert labels[170, 170] == 3
    assert record['ambiguous_whole_instances_ignored'] == 2


def test_padded_small_public_context_stays_ignored_without_fake_background():
    reference = qualify([cell()])
    _, labels, _ = grid.crop_grid(np.zeros((32, 32, 3), np.uint8), reference,
        (0, 0, 512, 512), reviewed_background=True)
    assert np.all(labels[16:] == -1) and np.all(labels[:, 16:] == -1)
