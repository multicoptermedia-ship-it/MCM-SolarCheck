"""Opt-in larger-context comparison of unchanged published RGB weights.

Select existing polygons; never average corners, boost confidence or read
reference outlines. Agreement of related models is not independent evidence.
"""
from .cvut_yolo_module_detector import CVUTYoloModuleDetector, checked_bytes
from .detection import ModuleDetection
from .module_quality import assess_module_detection
from .module_tiles import spatial_duplicates
from .polygon_geometry import convex_polygon_iou

MODE = 'cross-model-context-repair-1'
INPUT_PROFILE = 'native1024-and2048-area256-context-repair-rgb-unit'


def repair_context(base, own_context, partner_context, width, height):
    if (type(width) is not int or type(height) is not int
            or not 1 <= min(width, height) <= max(width, height) <= 1_000_000
            or width*height > 64_000_000):
        raise ValueError('BOUNDED_NATIVE_CONTEXT_REQUIRED')
    for proposals, limit in ((base, 2000), (own_context, 300), (partner_context, 300)):
        if (not isinstance(proposals, tuple) or len(proposals) > limit
                or any(not isinstance(d, ModuleDetection) or not assess_module_detection(
                    d, width, height, minimum_area_fraction=16/(width*height),
                    maximum_area_fraction=1.).accepted for d in proposals)):
            raise ValueError('BOUNDED_WHOLE_CONTEXT_PROPOSALS_REQUIRED')
    pairs = sorted([(convex_polygon_iou(a.polygon_px, b.polygon_px), i, j)
        for i, a in enumerate(own_context) for j, b in enumerate(partner_context)], reverse=True)
    used_own, used_partner, context = set(), set(), []
    for overlap, i, j in pairs:
        if overlap >= .75 and i not in used_own and j not in used_partner:
            context.append(own_context[i])
            used_own.add(i)
            used_partner.add(j)
    paired = len(context)
    if base:
        context = [c for c in context if any(
            convex_polygon_iou(d.polygon_px, c.polygon_px) > .2 for d in base)]
    retained = tuple(d for d in base if not any(
        convex_polygon_iou(d.polygon_px, c.polygon_px) > .2 for c in context))
    found, suppressed = spatial_duplicates(retained+tuple(context), width, height)
    if len(found) > 2000:
        raise ValueError('YOLO_COMPARISON_PROPOSAL_LIMIT')
    return found, dict(base_proposals=len(base), own_context_proposals=len(own_context),
        partner_context_proposals=len(partner_context), paired_context=paired,
        context_selected=len(context), context_unmatched_or_not_replacing=len(own_context)-len(context),
        base_retained=len(retained), base_replaced=len(base)-len(retained),
        duplicate_or_geometry_suppressed=suppressed, output_proposals=len(found),
        empty_base_fallback=not bool(base))


class CVUTYoloContextDetector:
    def __init__(self, path):
        self.base = CVUTYoloModuleDetector(path)
        partner_variant = 's' if self.base.variant == 'n' else 'n'
        self.partner = CVUTYoloModuleDetector(
            self.base.root/f'cvut-yolov8{partner_variant}-rgb.LOCAL.json')
        if self.partner.variant != partner_variant or self.partner.root != self.base.root:
            raise ValueError('PUBLISHED_YOLO_CONTEXT_PARTNER_REQUIRED')
        self.name = f'cvut-published-yolov8{self.base.variant}-rgb-context-repair'
        self.description = dict(self.base.description, comparison_mode=MODE,
            preprocessing=INPUT_PROFILE, native_tile_sizes=[1024, 2048],
            partner_variant=partner_variant,
            partner_weights_sha256=self.partner.description['weights_sha256'],
            model_version=self.base.description['model_version']+'+context-'+partner_variant,
            notice='Größerer Bildkontext mit beiden veröffentlichten Modellen; '
                'keine unabhängige Bestätigung oder automatische Übernahme.')

    def detect_array(self, bgr):
        base = self.base.detect_array(bgr)
        base_stage = dict(self.base.last_yolo_diagnostics)
        context = self.base._detect_array_tiles(bgr, native_tile_size=2048)
        context_stage = dict(self.base.last_yolo_diagnostics)
        partner = self.partner._detect_array_tiles(bgr, native_tile_size=2048)
        found, selection = repair_context(base, context, partner, bgr.shape[1], bgr.shape[0])
        checked_bytes(self.base._weights, self.base._expected)
        checked_bytes(self.partner._weights, self.partner._expected)
        self.last_yolo_context_diagnostics = dict(base=base_stage, context=context_stage,
            partner_context=dict(self.partner.last_yolo_diagnostics), selection=selection)
        return found
