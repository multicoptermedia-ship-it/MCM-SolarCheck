"""Reference-assisted RGB proposals constrained by an existing DSM's surface size.

No surface reconstruction, orthophoto generation, inferred CRS or grid filling.
All inputs are bounded, already aligned copies; all outputs remain proposals.
"""
from __future__ import annotations

from dataclasses import dataclass

import math
from ..services.dsm_reference_failure import SearchFailure
import cv2
import numpy as np

from .detection import ModuleDetection
from .module_tiles import _supported
from .polygon_geometry import convex_polygon_iou, is_valid_module_polygon
from ..services.orthophoto_pv_modules import _polygon_mask

PROFILE = 'rgb-example-dsm-surface-size-1'
SCALES = (.8, 1., 1.2)


def _quad(value, shape):
    p = np.asarray(value, dtype=np.float64)
    h, w = shape
    if (p.shape != (4, 2) or not np.isfinite(p).all()
            or not is_valid_module_polygon(p)
            or np.any(p < 1) or np.any(p[:, 0] > w-2) or np.any(p[:, 1] > h-2)):
        raise SearchFailure('REFERENCE_CORNERS')
    return p


def surface_size(polygon, elevation, valid, transform):
    """Estimate two surface edge lengths from a bounded local least-squares plane.

    Horizontal coordinates and height must already be in metres. A local plane
    estimates slope only, never creates a DSM or georeferences an image.
    """
    p = _quad(polygon, elevation.shape)
    if not _supported(tuple(map(tuple, p)), valid):
        raise SearchFailure('REFERENCE_NODATA')
    left, top = np.floor(p.min(0)).astype(int)
    right, bottom = np.ceil(p.max(0)).astype(int)+1
    inside = _polygon_mask(p, width=right-left, height=bottom-top, left=left, top=top)
    inside = cv2.erode(inside.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    rows, cols = np.nonzero(inside)
    if len(rows) < 16:
        raise SearchFailure('DSM_SUPPORT')
    # Deterministic bounded fitting, with centred coordinates for large GIS eastings.
    indices = np.linspace(0, len(rows)-1, min(1024, len(rows)), dtype=int)
    rows, cols = rows[indices]+top, cols[indices]+left
    a, b, _, d, e, _ = transform
    center = p.mean(0)
    dx, dy = cols-center[0], rows-center[1]
    x, y = a*dx+b*dy, d*dx+e*dy
    z = elevation[rows, cols].astype(np.float64)
    if not np.isfinite(z).all():
        raise SearchFailure('DSM_NONFINITE')
    design = np.column_stack((x, y, np.ones(len(x))))
    plane, _, rank, _ = np.linalg.lstsq(design, z-z.mean(), rcond=None)
    residual = float(np.sqrt(np.mean((design@plane-(z-z.mean()))**2)))
    if rank != 3 or math.hypot(*plane[:2]) > math.tan(math.radians(65)):
        raise SearchFailure('DSM_SLOPE')
    edge = np.roll(p, -1, axis=0)-p
    horizontal = np.column_stack((a*edge[:, 0]+b*edge[:, 1], d*edge[:, 0]+e*edge[:, 1]))
    vectors = np.column_stack((horizontal, horizontal@plane[:2]))
    lengths = np.linalg.norm(vectors, axis=1)
    size = ((lengths[0]+lengths[2])/2, (lengths[1]+lengths[3])/2)
    if (min(size) <= 0 or residual > max(.04, min(size)*.08)
            or np.max(np.abs(lengths/np.array([*size, *size])-1)) > .15
            or abs(float(np.dot(vectors[0], vectors[1])/(lengths[0]*lengths[1]))) > .3):
        raise SearchFailure('DSM_SURFACE')
    return tuple(map(float, size)), residual


def _rails(gray, polygon):
    """Require four bright frame ridges in a small bounded edge neighbourhood.

    Saved corners may sit on either edge of a thick/blurred frame. Sample native
    pixels across that frame instead of assuming its centre is exactly the
    stored line. Never move saved corners or accept size without image evidence.
    """
    p = np.asarray(polygon, dtype=np.float32)
    shortest = float(np.linalg.norm(np.roll(p, -1, axis=0)-p, axis=1).min())
    radius = min(6, max(2, int(shortest*.1)))
    for a, b in zip(p, np.roll(p, -1, axis=0)):
        v = b-a
        length = float(np.linalg.norm(v))
        if length < 10:
            return False
        n = np.array([-v[1], v[0]])/length
        pts = a+np.linspace(.08, .92, 48)[:, None]*v
        # All samples need real source support; no replicated image boundaries.
        offsets = np.arange(-radius-5, radius+6)
        q = pts[None, :, :]+offsets[:, None, None]*n
        if (np.any(q < 0) or np.any(q[:, :, 0] > gray.shape[1]-1)
                or np.any(q[:, :, 1] > gray.shape[0]-1)):
            return False
        values = cv2.remap(gray, q[:, :, 0].astype(np.float32),
                           q[:, :, 1].astype(np.float32), cv2.INTER_LINEAR).astype(float)
        found = False
        for offset in range(-radius, radius+1):
            index = offset+radius+5
            for half_width in (1, 2, 3):
                rail = values[index-half_width:index+half_width+1].mean(0)
                left = values[index-half_width-2]
                right = values[index+half_width+2]
                # A bright ridge must exceed BOTH shoulders. A background/PV
                # step alone is not a frame, even when its average looks bright.
                if (min(np.mean(rail-left), np.mean(rail-right)) > 10
                        and np.mean((rail > left+8)&(rail > right+8)) >= .55):
                    found = True
                    break
            if found:
                break
        if not found:
            return False
    return True


def _templates(gray, polygon):
    p = np.asarray(polygon, dtype=np.float64)
    lo = np.floor(p.min(0)).astype(int)
    hi = np.ceil(p.max(0)).astype(int)+1
    if np.max(hi-lo) > 768 or np.min(np.linalg.norm(np.roll(p, -1, axis=0)-p, axis=1)) < 16:
        raise SearchFailure('REFERENCE_PIXELS')
    crop = gray[lo[1]:hi[1], lo[0]:hi[0]]
    mask = _polygon_mask(p, width=crop.shape[1], height=crop.shape[0], left=lo[0], top=lo[1]).astype(np.uint8)*255
    center = p.mean(0)
    basis = np.column_stack((p[1]-p[0], p[3]-p[0]))
    for sx in SCALES:
        for sy in SCALES:
            scale = basis@np.diag([sx, sy])@np.linalg.inv(basis)
            poly = (p-center)@scale.T
            lower = np.floor(poly.min(0))
            poly -= lower
            size = tuple((np.ceil(poly.max(0)).astype(int)+1).tolist())
            matrix = np.column_stack((scale, scale@(lo-center)-lower))
            image = cv2.warpAffine(crop, matrix, size, flags=cv2.INTER_LINEAR)
            support = cv2.warpAffine(mask, matrix, size, flags=cv2.INTER_NEAREST)
            yield image, support, tuple(map(tuple, poly))


def _frame_image(gray, kernel):
    if kernel is None:
        return np.zeros_like(gray)
    ridges = cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, np.ones((kernel,kernel), np.uint8))
    return cv2.morphologyEx(ridges, cv2.MORPH_OPEN, np.ones((3,3), np.uint8))


