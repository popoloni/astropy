#!/usr/bin/env python3
"""Run this file in Pythonista or as the Juno project target."""
import importlib
from pathlib import Path
import sys


# iOS hosts can keep an interpreter alive across runs. A cached server from an
# older install may serve the new HTML but reject its JS and API requests.
_PACKAGES = {'analysis', 'astronomy', 'catalogs', 'config', 'mobile_app', 'models', 'utilities'}


def _detach_packages():
    return {name: sys.modules.pop(name) for name in tuple(sys.modules)
            if name.partition('.')[0] in _PACKAGES}


def run():
    root = str(Path(__file__).resolve().parents[1])
    previous = _detach_packages()
    sys.path.insert(0, root)
    try:
        # Reload even after an in-place update with the exact same folder name.
        importlib.invalidate_caches()
        from mobile_app import ios_app
        ios_app.run()
    finally:
        _detach_packages()
        sys.modules.update(previous)
        sys.path.remove(root)


if __name__ == '__main__':
    run()
