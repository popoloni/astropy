"""Regression cases for multi-night mosaic targets and their joint windows."""

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from analysis import mosaic_analysis as mosaics
from analysis.scheduling import combine_objects_and_groups
from astronomy.visibility import find_visibility_window
from config import settings
from models import CelestialObject


def target(name, ra_deg, dec=0):
    return CelestialObject(name, ra_deg / 15, dec, magnitude=8)


def test_group_wrap_and_scope_change(monkeypatch):
    objects = [target("NGC 1", 359), target("NGC 2", 1), target("IC 3", 3)]
    assert mosaics.analyze_mosaic_compatibility(objects, 3, 2) == [
        objects[:2], objects[1:]]
    # The outer members span four degrees, not the two degrees around 0h.
    assert not mosaics.can_objects_fit_in_mosaic(objects, 3, 2)
    assert not mosaics.can_objects_fit_in_mosaic(objects + [target("Far", 180)], 5, 2)

    start = datetime(2026, 6, 10, 21, tzinfo=timezone.utc)
    end = start + timedelta(hours=4)
    monkeypatch.setattr(mosaics, "find_visibility_window", lambda *a, **k: [(start, end)])
    monkeypatch.setattr(settings, "MOSAIC_FOV_WIDTH", 1.5)
    assert not mosaics.create_mosaic_groups(objects, start, end)

    monkeypatch.setattr(settings, "MOSAIC_FOV_WIDTH", 5)
    monkeypatch.setattr(settings, "MOSAIC_FOV_HEIGHT", 2.45)
    group, = mosaics.create_mosaic_groups(objects, start, end)
    assert group.ra_degrees == pytest.approx(1.0)
    assert group.fov == "5°x2.45°"
    assert "NGC1" in group.name and "NGC2" in group.name


def test_disjoint_intervals_and_no_duplicates(monkeypatch):
    a, b, c, d = [target(name, ra) for name, ra in zip("ABCD", (0, 0.1, 0.5, 1))]
    start = datetime(2026, 9, 15, 20, tzinfo=timezone.utc)

    def hour(n):
        return start + timedelta(hours=n)

    windows = {
        a: [(start, hour(2)), (hour(4), hour(6))],
        b: [(hour(1), hour(5))],
        c: [(hour(1.5), hour(4.5))],
        d: [(hour(2), hour(4))],
    }
    calls = []

    def find(obj, begin, end, use_margins):
        assert (begin, end, use_margins) == (start, hour(6), False)
        calls.append(obj)
        return windows[obj]

    monkeypatch.setattr(mosaics, "find_visibility_window", find)
    group, = mosaics.create_mosaic_groups([a, b, c, d, b], start, hour(6), use_margins=False)
    assert len(calls) == 4
    assert group.objects == [a, b, c]
    assert group.visibility_periods == [(hour(1.5), hour(2)), (hour(4), hour(4.5))]
    assert group.visibility_hours == 1
    assert find_visibility_window(group, hour(1.75), hour(4.25)) == [
        (hour(1.75), hour(2)), (hour(4), hour(4.25))]
    assert combine_objects_and_groups([a, b, c, d], [group], no_duplicates=True) == [group, d]
    assert mosaics.objects_visible_simultaneously([a, d, b], start, hour(6), False) is None


@pytest.mark.parametrize("month, day", [(3, 29), (10, 25)])
def test_dst_joint_duration_is_elapsed_time(monkeypatch, month, day):
    zone = ZoneInfo("Europe/Rome")
    t = datetime(2026, month, day, 0, 15, tzinfo=timezone.utc)
    start, end = [dt.astimezone(zone) for dt in (t, t + timedelta(hours=1))]
    a, b = target("A", 0), target("B", 0.25)
    monkeypatch.setattr(mosaics, "find_visibility_window", lambda *a, **k: [(start, end)])
    group, = mosaics.create_mosaic_groups([a, b], start, end)
    assert group.visibility_hours == 1
    assert group.overlap_periods[0][0].utcoffset() != group.overlap_periods[0][1].utcoffset()


def test_no_short_overlap_replaces_standalones(monkeypatch):
    objects = [target("NGC 6960/6992", 312), target("NGC6960", 311)]
    start = datetime(2026, 6, 10, 21, tzinfo=timezone.utc)
    end = start + timedelta(hours=4)
    windows = {
        objects[0]: [(start, start + timedelta(hours=2))],
        objects[1]: [(start + timedelta(hours=1.5), end)],
    }
    monkeypatch.setattr(mosaics, "find_visibility_window", lambda obj, *a, **k: windows[obj])
    groups = mosaics.create_mosaic_groups(objects, start, end)
    assert combine_objects_and_groups(objects, groups, no_duplicates=True) == objects

    windows[objects[1]] = [(start, end)]
    group, = mosaics.create_mosaic_groups(objects, start, end)
    assert group.name == "Mosaic: NGC6960/6992, NGC6960"


def test_mosaic_fit_accounts_for_footprints_and_missing_magnitude():
    left = CelestialObject("West", 359 / 15, 0, fov="120'x30'")
    right = CelestialObject("East", 1 / 15, 0, fov="1°x0.5°")
    assert not mosaics.can_objects_fit_in_mosaic([left, right], 3, 1)
    assert mosaics.can_objects_fit_in_mosaic([left, right], 4, 1)
    group = mosaics.MosaicGroup([left, right], [])
    assert group.ra_degrees == pytest.approx(359.75)
    assert group.magnitude is None
