"""
Coordinate conversion and parsing functions for astronomical calculations.
"""

import math
import re


def dms_dd(degrees, minutes, seconds):
    """Convert Degrees Minutes Seconds to Decimal Degrees"""
    A = abs(seconds) / 60
    B = (abs(minutes) + A) / 60
    C = abs(degrees) + B
    return -C if math.copysign(1, degrees) < 0 or minutes < 0 or seconds < 0 else C


def dd_dh(decimal_degrees):
    """Convert Decimal Degrees to Degree-Hours"""
    return decimal_degrees / 15


def dh_dd(degree_hours):
    """Convert Degree-Hours to Decimal Degrees"""
    return degree_hours * 15


def hms_dh(hours, minutes, seconds):
    """Convert Hours Minutes Seconds to Decimal Hours"""
    A = abs(seconds) / 60
    B = (abs(minutes) + A) / 60
    C = abs(hours) + B
    return -C if hours < 0 or minutes < 0 or seconds < 0 else C


def dh_hour(decimal_hours):
    """Return hour part of Decimal Hours"""
    A = abs(decimal_hours)
    B = A * 3600
    C = round(B - 60 * math.floor(B / 60), 2)
    D = 0 if C == 60 else C
    E = B + 60 if C == 60 else B
    return -(math.floor(E / 3600)) if decimal_hours < 0 else math.floor(E / 3600)


def dh_min(decimal_hours):
    """Return minutes part of Decimal Hours"""
    A = abs(decimal_hours)
    B = A * 3600
    C = round(B - 60 * math.floor(B / 60), 2)
    D = 0 if C == 60 else C
    E = B + 60 if C == 60 else B
    return math.floor(E / 60) % 60


def dh_sec(decimal_hours):
    """Return seconds part of Decimal Hours"""
    A = abs(decimal_hours)
    B = A * 3600
    C = round(B - 60 * math.floor(B / 60), 2)
    return 0 if C == 60 else C


_NUMBER = r"(?:\d+(?:\.\d*)?|\.\d+)"
_MARKS = str.maketrans({"−": "-", "′": "'", "″": '"', "º": "°"})


def _parse_angle(value, hours):
    """Parse a complete decimal or sexagesimal value without losing a -00 sign."""
    text = str(value).strip().lower().translate(_MARKS)
    major_unit, minutes_unit, seconds_unit = ('h', 'm', 's') if hours else ('°d', "m'", 's"')
    # Only the last component may be fractional. A missing or malformed value
    # must not silently produce a plausible-looking target at zero.
    single = re.fullmatch(rf"([+-]?{_NUMBER})\s*[{major_unit}]?", text)
    if single:
        angle = float(single[1])
    else:
        match = re.fullmatch(
            rf"([+-]?\d+)(?:\s*[:{major_unit}]\s*|\s+)({_NUMBER})"
            rf"(?:(?:\s*[:{minutes_unit}]\s*|\s+)({_NUMBER})\s*[{seconds_unit}]?|\s*[{minutes_unit}]?)",
            text)
        if not match or (match[3] is not None and '.' in match[2]):
            raise ValueError(f"Invalid coordinate {value!r}")
        major, minutes, seconds = float(match[1]), float(match[2]), float(match[3] or 0)
        if minutes >= 60 or seconds >= 60:
            raise ValueError(f"Invalid minutes or seconds in {value!r}")
        angle = dms_dd(major, minutes, seconds)
    if hours:
        if not 0 <= angle <= 24:
            raise ValueError(f"Right ascension outside 0–24 hours: {value!r}")
        return (angle % 24) * 15
    if not -90 <= angle <= 90:
        raise ValueError(f"Declination outside ±90°: {value!r}")
    return angle


def parse_ra(ra_str):
    """Convert decimal hours, HH:MM[:SS] or h/m/s notation to degrees."""
    return _parse_angle(ra_str, hours=True)


def parse_dec(dec_str):
    """Convert decimal degrees, ±DD:MM[:SS] or degree/minute/second notation."""
    return _parse_angle(dec_str, hours=False)


_RECTANGLE = re.compile(
    rf"""({_NUMBER})\s*([°'"]?)\s*[xX×]\s*({_NUMBER})\s*([°'"]?)""")
_UNITS_PER_DEGREE = {'°': 1, "'": 60, '"': 3600}


def parse_fov_dimensions(fov_str):
    """Rectangles in degrees. One unit applies to both axes, absent units mean arcminutes."""
    dimensions = []
    if not isinstance(fov_str, str):
        return dimensions
    for part in fov_str.translate(_MARKS).split(','):
        match = _RECTANGLE.fullmatch(part.strip())
        if not match:
            continue
        x, unit_x, y, unit_y = match.groups()
        width = float(x) / _UNITS_PER_DEGREE[unit_x or unit_y or "'"]
        height = float(y) / _UNITS_PER_DEGREE[unit_y or unit_x or "'"]
        if 0 < width < math.inf and 0 < height < math.inf:
            dimensions.append((width, height))
    return dimensions


def parse_fov(fov_str):
    """Return one area in square arcminutes per rectangular field."""
    return [(width * 60) * (height * 60)
            for width, height in parse_fov_dimensions(fov_str)]


def calculate_total_area(fov_str):
    """Sum rectangular fields in square arcminutes."""
    return sum(parse_fov(fov_str))
