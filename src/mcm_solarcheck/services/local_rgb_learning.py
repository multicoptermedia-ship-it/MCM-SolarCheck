"""Bounded local YOLO HEAD technique trial, never an independent quality test.

Uses the existing audited reference architecture/loss. No automatic model/data
fetch, product model switch, DSM input or customer-image upload.
"""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import time

import numpy as np

from . import local_rgb_learning_data as data
from .pv_synthetic_training import _local
from ..vision import cvut_yolo_research as reference

CHECK = 'solarcheck-local-rgb-head-technique-trial-1'
PARAMETERS = dict(seed=6400, updates=16, learning_rate=.0001, optimizer='SGD',
    momentum=0, first_trainable_block=22, input_size=256, checkpoint_every=4,
    augmentation='exact_quarter_turn_and_mirror', evaluation='training_contexts_only',
    confidence=.25, nms_iou=.7)


def state_hash(model):
    from hashlib import sha256
    h = sha256()
    for key, tensor in model.state_dict().items():
        h.update(key.encode()); h.update(tensor.detach().contiguous().numpy().tobytes())
    return h.hexdigest()


def atomic_state(torch, path, value):
    path = _local(path); temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, suffix='.next', delete=False) as stream:
            temporary = Path(stream.name)
            torch.save(value, stream)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def batch(torch, rgb, target, step):
    image, labels = np.rot90(rgb, step % 4), np.rot90(target, step % 4)
    if step//4 % 2:
        image, labels = image[:, ::-1], labels[:, ::-1]
    identities = np.unique(labels[labels > 0])
    dense = np.zeros_like(labels); boxes = []
    for ordinal, identity in enumerate(identities, 1):
        y, x = np.nonzero(labels == identity)
        dense[labels == identity] = ordinal
        boxes.append([(x.min()+x.max()+1)/512, (y.min()+y.max()+1)/512,
            (x.max()+1-x.min())/256, (y.max()+1-y.min())/256])
    # Conservative cells match the reference loss/assigner. Do not silently
    # teach an object as background when all its supported anchors disappear.
    from .pvis_yolo_training_targets import supported_instances
    if set(map(int, identities)) != set(supported_instances(labels)):
        raise ValueError('OBJECT_HAS_NO_KNOWN_ANCHOR')
    return dict(img=torch.from_numpy(image.transpose(2, 0, 1).copy()).float().div(255).unsqueeze(0),
        batch_idx=torch.zeros(len(identities)), cls=torch.zeros((len(identities), 1)),
        bboxes=torch.tensor(boxes, dtype=torch.float32),
        masks=torch.from_numpy(dense.copy()).unsqueeze(0).float(),
        valid_pixels=torch.from_numpy((labels >= 0).copy()).unsqueeze(0))


def score(reference_mask, masks, threshold):
    """Maximum-cardinality one-to-one matching on known pixels, also at IoU75."""
    from ..vision.cvut_yolo_validation import score_masks
    if threshold == .5:
        return score_masks(reference_mask, masks)
    if threshold != .75:
        raise ValueError('FIXED_SCORE_THRESHOLD_REQUIRED')
    valid = reference_mask >= 0
    ids = np.unique(reference_mask[reference_mask > 0])
    predictions = masks[masks[:, valid].any(axis=1)]
    areas = predictions[:, valid].sum(axis=1)
    adjacency = {}
    for identity in ids:
        intersection = predictions[:, reference_mask == identity].sum(axis=1)
        iou = intersection/np.maximum(1, (reference_mask == identity).sum()+areas-intersection)
        adjacency[int(identity)] = list(np.flatnonzero(iou >= threshold))
    owners = {}
    def match(identity, seen):
        for index in adjacency[identity]:
            if index in seen:
                continue
            seen.add(index)
            if index not in owners or match(owners[index], seen):
                owners[index] = identity
                return True
        return False
    for identity in ids:
        match(int(identity), set())
    return dict(reference_instances=len(ids), scored_prediction_instances=len(predictions),
        matched_instances=len(owners), additional_predictions=len(predictions)-len(owners),
        missed_references=len(ids)-len(owners))


def evaluate(torch, model, images, targets, *, should_cancel=lambda: False):
    from ..vision.cvut_yolo_validation import infer
    from ..vision.cvut_yolo_outlines import projective_outlines
    model.eval(); rows = []; masks_out = []
    with torch.inference_mode():
        for image, target in zip(images, targets):
            if should_cancel():
                raise InterruptedError('CANCELLED')
            boxes, masks, confidence = infer(torch, model, image)
            masks, _, diagnostic = projective_outlines(boxes, masks, confidence)
            rows.append(dict(iou050=score(target, masks, .5), iou075=score(target, masks, .75),
                outline_diagnostics=diagnostic))
            masks_out.append(masks)
    return rows, masks_out


def summarize(rows):
    keys = ('reference_instances', 'scored_prediction_instances', 'matched_instances',
        'additional_predictions', 'missed_references')
    return {name: {key: sum(r[name][key] for r in rows) for key in keys}
            for name in ('iou050', 'iou075')}


