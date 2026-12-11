"""Synthetic RGB rails, no customer pixels or released model."""
import cv2
import numpy as np
import pytest
from mcm_solarcheck.vision import module_frames as frames
from mcm_solarcheck.vision.detection import ModuleDetection
from mcm_solarcheck.vision.polygon_geometry import convex_polygon_iou


def detection(p=((45.,54.),(185.,55.),(185.,146.),(45.,146.)),score=.73):
    return ModuleDetection(p,score,'pv_module')


def fixture():
    rgb=np.full((200,240,3),(30,60,100),np.uint8)
    actual=((40.,50.),(190.,50.),(190.,150.),(40.,150.))
    cv2.polylines(rgb,[np.array(actual,np.int32)],True,(230,230,230),5)
    return rgb,actual


def test_native_rail_refinement_improves_boundary_without_changing_pixels_or_score():
    rgb,actual=fixture();original=rgb.copy();old=detection()
    result,diag=frames.refine_frames(rgb,(old,))
    assert convex_polygon_iou(result[0].polygon_px,actual)>convex_polygon_iou(old.polygon_px,actual)
    assert result[0].confidence==old.confidence and result[0].class_name==old.class_name
    assert np.array_equal(rgb,original) and diag['refined']==1
    assert diag['confidence_changed'] is False and diag['source_pixels_changed'] is False


def test_without_rails_original_polygon_remains_exactly_unchanged():
    rgb=np.full((200,240,3),70,np.uint8);old=detection()
    result,diag=frames.refine_frames(rgb,(old,))
    assert result==(old,) and diag['unchanged']==1


def test_nodata_blocks_proposed_movement_and_preserves_input_order(monkeypatch):
    rgb,_=fixture();old=detection();valid=np.ones(rgb.shape[:2],bool);valid[:,190:]=False
    monkeypatch.setattr(frames,'_refine',lambda rgb,p,lsd,minimum_supported_edges=2:tuple((x+10,y) for x,y in p))
    result,diag=frames.refine_frames(rgb,(old,),valid_pixels=valid)
    assert result==(old,) and diag['rejected_nodata']==1


def test_outside_image_movement_falls_back_to_original(monkeypatch):
    rgb,_=fixture();old=detection()
    monkeypatch.setattr(frames,'_refine',lambda rgb,p,lsd,minimum_supported_edges=2:tuple((x+100,y) for x,y in p))
    assert frames.refine_frames(rgb,(old,))[0]==(old,)


def test_cancellation_never_returns_a_partial_list_or_changes_inputs():
    rgb,_=fixture();before=rgb.copy();checks=iter([False,True]);old=(detection(),detection(score=.6))
    with pytest.raises(KeyboardInterrupt):frames.refine_frames(rgb,old,should_cancel=lambda:next(checks))
    assert np.array_equal(rgb,before)


@pytest.mark.parametrize('polygon',[
    ((45.,54.),(185.,146.),(185.,55.),(45.,146.)),
    ((-1.,54.),(185.,55.),(185.,146.),(45.,146.)),
    ((float('nan'),54.),(185.,55.),(185.,146.),(45.,146.)),
])
def test_invalid_original_geometry_is_rejected(polygon):
    rgb,_=fixture()
    with pytest.raises(ValueError):frames.refine_frames(rgb,(detection(polygon),))


def test_thin_projected_quadrilateral_is_not_rejected_as_physical_aspect_error():
    old=detection(((50.,50.),(180.,50.),(180.,55.),(50.,55.)))
    result,_=frames.refine_frames(np.full((200,240,3),70,np.uint8),(old,))
    assert result==(old,)


def test_source_shape_and_validity_mask_contracts():
    rgb,_=fixture()
    with pytest.raises(ValueError):frames.refine_frames(rgb.astype(np.float32),(detection(),))
    with pytest.raises(ValueError):frames.refine_frames(rgb,(detection(),),valid_pixels=np.ones((20,20),bool))
    assert frames.refine_frames(rgb,())[0]==()
