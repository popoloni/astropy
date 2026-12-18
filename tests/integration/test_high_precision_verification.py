#!/usr/bin/env python3
"""Exercise the selected precision path and require a complete CLI report."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import subprocess
import sys
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def test_precision_in_astropy():
    from astronomy import celestial
    from astronomy.precision.config import (
        get_precision_mode, load_precision_config, precision_context,
        should_use_high_precision, validate_precision_config)
    from config.settings import load_config

    config = load_config()
    assert validate_precision_config(load_precision_config())
    original_mode = get_precision_mode()
    assert celestial.PRECISION_AVAILABLE
    assert should_use_high_precision('auto') == config['precision']['use_high_precision']

    # Verify both branches regardless of the user's normal precision setting.
    # A change in the answer is not evidence that the new answer is better.
    instant = datetime(2025, 6, 1, 12, tzinfo=timezone.utc)
    samples = [instant + timedelta(minutes=i) for i in range(100)]
    results = {}
    celestial._solar_position.cache_clear()
    with patch.object(celestial, 'calculate_high_precision_sun_position',
                      wraps=celestial.calculate_high_precision_sun_position) as high_sun, \
            patch.object(celestial, 'log_precision_fallback') as fallback:
        for mode in ('standard', 'high'):
            with precision_context(mode):
                assert should_use_high_precision() == (mode == 'high')
                before = time.perf_counter()
                results[mode] = [celestial.calculate_sun_position(t) for t in samples]
                print(mode, 'seconds per 100 positions', time.perf_counter() - before)
                assert high_sun.call_count == (100 if mode == 'high' else 0)
                assert celestial.calculate_sun_position(instant, mode) == results[mode][0]
                assert all(-90 <= alt <= 90 and 0 <= az < 360 for alt, az in results[mode])
        fallback.assert_not_called()
    assert get_precision_mode() == original_mode
    for (alt, az), (other_alt, other_az) in zip(results['standard'], results['high']):
        assert abs(alt - other_alt) < 0.1
        assert abs((az - other_az + 180) % 360 - 180) < 0.1

    # Exercise the actual CLI in the configured default mode, including twilight.
    result = subprocess.run(
        [sys.executable, 'astronightplanner.py', '--report-only', '--date', '2025-06-15'],
        cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    twilight = config['visibility']['twilight_type'].title()
    for indicator in ('Date: 2025-06-15', 'Sunset:', 'Sunrise:', twilight + ' dusk:',
                      twilight + ' dawn:', 'Moon Phase:', 'Observable Objects:'):
        assert indicator in result.stdout, indicator


if __name__ == '__main__':
    test_precision_in_astropy()