def read_report(job):
    job = _local(job)
    path = _local(job/'report.LOCAL.json')
    if path.stat().st_size > 1_000_000:
        raise ValueError('REPORT_TOO_LARGE')
    report = json.loads(path.read_text(encoding='utf-8'))
    body = dict(report); digest = body.pop('report_sha256', None)
    if (digest != data.fingerprint(body) or report.get('check') != CHECK
            or report.get('evaluation_kind') != 'resubstitution_on_training_contexts'
            or report.get('independent_test') is not False or report.get('model_updated') is not False
            or report.get('production_approved') is not False
            or data.file_hash(job/'CANDIDATE_LOCAL_NOT_APPROVED.pt') != report['weights_sha256']
            or data.file_hash(job/'comparison.LOCAL.png') != report['preview_sha256']):
        raise ValueError('LOCAL_REPORT_CHANGED')
    return report


def shareable(report):
    # Never include paths, raw exceptions, coordinates, plant/group/label IDs.
    return {key: report[key] for key in ('check', 'status', 'updates', 'contexts',
        'source_module_outlines', 'baseline', 'after', 'evaluation_kind', 'independent_test',
        'experimental_weights_changed', 'frozen_parameters_unchanged', 'training_started',
        'model_updated', 'production_approved', 'accuracy_verified', 'coverage_verified',
        'georeferencing_verified', 'temperature_verified', 'automatically_accepted',
        'physical_module_ids_confirmed', 'pair_registered', 'images_uploaded')}


def _preview(path, images, targets, before, after):
    from PIL import Image, ImageDraw
    canvas = Image.new('RGB', (1024, 280*len(images)), 'white')
    draw = ImageDraw.Draw(canvas)
    for row, (image, target, b, a) in enumerate(zip(images, targets, before, after)):
        for col, (title, masks) in enumerate((('RGB', None), ('Gepruefte Referenz', (target > 0)[None]),
                ('Vorher / Trainingsbild', b), ('Nachher / Trainingsbild', a))):
            pixels = image.copy()
            if masks is not None:
                foreground = masks.any(0)
                color = np.array((0, 255, 80) if col == 1 else (0, 220, 255))
                pixels[foreground] = (.55*pixels[foreground]+.45*color).astype(np.uint8)
            pixels[target < 0] = (.5*pixels[target < 0]+.5*np.array((255, 0, 255))).astype(np.uint8)
            canvas.paste(Image.fromarray(pixels), (col*256, row*280+24))
            draw.text((col*256+4, row*280+4), title, fill='black')
    canvas.save(path)


