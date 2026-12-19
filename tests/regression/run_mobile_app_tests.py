#!/usr/bin/env python3
"""Compatibility entry point for the mobile regression tests."""
import sys

if __package__:
    from .run_all_regression_tests import main
else:
    from run_all_regression_tests import main


if __name__ == '__main__':
    sys.exit(main('mobile'))
