#!/usr/bin/env python3
"""Launch the same in-process demonstration from any working directory."""
from pathlib import Path
import sys


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from utilities.feature_demonstration import main as demonstrate
    return demonstrate()


if __name__ == '__main__':
    sys.exit(main())
