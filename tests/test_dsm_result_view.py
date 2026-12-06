"""Whole-roof zoom uses original raster windows and the available view width."""
import numpy as np
import pytest
from PySide6.QtCore import QPointF,Qt
from PySide6.QtTest import QTest

from mcm_solarcheck.gui.dsm_result_view import DSMResultView
from mcm_solarcheck.services import thermal_partial_pv as pv
from test_gui_dsm_reference_comparison import qapp,dispose_test_windows
from test_dsm_reference_comparison import saved_reference,run
from test_thermal_partial_pv import module_scene
from test_thermal_partial_comparison import scene
from test_opensfm_sparse_bridge import sparse_source


def test_zoom_fills_wide_view_loads_original_detail_and_pans_across_roof(qapp):
    view=DSMResultView();view.resize(1000,400);view.show();reads=[]
    original=np.zeros((2048,512,3),np.uint8);original[:,:,0]=np.arange(512)%256
    original[:,:,1]=(np.arange(2048)[:,None]%256)
    # Deliberately blank overview: detail must come from the reader.
    overview=np.zeros((128,32,3),np.uint8)
    def reader(window,shape):
        reads.append((window,shape));x,y,w,h=window
        assert shape==(h,w) and max(shape)<=2048
        return original[y:y+h,x:x+w]
    view.configure_raster(reader,lambda:None)
    view.show_location(overview,(0,0,512,2048),[],None);view.set_overview(True)
    qapp.processEvents();assert not reads
    view.zoom_by(1.5);qapp.processEvents()
    source,target=view.image_rects()
    assert target.width()==pytest.approx(view.width()) and target.height()==pytest.approx(view.height())
    assert reads and view._tile.width()>view.base.width()
    image=view.grab().toImage();point=view.display_point((264,1040))
    color=image.pixelColor(round(point.x()),round(point.y()))
    assert 4<=color.red()<=14 and 12<=color.green()<=20
    count=len(reads);view.grab();assert len(reads)==count
    before=source.center()
    QTest.mousePress(view,Qt.MouseButton.LeftButton,pos=target.center().toPoint())
    QTest.mouseMove(view,(target.center()+QPointF(0,-150)).toPoint())
    QTest.mouseRelease(view,Qt.MouseButton.LeftButton,pos=(target.center()+QPointF(0,-150)).toPoint())
    qapp.processEvents()
    assert view.image_rects()[0].center().y()>before.y() and len(reads)>count
    view.zoom_by(1/1.5);qapp.processEvents()
    assert view.overview and view._view is None
    assert view.image_rects()[0].height()==128
    view.close();view.deleteLater();qapp.processEvents()


def test_cached_detail_is_not_displayed_after_source_change(qapp):
    view=DSMResultView();view.resize(900,400);view.show();state={'changed':False};failures=[]
    def check():
        if state['changed']:raise ValueError('PRIVATE detail must never be shown')
    view.configure_raster(lambda window,shape:np.full((*shape,3),150,np.uint8),check)
    view.show_location(np.zeros((400,100,3),np.uint8),(0,0,100,400),[],None)
    view.set_overview(True);view.zoom_by(1.5);qapp.processEvents();assert view._tile is not None
    view.source_failed.connect(lambda:failures.append(True));state['changed']=True
    image=view.grab().toImage()
    assert failures and view._tile is None and image.pixelColor(20,20).red()==30
    view.close();view.deleteLater();qapp.processEvents()


def test_large_roof_reads_bounded_preview_then_native_detail_and_keeps_anchor(qapp):
    view=DSMResultView();view.resize(1000,400);view.show();reads=[]
    def reader(window,shape):
        reads.append((window,shape))
        assert max(shape)<=2048 and shape[0]*shape[1]<=2048**2
        return np.full((*shape,3),120,np.uint8)
    view.configure_raster(reader,lambda:None)
    view.show_location(np.zeros((1000,250,3),np.uint8),(100,200,10000,40000),[],None)
    view.set_overview(True);view.zoom_by(1.5);qapp.processEvents()
    assert max(reads[-1][0][2:])>2048 and max(reads[-1][1])==2048
    anchor=view.image_rects()[1].center()+QPointF(30,10)
    def at_anchor():
        source,target=view.image_rects()
        return QPointF(source.left()+(anchor.x()-target.left())*source.width()/target.width(),
            source.top()+(anchor.y()-target.top())*source.height()/target.height())
    before=at_anchor();view.zoom_by(1.5,anchor)
    assert at_anchor().x()==pytest.approx(before.x()) and at_anchor().y()==pytest.approx(before.y())
    for _ in range(10):view.zoom_by(1.5,anchor)
    qapp.processEvents()
    assert max(reads[-1][0][2:])<2048
    assert reads[-1][1]==(reads[-1][0][3],reads[-1][0][2])
    assert view.zoom_factor()<=128.00001
    view.resize(900,650);qapp.processEvents()
    assert view.image_rects()[1].width()==pytest.approx(view.width())
    view.set_overview(True);qapp.processEvents();assert view.image_rects()[0].height()==1000
    view.close();view.deleteLater();qapp.processEvents()


def test_saved_result_zoom_changes_no_geometry_or_source_and_stays_on_whole_raster(saved_reference,qapp,monkeypatch):
    from mcm_solarcheck.gui.dsm_reference_comparison import DSMReferenceDialog
    from mcm_solarcheck.services import dsm_reference_comparison as service
    _,value,dsm,key,identity=saved_reference;path,record=run(saved_reference,whole_rgb=True)
    paths=[path,value.rgb_path,value.thermal_path,dsm,value.folder/pv.STATE];before={p:p.read_bytes() for p in paths}
    monkeypatch.setattr(service,'detect_from_reference',lambda *a,**k:pytest.fail('No detection in zoom'))
    dialog=DSMReferenceDialog(value,key,identity);dialog.resize(1200,780);dialog.show();dialog._load(path)
    dialog.overview_button.click();qapp.processEvents();dialog.view.zoom_by(1.5);qapp.processEvents()
    assert dialog.view.reader is not None and dialog.view.window==record['window']
    assert dialog.view.image_rects()[1].width()==pytest.approx(dialog.view.width())
    dialog.selection.setCurrentIndex(2);qapp.processEvents()
    assert dialog.view.window==record['window'] and dialog.view.polygon==record['proposals'][1]['polygon_px']
    dialog.overview_button.click();qapp.processEvents()
    assert dialog.view.overview and dialog.view._view is None
    assert dialog.report==record and {p:p.read_bytes() for p in paths}==before
    dialog.close()
