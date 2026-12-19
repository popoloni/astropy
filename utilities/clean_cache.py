#!/usr/bin/env python3
"""Remove generated Python and test caches from this checkout only."""
import argparse
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
CACHES = {'__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache'}
SKIP = {'.git', '.venv', 'venv', 'env', 'node_modules', '.tox', '.nox'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true', help='List what would be removed.')
    args = parser.parse_args(argv)
    errors = 0

    def warn(exc):
        nonlocal errors
        print(exc, file=sys.stderr)
        errors += 1

    for folder, dirs, files in os.walk(ROOT, onerror=warn):
        base = Path(folder)
        if 'pyvenv.cfg' in files or (base != ROOT and '.git' in dirs + files):
            dirs.clear()
            continue
        targets = [base / name for name in dirs if name in CACHES]
        dirs[:] = [name for name in dirs if name not in SKIP | CACHES]
        targets.extend(base / name for name in files if name.endswith(('.pyc', '.pyo')))
        for item in targets:
            if item.is_symlink():
                continue
            print('Would remove' if args.dry_run else 'Removing', item.relative_to(ROOT))
            if not args.dry_run:
                try:
                    if item.is_dir():
                        shutil.rmtree(item)
                    else:
                        item.unlink()
                except OSError as exc:
                    warn(exc)
    return int(bool(errors))


if __name__ == '__main__':
    sys.exit(main())
