#!/usr/bin/env python3
"""Compatibility launcher for the shared, in-process feature demonstration."""
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from utilities.feature_demonstration import main

if __name__ == "__main__":
    main()