def _frame_kernel(gray, reference, should_cancel):
    for size in (5, 7, 9, 11, 15):
        if should_cancel():
            raise KeyboardInterrupt
        if _rails(_frame_image(gray, size), reference):
            return size
    return None


def _frame_pixels(gray, reference, should_cancel):
    """Standard morphological band-pass tuned to visible reference rails."""
    return _frame_image(gray, _frame_kernel(gray, reference, should_cancel))


def _frame_response(gray, polygon, shape):
    """Four-sided geometric contrast, independent of the example's cell pixels.

    Standard OpenCV correlation of zero-sum frame/shoulder kernels. A minimum
    over all four sides prevents three strong sides from filling a missing one.
    Only proposes locations: native rails, DSM, validity and size still gate them.
    """
    p = np.asarray(polygon, dtype=np.float32)
    shortest = float(np.linalg.norm(np.roll(p, -1, axis=0)-p, axis=1).min())
    radius = min(6, max(2, int(shortest*.1)))
    margin = radius+5
    h, w = shape
    padded = cv2.copyMakeBorder(gray.astype(np.float32), margin, margin,
                               margin, margin, cv2.BORDER_CONSTANT, value=0)
    response = None
    for a, b in zip(p, np.roll(p, -1, axis=0)):
        v = b-a
        n = np.array([-v[1], v[0]])/np.linalg.norm(v)
        a, b = a+.15*v+margin, b-.15*v+margin
        def strip(offset, thickness):
            mask = np.zeros((h+2*margin, w+2*margin), np.float32)
            # Flat ends exclude perpendicular corner rails from side evidence.
            half = thickness//2
            corners = np.rint([a+(offset-half)*n, b+(offset-half)*n,
                               b+(offset+half)*n, a+(offset+half)*n]).astype(np.int32)
            cv2.fillConvexPoly(mask, corners, 1.)
            return mask/max(1., float(mask.sum()))
        kernel = strip(0, 2*radius+3)-.5*(strip(-radius-4, 1)+strip(radius+4, 1))
        side = cv2.matchTemplate(padded, kernel, cv2.TM_CCORR)
        response = side if response is None else np.minimum(response, side)
    return response


