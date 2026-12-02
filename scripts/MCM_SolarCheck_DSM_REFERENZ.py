"""Explicit local RGB/reference/DSM worker; no installation or reconstruction."""
from pathlib import Path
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
    args = parser.parse_args(argv)
    try:
        import cv2
        cv2.setNumThreads(2)
        from mcm_solarcheck.services.dsm_reference_comparison import compare_saved_region
        compare_saved_region(args.source, args.dsm, args.region, args.reference,
            height_unit=args.height_unit, run_token=args.run_token)
        return 0
    except Exception:
        # Paths, references and source metadata stay in the local report only.
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
