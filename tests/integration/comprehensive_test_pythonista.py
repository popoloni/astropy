#!/usr/bin/env python3
"""Run the same planner checks inside Pythonista or Juno, without subprocesses."""
from pathlib import Path
import sys


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tests.integration.comprehensive_test import main as run
    return run(in_process=True)


if __name__ == '__main__':
    sys.exit(main())