def _boundary_profile(gray, a, b, center, valid_pixels, *, inward=True):
    """Native cross-frame samples, not the module's cell texture."""
    a,b = np.asarray(a,float),np.asarray(b,float)
    v = b-a
    n = np.array([-v[1],v[0]])/np.linalg.norm(v)
    if np.dot(n,np.asarray(center)-(a+b)/2)<0:
        n = -n
    if not inward:
        n = -n
    points = a+np.linspace(.2,.8,48)[:,None]*v
    q = points[:,None,:]+np.arange(-18,19)[None,:,None]*n
    if (np.any(q<0) or np.any(q[:,:,0]>gray.shape[1]-1)
            or np.any(q[:,:,1]>gray.shape[0]-1)):
        return None
    x,y=np.floor(q[:,:,0]).astype(int),np.floor(q[:,:,1]).astype(int)
    nx,ny=np.minimum(x+1,gray.shape[1]-1),np.minimum(y+1,gray.shape[0]-1)
    if not (valid_pixels[y,x]&valid_pixels[y,nx]&valid_pixels[ny,x]&valid_pixels[ny,nx]).all():
        return None
    values = cv2.remap(gray,q[:,:,0].astype(np.float32),q[:,:,1].astype(np.float32),
                       cv2.INTER_LINEAR).astype(float)
    return np.mean(values,axis=0)


def _profile_similarity(sample, examples):
    if sample is None:
        return None
    scores=[]
    for example in examples:
        template=example[6:-6]-example[6:-6].mean()
        for offset in range(13):
            value=sample[offset:offset+25]
            value=value-value.mean()
            norm=float(np.linalg.norm(template)*np.linalg.norm(value))
            if norm>1e-6:
                scores.append(float(np.dot(template,value)/norm))
    return max(scores) if scores else None


def _reference_profiles(gray, ref, size, valid_pixels):
    ref = np.asarray(ref,float)
    ends = (1,3) if size[0]>=size[1] else (0,2)
    outer = [_boundary_profile(gray,ref[i],ref[(i+1)%4],ref.mean(0),valid_pixels) for i in ends]
    if ends == (1,3):
        a,b = (ref[0]+ref[1])/2,(ref[2]+ref[3])/2
    else:
        a,b = (ref[1]+ref[2])/2,(ref[3]+ref[0])/2
    inner = [_boundary_profile(gray,a,b,ref.mean(0),valid_pixels,inward=d) for d in (True,False)]
    return dict(ends=ends,outer=outer,inner=inner,
        available=all(x is not None and np.ptp(x)>10 for x in outer+inner))


