"""Conservative native RGB frame refinement; never edits source pixels or IDs.

Uses standard OpenCV line segments and local rail contrast. This is a geometric
proposal only, not a physical module, coverage or temperature approval.
"""
import math
import cv2
import numpy as np
from .detection import ModuleDetection
from .polygon_geometry import is_valid_module_polygon
from .module_tiles import _supported

PROFILE = 'native-rgb-module-frame-lines-1'

def _refine(rgb, polygon, lsd, minimum_supported_edges=2):
 p=np.array(polygon,dtype=np.float32);edges=np.roll(p,-1,axis=0)-p;lengths=np.linalg.norm(edges,axis=1);radius=min(24.,float(lengths.min())*.2)
 if radius<2:return polygon
 lo=np.floor(p.min(0)-radius-4).astype(int);hi=np.ceil(p.max(0)+radius+5).astype(int);lo=np.maximum(0,lo);hi=np.minimum([rgb.shape[1],rgb.shape[0]],hi)
 if np.any(hi-lo>1100):return polygon
 gray=cv2.cvtColor(rgb[lo[1]:hi[1],lo[0]:hi[0]],cv2.COLOR_RGB2GRAY);lines=lsd.detect(gray)[0]
 if lines is None or len(lines)>4096:return polygon
 lines=lines[:,0].reshape(-1,2,2)+lo;newlines=[];supported=0
 def signal(a,b):
  direction=(b-a)/np.linalg.norm(b-a);normal=np.array([-direction[1],direction[0]]);points=a[None,:]+np.linspace(.1,.9,64)[:,None]*(b-a)[None,:]-lo
  def values(delta):
   q=points+delta*normal;return cv2.remap(gray,q[:,0].astype(np.float32)[None],q[:,1].astype(np.float32)[None],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)[0].astype(float)
  center=(values(-1)+values(0)+values(1))/3;outer=(values(-5)+values(5))/2
  return float(np.mean(center-outer)+.15*np.median(center)),float(np.mean(center>outer+12))
 for i in range(4):
  a=p[i];b=p[(i+1)%4];u=(b-a)/lengths[i];n=np.array([-u[1],u[0]]);middle=(a+b)/2;best=(a,b);base,basecov=signal(a,b);bestscore=base
  for segment in lines:
   v=segment[1]-segment[0];vlen=np.linalg.norm(v)
   if vlen<lengths[i]*.35:continue
   v=v/vlen
   if np.dot(u,v)<0:v=-v
   angle=math.degrees(math.acos(float(np.clip(np.dot(u,v),-1,1))))
   if angle>10:continue
   distance=float(np.dot(segment.mean(0)-middle,n))
   if abs(distance)>radius:continue
   projection=np.dot(segment-a,u)
   if min(projection.max(),lengths[i])-max(projection.min(),0)<lengths[i]*.3:continue
   normal=np.array([-v[1],v[0]]);center=middle+np.dot(segment[0]-middle,normal)*normal
   for shift in (-2.,0.,2.):
    start=center+shift*normal-v*lengths[i]/2;end=center+shift*normal+v*lengths[i]/2
    score,cov=signal(start,end);score-=abs(distance)/radius*5+angle*.4
    if cov>=.65 and score>bestscore+3 and score>22:bestscore=score;best=(start,end)
  if best is not (a,b) and not np.array_equal(best[0],a):supported+=1
  v=best[1]-best[0];normal=np.array([-v[1],v[0]]);normal/=np.linalg.norm(normal);newlines.append((normal,float(np.dot(normal,best[0]))))
 if supported<minimum_supported_edges:return polygon
 corners=[]
 for i in range(4):
  n1,d1=newlines[(i-1)%4];n2,d2=newlines[i]
  if abs(np.linalg.det(np.array([n1,n2])))<.1:return polygon
  corners.append(np.linalg.solve(np.array([n1,n2]),np.array([d1,d2])))
 q=np.array(corners,dtype=np.float32);ratio=cv2.contourArea(q)/max(1e-6,cv2.contourArea(p))
 if not cv2.isContourConvex(q) or not .7<=ratio<=1.3 or np.max(np.linalg.norm(q-p,axis=1))>radius*1.7:return polygon
 return tuple(tuple(map(float,x)) for x in q)

def refine_frames(rgb, detections, *, valid_pixels=None, should_cancel=lambda: False, minimum_supported_edges=2):
    """Return same ordered proposals/confidences with bounded frame corrections.

    Callers must pass the source validity mask for rasters with NoData. Detection
    coordinates are native pixel centers; no resize, reprojection or matching.
    Cancellation returns no partial list and never changes inputs.
    The optional one-edge mode is reserved for callers that independently
    verify four centered rails, validity, physical size and small movement.
    """
    if (type(minimum_supported_edges) is not int or minimum_supported_edges not in (1,2)
            or not isinstance(rgb,np.ndarray) or rgb.dtype!=np.uint8 or rgb.ndim!=3
            or rgb.shape[2]!=3 or not 1<=rgb.shape[0]*rgb.shape[1]<=25_000_000
            or not isinstance(detections,tuple) or len(detections)>5000):
        raise ValueError('Bounded native RGB and ordered proposal tuple required')
    if valid_pixels is not None and (not isinstance(valid_pixels,np.ndarray)
            or valid_pixels.dtype!=bool or valid_pixels.shape!=rgb.shape[:2]):
        raise ValueError('Matching boolean source validity mask required')
    lsd=cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD)
    results=[];changed=0;unsupported=0
    for detection in detections:
        if should_cancel():raise KeyboardInterrupt
        p=np.asarray(detection.polygon_px,dtype=np.float32)
        if (p.shape!=(4,2) or not np.isfinite(p).all() or not is_valid_module_polygon(p)
                or np.any(p<0) or np.any(p[:,0]>=rgb.shape[1]) or np.any(p[:,1]>=rgb.shape[0])):
            raise ValueError('Finite native convex quadrilateral required')
        polygon=_refine(rgb,detection.polygon_px,lsd,minimum_supported_edges)
        q=np.asarray(polygon,dtype=np.float32)
        if (np.max(np.linalg.norm(q-p,axis=1))<.25
                or np.any(q<0) or np.any(q[:,0]>=rgb.shape[1]) or np.any(q[:,1]>=rgb.shape[0])):
            polygon=detection.polygon_px
        elif valid_pixels is not None and not _supported(polygon,valid_pixels):
            unsupported+=1;polygon=detection.polygon_px
        if polygon!=detection.polygon_px:changed+=1
        results.append(ModuleDetection(polygon,detection.confidence,detection.class_name))
    if should_cancel():raise KeyboardInterrupt
    return tuple(results),dict(profile=PROFILE,input_proposals=len(detections),
        refined=changed,unchanged=len(detections)-changed,rejected_nodata=unsupported,
        confidence_changed=False,source_pixels_changed=False)
