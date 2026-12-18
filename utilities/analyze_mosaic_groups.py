#!/usr/bin/env python3
"""Command-line report for the planner's configured mosaic field."""

import math
import os
import sys

if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analysis.mosaic_analysis import (
    analyze_object_groups, calculate_angular_separation, can_objects_fit_in_mosaic,
    objects_visible_simultaneously,
)
from astronomy import calculate_visibility_duration, filter_visible_objects, get_local_timezone
from catalogs import get_objects_from_catalog
from config import settings
from models.mosaic_groups import mosaic_bounds
from utilities.time_sim import get_current_datetime


def can_fit_in_mosaic(objects_list):
    """Preserve the utility's public interface for existing scripts."""
    return can_objects_fit_in_mosaic(objects_list)


def print_group_analysis(groups):
    """Print the analysis results."""
    if not groups:
        print("No suitable object groups found for mosaic photography.")
        return
    
    print(f"Found {len(groups)} suitable mosaic groups:")
    print()
    
    for i, (group, overlap_periods) in enumerate(groups, 1):
        print(f"MOSAIC GROUP {i}")
        print("-" * 30)
        
        _, _, ra_span, dec_span = mosaic_bounds(group)
        print(f"Spatial extent: {ra_span:.1f}° × {dec_span:.1f}°")
        print(f"Objects ({len(group)}):")
        
        for obj in group:
            ra_hours = math.degrees(obj.ra) / 15
            dec_deg = math.degrees(obj.dec)
            print(f"  • {obj.name}")
            print(f"    RA: {ra_hours:.2f}h, Dec: {dec_deg:.1f}°")
            if obj.magnitude is not None:
                print(f"    Magnitude: {obj.magnitude}")
            if obj.fov:
                print(f"    FOV: {obj.fov}")
        
        print("\nSimultaneous visibility periods:")
        total_time = calculate_visibility_duration(overlap_periods)
        for period_start, period_end in overlap_periods:
            duration = calculate_visibility_duration([(period_start, period_end)])
            print(f"  {period_start:%H:%M %Z} - {period_end:%H:%M %Z} ({duration:.1f}h)")

        print(f"Total overlap time: {total_time:.1f} hours")
        
        # Calculate separations between objects
        print("\nObject separations:")
        for j, obj1 in enumerate(group):
            for k, obj2 in enumerate(group):
                if j < k:
                    sep = calculate_angular_separation(obj1, obj2)
                    obj1_short = obj1.name.split('/')[0]
                    obj2_short = obj2.name.split('/')[0]
                    print(f"  {obj1_short} - {obj2_short}: {sep:.1f}°")
        
        print()


def main():
    """Report simultaneous windows for the current or upcoming night."""
    from astronomy.celestial import observing_night

    start_time, end_time = observing_night(get_current_datetime(get_local_timezone()))
    print(f"Mosaic field: {settings.MOSAIC_FOV_WIDTH:g}° × {settings.MOSAIC_FOV_HEIGHT:g}°")
    print(f"Night: {start_time:%Y-%m-%d %H:%M %Z} – {end_time:%Y-%m-%d %H:%M %Z}")
    objects = get_objects_from_catalog()
    visible, _ = filter_visible_objects(objects, start_time, end_time, exclude_insufficient=False)
    print_group_analysis(analyze_object_groups(visible, start_time, end_time))


if __name__ == "__main__":
    main()
