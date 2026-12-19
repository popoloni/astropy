#!/usr/bin/env python3
"""Exercise both night planners without installing any testing packages."""
import sys
from pathlib import Path


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from tests.integration.comprehensive_test import main as run
    # iOS hosts cannot start subprocesses. No shell probes are needed.
    return run(in_process=sys.platform in ('ios', 'darwin') or not sys.executable)


if __name__ == '__main__':
    sys.exit(main())
