#!/usr/bin/env python3
"""Run the desktop suite, forwarding pytest options and its exit status."""
from pathlib import Path
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parents[1]
    return subprocess.call([sys.executable, '-m', 'pytest', *sys.argv[1:]], cwd=root)


if __name__ == '__main__':
    sys.exit(main())
