#!/usr/bin/env python3
"""Check and preview the current highlighting for scheduled targets."""
from pathlib import Path
import sys


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    import astronightplanner
    print('Faint bars show clear intervals. Solid bars show scheduled exposures.')
    return astronightplanner.main(['--quarters', '--location', 'milano',
                                   '--scope', 'vespera_passenger', '--date', '2026-12-17'])


def test_quarter_chart_highlights_scheduled_intervals(tmp_path, monkeypatch):
    from config import session
    from matplotlib import pyplot as plt
    from models import SchedulingStrategy

    monkeypatch.setattr(session, 'STORE', tmp_path / 'observatory.json')
    monkeypatch.setattr(plt, 'show', lambda: None)
    plan = main()
    chart = plt.gcf()._night_chart
    assert len(chart.skies) == 4
    first = plan.schedules[SchedulingStrategy.BEST_IMAGING_WINDOW][0]
    assert chart.rows[0][0] == first[2].name
    first_bars = [p for p in chart.bars.patches if abs(p.get_y() + p.get_height()/2) < 1e-6]
    assert any(p.get_alpha() < 1 for p in first_bars)
    duration = (first[1] - first[0]).total_seconds() / 3600
    assert any(p.get_alpha() == 1 and abs(p.get_width() - duration) < 1e-6 for p in first_bars)


if __name__ == '__main__':
    main()