def run(input_folder, initial_weights, output, *, seconds=1200, should_cancel=lambda: False,
        progress=lambda value: None):
    import os
    os.environ['YOLO_AUTOINSTALL'] = 'false'
    import torch
    from ultralytics.cfg import get_cfg
    if type(seconds) not in (int, float) or not 1 <= seconds <= 1200:
        raise ValueError('BOUNDED_SESSION_REQUIRED')
    images, targets, manifest = data.read_package(input_folder)
    initial_weights, output = _local(initial_weights), _local(output)
    initial_bytes = initial_weights.read_bytes()
    state = reference.published_rgb_state(initial_bytes, torch)
    torch.set_num_threads(2); torch.use_deterministic_algorithms(True); torch.manual_seed(PARAMETERS['seed'])
    config = dict(input_id=manifest['input_id'], manifest_sha256=manifest['manifest_sha256'],
        initial_weights_sha256=data.file_hash(initial_weights), parameters=PARAMETERS,
        trainer_sha256=sha256(Path(__file__).read_bytes()).hexdigest(), runtime=dict(torch=str(torch.__version__),
        ultralytics=__import__('ultralytics').__version__))
    identity = data.fingerprint(config)
    job = _local(output/identity); job.mkdir(parents=True, exist_ok=True)
    if (job/'report.LOCAL.json').exists():
        return job, read_report(job)
    model = reference.reference_model(torch, state); model.args = get_cfg()
    reference.configure_public_training(torch, model, 22)
    trainable = [p for p in model.parameters() if p.requires_grad]
    frozen = {k: v.clone() for k, v in model.state_dict().items()
        if k not in {n for n, p in model.named_parameters() if p.requires_grad}}
    original_hash = state_hash(model)
    criterion = reference.known_pixel_loss(torch, model)
    optimizer = torch.optim.SGD(trainable, lr=PARAMETERS['learning_rate'], momentum=0)
    baseline, before = evaluate(torch, model, images, targets, should_cancel=should_cancel)
    progress_path = job/'progress.LOCAL.json'; completed = 0; losses = []
    def load_checkpoint():
        progress_record = json.loads(progress_path.read_text(encoding='utf-8'))
        number = progress_record['completed']
        if type(number) is not int or not 0 <= number <= PARAMETERS['updates']:
            raise ValueError('CHECKPOINT_PROGRESS_CHANGED')
        checkpoint_path = _local(job/f'checkpoint-{number:04d}.LOCAL.pt')
        if data.file_hash(checkpoint_path) != progress_record['sha256']:
            raise ValueError('CHECKPOINT_BYTES_CHANGED')
        return torch.load(checkpoint_path, map_location='cpu', weights_only=True)
    if progress_path.exists():
        saved = load_checkpoint()
        if saved['config'] != config or not 0 <= saved['completed'] <= PARAMETERS['updates']:
            raise ValueError('CHECKPOINT_LINEAGE_CHANGED')
        # Same reference validation as initial/candidate weights, including finites.
        restored_checkpoint = reference.reference_model(torch, saved['state'])
        model.load_state_dict(restored_checkpoint.state_dict(), strict=True)
        completed, losses = saved['completed'], saved['losses']
        torch.set_rng_state(saved['rng'])
    def save():
        checkpoint_path = job/f'checkpoint-{completed:04d}.LOCAL.pt'
        atomic_state(torch, checkpoint_path, dict(config=config, completed=completed,
            state=model.state_dict(), losses=losses, rng=torch.get_rng_state()))
        data.atomic_json(progress_path, dict(completed=completed, sha256=data.file_hash(checkpoint_path)))
    if not progress_path.exists():
        save()
    started = time.monotonic()
    while completed < PARAMETERS['updates']:
        if should_cancel() or time.monotonic()-started >= seconds:
            # Never serialize a half-executed optimizer update. Only this last
            # fully published checkpoint is the resumable state.
            saved = load_checkpoint()
            return job, dict(check=CHECK, status='checkpoint_available', updates=saved['completed'],
                training_started=saved['completed'] > 0, model_updated=False, production_approved=False)
        index = completed % len(images)
        reference.public_training_mode(torch, model)
        optimizer.zero_grad(set_to_none=True)
        current = batch(torch, images[index], targets[index], completed)
        predictions = model(current['img'])
        for value in (*predictions[0], predictions[1], predictions[2]):
            value.retain_grad()
        loss, _ = criterion(predictions, current)
        if not torch.isfinite(loss).item():
            raise ValueError('NONFINITE_TRAINING_LOSS')
        loss.backward()
        for feature, known in zip(predictions[0], criterion.known_grids):
            if torch.any(feature.grad.masked_select(~known.expand_as(feature)) != 0):
                raise ValueError('UNKNOWN_ANCHOR_GRADIENT')
        if (torch.any(predictions[1].grad.masked_select(~criterion.known_anchors[:, None].expand_as(predictions[1])) != 0)
                or torch.any(predictions[2].grad.masked_select(~criterion.known_proto[None, None].expand_as(predictions[2])) != 0)):
            raise ValueError('UNKNOWN_MASK_GRADIENT')
        torch.nn.utils.clip_grad_norm_(trainable, 10, error_if_nonfinite=True)
        optimizer.step(); completed += 1; losses.append(float(loss.detach()))
        if completed % PARAMETERS['checkpoint_every'] == 0:
            save(); progress(dict(completed_updates=completed, total_updates=PARAMETERS['updates']))
    if any(not torch.equal(value, model.state_dict()[key]) for key, value in frozen.items()):
        raise ValueError('FROZEN_STATE_CHANGED')
    after, predictions_after = evaluate(torch, model, images, targets, should_cancel=should_cancel)
    candidate = job/'CANDIDATE_LOCAL_NOT_APPROVED.pt'
    atomic_state(torch, candidate, model.state_dict())
    restored = reference.reference_model(torch, torch.load(candidate, map_location='cpu', weights_only=True))
    again, loaded_masks = evaluate(torch, restored, images, targets, should_cancel=should_cancel)
    if again != after or any(not np.array_equal(a, b) for a, b in zip(predictions_after, loaded_masks)):
        raise ValueError('RELOADED_PREDICTIONS_DIFFER')
    _preview(job/'comparison.LOCAL.png', images, targets, before, predictions_after)
    if data.read_package(input_folder)[2] != manifest or data.file_hash(initial_weights) != config['initial_weights_sha256']:
        raise ValueError('TRAINING_SOURCES_CHANGED')
    report = dict(check=CHECK, status='finished_technique_trial_not_production', config=config,
        updates=completed, contexts=len(images), source_module_outlines=manifest['module_outlines'],
        baseline=summarize(baseline), after=summarize(after), rows_before=baseline, rows_after=after,
        evaluation_kind='resubstitution_on_training_contexts', independent_test=False,
        experimental_weights_changed=state_hash(model) != original_hash, frozen_parameters_unchanged=True,
        weights_sha256=data.file_hash(candidate), preview_sha256=data.file_hash(job/'comparison.LOCAL.png'),
        training_started=True, model_updated=False, production_approved=False, accuracy_verified=False,
        coverage_verified=False, georeferencing_verified=False, temperature_verified=False,
        automatically_accepted=False, physical_module_ids_confirmed=False, pair_registered=False,
        images_uploaded=False, elapsed_training_seconds=round(time.monotonic()-started, 3))
    report['report_sha256'] = data.fingerprint(report)
    data.atomic_json(job/'report.LOCAL.json', report)
    return job, read_report(job)
