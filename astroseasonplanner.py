#!/usr/bin/env python3
"""Compare Thursday evening samples using the same sky and instrument as the night planners."""

import argparse
from collections import Counter
from copy import copy
from datetime import date, datetime
import math
from statistics import mean

from analysis.night_plan import build_night_plan
from astronomy import calculate_altaz, calculate_moon_position, get_local_timezone
from astronomy.celestial import NoSolarEventError, calculate_moon_illumination
from astronomy.precision import get_precision_mode, list_available_features, precision_context
from astronomy.time_utils import as_utc
from catalogs import get_objects_from_catalog
from config import settings
from config.session import DEFAULTS, SCOPES, selection
from utilities.observatory_cli import add_observatory_arguments, print_observatories
from utilities.time_sim import get_current_datetime


def plot_weekly_analysis(weekly_results, period_desc="analysis period"):
    # Keep text-only use independent of the desktop plotting libraries.
    from plots.weekly import plot_weekly_analysis as plot
    return plot(weekly_results, period_desc)


def _site_year():
    return get_current_datetime(get_local_timezone()).year


def get_weeks_for_period(period_type, period_value, year=None):
    """Select by the actual Thursday, including week 53 when present."""
    year = year or _site_year()
    months = {
        'year': 12, 'half': 6, 'quarter': 3, 'month': 1
    }[period_type]
    period = 1 if period_type == 'year' else int(str(period_value).upper().lstrip('HQ'))
    if not 1 <= period <= 12 // months:
        raise ValueError(f'Invalid {period_type} selection')
    # December 28 always belongs to the final ISO week of its year.
    last = date(year, 12, 28).isocalendar()[1]
    return [w for w in range(1, last + 1)
            if (date.fromisocalendar(year, w, 4).month - 1) // months + 1 == period]


def get_weekly_dates(weeks_to_analyze, year=None):
    """Map ISO week numbers to their local Thursday evening dates."""
    year = year or _site_year()
    return {w: datetime.fromisocalendar(year, w, 4) for w in weeks_to_analyze}


def _moon_separation(obj, instant):
    """Angular distance in degrees for the seasonal ranking only."""
    a, z = map(math.radians, calculate_altaz(obj, instant))
    b, w = map(math.radians, calculate_moon_position(instant))
    cosine = math.sin(a)*math.sin(b) + math.cos(a)*math.cos(b)*math.cos(z - w)
    return math.degrees(math.acos(max(-1, min(1, cosine))))


def analyze_weekly_conditions(objects, week_date):
    """Summarize one complete integration per target, independent of other weeks."""
    if settings.IMAGING is None:
        with selection(DEFAULTS, active=True):
            return analyze_weekly_conditions(objects, week_date)

    # The planner annotates each target in place. Keep prior weeks' imaging,
    # visibility windows and lunar warnings intact when reusing the catalog.
    evening = week_date.date() if isinstance(week_date, datetime) else week_date
    plan = build_night_plan(evening, objects=[copy(obj) for obj in objects],
                            multi_night=False, mosaic=settings.MOSAIC_ENABLED,
                            no_duplicates=False, use_margins=False)
    duration = as_utc(plan.end) - as_utc(plan.start)
    midpoint = as_utc(plan.start) + duration / 2
    moon_free, affected = [], []
    for obj in plan.visible:
        # The warning covers the actual clear intervals, even if the Moon
        # is below the horizon at the midpoint used by the ranking.
        bucket = affected if obj.near_moon else moon_free
        bucket.append((obj, _moon_separation(obj, midpoint)))

    groups = [group.objects for group in plan.groups]
    grouped = {obj.name for group in groups for obj in group}
    singles = [[obj] for obj in plan.visible if obj.name not in grouped]
    sizes = [len(group) for group in groups]
    low, high, start, stop = settings.BALCONY.profile['limits']
    return {
        'week_date': week_date,
        'total_objects': len(objects),
        'observable_objects': len(plan.visible) + len(plan.insufficient),
        'sufficient_time_objects': len(plan.visible),
        'insufficient_time_objects': len(plan.insufficient),
        'exposure_limited_objects': sum(bool(obj.imaging['remaining']) for obj in plan.insufficient),
        'bortle_index': settings.BORTLE_INDEX,
        'moon_phase': plan.moon_phase,
        'moon_illumination': calculate_moon_illumination(plan.start),
        'moon_free_objects': moon_free,
        'moon_affected_objects': affected,
        'single_objects': singles,
        'mosaic_groups': groups,
        'moon_free_clusters': [g.objects for g in plan.groups if not g.near_moon],
        'moon_affected_clusters': [g.objects for g in plan.groups if g.near_moon],
        'mosaic_stats': {
            'total_clusters': len(groups) + len(singles),
            'single_frame_targets': sum(obj.imaging['grid']['panels'] == 1 for obj in plan.visible),
            'mosaic_groups': len(groups),
            'objects_in_mosaics': len(grouped),
            'cluster_sizes': sizes,
            'largest_cluster': max(sizes, default=0),
            'avg_cluster_size': mean(sizes) if sizes else 0,
            'small_mosaics': sum(n <= 3 for n in sizes),
            'medium_mosaics': sum(4 <= n <= 6 for n in sizes),
            'large_mosaics': sum(n > 6 for n in sizes),
        },
        'night_duration': duration.total_seconds() / 3600,
        'twilight_evening': plan.start,
        'twilight_morning': plan.end,
        'config_window_stats': {
            'mode': settings.BALCONY.mode,
            'min_altitude': low, 'max_altitude': high,
            'min_azimuth': start, 'max_azimuth': stop,
            'min_visibility_hours': settings.VISIBILITY_LIST_THRESHOLD_HOURS,
        }
    }


def score_week_for_astrophotography(week_data):
    """Score a week for astrophotography potential"""
    score = 0
    
    # Base score from observable objects (not total catalog)
    score += week_data['observable_objects'] * 2
    
    # Bonus for moon-free objects (heavily weighted)
    score += len(week_data['moon_free_objects']) * 10
    
    # Bonus for mosaic opportunities
    score += len(week_data['mosaic_groups']) * 15
    score += len(week_data['moon_free_clusters']) * 25
    
    # Penalty for high moon illumination
    moon_penalty = week_data['moon_illumination'] * 50
    score -= moon_penalty
    
    # Bonus for sufficient observation time objects (config window compliant)
    score += week_data['sufficient_time_objects'] * 5
    
    # Bonus for longer nights
    score += week_data['night_duration'] * 5
    
    return max(0, score)  # Ensure non-negative score

def get_top_objects_for_week(week_data, top_n=5):
    """Get top recommended objects/groups for a week"""
    recommendations = []
    
    # Score individual objects
    for obj, moon_separation in week_data['moon_free_objects']:
        obj_score = 100 - week_data['moon_illumination'] * 30 + moon_separation
        recommendations.append({
            'type': 'single',
            'objects': [obj],
            'score': obj_score,
            'moon_free': True,
            'description': f"{obj.name} (single target)"
        })
    
    # Add moon-affected objects with lower scores
    for obj, moon_separation in week_data['moon_affected_objects']:
        obj_score = 30 + moon_separation - week_data['moon_illumination'] * 40
        recommendations.append({
            'type': 'single',
            'objects': [obj],
            'score': obj_score,
            'moon_free': False,
            'description': f"{obj.name} (moon-affected)"
        })
    
    # Score mosaic groups (heavily favor these)
    for cluster in week_data['moon_free_clusters']:
        cluster_score = 150 + len(cluster) * 20 - week_data['moon_illumination'] * 20
        cluster_names = [obj.name for obj in cluster]
        recommendations.append({
            'type': 'mosaic',
            'objects': cluster,
            'score': cluster_score,
            'moon_free': True,
            'description': f"Mosaic group: {', '.join(cluster_names[:3])}{'...' if len(cluster) > 3 else ''}"
        })
    
    for cluster in week_data['moon_affected_clusters']:
        cluster_score = 80 + len(cluster) * 10 - week_data['moon_illumination'] * 50
        cluster_names = [obj.name for obj in cluster]
        recommendations.append({
            'type': 'mosaic',
            'objects': cluster,
            'score': cluster_score,
            'moon_free': False,
            'description': f"Mosaic group (moon-affected): {', '.join(cluster_names[:3])}{'...' if len(cluster) > 3 else ''}"
        })
    
    # Sort by score and return top N
    recommendations.sort(key=lambda x: x['score'], reverse=True)
    return recommendations[:top_n]


def analyze_yearly_object_conditions(weeks_to_analyze, year=None, weekly_results=None, objects=None):
    """Rank the same samples as the weekly summary, without recomputing the season."""
    if objects is None:
        objects = get_objects_from_catalog()
    if weekly_results is None:
        weekly_results = {w: analyze_weekly_conditions(objects, day)
                          for w, day in get_weekly_dates(weeks_to_analyze, year).items()}

    result = {
        obj.name: {'object': obj, 'visibility_score_by_week': {}, 'moon_free_weeks': [],
                   'config_compliant_weeks': [], 'group_weeks': [], 'panel_weeks': []}
        for obj in objects
    }
    for week in weeks_to_analyze:
        sample = weekly_results[week]
        # A group can be feasible even if a member is not a standalone target.
        for name in {obj.name for group in sample['mosaic_groups'] for obj in group}:
            result[name]['group_weeks'].append(week)
        for obj, separation in sample['moon_free_objects'] + sample['moon_affected_objects']:
            data = result[obj.name]
            data['config_compliant_weeks'].append(week)
            if obj.imaging['grid']['panels'] > 1:
                data['panel_weeks'].append(week)
            if obj.near_moon:
                score = 30 + separation - sample['moon_illumination'] * 40
            else:
                data['moon_free_weeks'].append(week)
                score = 100 + separation - sample['moon_illumination'] * 30
            data['visibility_score_by_week'][week] = score

    for data in result.values():
        data['best_weeks'] = sorted(data['visibility_score_by_week'].items(),
                                    key=lambda item: item[1], reverse=True)[:5]
    return result


def analyze_weekly_astrophotography(period_type='year', period_value=None, year=None, objects=None):
    """Main weekly analysis function with configurable time periods"""
    if year is None:
        year = _site_year()
    
    period_desc = get_period_description(period_type, period_value)
    print(f"Starting weekly astrophotography analysis for {period_desc} {year}...")
    
    all_objects = get_objects_from_catalog() if objects is None else objects

    # Get weeks to analyze based on period selection
    weeks_to_analyze = get_weeks_for_period(period_type, period_value, year)
    weekly_dates = get_weekly_dates(weeks_to_analyze, year)
    
    print(f"Analyzing {len(weeks_to_analyze)} weeks (weeks {min(weeks_to_analyze)}-{max(weeks_to_analyze)}) for year {year}")
    
    weekly_results = {}
    
    # Analyze each week
    for week_num, week_date in weekly_dates.items():
        print(f"\nAnalyzing week {week_num} ({week_date.strftime('%Y-%m-%d')})...")
        
        week_data = analyze_weekly_conditions(all_objects, week_date)
        week_data['score'] = score_week_for_astrophotography(week_data)
        week_data['top_objects'] = get_top_objects_for_week(week_data)
        
        weekly_results[week_num] = week_data
        
        print(f"  Twilight: {week_data['twilight_evening']:%H:%M %Z} – {week_data['twilight_morning']:%H:%M %Z}")
        print(f"  Total catalog objects: {week_data['total_objects']}")
        print(f"  Observable tonight: {week_data['observable_objects']}")
        print(f"  Config-compliant: {week_data['sufficient_time_objects']}")
        print(f"  Exposure-limited: {week_data['exposure_limited_objects']}")
        print(f"  Moon illumination: {week_data['moon_illumination']*100:.1f}%")
        print(f"  Moon-free objects: {len(week_data['moon_free_objects'])}")
        print(f"  Single-frame targets: {week_data['mosaic_stats']['single_frame_targets']}")
        print(f"  Mosaic groups: {len(week_data['mosaic_groups'])} (Small: {week_data['mosaic_stats']['small_mosaics']}, Medium: {week_data['mosaic_stats']['medium_mosaics']}, Large: {week_data['mosaic_stats']['large_mosaics']})")
        if week_data['mosaic_stats']['cluster_sizes']:
            print(f"  Mosaic sizes: {week_data['mosaic_stats']['cluster_sizes']}")
        print(f"  Week score: {week_data['score']:.1f}")
    
    return weekly_results, weeks_to_analyze

def get_period_description(period_type, period_value):
    """Get human-readable description of the analysis period"""
    if period_type == 'year':
        return "entire year"
    elif period_type == 'half':
        return f"half-year {period_value.upper()}"
    elif period_type == 'quarter':
        return f"quarter {period_value.upper()}"
    elif period_type == 'month':
        month_names = ['', 'January', 'February', 'March', 'April', 'May', 'June',
                      'July', 'August', 'September', 'October', 'November', 'December']
        if isinstance(period_value, int) and 1 <= period_value <= 12:
            return f"month {month_names[period_value]}"
        else:
            return f"month {period_value}"
    else:
        return "selected period"

def print_weekly_summary(weekly_results, period_desc="analysis period"):
    """Print comprehensive weekly analysis summary"""
    print("\n" + "="*80)
    print(f"WEEKLY ASTROPHOTOGRAPHY ANALYSIS SUMMARY - {period_desc.upper()}")
    print("="*80)
    
    weeks = sorted(weekly_results.keys())
    if not weeks:
        print("No weeks analyzed.")
        return
    
    best_week = max(weeks, key=lambda w: weekly_results[w]['score'])
    best_week_data = weekly_results[best_week]
    
    print(f"\nAnalyzed {len(weeks)} weeks (weeks {min(weeks)}-{max(weeks)})")
    print(f"Best week for astrophotography: Week {best_week} ({best_week_data['week_date'].strftime('%Y-%m-%d')})")
    print(f"Best week score: {best_week_data['score']:.1f}")
    
    # Display config window information
    config_stats = best_week_data['config_window_stats']
    print(f"\nVisibility Window Configuration:")
    print(f"  Balcony profile: {config_stats['mode']}")
    if config_stats['mode'] == 'rect':
        print(f"  Altitude range: {config_stats['min_altitude']}° - {config_stats['max_altitude']}°")
        print(f"  Azimuth range: {config_stats['min_azimuth']}° - {config_stats['max_azimuth']}°")
    print(f"  Minimum visibility: {config_stats['min_visibility_hours']} hours")
    
    # Best week details
    print(f"\nBest Week Details (Week {best_week}):")
    print(f"  Date: {best_week_data['week_date'].strftime('%Y-%m-%d (%A)')}")
    print(f"  Total catalog objects: {best_week_data['total_objects']}")
    print(f"  Observable objects: {best_week_data['observable_objects']}")
    print(f"  Config-compliant objects: {best_week_data['sufficient_time_objects']}")
    print(f"  Exposure-limited objects: {best_week_data['exposure_limited_objects']}")
    print(f"  Insufficient time objects: {best_week_data['insufficient_time_objects']}")
    print(f"  Bortle index: {best_week_data['bortle_index']}")
    print(f"  Moon illumination: {best_week_data['moon_illumination']*100:.1f}%")
    print(f"  Moon-free objects: {len(best_week_data['moon_free_objects'])}")
    print(f"  Moon-affected objects: {len(best_week_data['moon_affected_objects'])}")
    print(f"  Ungrouped objects: {len(best_week_data['single_objects'])}")
    print(f"  Mosaic groups: {len(best_week_data['mosaic_groups'])}")
    print(f"  Moon-free mosaics: {len(best_week_data['moon_free_clusters'])}")
    print(f"  Night duration: {best_week_data['night_duration']:.1f} hours")
    
    # Top recommendations for best week
    print(f"\nTop 5 Recommendations for Week {best_week}:")
    for i, rec in enumerate(best_week_data['top_objects'], 1):
        moon_status = "🌑 Moon-free" if rec['moon_free'] else "🌕 Moon-affected"
        print(f"  {i}. {rec['description']} - Score: {rec['score']:.1f} ({moon_status})")
    
    # Week comparison
    print(f"\nWeek Comparison:")
    print(f"{'Week':<6} {'Date':<12} {'Score':<8} {'Observable':<10} {'Config':<7} {'Exp-Lim':<8} {'Moon%':<6} {'M-Free':<7} {'Mosaics':<8}")
    print("-" * 88)
    
    for week in weeks:
        data = weekly_results[week]
        marker = "★ " if week == best_week else "  "
        print(f"{marker}{week:<4} {data['week_date'].strftime('%m-%d'):<12} "
              f"{data['score']:<8.1f} {data['observable_objects']:<10} "
              f"{data['sufficient_time_objects']:<7} {data['exposure_limited_objects']:<8} "
              f"{data['moon_illumination']*100:<6.1f} "
              f"{len(data['moon_free_objects']):<7} {len(data['mosaic_groups']):<8}")
    
    # Statistics summary
    avg_score = mean([weekly_results[w]['score'] for w in weeks])
    avg_observable = mean([weekly_results[w]['observable_objects'] for w in weeks])
    avg_config_compliant = mean([weekly_results[w]['sufficient_time_objects'] for w in weeks])
    avg_exposure_limited = mean([weekly_results[w]['exposure_limited_objects'] for w in weeks])
    
    print(f"\nStatistics Summary:")
    print(f"  Average week score: {avg_score:.1f}")
    print(f"  Average observable objects: {avg_observable:.1f}")
    print(f"  Average config-compliant objects: {avg_config_compliant:.1f}")
    print(f"  Average exposure-limited objects: {avg_exposure_limited:.1f}")


MONTH_NAMES = ('', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
               'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')


def get_best_month_for_object(best_weeks_list, year=None):
    """Choose the month with the most recommended Thursdays, earliest on ties."""
    if not best_weeks_list:
        return "None"
    year = year or _site_year()
    counts = Counter(date.fromisocalendar(year, week, 4).month for week, _ in best_weeks_list)
    return MONTH_NAMES[max(sorted(counts), key=counts.get)]


def print_yearly_object_analysis(object_analysis, period_desc="analysis period", year=None):
    """Print analysis of best times for each object throughout the specified period"""
    print("\n" + "="*100)
    print(f"OBJECT OPTIMIZATION ANALYSIS - {period_desc.upper()}")
    print("="*100)
    
    # Prepare object data with best month information
    all_objects_data = []
    for obj_name, data in object_analysis.items():
        if data['best_weeks'] and len(data['moon_free_weeks']) > 0:
            best_score = data['best_weeks'][0][1] if data['best_weeks'] else 0
            first_best_week = data['best_weeks'][0][0] if data['best_weeks'] else 999
            best_month = get_best_month_for_object(data['best_weeks'], year)
            moon_free_count = len(data['moon_free_weeks'])
            config_count = len(data['config_compliant_weeks'])
            
            all_objects_data.append({
                'name': obj_name,
                'best_score': best_score,
                'first_best_week': first_best_week,
                'best_month': best_month,
                'moon_free_count': moon_free_count,
                'config_count': config_count,
                'best_weeks': data['best_weeks'],
                'data': data
            })
    
    # Sort by first best week
    all_objects_data.sort(key=lambda x: x['first_best_week'])
    
    # Filter for different categories
    top_objects = [obj for obj in all_objects_data if obj['moon_free_count'] >= 4]
    limited_objects = [obj for obj in all_objects_data if obj['moon_free_count'] < 4]
    
    # Top Objects (≥4 opportunities)
    if top_objects:
        print(f"\nTop Objects with Excellent Opportunities (≥4 moon-free weeks):")
        print(f"{'Object':<30} {'Best Score':<11} {'Moon-Free':<10} {'Config-OK':<10} {'Best Month':<11} {'Best Weeks'}")
        print("-" * 105)
        
        for obj in top_objects:  # Show all top objects, no arbitrary limit
            # Sort best weeks by week number for display
            sorted_weeks = sorted([week for week, _ in obj['best_weeks'][:5]])
            best_weeks_str = ", ".join([str(week) for week in sorted_weeks])
            print(f"{obj['name']:<30} {obj['best_score']:<11.1f} {obj['moon_free_count']:<10} "
                  f"{obj['config_count']:<10} {obj['best_month']:<11} {best_weeks_str}")
    
    # Limited Opportunities (<4 weeks)
    if limited_objects:
        print(f"\nObjects with Limited Opportunities (<4 moon-free weeks):")
        print(f"{'Object':<30} {'Moon-Free':<10} {'Config-OK':<10} {'Best Month':<11} {'Best Weeks'}")
        print("-" * 85)
        
        for obj in limited_objects:  # Show all limited objects, no arbitrary limit
            # Sort best weeks by week number for display
            sorted_weeks = sorted([week for week, _ in obj['best_weeks'][:5]])
            best_weeks_str = ", ".join([str(week) for week in sorted_weeks])
            print(f"{obj['name']:<30} {obj['moon_free_count']:<10} {obj['config_count']:<10} "
                  f"{obj['best_month']:<11} {best_weeks_str}")
    
    # All Objects Summary
    print(f"\nAll Objects Summary (ordered by first best week):")
    print(f"{'Object':<30} {'1st Week':<9} {'Best Score':<11} {'Moon-Free':<10} {'Best Month':<11} {'Best Weeks'}")
    print("-" * 105)
    
    for obj in all_objects_data:  # Show all objects, no arbitrary limit
        # Sort best weeks by week number for display
        sorted_weeks = sorted([week for week, _ in obj['best_weeks'][:4]])
        best_weeks_str = ", ".join([str(week) for week in sorted_weeks])
        print(f"{obj['name']:<30} {obj['first_best_week']:<9} {obj['best_score']:<11.1f} "
              f"{obj['moon_free_count']:<10} {obj['best_month']:<11} {best_weeks_str}")
    
    # Report actual panel plans and feasible group membership, including
    # targets with no Moon-free sample, separately from the rankings above.
    print("\nMosaic Groups Analysis:")
    print(f"{'Object':<30} {'Type':<12} Weeks")
    print("-" * 70)
    for name, data in object_analysis.items():
        for label, key in [('Individual', 'panel_weeks'), ('Group', 'group_weeks')]:
            if data[key]:
                print(f"{name:<30} {label:<12} {', '.join(map(str, data[key]))}")

    # Monthly statistics
    print(f"\nMonthly Best Opportunities Summary:")
    month_stats = {}
    for obj in all_objects_data:
        month = obj['best_month']
        if month != "None":
            month_stats[month] = month_stats.get(month, 0) + 1
    
    if month_stats:
        sorted_months = sorted(month_stats.items(), key=lambda x: MONTH_NAMES.index(x[0]))
        print(f"{'Month':<8} {'Objects with Best Opportunities'}")
        print("-" * 40)
        for month, count in sorted_months:
            print(f"{month:<8} {count}")

def _parser():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(description='Trajectory Analysis and Weekly Astrophotography Planning')
    
    period_group = parser.add_mutually_exclusive_group(required=False)
    period_group.add_argument('--half', choices=['H1', 'H2'], 
                            help='Analyze first (H1) or second (H2) half of year')
    period_group.add_argument('--quarter', choices=['Q1', 'Q2', 'Q3', 'Q4'],
                            help='Analyze specific quarter')
    period_group.add_argument('--month', type=int, choices=range(1, 13),
                            help='Analyze specific month (1-12)')
    period_group.add_argument('--year', action='store_true',
                            help='Analyze entire year (default)')
    
    parser.add_argument('--no-plots', action='store_true',
                      help='Skip generating plots')
    parser.add_argument('--high-precision', action='store_true',
                      help='Enable high precision astronomical calculations')
    parser.add_argument('--precision-info', action='store_true',
                      help='Display precision capabilities and exit')
    
    add_observatory_arguments(parser)
    parser.add_argument('--scope', choices=SCOPES, default=DEFAULTS['scope'])
    parser.add_argument('--mount', choices=['altaz', 'eq'], default='altaz')
    parser.add_argument('--threshold', type=float, default=DEFAULTS['threshold'],
                        help='Minimum visible hours')
    parser.add_argument('--twilight', choices=['civil', 'nautical', 'astronomical'],
                        default=DEFAULTS['twilight'])
    parser.add_argument('--frame', type=float, help='Seconds per individual exposure')
    parser.add_argument('--overhead', type=float, help='Seconds for setup or a change of target')
    return parser


def parse_arguments(argv=None):
    return _parser().parse_args(argv)


def display_precision_info():
    print("ASTRONOMICAL PRECISION CAPABILITIES")
    print(f"Precision mode: {get_precision_mode().upper()}")
    for phase, features in list_available_features().items():
        print(f"{phase}:")
        for feature in features:
            print(f"  • {feature}")


def main(argv=None):
    parser = _parser()
    args = parser.parse_args(argv)
    if args.list_observatories is not None:
        print_observatories(args.list_observatories)
        return
    if args.precision_info:
        display_precision_info()
        return

    period = next((p for p in ('half', 'quarter', 'month') if getattr(args, p)), 'year')
    value = getattr(args, period) if period != 'year' else None
    params = {k: v for k, v in vars(args).items() if v is not None}
    mode = 'high' if args.high_precision else get_precision_mode()
    try:
        with selection(params, active=True), precision_context(mode):
            year = _site_year()
            desc = f'{get_period_description(period, value)} {year}'
            print("SEASONAL ASTROPHOTOGRAPHY PLANNER")
            print(f"Analysis period: {desc} (Thursday evenings)")
            print(f"Location: {settings.DEFAULT_LOCATION['name']} · {settings.TIMEZONE} · "
                  f"{args.twilight} twilight")
            print(f"Instrument: {settings.SCOPE_NAME} · {args.mount} · "
                  f"{settings.SCOPE_FOV_WIDTH:g}° × {settings.SCOPE_FOV_HEIGHT:g}°")
            print(f"Precision mode: {mode.upper()}")
            catalog = get_objects_from_catalog()
            results, weeks = analyze_weekly_astrophotography(period, value, year, catalog)
            objects = analyze_yearly_object_conditions(weeks, year, results, catalog)
    except (ValueError, NoSolarEventError) as exc:
        parser.error(str(exc))

    print_weekly_summary(results, desc)
    print_yearly_object_analysis(objects, desc, year)
    if not args.no_plots:
        import matplotlib.pyplot as plt
        plot_weekly_analysis(results, desc)
        plt.show()
    return results, objects


if __name__ == '__main__':
    main()
