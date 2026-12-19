#!/usr/bin/env python3
"""Print the same report as the quarters view, without charts."""
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import astronightplanner


def main(argv=()):
    return astronightplanner.main(['--quarters', '--report-only', *argv])


if __name__ == '__main__':
    main(sys.argv[1:])
