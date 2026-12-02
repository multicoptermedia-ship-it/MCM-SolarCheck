"""Synthetic whole modules, independent DSM slopes and explicit unknown pixels."""
import cv2
import numpy as np
import pytest

from mcm_solarcheck.vision import dsm_reference_modules as detection
from mcm_solarcheck.vision.polygon_geometry import convex_polygon_iou


def generated_scene(columns=4):
    rgb = np.full((240, columns*100+20, 3), 110, np.uint8)
    polygons = []
    for y in (20, 90, 160):
        for x in range(20, columns*100, 100):
            rgb[y:y+41, x:x+81] = (35, 60, 95)
            for dx in range(10, 80, 10):
                cv2.line(rgb, (x+dx, y+1), (x+dx, y+39), (120, 130, 140), 1)
            cv2.line(rgb, (x+1, y+20), (x+79, y+20), (120, 130, 140), 1)
            polygon = ((x, y), (x+80, y), (x+80, y+40), (x, y+40))
            cv2.polylines(rgb, [np.array(polygon, np.int32)], True, (235, 235, 235), 3)
            polygons.append(polygon)
    heights = np.full(rgb.shape[:2], 100., np.float32)
    valid = np.ones(heights.shape, bool)
    return rgb, heights, valid, polygons


TRANSFORM = (.02, 0., 350020., 0., -.02, 5650000.)


def test_one_example_finds_eleven_other_complete_modules_and_preserves_every_source():
    rgb, heights, valid, targets = generated_scene()
    before = [a.copy() for a in (rgb, heights, valid)]
    results, diagnostic = detection.detect_from_reference(rgb, heights, valid, TRANSFORM, targets[0])
    assert len(results) == 11
    assert all(max(convex_polygon_iou(d.polygon_px, p) for d in results) > .95 for p in targets[1:])
    assert all(convex_polygon_iou(d.polygon_px, targets[0]) < .1 for d in results)
    assert diagnostic['reference_surface_edges_m'] == pytest.approx((1.6, .8))
    assert all(np.array_equal(a, b) for a, b in zip(before, (rgb, heights, valid)))
    for flag in ('accuracy_verified', 'coverage_verified', 'georeferencing_verified', 'temperature_verified',
                 'automatically_accepted', 'physical_module_ids_confirmed', 'model_updated'):
        assert diagnostic[flag] is False


def test_dsm_changes_size_gate_even_when_rgb_and_projected_outline_are_identical():
    rgb, heights, valid, targets = generated_scene()
    # Same visible size, different surface length on this separate tilted face.
    y, x = np.indices(heights.shape)
    heights[85:140, 115:210] = 100+1.5*(x[85:140, 115:210]-120)*.02
    results, diagnostic = detection.detect_from_reference(rgb, heights, valid, TRANSFORM, targets[0])
    assert len(results) == 10
    assert all(convex_polygon_iou(d.polygon_px, targets[5]) < .1 for d in results)
    assert diagnostic['rejected']['surface'] > 0


def test_plane_slope_estimates_surface_size_without_using_absolute_height_as_size():
    rgb, heights, valid, targets = generated_scene()
    y, x = np.indices(heights.shape)
    heights[:] = 700+.5*x*.02
    size, residual = detection.surface_size(targets[0], heights, valid, TRANSFORM)
    assert size == pytest.approx((1.6*np.sqrt(1.25), .8), rel=1e-4)
    assert residual < .001


def test_same_surface_size_is_found_on_a_more_tilted_and_shorter_projected_module():
    rgb, heights, valid, targets = generated_scene()
    patch = rgb[20:61, 20:101].copy()
    rgb[85:140, 115:210] = 110
    rgb[90:131, 120:185] = cv2.resize(patch, (65, 41), interpolation=cv2.INTER_LINEAR)
    y, x = np.indices(heights.shape)
    heights[85:140, 115:210] = 100+.75*(x[85:140, 115:210]-120)*.02
    results, _ = detection.detect_from_reference(rgb, heights, valid, TRANSFORM, targets[0])
    compressed = ((120, 90), (184, 90), (184, 130), (120, 130))
    assert max(convex_polygon_iou(d.polygon_px, compressed) for d in results) > .9
    assert len(results) == 11


def test_constant_exposure_offset_does_not_change_the_synthetic_module_inventory():
    rgb, heights, valid, targets = generated_scene()
    rgb[85:140, 115:210] = np.minimum(rgb[85:140, 115:210].astype(np.uint16)+15, 255).astype(np.uint8)
    results, _ = detection.detect_from_reference(rgb, heights, valid, TRANSFORM, targets[0])
    assert len(results) == 11


