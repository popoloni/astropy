"""Rendering a night must preserve real intervals, including both autumn hours."""

import unittest
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import patch

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from astronomy.time_utils import UTC, utc_to_local
from plots.mosaic.desktop import plot_mosaic_fov_at_optimal_time, plot_mosaic_group_trajectory
from plots.trajectory.desktop import plot_object_trajectory
from plots.utils.common import azimuth_to_display_x, get_abbreviated_name
from plots.visibility.desktop import plot_visibility_chart
from plots.visibility.mobile import MobileVisibilityPlotter


class Target:
    name = 'NGC 6960/6992'
    magnitude = 7


@patch('config.settings.TIMEZONE', 'Europe/Rome')
class NightChartTests(unittest.TestCase):
    def tearDown(self):
        plt.close('all')

    def test_spring_excludes_nonexistent_hour(self):
        start = datetime(2026, 3, 28, 23, tzinfo=UTC)
        end = start + timedelta(hours=4)
        _, ax = plot_visibility_chart([], utc_to_local(start), utc_to_local(end))
        labels = [tick.get_text().split()[0] for tick in ax.get_xticklabels()]
        self.assertEqual(labels, ['00:00', '01:00', '03:00', '04:00', '05:00'])
        self.assertAlmostEqual((ax.get_xlim()[1] - ax.get_xlim()[0]) * 24, 4)

    def test_fall_distinguishes_both_hours_and_clips_schedules_to_windows(self):
        start = datetime(2026, 10, 24, 23, tzinfo=UTC)
        end = start + timedelta(hours=4)
        first = datetime(2026, 10, 25, 0, 15, tzinfo=UTC)
        second = first + timedelta(hours=1)
        periods = [(utc_to_local(first), utc_to_local(second)),
                   (utc_to_local(second + timedelta(minutes=30)), utc_to_local(end))]
        target = Target()
        with patch('plots.visibility.desktop.find_visibility_window', return_value=periods) as lookup:
            _, ax = plot_visibility_chart([target], utc_to_local(start), utc_to_local(end),
                                          [(start, end, target)])
        lookup.assert_called_once()
        ticks = [tick.get_text().split() for tick in ax.get_xticklabels()]
        self.assertIn(['02:00', 'CEST'], ticks)
        self.assertIn(['02:00', 'CET'], ticks)
        labels = {text.get_text() for text in ax.texts}
        self.assertTrue({'02:15 CEST', '02:15 CET'} <= labels)
        scheduled = [p for p in ax.patches if p.get_hatch()]
        self.assertEqual(len(scheduled), 2)
        self.assertAlmostEqual(scheduled[0].get_width() * 24, 1)
        self.assertAlmostEqual(scheduled[1].get_width() * 24, 1.25)

    def test_mobile_chart_does_not_invent_full_night_visibility(self):
        start = datetime(2026, 6, 21, 20, tzinfo=UTC)
        end = start + timedelta(hours=4)
        windows = [(start, start + timedelta(minutes=45)), (end - timedelta(minutes=30), end)]
        plotter = MobileVisibilityPlotter()
        with patch('plots.visibility.mobile.find_visibility_window', return_value=windows):
            for draw in (plotter.create_simple_visibility_chart, plotter.create_visibility_chart):
                ax = draw([Target()], start, end).axes[0]
                self.assertEqual(len(ax.patches), 2)
                self.assertAlmostEqual(sum(p.get_width() for p in ax.patches) * 1440, 75)
                self.assertEqual(ax.get_xticklabels()[0].get_text(), '22:00')

    def test_trajectory_does_not_bridge_visibility_gaps_or_mutate_moon_data(self):
        start = datetime(2026, 10, 25, 0, tzinfo=UTC)
        end = start + timedelta(hours=2)
        target = Target()
        target.visibility_periods = [(start, start + timedelta(minutes=10)),
                                     (start + timedelta(hours=1), end)]
        target.moon_influence_periods = list(target.visibility_periods)
        _, ax = plt.subplots()
        with patch('plots.trajectory.desktop.find_visibility_window', return_value=target.visibility_periods), \
             patch('plots.trajectory.desktop.calculate_altaz', return_value=(45, 355)):
            plot_object_trajectory(ax, target, start, end, 'red')
        self.assertEqual(target.moon_influence_periods, target.visibility_periods)
        paths = [line for line in ax.lines if line.get_zorder() == 1]
        self.assertEqual([len(path.get_xdata()) for path in paths], [10, 60])
        labels = {text.get_text() for text in ax.texts}
        self.assertTrue({'02h CEST', '02h CET'} <= labels)

    def test_mosaic_uses_only_shared_windows_and_projects_fov_once(self):
        start = datetime(2026, 12, 17, 18, tzinfo=UTC)
        end = start + timedelta(hours=2)
        windows = [(start, start + timedelta(minutes=10)), (end - timedelta(minutes=5), end)]
        group = SimpleNamespace(objects=[Target(), Target()], overlap_periods=windows)
        _, ax = plt.subplots()
        with patch('plots.mosaic.desktop.calculate_altaz', return_value=(45, 355)), \
             patch('plots.mosaic.desktop.calculate_sun_position', return_value=(-20, 0)), \
             patch('plots.mosaic.desktop.is_visible', return_value=True), \
             patch.multiple('plots.mosaic.desktop', MIN_AZ=315, MAX_AZ=90):
            plot_mosaic_group_trajectory(ax, group, start, end, 'red', 1)
            plot_mosaic_fov_at_optimal_time(ax, group, windows, 'red')
        self.assertEqual([len(line.get_xdata()) for line in ax.lines if len(line.get_xdata()) > 1],
                         [10, 5, 10, 5])
        self.assertAlmostEqual(ax.patches[0].center[0], 40)
        self.assertEqual(azimuth_to_display_x(312, 315, 90), -3)
        self.assertNotEqual(get_abbreviated_name(Target.name), get_abbreviated_name('NGC 6960'))


if __name__ == '__main__':
    unittest.main()
