#!/usr/bin/env python3
"""Exercise the legacy planner exports on a reproducible winter observing night."""

from datetime import date
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from astronightplanner import (
    get_combined_catalog, find_astronomical_twilight, filter_visible_objects,
    create_mosaic_groups, combine_objects_and_groups, SchedulingStrategy,
    generate_observation_schedule, MosaicGroup,
)
from mobile_app.ios_app import _selection


def test_mosaic_integration():
    """Preserve real catalog, grouping, deduplication and scheduling coverage."""
    with _selection({'location': 'cavriglia', 'scope': 'dwarf_mini',
                     'twilight': 'civil', 'threshold': '1'}):
        start, end = find_astronomical_twilight(date(2026, 12, 17))
        assert start < end
        catalog = get_combined_catalog()
        visible, insufficient = filter_visible_objects(
            catalog, start, end, exclude_insufficient=True, use_margins=True)
        assert visible and set(visible).isdisjoint(insufficient)
        groups = create_mosaic_groups(visible, start, end)
        assert groups
        members = set()
        for group in groups:
            assert isinstance(group, MosaicGroup) and group.is_mosaic_group
            assert group.name and group.fov
            assert math.isfinite(group.ra) and math.isfinite(group.dec)
            assert group.magnitude is None or math.isfinite(group.magnitude)
            assert 2 <= len(group.objects) <= 4
            assert members.isdisjoint(group.objects)
            members.update(group.objects)
            assert group.calculate_total_overlap_duration() > 0
            for a, b in group.visibility_periods:
                assert start <= a < b <= end
                for member in group.objects:
                    assert any(x <= a and b <= y for x, y in member.visibility_periods)

        strategy = SchedulingStrategy.MOSAIC_GROUPS
        combined = combine_objects_and_groups(visible, groups, strategy)
        expected = set(groups) | (set(visible) - members)
        assert set(combined) == expected
        assert len(combined) == len(expected)
        schedule = generate_observation_schedule(combined, start, end, strategy=strategy)
        assert any(obj in groups for _, _, obj in schedule)
        cursor = start
        for a, b, obj in schedule:
            assert obj in expected
            assert cursor <= a < b <= end
            assert any(x <= a and b <= y for x, y in obj.visibility_periods)
            cursor = b


if __name__ == '__main__':
    test_mosaic_integration()
    print('Mosaic integration passed')