def test_excessive_correspondence_budget_rejects_instead_of_silently_truncating(monkeypatch):
    rgb, heights, valid, targets = generated_scene()
    monkeypatch.setattr(cv2, 'matchTemplate', lambda *a, **k: np.ones((100, 100), np.float32))
    with pytest.raises(ValueError, match='Zu viele'):
        detection.detect_from_reference(rgb, heights, valid, TRANSFORM, targets[0])


def test_empty_grid_location_is_never_filled_from_example_size_alone():
    rgb, heights, valid, targets = generated_scene()
    rgb[85:140, 115:210] = 110
    results, _ = detection.detect_from_reference(rgb, heights, valid, TRANSFORM, targets[0])
    assert len(results) == 10
    assert all(convex_polygon_iou(d.polygon_px, targets[5]) < .1 for d in results)


def test_unknown_dsm_or_rgb_hole_blocks_a_candidate():
    rgb, heights, valid, targets = generated_scene()
    valid[105, 150] = False
    heights[105, 150] = np.nan
    results, _ = detection.detect_from_reference(rgb, heights, valid, TRANSFORM, targets[0])
    assert len(results) == 10
    assert all(convex_polygon_iou(d.polygon_px, targets[5]) < .1 for d in results)


@pytest.mark.parametrize('bad', ['nodata', 'rough', 'missing_rail', 'out_of_image', 'small', 'crossed'])
def test_unclear_example_cannot_be_used_as_a_size_template(bad):
    rgb, heights, valid, targets = generated_scene()
    polygon = targets[0]
    if bad == 'nodata':
        valid[30, 30] = False
    elif bad == 'rough':
        y, x = np.indices(heights.shape)
        heights[21:60, 21:100] += ((x+y)%2)[21:60, 21:100]*2
    elif bad == 'missing_rail':
        rgb[18:23, 18:103] = (35, 60, 95)
    elif bad == 'out_of_image':
        polygon = ((-1, 20), (100, 20), (100, 60), (-1, 60))
    elif bad == 'small':
        polygon = ((20, 20), (25, 20), (25, 25), (20, 25))
    else:
        polygon = (polygon[0], polygon[2], polygon[1], polygon[3])
    with pytest.raises(ValueError):
        detection.detect_from_reference(rgb, heights, valid, TRANSFORM, polygon)


def test_abort_mid_search_never_returns_partial_proposals_or_alters_rgb():
    rgb, heights, valid, targets = generated_scene()
    before = rgb.copy()
    calls = []
    def cancelled():
        calls.append(1)
        return len(calls) > 5
    with pytest.raises(KeyboardInterrupt):
        detection.detect_from_reference(rgb, heights, valid, TRANSFORM, targets[0], should_cancel=cancelled)
    assert np.array_equal(before, rgb)


def test_rotated_metric_grid_gives_same_surface_dimensions():
    rgb, heights, valid, targets = generated_scene()
    angle = .4
    t = (.02*np.cos(angle), .02*np.sin(angle), 1e6,
         .02*np.sin(angle), -.02*np.cos(angle), 6e6)
    size, _ = detection.surface_size(targets[0], heights, valid, t)
    assert size == pytest.approx((1.6, .8))


def test_rotated_modules_are_searched_in_the_reference_orientation():
    rgb, heights, valid, targets = generated_scene()
    matrix = cv2.getRotationMatrix2D((210, 120), 24, 1)
    matrix[:, 2] += [90, 180]
    rotated = cv2.warpAffine(rgb, matrix, (600, 600), borderValue=(110, 110, 110))
    polygons = [np.column_stack((p, np.ones(4)))@matrix.T for p in targets]
    heights = np.full((600, 600), 100., np.float32)
    results, _ = detection.detect_from_reference(rotated, heights, np.ones((600, 600), bool), TRANSFORM, polygons[0])
    assert len(results) == 11
    assert all(max(convex_polygon_iou(d.polygon_px, p) for d in results) > .9 for p in polygons[1:])


@pytest.mark.parametrize('shift', [(3,0),(-3,0),(0,3),(0,-3),(3,2)])
def test_four_frames_are_supported_when_saved_corners_are_on_the_frame_edge(shift):
    rgb, _, _, polygons = generated_scene()
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    reference = np.asarray(polygons[0])+shift
    before = gray.copy()
    assert detection._rails(gray, reference)
    assert np.array_equal(gray, before)