def _whole_module_selection(gray, candidates, reference, size, valid_pixels, should_cancel, *, profiles=None):
    """Suppress half-period hypotheses using complete reference end profiles.

    Dimensions stay fixed to the whole example. No adjacent boxes are joined,
    shifted or filled. If boundary evidence cannot distinguish conflicting
    hypotheses, retain a proposal marked for local boundary review.
    """
    # First collapse nearby fits of the SAME footprint by their unchanged pixel
    # correlation. Half-period alternatives overlap only about one third and
    # remain separate for the outer-vs-inner boundary comparison below.
    representatives=[];duplicates=0
    for item in sorted(candidates,key=lambda d:(-d.confidence,d.polygon_px)):
        if should_cancel():raise KeyboardInterrupt
        if any(convex_polygon_iou(item.polygon_px,p.polygon_px)>.65 for p in representatives):
            duplicates+=1
        else:
            representatives.append(item)
    profiles = profiles if profiles is not None else _reference_profiles(gray,reference,size,valid_pixels)
    ends,outer,inner,available = (profiles[k] for k in ('ends','outer','inner','available'))
    ranked=[]
    for item in representatives:
        if should_cancel():raise KeyboardInterrupt
        p=np.asarray(item.polygon_px,float)
        differences=[]
        if available:
            for i in ends:
                profile=_boundary_profile(gray,p[i],p[(i+1)%4],p.mean(0),valid_pixels)
                outscore=_profile_similarity(profile,outer)
                inscore=_profile_similarity(profile,inner)
                if outscore is None or inscore is None:break
                differences.append(outscore-inscore)
        score=min(differences) if len(differences)==2 else None
        ranked.append((item,score))
    # Outer-vs-inner frame evidence precedes full-cell correlation. This prevents
    # a well-correlated half-shifted window from winning against a complete one.
    ranked.sort(key=lambda pair:(-(pair[1] if pair[1] is not None else -2),
                                -pair[0].confidence,pair[0].polygon_px))
    kept=[];scores=[];uncertain=set();overlaps=0
    for item,score in ranked:
        if should_cancel():raise KeyboardInterrupt
        reference_overlap=convex_polygon_iou(item.polygon_px,reference)
        if reference_overlap>.2:
            duplicates+=1;overlaps+=1
            continue
        matches=[(i,convex_polygon_iou(item.polygon_px,other.polygon_px))
                 for i,other in enumerate(kept)]
        matches=[(i,overlap) for i,overlap in matches if overlap>.2]
        if matches:
            duplicates+=1
            if any(overlap<.65 for _,overlap in matches):overlaps+=1
            for i,overlap in matches:
                if overlap<.65 and (score is None or scores[i] is None or abs(scores[i]-score)<.1):
                    uncertain.add(i)
            continue
        kept.append(item);scores.append(score)
    return tuple(kept),duplicates,dict(profiles_available=available,overlap_suppressed=overlaps,
        ambiguous_outlines=len(uncertain)),sorted(uncertain)


def _validate_arrays(rgb, elevation, valid_pixels, transform, minimum_similarity):
    if (not isinstance(rgb, np.ndarray) or rgb.dtype != np.uint8 or rgb.ndim != 3
            or rgb.shape[2] != 3 or max(rgb.shape[:2]) > 2048
            or not isinstance(elevation, np.ndarray) or elevation.shape != rgb.shape[:2]
            or not np.issubdtype(elevation.dtype, np.floating)
            or not isinstance(valid_pixels, np.ndarray) or valid_pixels.dtype != bool
            or valid_pixels.shape != rgb.shape[:2] or len(transform) != 6
            or not np.isfinite(transform).all() or abs(transform[0]*transform[4]-transform[1]*transform[3]) < 1e-12
            or not .5 <= minimum_similarity <= .95):
        raise SearchFailure('INPUT_ARRAYS')


@dataclass(frozen=True)
class ReferenceContext:
    size: tuple
    residual: float
    templates: tuple
    profiles: dict
    kernel: int | None
    metric: tuple


def prepare_reference(rgb, elevation, valid_pixels, transform, reference, *, should_cancel=lambda: False):
    """Calibrate once from the unchanged, supported whole example, never a new tile."""
    _validate_arrays(rgb,elevation,valid_pixels,transform,.65)
    if should_cancel():
        raise KeyboardInterrupt
    ref = _quad(reference,rgb.shape[:2])
    valid = valid_pixels & np.isfinite(elevation)
    gray = cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    size,residual = surface_size(ref,elevation,valid,transform)
    if not _rails(gray,ref):
        raise SearchFailure('REFERENCE_FRAME')
    templates = tuple(_templates(gray,ref))
    if any(np.std(image[mask>0])<8 for image,mask,_ in templates):
        raise SearchFailure('REFERENCE_TEXTURE')
    return ReferenceContext(size,residual,templates,_reference_profiles(gray,ref,size,valid),
        _frame_kernel(gray,ref,should_cancel),tuple(transform[i] for i in (0,1,3,4)))


