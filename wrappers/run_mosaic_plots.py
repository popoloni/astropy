#!/usr/bin/env python3
"""Pythonista shortcut for the same multi-night planner as the iOS app."""
import os
import sys

if not __package__:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from astromultinightplanner import main

if __name__ == "__main__":
    main()
