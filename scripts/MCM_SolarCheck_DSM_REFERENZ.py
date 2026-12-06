"""Explicit local RGB/reference/DSM worker; no installation or reconstruction."""
from pathlib import Path
import json
import argparse
import os
import sys

os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
os.environ.setdefault('OMP_NUM_THREADS', '2')

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True)
    parser.add_argument('--dsm', required=True)
    parser.add_argument('--region', required=True)
    parser.add_argument('--reference', required=True)
    parser.add_argument('--height-unit', choices=('m',), required=True)
    parser.add_argument('--run-token', required=True)
    parser.add_argument('--whole-rgb', action='store_true')
    refinement = parser.add_mutually_exclusive_group()
    refinement.add_argument('--refine-report')
    refinement.add_argument('--fine-report')
    parser.add_argument('--extra-reference', action='append', nargs=2, default=[], metavar=('REGION','MODUL'))
    args = parser.parse_args(argv)
    from mcm_solarcheck.services.dsm_reference_failure import SearchFailure, failure_record
    stage = 'DEPENDENCIES'
    try:
        import cv2
        cv2.setNumThreads(2)
        from mcm_solarcheck.services.dsm_reference_comparison import compare_saved_region
        stage = 'SEARCH'
        if args.fine_report:
            from mcm_solarcheck.services.dsm_frame_fine_alignment import fine_saved_report
            fine_saved_report(args.source,args.fine_report,run_token=args.run_token,
                progress=lambda done,total: print(f'DSM_PROGRESS {done} {total}',flush=True))
            return 0
        if args.refine_report:
            from mcm_solarcheck.services.dsm_reference_frame_alignment import align_saved_report
            align_saved_report(args.source,args.refine_report,run_token=args.run_token,
                progress=lambda done,total: print(f'DSM_PROGRESS {done} {total}',flush=True))
            return 0
        compare_saved_region(args.source, args.dsm, args.region, args.reference,
            height_unit=args.height_unit, run_token=args.run_token, whole_rgb=args.whole_rgb,
            extra_references=args.extra_reference,
            progress=lambda done,total: print(f'DSM_PROGRESS {done} {total}',flush=True))
        return 0
    except Exception as error:
        code = (error.code if isinstance(error, SearchFailure) else
                'DEPENDENCIES' if stage == 'DEPENDENCIES' else
                'LOCAL_IO' if isinstance(error, OSError) else
                'SOURCE_OR_REVIEW' if isinstance(error, ValueError) else 'SEARCH_RUNTIME')
        print(json.dumps(failure_record(code)))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
