#!/usr/bin/env python3
"""Plot the schedule that favours more targets."""
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import astronightplanner


def main(argv=()):
    return astronightplanner.main(['--schedule', 'max_objects', *argv])


if __name__ == '__main__':
    main(sys.argv[1:])
