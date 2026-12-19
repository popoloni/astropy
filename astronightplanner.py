"""Command-line night planner and compatibility exports for the wrappers."""
import argparse
from datetime import date

from analysis.night_plan import build_night_plan
from astronomy.celestial import find_astronomical_twilight, NoSolarEventError
from models import SchedulingStrategy, CelestialObject, Observer, MosaicGroup
from config.settings import load_config, get_default_location, _import_mosaic_functions
from catalogs import (
    get_messier_catalog, get_additional_dso, get_combined_catalog,
    normalize_object_name, are_same_object, enrich_object_name,
    get_object_by_name, get_objects_by_type, sort_objects_by_size,
    sort_objects_by_altitude, get_object_type, merge_catalogs,
    get_objects_from_csv
)
from astronomy import (
    get_local_timezone, local_to_utc, utc_to_local, calculate_julian_date,
    format_time, dms_dd, dd_dh, dh_dd, hms_dh, dh_hour, dh_min, dh_sec,
    parse_ra, parse_dec, parse_fov, calculate_total_area,
    calculate_lst, calculate_sun_position, calculate_altaz,
    calculate_moon_phase, calculate_moon_position,
    calculate_moon_interference_radius, is_near_moon, get_moon_phase_icon,
    is_visible, find_visibility_window, calculate_visibility_duration,
    find_sunset_sunrise, find_configured_twilight,
    calculate_required_panels, calculate_required_exposure, is_object_imageable,
    filter_visible_objects
)
from analysis import (
    calculate_object_score, calculate_max_altitude, find_best_objects,
    filter_objects_by_criteria, generate_observation_schedule, 
    combine_objects_and_groups, create_mosaic_groups, analyze_mosaic_compatibility,
    print_schedule_strategy_report, generate_schedule_section_content,
    print_combined_report, print_objects_by_type, ReportGenerator
)
from utilities.time_sim import get_current_datetime, get_simulated_datetime
from utilities.observatory_cli import add_observatory_arguments, print_observatories

# Some existing scripts import plot helpers from this module. Resolve those
# imports lazily so report-only sessions never initialize a graphics backend.
_PLOT_EXPORTS = {
    'setup_altaz_plot', 'plot_object_trajectory', 'plot_moon_trajectory',
    'plot_visibility_chart', 'plot_quarterly_trajectories', 'get_abbreviated_name',
    'calculate_label_offset', 'find_optimal_label_position', 'finalize_plot_legend',
    'plot_mosaic_fov_indicator', 'calculate_group_center_position',
    'plot_mosaic_group_trajectory', 'plot_mosaic_fov_at_optimal_time',
    'create_mosaic_trajectory_plot', 'create_mosaic_grid_plot',
}


def __getattr__(name):
    if name in _PLOT_EXPORTS:
        import plots
        return getattr(plots, name)
    raise AttributeError(name)


# Other project scripts import the configured constants from this module.
from config.settings import *


def main(argv=None, *, multi_night=False):
    """Run a local evening date or the current/next night at the site."""
    parser = argparse.ArgumentParser(description='Astronomical visibility report and charts')
    parser.add_argument('--date', type=date.fromisoformat, help='Local evening (YYYY-MM-DD)')
    parser.add_argument('--object', type=str, default=None, help='Specific object to display')
    parser.add_argument('--type', type=str, default=None, help='Filter by object type')
    parser.add_argument('--report-only', action='store_true', help='Show only the text report')
    from config.session import DEFAULTS, SCOPES, selection
    from config import settings
    parser.add_argument('--schedule', choices=[v.value for v in SchedulingStrategy],
                        default='best_imaging_window', help='Scheduling strategy to plot')
    add_observatory_arguments(parser)
    parser.add_argument('--scope', choices=SCOPES, default=DEFAULTS['scope'])
    parser.add_argument('--mount', choices=['altaz','eq'], default='altaz')
    parser.add_argument('--threshold', type=float, default=DEFAULTS['threshold'])
    parser.add_argument('--twilight', choices=['civil','nautical','astronomical'],default=DEFAULTS['twilight'])
    parser.add_argument('--frame', type=float, help='Seconds per individual exposure')
    parser.add_argument('--overhead', type=float, help='Seconds for setup or a change of target')
    parser.add_argument('--no-margins', action='store_true', help='Compatibility option. Balcony profiles always use inward clearance.')
    parser.add_argument('--single-night', action='store_true', help='Only include complete integrations')
    parser.add_argument('--show-members',action='store_true',help='Keep individual members of mosaic groups')
    parser.add_argument('--simulate-time', type=str, default=None, 
                      help='Simulate running at a specific time (format: HH:MM or HH:MM:SS)')
    parser.add_argument('--quarters', action='store_true',
                      help='Use 4-quarter trajectory plots instead of single plot')
    parser.add_argument('--mosaic', action='store_true',
                      help='Enable mosaic group analysis and specialized plots')
    parser.add_argument('--mosaic-only', action='store_true',
                      help='Show only mosaic groups (implies --mosaic)')
    parser.add_argument('--no-duplicates', action='store_true',
                      help='When used with --mosaic, exclude individual objects that are already part of mosaic groups from standalone display')
    
    args = parser.parse_args(argv)
    if args.list_observatories is not None:
        print_observatories(args.list_observatories)
        return
    strategy = SchedulingStrategy(args.schedule)
    multi_night = multi_night and not args.single_night
    params = {k:v for k,v in vars(args).items() if v is not None}
    params['multi'] = int(multi_night)
    try:
        with selection(params,active=True):
            now = get_simulated_datetime(args.simulate_time, get_local_timezone(), args.date)
            plan = build_night_plan(
                None if now else args.date, now=now, multi_night=multi_night,
                mosaic=args.mosaic and settings.MOSAIC_ENABLED, mosaic_only=args.mosaic_only,
                no_duplicates=args.no_duplicates and not args.show_members, use_margins=False,
                strategy=strategy, object_name=args.object, object_type=args.type)
            print(plan.report)
            if not args.report_only and plan.targets:
                show_plots(plan, strategy, False, args)
            return plan
    except (ValueError, NoSolarEventError) as exc:
        parser.error(str(exc))


def show_plots(plan, strategy, use_margins, args):
    from plots.night import show_charts
    show_charts(plan, strategy, args)


if __name__ == '__main__':
    main()
