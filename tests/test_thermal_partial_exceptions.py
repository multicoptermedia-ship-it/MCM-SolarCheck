"""Synthetic geometry, explicit unknown areas and stale-decision contracts."""
from copy import deepcopy

import pytest

from mcm_solarcheck.services import thermal_partial_exceptions as hints


def entry(identity, polygon, score=.99, status='pending', **extra):
    return dict(module_id=identity, status=status, note='', deleted=False, origin='detected', history=[],
        proposal=dict(rgb_polygon_px=polygon, confidence=score,
            module_analysis_verified=False, geometric_registration_verified=False,
            thermal_calibration_verified=False), **extra)


def box(x,y,w=80,h=40):
    return ((x,y),(x+w,y),(x+w,y+h),(x,y+h))


def region(*entries):
    return dict(window=[0,0,2048,2048],detector='generated-only',entries=list(entries))


def module_issues(value):
    return [i for i in hints.region_issues('test',value) if i.kind=='module']


def test_high_scores_do_not_hide_two_small_fragments_inside_an_outer_module():
    value=region(entry('outer',box(40,40,180,80)),entry('small-a',box(50,50,40,40)),
        entry('small-b',box(130,50,40,40)))
    original=deepcopy(value);issues=module_issues(value)
    assert {i.target for i in issues}=={'outer','small-a','small-b'}
    assert all('Überlappende Umrisse oder Teilflächen' in i.reasons for i in issues)
    assert value==original


def test_saved_matching_outline_is_preserved_while_conflicting_pending_fragment_is_flagged():
    value=region(entry('accepted',box(40,40,180,80),status='outline_ok'),entry('small',box(50,50,40,40)))
    original=deepcopy(value)
    assert [i.target for i in module_issues(value)]==['small']
    assert value==original and value['entries'][0]['status']=='outline_ok'


def test_large_regular_field_does_not_create_one_thousand_mandatory_review_rows():
    value=region(*(entry(f'M-{i}',box(20+(i%40)*48,20+(i//40)*70,40,55)) for i in range(1000)))
    issues=hints.region_issues('test',value)
    assert len(issues)==1 and issues[0].kind=='region' and issues[0].state=='open'
    assert all(e['status']=='pending' for e in value['entries'])
    assert hints.PROFILE['thresholds_validated'] is hints.PROFILE['reference_labels_used'] is False


def test_manual_zero_score_is_not_interpreted_as_a_bad_model_prediction():
    value=region(entry('manual',box(40,40),score=0))
    value['entries'][0]['origin']='manual'
    issue=module_issues(value)[0]
    assert issue.reasons==('Manuell geänderter Umriss noch offen',)


def test_edge_location_and_low_model_score_are_hints_not_automatic_rejections():
    value=region(entry('edge',box(1,40)),entry('low',box(400,40),score=.1))
    assert len(module_issues(value))==2
    assert all(e['status']=='pending' for e in value['entries'])


def test_rejected_deleted_and_already_matching_drafts_are_not_reintroduced_for_score_alone():
    value=region(entry('rejected',box(40,40),score=0,status='rejected'),
        entry('accepted',box(200,40),score=0,status='outline_ok'),entry('deleted',box(400,40),score=0))
    value['entries'][2]['deleted']=True
    assert module_issues(value)==[]


def test_no_candidates_remains_an_unknown_area_without_inventing_module_ids():
    value=region();issue=hints.region_issues('empty',value)[0]
    assert issue.kind=='region' and issue.target=='' and issue.state=='open'
    assert 'Keine aktiven Vorschläge' in issue.reasons[0]
    updated=hints.add_area(value,box(20,20))
    assert value['entries']==updated['entries']==[] and 'review_areas' not in value
    assert [i.kind for i in hints.region_issues('empty',updated)]==['area','region']


@pytest.mark.parametrize('polygon',[(),((1,1),(2,2),(3,3)),box(-2,2),
    ((1,1),(80,1),(20,20),(1,80)),((1,1),(80,1),(80,float('nan')),(1,80))])
def test_invalid_unknown_area_does_not_change_original_region(polygon):
    value=region();original=deepcopy(value)
    with pytest.raises(ValueError):hints.add_area(value,polygon)
    assert value==original


@pytest.mark.parametrize('target_kind',['area','region'])
def test_geometry_changes_reopen_closed_area_reviews_but_preserve_old_decision_and_note(target_kind):
    value=hints.add_area(region(entry('one',box(40,40))),box(400,400))
    issue=next(i for i in hints.region_issues('test',value) if i.kind==target_kind)
    updated=hints.review_issue(value,issue,'done','Synthetic local decision')
    closed=next(i for i in hints.region_issues('test',updated) if i.kind==target_kind)
    assert closed.state=='done'
    updated['entries'][0]['note']='Note change alone is not new geometry'
    assert next(i for i in hints.region_issues('test',updated) if i.kind==target_kind).state=='done'
    updated['entries'][0]['proposal']['rgb_polygon_px']=box(41,40)
    reopened=next(i for i in hints.region_issues('test',updated) if i.kind==target_kind)
    assert reopened.state=='open' and reopened.note=='Synthetic local decision'
    assert 'Modulstand geändert: erneut prüfen' in reopened.reasons
    stored=updated['region_review'] if target_kind=='region' else updated['review_areas'][0]
    assert stored['status']=='done'


def test_decision_form_can_return_to_a_staged_area_without_losing_note_or_state():
    value=hints.add_area(region(),box(400,400))
    issue=hints.region_issues('test',value)[0]
    updated=hints.review_issue(value,issue,'unresolved','Still occluded')
    assert hints.issue_decision(updated,issue)==('unresolved','Still occluded')


@pytest.mark.parametrize('field,value',[('status','approved'),('note','x'*1001),
    ('signature','invalid'),('signature',None),('coverage_verified',True)])
def test_invalid_area_review_metadata_is_not_accepted(field,value):
    source=hints.add_area(region(),box(400,400));source['review_areas'][0].update(status='done',signature='a'*64)
    source['review_areas'][0][field]=value
    with pytest.raises(ValueError):hints.validate_extras(source,source)


def test_duplicate_area_ids_and_area_budget_fail_before_persistence():
    value=hints.add_area(region(),box(400,400))
    value['review_areas'].append(deepcopy(value['review_areas'][0]))
    with pytest.raises(ValueError):hints.validate_extras(value,value)
    value['review_areas']=[value['review_areas'][0]]*500
    with pytest.raises(ValueError):hints.add_area(value,box(200,200))


def test_outline_decision_does_not_approve_other_pending_modules_or_area_coverage():
    value=region(entry('low',box(40,40),score=.1),entry('other',box(400,40),score=.1))
    issue=module_issues(value)[0]
    updated=hints.review_issue(value,issue,'outline_ok','Checked manually')
    assert updated['entries'][0]['status']=='outline_ok' and updated['entries'][1]['status']=='pending'
    assert all(e['proposal']['module_analysis_verified'] is False for e in updated['entries'])
    assert hints.region_issues('test',updated)[-1].state=='open'
