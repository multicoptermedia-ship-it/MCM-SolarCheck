"""Synthetic native contexts; never download or decode customer imagery."""
from io import BytesIO
from hashlib import sha256
import numpy as np
from PIL import Image
import pytest
from mcm_solarcheck.services import pvis_natural_contexts as natural


def annotation(identity, points, image_id=1):
    return dict(id=identity, image_id=image_id,
                segmentation=[[v for p in points for v in p]])


def image():
    return dict(id=1, width=640, height=512)


def jpeg():
    stream=BytesIO()
    Image.new('RGB',(640,512),(35,50,80)).save(stream,format='JPEG')
    return stream.getvalue()


def test_selects_complete_foreshortened_training_contexts_deterministically():
    anns=[annotation(1,[(70,80),(230,80),(230,100),(70,100)]),
          annotation(2,[(350,350),(510,350),(510,370),(350,370)])]
    windows=natural.contexts(image(),anns,station='009')
    assert windows==natural.contexts(image(),anns[::-1],station='009')
    assert len(windows)==2 and all(w[2:]==(256,256) for w in windows)
    assert all(0<=w[0]<=384 and 0<=w[1]<=256 for w in windows)


@pytest.mark.parametrize('points', [
    [(0,80),(160,80),(160,100),(0,100)],
    [(70,80),(230,80),(230,240),(70,240)],
    [(70,80),(320,80),(320,100),(70,100)],
    [(70,80),(230,100),(70,100),(230,80)],
])
def test_boundary_nonelongated_large_and_crossed_regions_are_not_seeds(points):
    assert natural.contexts(image(),[annotation(1,points)],station='009')==()


@pytest.mark.parametrize('station',['033','024','018','029','customer'])
def test_only_declared_training_source_can_select_or_decode(station,monkeypatch):
    monkeypatch.setattr(Image,'open',lambda *a,**kw:pytest.fail('Forbidden image opened'))
    with pytest.raises(PermissionError):natural.contexts(image(),[],station=station)
    with pytest.raises(PermissionError):natural.native_sample(b'not pixels',image(),[],station=station,window=(0,0,256,256))


def test_wrong_annotation_association_is_rejected_before_decode(monkeypatch):
    monkeypatch.setattr(Image,'open',lambda *a,**kw:pytest.fail('Wrong image opened'))
    anns=[annotation(1,[(70,80),(230,80),(230,100),(70,100)],image_id=2)]
    with pytest.raises(ValueError):natural.contexts(image(),anns,station='009')
    with pytest.raises(ValueError):natural.native_sample(b'none',image(),anns,station='009',window=(0,0,256,256))


def test_keeps_other_complete_module_targets_and_original_bytes():
    data=jpeg();before=sha256(data).hexdigest()
    anns=[annotation(1,[(70,80),(230,80),(230,100),(70,100)]),
          annotation(2,[(140,140),(200,140),(200,200),(140,200)])]
    rgb,labels,record=natural.native_sample(data,image(),anns,station='009',window=(0,0,256,256))
    assert rgb.shape==(256,256,3) and labels.dtype==np.int32
    assert labels[90,100]==1 and labels[170,170]==2
    assert record['retained_instances']==2 and sha256(data).hexdigest()==before
    assert record['instances_sha256']==sha256(labels.astype('<i4').tobytes()).hexdigest()


def test_overlapped_modules_are_ignored_entirely_instead_of_partial_positive():
    anns=[annotation(1,[(30,40),(130,40),(130,120),(30,120)]),
          annotation(2,[(100,40),(180,40),(180,120),(100,120)]),
          annotation(3,[(190,180),(230,180),(230,220),(190,220)])]
    _,labels,record=natural.native_sample(jpeg(),image(),anns,station='009',window=(0,0,256,256))
    assert labels[60,40]==-1 and labels[60,160]==-1 and labels[200,200]==3
    assert record['whole_ambiguous_instances_ignored']==2
    assert set(record['source_annotation_ids'])=={'3'}


def test_cancellation_precedes_pixel_decoding(monkeypatch):
    monkeypatch.setattr(Image,'open',lambda *a,**kw:pytest.fail('Cancelled decode'))
    with pytest.raises(KeyboardInterrupt):
        natural.native_sample(b'none',image(),[],station='009',window=(0,0,256,256),should_cancel=lambda:True)