@pytest.mark.parametrize('width,blur', [(7,0),(9,1.5)])
def test_wide_or_blurred_complete_frames_keep_all_four_sides_required(width, blur):
    rgb, _, _, polygons = generated_scene()
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    polygon = np.asarray(polygons[0], np.int32)
    cv2.polylines(gray, [polygon], True, 235, width)
    if blur:
        gray = cv2.GaussianBlur(gray, (9,9), blur)
    assert detection._rails(gray, polygon)
    gray[10:30, 10:110] = 60
    assert not detection._rails(gray, polygon)


def test_far_away_frame_is_not_used_to_invent_support_for_a_wrong_outline():
    rgb, _, _, polygons = generated_scene()
    assert not detection._rails(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), np.asarray(polygons[0])+(0,12))


def test_shifted_reference_can_search_without_changing_saved_corners_or_rgb():
    rgb, heights, valid, polygons = generated_scene()
    reference = np.asarray(polygons[0])+(3,2)
    before = reference.copy(), rgb.copy()
    result, _ = detection.detect_from_reference(rgb, heights, valid, TRANSFORM, reference)
    assert len(result) == 11
    assert all(max(convex_polygon_iou(d.polygon_px, p) for d in result) > .8 for p in polygons[1:])
    assert np.array_equal(reference, before[0]) and np.array_equal(rgb, before[1])


def test_plain_brightness_step_without_a_frame_does_not_supply_four_rails():
    gray = np.full((100, 160), 110, np.uint8)
    gray[20:61,20:101] = 50
    assert not detection._rails(gray, ((20,20),(100,20),(100,60),(20,60)))


def textured_scene(mode):
    rgb, z, valid, polygons = generated_scene()
    rng = np.random.default_rng(5401)
    for i, p in enumerate(polygons[1:]):
        x, y = map(int, p[0])
        h, w = 35, 75
        if mode == 'noise':
            a = rng.integers(10,220,(h,w),dtype=np.uint8)
        elif mode == 'inverse':
            a = np.full((h,w),200,np.uint8); a[:,::10] = 20
        elif mode == 'stripes':
            a = np.tile(np.where((np.arange(w)//8+i)%2,180,25).astype(np.uint8),(h,1))
        else:
            a = cv2.resize(rng.integers(15,210,(5,9),dtype=np.uint8),(w,h),interpolation=cv2.INTER_NEAREST)
        rgb[y+3:y+38,x+3:x+78] = a[:,:,None]
    return rgb, z, valid, polygons


@pytest.mark.parametrize('mode', ['noise','inverse','stripes','blocks'])
def test_frame_search_does_not_require_the_same_cell_pattern_or_brightness(mode):
    rgb, z, valid, polygons = textured_scene(mode)
    before = rgb.copy()
    result, diagnostic = detection.detect_from_reference(rgb,z,valid,TRANSFORM,polygons[0])
    assert len(result) == 11
    assert all(max(convex_polygon_iou(d.polygon_px,p) for d in result) > .8 for p in polygons[1:])
    assert diagnostic['search_counts']['frame_peaks'] > 0
    assert sum(diagnostic['search_counts'].values()) == diagnostic['image_peaks']
    assert np.array_equal(before,rgb)


def test_four_frame_search_never_fills_an_empty_position_with_different_cell_patterns():
    rgb,z,valid,polygons = textured_scene('noise')
    rgb[85:140,115:210] = 110
    result, _ = detection.detect_from_reference(rgb,z,valid,TRANSFORM,polygons[0])
    assert len(result) == 10
    assert all(convex_polygon_iou(d.polygon_px,polygons[5]) < .1 for d in result)


def test_frame_search_still_requires_dsm_support_for_each_proposed_module():
    rgb,z,valid,polygons = textured_scene('noise')
    z[105,150] = np.nan; valid[105,150] = False
    result, _ = detection.detect_from_reference(rgb,z,valid,TRANSFORM,polygons[0])
    assert len(result) == 10
    assert all(convex_polygon_iou(d.polygon_px,polygons[5]) < .1 for d in result)


def test_cell_wires_without_outer_frames_cannot_create_geometry_only_modules():
    rgb,z,valid,polygons = generated_scene()
    for p in polygons[1:]:
        x,y = map(int,p[0])
        cv2.polylines(rgb,[np.asarray(p,np.int32)],True,(35,60,95),5)
    result, _ = detection.detect_from_reference(rgb,z,valid,TRANSFORM,polygons[0])
    assert not result
