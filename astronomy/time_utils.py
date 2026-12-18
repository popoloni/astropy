"""Time conversion at the boundary between the observing site and UTC."""

from datetime import timezone
import math
from functools import lru_cache

try:
    import pytz
except ImportError:  # Python hosts with only the standard library's IANA data
    pytz = None
try:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
except ImportError:
    ZoneInfo = None

UTC = pytz.UTC if pytz else timezone.utc


@lru_cache(maxsize=32)
def timezone_for(name):
    """Use the site's IANA rules, independent of the device's time zone."""
    # Modern IANA data includes the recurring rules after the last stored
    # transition. Some iOS hosts only ship a usable database with pytz.
    if ZoneInfo is not None:
        try:
            return ZoneInfo(name)
        except ZoneInfoNotFoundError:
            if pytz is None:
                raise
    if pytz is None:
        raise RuntimeError("The host has no IANA time-zone provider")
    return pytz.timezone(name)


def get_local_timezone():
    """Return the active observer's time zone."""
    from config.settings import TIMEZONE
    return timezone_for(TIMEZONE)


def localize(wall_time, zone=None):
    """Interpret a local clock reading, rejecting missing and repeated times.

    An aware input always identifies an instant, even during the repeated hour.
    """
    if zone is None:
        zone = get_local_timezone()
    if wall_time.tzinfo is not None:
        return wall_time.astimezone(UTC).astimezone(zone)
    if hasattr(zone, 'localize'):
        try:
            return zone.localize(wall_time, is_dst=None)
        except pytz.InvalidTimeError as exc:
            raise ValueError(f"Ambiguous or nonexistent local time: {wall_time} in {zone}") from exc

    # ZoneInfo permits either fold even in a gap. Round-trip to distinguish
    # actual instants and deduplicate the ordinary, unambiguous case.
    candidates = set()
    for fold in (0, 1):
        instant = wall_time.replace(tzinfo=zone, fold=fold).astimezone(UTC)
        if instant.astimezone(zone).replace(tzinfo=None) == wall_time:
            candidates.add(instant)
    if len(candidates) != 1:
        raise ValueError(f"Ambiguous or nonexistent local time: {wall_time} in {zone}")
    return candidates.pop().astimezone(zone)


def as_utc(dt):
    """Normalize an astronomical timestamp. Naive ephemeris inputs mean UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def local_to_utc(local_time):
    """Convert a local wall time or an identified instant to UTC."""
    if local_time.tzinfo is None:
        local_time = localize(local_time)
    return local_time.astimezone(UTC)


def utc_to_local(utc_time):
    """Convert UTC to the observing site at the instant's actual UTC offset."""
    return as_utc(utc_time).astimezone(get_local_timezone())


def calculate_julian_date(dt):
    """Calculate Julian Date from datetime (UTC)."""
    dt = as_utc(dt)
    year, month, day = dt.year, dt.month, dt.day
    if month <= 2:
        year -= 1
        month += 12
    a = year // 100
    b = 2 - a + (a // 4)
    jd = math.floor(365.25 * (year + 4716)) + math.floor(30.6001 * (month + 1)) + day + b - 1524.5
    jd += (dt.hour + dt.minute/60 + (dt.second + dt.microsecond/1e6)/3600)/24.0
    return jd


def format_time(time):
    """Display site time, disambiguating the repeated hour when DST ends."""
    if time.tzinfo is not None:
        time = utc_to_local(time)
        try:
            localize(time.replace(tzinfo=None))
        except ValueError:
            return time.strftime("%H:%M %Z")
    return time.strftime("%H:%M")