def detect_from_reference(rgb, elevation, valid_pixels, transform, reference,
                          *, should_cancel=lambda: False, minimum_similarity=.65, prepared=None):
    """Search nine reference sizes, then require RGB rails and DSM size agreement.

    This is reference-assisted, not zero-shot AI. Correlation is not probability;
    the reference is excluded from returned discoveries. Orientation is local to
    the example group. Cancellation/budget exhaustion publish no partial result.
    """
    _validate_arrays(rgb,elevation,valid_pixels,transform,minimum_similarity)
    if should_cancel():
        raise KeyboardInterrupt
    context = prepared if prepared is not None else prepare_reference(
        rgb,elevation,valid_pixels,transform,reference,should_cancel=should_cancel)
    if (not isinstance(context,ReferenceContext)
            or context.metric != tuple(transform[i] for i in (0,1,3,4))):
        raise SearchFailure('INPUT_ARRAYS')
    ref = np.asarray(reference,float)
    valid_pixels = valid_pixels & np.isfinite(elevation)
    gray = cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    size,residual = context.size,context.residual
    frame_gray = _frame_image(gray,context.kernel)
    frame_supported = context.kernel is not None
    candidates = []
    rejected = dict(nodata=0, frame=0, surface=0, reference=0, duplicates=0)
    peaks = 0
    search_counts = dict(appearance_peaks=0, frame_peaks=0)
    for image, mask, polygon in context.templates:
        if should_cancel():
            raise KeyboardInterrupt
        if image.shape[0] > gray.shape[0] or image.shape[1] > gray.shape[1]:
            continue
        if np.std(image[mask > 0]) < 8:
            raise SearchFailure('REFERENCE_TEXTURE')
        similarity = cv2.matchTemplate(gray, image, cv2.TM_CCOEFF_NORMED, mask=mask)
        similarity[~np.isfinite(similarity)] = -1
        similarity[(similarity < -1)|(similarity > 1.0001)] = -1
        kernel = max(3, min(81, int(min(image.shape)*.35))) | 1
        frame = (_frame_response(frame_gray, polygon, image.shape) if frame_supported
                 else np.zeros_like(similarity))
        for field, threshold, counter in ((similarity, minimum_similarity, 'appearance_peaks'),
                                           (frame, 10., 'frame_peaks')):
            if should_cancel():
                raise KeyboardInterrupt
            maxima = cv2.dilate(field, np.ones((kernel, kernel), np.uint8))
            yy, xx = np.nonzero((field >= threshold)&(field == maxima))
            peaks += len(xx)
            search_counts[counter] += len(xx)
            if peaks > 2000:
                raise SearchFailure('SEARCH_BUDGET')
            for x, y in zip(xx, yy):
                if should_cancel():
                    raise KeyboardInterrupt
                p = tuple((float(px+x), float(py+y)) for px, py in polygon)
                if convex_polygon_iou(p, ref) > .5:
                    rejected['reference'] += 1
                    continue
                try:
                    p = tuple(map(tuple, _quad(p, rgb.shape[:2])))
                    if not _supported(p, valid_pixels):
                        rejected['nodata'] += 1
                        continue
                    measured, _ = surface_size(p, elevation, valid_pixels, transform)
                    if max(abs(a/b-1) for a, b in zip(measured, size)) > .15:
                        raise SearchFailure('SURFACE_SIZE')
                except ValueError:
                    rejected['surface'] += 1
                    continue
                if not _rails(gray, p):
                    rejected['frame'] += 1
                    continue
                candidates.append(ModuleDetection(p, float(np.clip(similarity[y, x], 0, 1))))
    kept, duplicates, whole, ambiguous = _whole_module_selection(
        gray,candidates,ref,size,valid_pixels,should_cancel,profiles=context.profiles)
    rejected['duplicates'] += duplicates
    if should_cancel():
        raise KeyboardInterrupt
    return tuple(kept), dict(profile=PROFILE, reference_surface_edges_m=list(size),
        reference_dsm_fit_rmse_m=residual, template_variants=9, image_peaks=peaks,
        candidate_outlines=len(kept), rejected=rejected, search_counts=search_counts,
        frame_search_supported=frame_supported, whole_module_selection=whole,
        boundary_ambiguous_indices=ambiguous,
        similarity_kind='template_correlation_not_probability',
        accuracy_verified=False, coverage_verified=False, georeferencing_verified=False,
        temperature_verified=False, automatically_accepted=False, physical_module_ids_confirmed=False,
        source_pixels_modified=False, model_updated=False)
