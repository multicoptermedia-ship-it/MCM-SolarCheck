"""Bounded read-only raster detail for free zoom/pan of saved DSM results."""
import math

from PySide6.QtCore import QRectF, Qt, Signal

from .thermal_partial_exceptions import ProblemLocationView
from .orthophoto_comparison import _pixmap_from_rgb


class DSMResultView(ProblemLocationView):
    source_failed = Signal()

    def __init__(self):
        super().__init__(neighbor_color=(0, 220, 255), neighbor_width=3, neighbor_halo=6, max_zoom=128)
        self.reader = self.source_check = None
        self._tile_key = self._tile = None

    def configure_raster(self, reader=None, source_check=None):
        self.reader, self.source_check = reader, source_check
        self._tile_key = self._tile = None

    def _bounded_source(self, source):
        if self.reader is None or (self.overview and self._view is None):
            return super()._bounded_source(source)
        # A zoomed viewport uses the available widget aspect ratio, rather
        # than inheriting the narrow aspect ratio of the entire roof.
        aspect = max(1, self.width())/max(1, self.height())
        maximum = min(self.base.width(), self.base.height()*aspect)
        minimum = min(maximum, max(self.base.width(), self.base.height()*aspect)/self.max_zoom)
        width = max(minimum, min(maximum, source.width()))
        height = width/aspect
        center = source.center()
        return QRectF(max(0., min(self.base.width()-width, center.x()-width/2)),
            max(0., min(self.base.height()-height, center.y()-height/2)), width, height)

    def zoom_by(self, factor, anchor=None):
        if self.reader is not None and self.base is not None and anchor is None:
            anchor = self.image_rects()[1].center()
        if self.reader is not None and self.base is not None and factor<1:
            maximum = min(self.base.width(),self.base.height()*max(1,self.width())/max(1,self.height()))
            if self.image_rects()[0].width()/factor>=maximum-.001:
                self.set_overview(True)
                return
        super().zoom_by(factor, anchor)

    def paint_image(self, painter, source, target):
        if self.reader is None:
            return super().paint_image(painter, source, target)
        try:
            self.source_check()
            if self.overview and self._view is None:
                return super().paint_image(painter, source, target)
            col,row,width,height = self.window
            sx,sy = width/self.base.width(),height/self.base.height()
            left,top = max(col,math.floor(col+source.left()*sx)),max(row,math.floor(row+source.top()*sy))
            right,bottom = min(col+width,math.ceil(col+source.right()*sx)),min(row+height,math.ceil(row+source.bottom()*sy))
            window = (left,top,max(1,right-left),max(1,bottom-top))
            scale = min(1.,2048/max(window[2:]))
            shape = tuple(max(1,round(n*scale)) for n in (window[3],window[2]))
            key = window,shape
            if key != self._tile_key:
                tile = _pixmap_from_rgb(self.reader(window,shape))
                self.source_check()
                self._tile,self._tile_key = tile,key
            patch = QRectF((col+source.left()*sx-left)*self._tile.width()/window[2],
                (row+source.top()*sy-top)*self._tile.height()/window[3],
                source.width()*sx*self._tile.width()/window[2],source.height()*sy*self._tile.height()/window[3])
            painter.drawPixmap(target,self._tile,patch)
        except (ValueError,TypeError,KeyError,OSError,RuntimeError):
            self._tile_key = self._tile = None
            painter.setPen(Qt.GlobalColor.white)
            painter.drawText(target,Qt.AlignmentFlag.AlignCenter,'RGB nicht lesbar oder verändert; Vergleich erneut öffnen.')
            self.source_failed.emit()
            return False
