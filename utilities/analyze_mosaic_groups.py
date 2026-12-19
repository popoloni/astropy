#!/usr/bin/env python3
"""Command-line report for the planner's configured mosaic field."""

import argparse
from datetime import date
import math
import os
import sys

if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analysis.mosaic_analysis import (
    analyze_object_groups, calculate_angular_separation, can_objects_fit_in_mosaic,
    objects_visible_simultaneously,
)
from astronomy import calculate_visibility_duration
from config import settings
from models.mosaic_groups import mosaic_bounds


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


def main(argv=None):
    """Report simultaneous windows with the planner's field and balcony checks."""
    from analysis.night_plan import build_night_plan
    from astronomy.celestial import NoSolarEventError, TWILIGHT_ALTITUDES
    from config.session import DEFAULTS, SITES, SCOPES, selection

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date', type=date.fromisoformat, help='Local evening (YYYY-MM-DD)')
    parser.add_argument('--location', choices=SITES, default=DEFAULTS['location'])
    parser.add_argument('--scope', choices=SCOPES, default=DEFAULTS['scope'])
    parser.add_argument('--mount', choices=['altaz', 'eq'], default='altaz')
    parser.add_argument('--twilight', choices=TWILIGHT_ALTITUDES, default=DEFAULTS['twilight'])
    args = parser.parse_args(argv)
    try:
        with selection(vars(args), active=True):
            print(f"{settings.DEFAULT_LOCATION['name']} · {settings.SCOPE_NAME} · {args.mount}")
            if not settings.MOSAIC_ENABLED:
                print("Mosaics are unavailable for this setup.")
                if SCOPES[args.scope].get('mosaic_requires_eq'):
                    print("Use --mount eq for an equatorially mounted telescope.")
                return
            plan = build_night_plan(args.date, mosaic_only=True, use_margins=False)
            print(f"Mosaic field: {settings.MOSAIC_FOV_WIDTH:g}° × {settings.MOSAIC_FOV_HEIGHT:g}°")
            print(f"Night: {plan.start:%Y-%m-%d %H:%M %Z} – {plan.end:%Y-%m-%d %H:%M %Z}")
            print_group_analysis([(group.objects, group.overlap_periods) for group in plan.groups])
    except (ValueError, NoSolarEventError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
