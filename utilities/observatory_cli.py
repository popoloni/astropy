"""Shared command-line controls for the same observatories used on mobile."""
from shlex import quote

from config import session


def add_observatory_arguments(parser):
    try:
        sites = session.site_directory()
    except (OSError, ValueError) as error:
        parser.error(f'Cannot read the observatories. Check observatory.json. {error}')
    parser.add_argument('--location', choices=sites, default=session.DEFAULTS['location'],
                        help='Observing site ID (default: %(default)s)')
    parser.add_argument('--position', metavar='ID',
                        help='Tripod position at this site (default: first position). '
                             'Use --list-observatories to find its ID.')
    parser.add_argument('--list-observatories', action='store_const', const=sites,
                        help='List sites, balconies and tripod positions and exit')


def print_observatories(sites):
    """Print ready-to-use argument pairs without exposing coordinates or logs."""
    for location, site in sites.items():
        print(site['name'])
        for balcony in site['balconies']:
            for position in balcony['positions']:
                print(f"  {balcony['name']} · {position['name']}    "
                      f"--location {quote(location)} --position {quote(position['id'])}")
