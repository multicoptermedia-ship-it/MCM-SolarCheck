"""Explicit public grid qualification; no downloads, models or training.

Use the original public archive, not a customer image folder. --show reopens
only the sealed numeric report. Existing reports and source archives stay intact.
"""
import argparse
import json
from pathlib import Path
import sys
import zipfile

sys.path[:0] = [str(Path(__file__).resolve().parent),
                 str(Path(__file__).resolve().parents[1]/'src')]
from MCM_SolarCheck_CVUT_PAKETPRUEFUNG import atomic_json, checked_member_name, local, package_lock
from mcm_solarcheck.services import cvut_grid_reference as grid

CATALOG = Path(__file__).resolve().parents[1]/'config/cvut_rgb_grid_observed_members.json'


def _signature(path):
    value = path.stat()
    return value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns, value.st_ctime_ns


def show(path):
    path = Path(path).expanduser().resolve(strict=True)
    if path.stat().st_size > 4_000_000:
        raise ValueError('Bounded reference report required')
    return grid.verify_report(json.loads(path.read_text(encoding='utf-8')))


def qualify(archive_path, output, *, should_cancel=lambda: False):
    archive_path, output = local(Path(archive_path).absolute()), local(Path(output).absolute())
    if archive_path == output or not archive_path.is_file() or output.suffix != '.json':
        raise ValueError('Separate source archive and JSON output required')
    catalog = json.loads(CATALOG.read_text(encoding='utf-8'))
    signature = _signature(archive_path)
    if signature[2] != catalog['archive_bytes'] or not zipfile.is_zipfile(archive_path):
        raise ValueError('Known original public CVUT archive required')
    output.parent.mkdir(parents=True, exist_ok=True)
    with package_lock(output.parent, 'cvut-grid-reference.lock'):
        if output.exists():
            raise FileExistsError('Report exists; use --show or a new filename')
        with zipfile.ZipFile(archive_path) as archive:
            members, seen = {}, set()
            if not 0 < len(archive.infolist()) <= 2000:
                raise ValueError('Bounded original ZIP directory required')
            for info in archive.infolist():
                name = checked_member_name(info, seen)
                members[name] = info
            def read_member(name, size):
                if should_cancel():
                    raise KeyboardInterrupt
                item = members.get(name)
                if (item is None or item.file_size != size
                        or item.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)):
                    raise ValueError('Pinned public ZIP member differs')
                with archive.open(item) as stream:
                    return stream.read(size+1)
            report = grid.qualify_catalog(catalog, read_member, should_cancel=should_cancel)
        grid.verify_report(report)
        if should_cancel():
            raise KeyboardInterrupt
        if _signature(archive_path) != signature:
            raise ValueError('Public archive changed during qualification')
        if output.exists():
            raise FileExistsError('Existing report is preserved')
        atomic_json(output, report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--archive', type=Path)
    modes.add_argument('--show', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(argv)
    if bool(args.archive) != bool(args.output):
        parser.error('--archive requires --output; --show is read-only')
    try:
        result = show(args.show) if args.show else qualify(args.archive, args.output)
        print(json.dumps({k: v for k, v in result.items() if k != 'rows'}, indent=2, ensure_ascii=False))
        return 0
    except KeyboardInterrupt:
        print('Referenzprüfung abgebrochen; kein fertiger Teilbericht veröffentlicht.')
        return 130
    except Exception as error:
        print(json.dumps(dict(check=grid.CHECK, status='not_completed',
            exception_type=type(error).__name__, training_started=False,
            customer_images_read=False, model_updated=False), indent=2))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
