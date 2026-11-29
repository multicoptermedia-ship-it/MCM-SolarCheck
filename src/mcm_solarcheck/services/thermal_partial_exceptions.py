"""Local review hints, never an automatic module or coverage approval.

Only draft geometry, saved local decisions and explicit user areas are used.
No inference, image access, database, training or file writes occur here.
"""
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json
from math import floor, isfinite
import re

from ..vision.detection import ModuleDetection
from ..vision.module_quality import assess_module_detection
from ..vision.polygon_geometry import convex_polygon_iou, convex_polygon_ios

PROFILE = dict(id='local-pv-exception-hints-1', low_score=.5, edge_pixels=2,
    overlap_iou=.25, containment_ios=.8, maximum_pairs=1_000_000,
    thresholds_validated=False, reference_labels_used=False)
STATES = ('open', 'done', 'unresolved')
MAX_AREAS = 500


@dataclass(frozen=True)
class ReviewIssue:
    region_key: str
    kind: str
    target: str
    polygon: tuple
    reasons: tuple[str, ...]
    state: str
    note: str

    @property
    def key(self):
        return self.region_key, self.kind, self.target


def area_polygon(region, polygon):
    """Four native RGB corners mark an unknown area, not a guessed module."""
    if (not isinstance(polygon, (tuple, list)) or len(polygon) != 4
            or any(not isinstance(p, (tuple, list)) or len(p) != 2
                or any(type(v) not in (int, float) or not isfinite(v) for v in p) for p in polygon)):
        raise ValueError('Vier gültige Bereichsecken markieren.')
    col, row, width, height = region['window']
    polygon = tuple(tuple(p) for p in polygon)
    local = tuple((x-col, y-row) for x, y in polygon)
    if not assess_module_detection(ModuleDetection(local, 0), width, height,
            minimum_area_fraction=0, maximum_area_fraction=1).accepted:
        raise ValueError('Vier konvexe Bereichsecken innerhalb des RGB-Ausschnitts markieren.')
    return polygon


def _decision(value):
    if (not isinstance(value, dict) or set(value) != {'status', 'note', 'signature'}
            or value['status'] not in STATES or not isinstance(value['note'], str)
            or len(value['note']) > 1000 or value['signature'] is not None
                and (not isinstance(value['signature'], str)
                    or not re.fullmatch('[0-9a-f]{64}', value['signature']))
            or value['status'] != 'open' and value['signature'] is None):
        raise ValueError('Ungültige lokale Problemstellen-Beurteilung.')
    return deepcopy(value)


def validate_extras(region, source):
    """Called by the existing draft parser; absent legacy fields stay absent."""
    result = {}
    if 'review_areas' in source:
        areas = source['review_areas']
        if not isinstance(areas, list) or len(areas) > MAX_AREAS:
            raise ValueError('Maximal 500 lokal markierte Problemstellen speichern.')
        result['review_areas'] = []
        for index, area in enumerate(areas, 1):
            if (not isinstance(area, dict) or set(area) != {'area_id', 'polygon', 'status', 'note', 'signature'}
                    or area['area_id'] != f'U-{index:04d}'):
                raise ValueError('Ungültige lokale Bereichs-ID.')
            decision = _decision({k: area[k] for k in ('status', 'note', 'signature')})
            result['review_areas'].append(dict(area_id=area['area_id'],
                polygon=area_polygon(region, area['polygon']), **decision))
    if 'region_review' in source:
        result['region_review'] = _decision(source['region_review'])
    return result


def region_signature(region):
    value = dict(profile=PROFILE, window=region['window'], detector=region['detector'],
        entries=[dict(module_id=e['module_id'], proposal=e['proposal'], status=e['status'],
            deleted=e.get('deleted', False), origin=e.get('origin', 'detected'),
            edited=bool(e.get('history'))) for e in region['entries']],
        areas=[dict(area_id=a['area_id'], polygon=a['polygon']) for a in region.get('review_areas', [])])
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def _effective(decision, signature):
    if decision is None:
        return 'open', '', False
    changed = decision['status'] != 'open' and decision['signature'] != signature
    return ('open' if changed else decision['status']), decision['note'], changed


def add_area(region, polygon):
    updated = deepcopy(region)
    areas = updated.setdefault('review_areas', [])
    if len(areas) >= MAX_AREAS:
        raise ValueError('Maximal 500 lokal markierte Problemstellen speichern.')
    areas.append(dict(area_id=f'U-{len(areas)+1:04d}', polygon=area_polygon(region, polygon),
        status='open', note='', signature=None))
    return updated


def issue_decision(region, issue):
    if issue.kind == 'module':
        entry = next(e for e in region['entries'] if e['module_id'] == issue.target)
        return entry['status'], entry['note']
    decision = (region.get('region_review') if issue.kind == 'region' else
        next(a for a in region.get('review_areas', []) if a['area_id'] == issue.target))
    status, note, _ = _effective(decision, region_signature(region))
    return status, note


