#!/usr/bin/env python3
"""Simulate a 01:30 local session without changing the device clock."""
from pathlib import Path
import sys


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    import astronightplanner
    return astronightplanner.main(['--simulate-time', '01:30', '--report-only'])


if __name__ == '__main__':
    main()