def review_issue(region, issue, status, note):
    """Return a local decision; the existing explicit save publishes it later."""
    updated = deepcopy(region)
    if issue.kind == 'module':
        if status not in ('pending', 'outline_ok', 'rejected') or not isinstance(note, str) or len(note)>1000:
            raise ValueError('Ungültige lokale Umrissprüfung.')
        entry = next(e for e in updated['entries'] if e['module_id'] == issue.target and not e.get('deleted', False))
        entry.update(status=status, note=note)
    else:
        value = _decision(dict(status=status, note=note,
            signature=region_signature(region) if status != 'open' else None))
        if issue.kind == 'region':
            updated['region_review'] = value
        elif issue.kind == 'area':
            area = next(a for a in updated.get('review_areas', []) if a['area_id'] == issue.target)
            area.update(value)
        else:
            raise ValueError('Unbekannte lokale Problemstelle.')
    return updated


def region_issues(key, region):
    """Geometry/score hints remain distinct from every still-unreviewed draft."""
    entries = [e for e in region['entries'] if not e.get('deleted', False) and e['status'] != 'rejected']
    reasons = {e['module_id']: [] for e in entries if e['status'] == 'pending'}
    col, row, width, height = region['window']
    bins, pairs = {}, 0
    for index, entry in enumerate(entries):
        polygon = entry['proposal']['rgb_polygon_px']
        xs, ys = zip(*polygon)
        why = reasons.get(entry['module_id'])
        edited = entry.get('origin') == 'manual' or bool(entry.get('history'))
        if why is not None:
            if edited:
                why.append('Manuell geänderter Umriss noch offen')
            elif entry['proposal']['confidence'] < PROFILE['low_score']:
                why.append('Niedriger Modellwert (ungeprüfte Hinweisschwelle)')
            if min(min(xs)-col, min(ys)-row, col+width-1-max(xs), row+height-1-max(ys)) <= PROFILE['edge_pixels']:
                why.append('Umriss nahe am Ausschnittrand')
        cells = [(x, y) for x in range(floor(min(xs)/128), floor(max(xs)/128)+1)
                 for y in range(floor(min(ys)/128), floor(max(ys)/128)+1)]
        neighbors = sorted({i for cell in cells for i in bins.get(cell, ())})
        for other in neighbors:
            previous = entries[other]
            if entry['module_id'] not in reasons and previous['module_id'] not in reasons:
                continue
            pairs += 1
            if pairs > PROFILE['maximum_pairs']:
                raise ValueError('Zu viele überlappende Umrisse; kleinere Ausschnitte zur Prüfung verwenden.')
            other_polygon = previous['proposal']['rgb_polygon_px']
            ox, oy = zip(*other_polygon)
            if max(xs) <= min(ox) or max(ox) <= min(xs) or max(ys) <= min(oy) or max(oy) <= min(ys):
                continue
            if (convex_polygon_ios(polygon, other_polygon) >= PROFILE['containment_ios']
                    or convex_polygon_iou(polygon, other_polygon) >= PROFILE['overlap_iou']):
                for target in (entry['module_id'], previous['module_id']):
                    if target in reasons and 'Überlappende Umrisse oder Teilflächen' not in reasons[target]:
                        reasons[target].append('Überlappende Umrisse oder Teilflächen')
        for cell in cells:
            bins.setdefault(cell, []).append(index)
    result = [ReviewIssue(key, 'module', e['module_id'], tuple(e['proposal']['rgb_polygon_px']),
        tuple(reasons[e['module_id']]), 'open', e['note']) for e in entries if reasons.get(e['module_id'])]
    signature = region_signature(region)
    for area in region.get('review_areas', []):
        status, note, changed = _effective(area, signature)
        result.append(ReviewIssue(key, 'area', area['area_id'], tuple(area['polygon']),
            ('Manuell markierter unklarer Bereich',) + (('Modulstand geändert: erneut prüfen',) if changed else ()), status, note))
    status, note, changed = _effective(region.get('region_review'), signature)
    why = ('Ausschnitt auf unerkannte oder unklare Module prüfen' if entries else
           'Keine aktiven Vorschläge: Ausschnitt bleibt ungeklärt')
    result.append(ReviewIssue(key, 'region', '', (),
        (why,) + (('Modulstand geändert: erneut prüfen',) if changed else ()), status, note))
    return result


def exception_counts(regions):
    """Shareable counters only: no paths, coordinates, IDs, notes or source hashes."""
    issues = [i for key, region in regions.items() for i in region_issues(key, region)]
    entries = [e for region in regions.values() for e in region['entries']]
    active = [e for e in entries if not e.get('deleted', False)]
    return dict(check='solarcheck-pv-exception-counts-1', profile=PROFILE['id'],
        regions=len(regions), active_drafts=len(active), deleted_drafts=len(entries)-len(active),
        draft_reviews={status: sum(e['status'] == status for e in active)
            for status in ('pending', 'outline_ok', 'rejected')},
        problem_hints={kind: {state: sum(i.kind == kind and i.state == state for i in issues)
            for state in STATES} for kind in ('module', 'area', 'region')},
        thresholds_validated=False, coverage_verified=False, georeferencing_verified=False,
        temperature_verified=False, pair_registered=False, physical_module_ids_confirmed=False,
        automatically_accepted=False, accuracy_verified=False, training_started=False,
        images_exported=False, model_updated=False,
        notice='Lokale Prüfhinweise und Bereichsbeurteilungen, keine Vollständigkeitsquote oder Qualitätsfreigabe.')
