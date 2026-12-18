"""
Celestial body calculations (sun, moon) for astronomical observations.

This module provides both standard and high-precision astronomical calculations
with configurable precision modes and graceful fallback capabilities.
"""

import math
from datetime import datetime, time, timedelta
from functools import lru_cache
import logging
from typing import Optional, Dict, Any, Union, List, Tuple
from .time_utils import UTC, as_utc, calculate_julian_date, get_local_timezone, localize

# Set up logger for this module
logger = logging.getLogger(__name__)

# Import precision modules
try:
    from .precision.config import should_use_high_precision, log_precision_fallback
    
    def _get_effective_precision_mode(precision_mode):
        """Get the effective precision mode based on configuration and request"""
        if precision_mode == 'auto' or precision_mode is None:
            return 'high' if should_use_high_precision() else 'standard'
        return precision_mode
    from .precision.high_precision import (
        calculate_high_precision_lst,
        calculate_high_precision_sun_position,
        calculate_high_precision_moon_position,
        calculate_high_precision_moon_phase
    )
    from .precision.atmospheric import apply_atmospheric_refraction
    PRECISION_AVAILABLE = True
except ImportError as e:
    logger.debug("High-precision modules not available: %s", e)
    PRECISION_AVAILABLE = False

    def _get_effective_precision_mode(precision_mode):
        return 'standard'


def calculate_lst(dt, observer_lon: float, precision_mode: Optional[str] = None) -> float:
    """
    Calculate Local Sidereal Time with configurable precision
    
    Args:
        dt: Datetime object (UTC)
        observer_lon: Observer longitude in radians
        precision_mode: Override precision mode ('standard', 'high', 'auto', None)
        
    Returns:
        Local Sidereal Time in radians
    """
    # Try high-precision calculation if available and enabled
    if PRECISION_AVAILABLE and should_use_high_precision(precision_mode):
        try:
            # Convert longitude from radians to degrees for high-precision function
            observer_lon_deg = math.degrees(observer_lon)
            lst_hours = calculate_high_precision_lst(as_utc(dt), observer_lon_deg)
            # Convert from hours to radians
            return (lst_hours * 15.0 * math.pi / 180.0) % (2 * math.pi)
        except Exception as e:
            if PRECISION_AVAILABLE:
                log_precision_fallback('LST', e)
    
    # Standard implementation (original code)
    return _calculate_standard_lst(as_utc(dt), observer_lon)


@lru_cache(maxsize=2048)
def _calculate_standard_lst(dt, observer_lon: float) -> float:
    """Mean sidereal time, keyed by UTC and longitude for repeated tracks."""
    jd = calculate_julian_date(dt)
    t = (jd - 2451545.0) / 36525
    
    gst = 280.46061837 + 360.98564736629 * (jd - 2451545.0) + 0.000387933 * t**2 - t**3/38710000
    gst = math.radians(gst % 360)
    
    lst = gst + observer_lon
    return lst % (2 * math.pi)


def _horizontal_coordinates(ra, dec, latitude, lst):
    """Horizontal degrees from equatorial radians, north = 0°, east = 90°."""
    hour_angle = lst - ra
    sin_lat, cos_lat = math.sin(latitude), math.cos(latitude)
    sin_dec, cos_dec = math.sin(dec), math.cos(dec)
    equator = cos_dec * math.cos(hour_angle)
    up = sin_dec * sin_lat + equator * cos_lat
    north = sin_dec * cos_lat - equator * sin_lat
    east = -cos_dec * math.sin(hour_angle)
    alt = math.asin(max(-1.0, min(1.0, up)))
    az = math.atan2(east, north) if abs(north) + abs(east) > 1e-12 else 0.0
    return math.degrees(alt), math.degrees(az) % 360.0


def calculate_sun_position(dt, precision_mode: Optional[str] = None) -> tuple:
    """Geometric Sun altitude and azimuth in degrees at the active site."""
    from config.settings import OBSERVER
    high = PRECISION_AVAILABLE and should_use_high_precision(precision_mode)
    return _solar_position(as_utc(dt), OBSERVER.lat, OBSERVER.lon, high)


@lru_cache(maxsize=2048)
def _solar_position(dt, latitude, longitude, high):
    """Compute each solar sample only once for all targets at the same site."""
    if high:
        try:
            # The auxiliary ephemeris returns the true geometric ecliptic
            # longitude in mean equatorial coordinates, so include light
            # aberration, nutation and the offset of the true equinox.
            coords = calculate_high_precision_sun_position(dt + timedelta(seconds=69.184))
            ra, dec = math.radians(coords['ra']), math.radians(coords['dec'])
            psi, eps, deps = _nutation(calculate_julian_date(dt)-2451545.)
            x = math.cos(ra)*math.cos(dec)
            y, z = _rotate(math.sin(ra)*math.cos(dec), math.sin(dec), -eps)
            radius = coords['distance']
            x, y = _rotate(x, y, psi - math.radians(20.49/3600)/radius)
            y, z = _rotate(y, z, eps+deps)
            lst = calculate_lst(dt, longitude, 'high') + psi*math.cos(eps+deps)
            alt, az = _horizontal_coordinates(
                math.atan2(y,x), math.atan2(z, math.hypot(x,y)), latitude, lst)
            return alt - 8.794/3600*math.cos(math.radians(alt))/radius, az
        except Exception as exc:
            log_precision_fallback('sun_position', exc)

    n = calculate_julian_date(dt) - 2451545.0
    lon = _sun_longitude(n)
    epsilon = math.radians(23.439 - 0.00000036 * n)
    ra = math.atan2(math.cos(epsilon) * math.sin(lon), math.cos(lon))
    dec = math.asin(math.sin(epsilon) * math.sin(lon))
    alt, az = _horizontal_coordinates(ra, dec, latitude, _calculate_standard_lst(dt, longitude))
    # Solar horizontal parallax approaches 8.8 arcseconds at the horizon.
    return alt - 8.794/3600*math.cos(math.radians(alt)), az


def _sun_longitude(n):
    """USNO approximate ecliptic longitude in radians for days since J2000."""
    mean_lon = math.radians((280.459 + 0.98564736 * n) % 360)
    g = math.radians((357.529 + 0.98560028 * n) % 360)
    return mean_lon + math.radians(1.915 * math.sin(g) + 0.020 * math.sin(2 * g))


@lru_cache(maxsize=2048)
def _catalog_position(ra, dec, name, day):
    """Precess a J2000 target once per UTC day. Also approximate daily aberration and nutation."""
    epoch = datetime.combine(day, time(12), tzinfo=UTC)
    ra, dec = validate_catalog_coordinates(ra, dec, name)
    ra, dec = apply_proper_motion_correction(ra, dec, epoch, name)
    ra, dec = apply_precession_correction(ra, dec, epoch)
    # First-order annual aberration using the velocity direction of Earth.
    # Work in Cartesian coordinates to remain well conditioned near the poles.
    days = calculate_julian_date(epoch) - 2451545.0
    psi, eps, deps = _nutation(days)
    sun = _sun_longitude(days)
    k = math.radians(20.49552 / 3600)
    x = math.cos(ra)*math.cos(dec) + k*math.sin(sun)
    v = -k * math.cos(sun)
    y = math.sin(ra)*math.cos(dec) + v*math.cos(eps)
    z = math.sin(dec) + v*math.sin(eps)
    # Rotate through the ecliptic to the true equator, then subtract
    # the equation of the equinoxes because calculate_lst returns GMST.
    y, z = _rotate(y, z, -eps)
    x, y = _rotate(x, y, psi)
    y, z = _rotate(y, z, eps + deps)
    return (math.atan2(y, x)-psi*math.cos(eps+deps)) % math.tau, math.atan2(z, math.hypot(x, y))


def _rotate(x, y, a):
    c, s = math.cos(a), math.sin(a)
    return c*x - s*y, s*x + c*y


@lru_cache(maxsize=256)
def _nutation(days):
    """Four dominant nutation terms. Return dψ, mean ε and dε in radians."""
    t = days / 36525
    node = math.radians(125.04452 - 1934.136261*t)
    sun2 = math.radians(2*(280.4665 + 36000.7698*t))
    moon2 = math.radians(2*(218.3165 + 481267.8813*t))
    dpsi = (-17.20*math.sin(node) - 1.32*math.sin(sun2)
            - 0.23*math.sin(moon2) + 0.21*math.sin(2*node))
    deps = (9.20*math.cos(node) + 0.57*math.cos(sun2)
            + 0.10*math.cos(moon2) - 0.09*math.cos(2*node))
    return math.radians(dpsi/3600), math.radians(23.43929111-0.013004167*t), math.radians(deps/3600)


def calculate_altaz(obj, dt):
    """Return apparent altitude and north-through-east azimuth in degrees."""
    from config.settings import OBSERVER
    dt = as_utc(dt)
    ra, dec = _catalog_position(obj.ra, obj.dec, getattr(obj, 'name', ''), dt.date())
    altitude, azimuth = _horizontal_coordinates(
        ra, dec, OBSERVER.lat, calculate_lst(dt, OBSERVER.lon)
    )
    if altitude >= -1.0:
        altitude = apply_enhanced_atmospheric_refraction(
            altitude, getattr(OBSERVER, 'elevation', 0.0)
        )
    return altitude, azimuth


def validate_catalog_coordinates(ra, dec, obj):
    """
    Validate and correct catalog coordinates for reference frame issues
    
    Args:
        ra, dec: Input coordinates in radians
        obj: CelestialObject for context
        
    Returns:
        (ra_corrected, dec_corrected) in radians
    """
    if abs(dec) > math.pi / 2:
        name = getattr(obj, 'name', obj)
        logger.warning("Invalid declination for %s: %.2f°", name, math.degrees(dec))
        dec = max(-math.pi / 2, min(math.pi / 2, dec))
    return ra % (2 * math.pi), dec


def apply_proper_motion_correction(ra, dec, dt, obj):
    """
    Apply proper motion corrections for nearby bright stars
    
    Args:
        ra, dec: Coordinates in radians (J2000.0 epoch)
        dt: Observation datetime
        obj: CelestialObject
        
    Returns:
        (ra_corrected, dec_corrected) in radians
    """
    from .time_utils import calculate_julian_date
    
    # Calculate years since J2000.0
    jd = calculate_julian_date(dt)
    years_since_j2000 = (jd - 2451545.0) / 365.25
    
    # Get object name for proper motion lookup
    obj_name = (obj if isinstance(obj, str) else getattr(obj, 'name', '')).lower()
    
    # Proper motion data for bright stars (mas/year)
    # Data from Hipparcos/Gaia catalogs
    proper_motions = {
        'sirius': {'pmra': -546.01, 'pmdec': -1223.08, 'parallax': 379.21},
        'vega': {'pmra': 200.94, 'pmdec': 286.23, 'parallax': 130.23},
        'arcturus': {'pmra': -1093.45, 'pmdec': -1999.40, 'parallax': 88.83},
        'capella': {'pmra': 75.52, 'pmdec': -426.89, 'parallax': 77.29},
        'rigel': {'pmra': 1.31, 'pmdec': 0.50, 'parallax': 3.78},
        'betelgeuse': {'pmra': 27.33, 'pmdec': 10.86, 'parallax': 4.51},
        'aldebaran': {'pmra': 62.78, 'pmdec': -189.36, 'parallax': 50.09},
        'spica': {'pmra': -42.50, 'pmdec': -31.73, 'parallax': 12.44},
        'antares': {'pmra': -12.11, 'pmdec': -23.30, 'parallax': 5.40},
        'fomalhaut': {'pmra': 328.95, 'pmdec': -164.67, 'parallax': 129.81},
        'polaris': {'pmra': 44.22, 'pmdec': -11.74, 'parallax': 7.56},
        'procyon': {'pmra': -714.59, 'pmdec': -1036.80, 'parallax': 284.56},
        'altair': {'pmra': 536.23, 'pmdec': 385.29, 'parallax': 194.95},
        'deneb': {'pmra': 2.01, 'pmdec': 1.85, 'parallax': 2.31},
        'regulus': {'pmra': -249.40, 'pmdec': 4.91, 'parallax': 42.09}
    }
    
    # Check if this star has known proper motion
    star_data = None
    for star_name, data in proper_motions.items():
        if obj_name.strip() == star_name:
            star_data = data
            break
    
    if star_data is None:
        # No proper motion data available, return original coordinates
        return ra, dec
    
    # Apply proper motion correction
    pmra_mas_per_year = star_data['pmra']  # milliarcseconds per year
    pmdec_mas_per_year = star_data['pmdec']
    
    # Convert proper motion from mas/year to radians
    pmra_rad_per_year = math.radians(pmra_mas_per_year / (3600.0 * 1000.0))
    pmdec_rad_per_year = math.radians(pmdec_mas_per_year / (3600.0 * 1000.0))
    
    # Apply proper motion correction
    # Note: RA proper motion needs to be divided by cos(dec) for spherical coordinates
    delta_ra = pmra_rad_per_year * years_since_j2000 / math.cos(dec)
    delta_dec = pmdec_rad_per_year * years_since_j2000
    
    ra_corrected = ra + delta_ra
    dec_corrected = dec + delta_dec
    
    # Normalize coordinates
    ra_corrected = ra_corrected % (2 * math.pi)
    dec_corrected = max(-math.pi/2, min(math.pi/2, dec_corrected))
    
    # Only log proper motion corrections for very significant changes (> 30 arcseconds)
    if abs(math.degrees(delta_ra)*3600) > 30.0 or abs(math.degrees(delta_dec)*3600) > 30.0:
        logging.info(f"Applied significant proper motion to {obj_name}: ΔRA={math.degrees(delta_ra)*3600:.1f}\", ΔDec={math.degrees(delta_dec)*3600:.1f}\"")
    
    return ra_corrected, dec_corrected


def apply_enhanced_atmospheric_refraction(altitude_deg, observer_elevation_m=0.0):
    """Approximate apparent altitude using Sæmundsson refraction in arcminutes."""
    if altitude_deg < -1.0 or altitude_deg >= 90.0:
        return altitude_deg
    corrected = altitude_deg + 10.3 / (altitude_deg + 5.11)
    arcminutes = max(0.0, 1.02 / math.tan(math.radians(corrected)))
    pressure_ratio = math.exp(-observer_elevation_m / 8400.0)
    return altitude_deg + arcminutes * pressure_ratio * (283.0 / 288.15) / 60.0


@lru_cache(maxsize=2048)
def _lunar_ecliptic(dt):
    """Geocentric longitude, latitude (radians) and distance (km).

    Leading terms of Meeus, Astronomical Algorithms, chapter 47. The sine
    coefficients here are degrees. Use the same longitude for phase and sky
    position so the two cannot drift apart.
    """
    # Lunar arguments are dynamical, unlike the UTC rotation clock.
    # Contemporary TT-UTC (since 2017) is adequate for this truncated theory.
    t = (calculate_julian_date(dt) - 2451545.0 + 69.184/86400) / 36525.0
    mean_lon = (218.3164477 + 481267.88123421 * t - 0.0015786 * t**2) % 360
    d = math.radians((297.8501921 + 445267.1114034 * t - 0.0018819 * t**2) % 360)
    sun = math.radians((357.5291092 + 35999.0502909 * t - 0.0001536 * t**2) % 360)
    moon = math.radians((134.9633964 + 477198.8675055 * t + 0.0087414 * t**2) % 360)
    f = math.radians((93.2720950 + 483202.0175233 * t - 0.0036539 * t**2) % 360)

    lon = (mean_lon + 6.289 * math.sin(moon) + 1.274 * math.sin(2*d - moon)
           + 0.658 * math.sin(2*d) + 0.214 * math.sin(2*moon)
           - 0.185 * math.sin(sun) - 0.114 * math.sin(2*f)
           + 0.059 * math.sin(2*d - 2*moon) + 0.057 * math.sin(2*d - sun - moon)
           + 0.053 * math.sin(2*d + moon) + 0.046 * math.sin(2*d - sun)
           - 0.041 * math.sin(sun - moon) - 0.035 * math.sin(d)
           - 0.030 * math.sin(sun + moon))
    lat = (5.128 * math.sin(f) + 0.281 * math.sin(moon + f)
           + 0.278 * math.sin(moon - f) + 0.173 * math.sin(2*d - f)
           + 0.055 * math.sin(2*d - moon + f) + 0.046 * math.sin(2*d - moon - f)
           + 0.033 * math.sin(2*d + f) + 0.017 * math.sin(2*moon + f))
    distance = (385001 - 20905 * math.cos(moon) - 3699 * math.cos(2*d - moon)
                - 2956 * math.cos(2*d) - 570 * math.cos(2*moon))
    # Extra terms from Meeus 47.A/B for the lunar orbit.
    sin, cos = math.sin, math.cos
    l = math.radians(mean_lon)
    a1 = math.radians(119.75 + 131.849*t)
    a2 = math.radians(53.09 + 479264.290*t)
    a3 = math.radians(313.45 + 481266.484*t)
    extra_lon = (15327*sin(2*d-2*f) - 12528*sin(moon+2*f) + 10980*sin(moon-2*f)
                 + 10675*sin(4*d-moon) + 10034*sin(3*moon) + 8548*sin(4*d-2*moon)
                 - 7888*sin(2*d+sun-moon) - 6766*sin(2*d+sun) - 5163*sin(d-moon)
                 + 4987*sin(d+sun) + 4036*sin(2*d-sun+moon) + 3994*sin(2*d+2*moon)
                 + 3861*sin(4*d) + 3665*sin(2*d-3*moon) - 2689*sin(sun-2*moon)
                 - 2602*sin(2*d-moon+2*f) + 2390*sin(2*d-sun-2*moon) - 2348*sin(d+moon)
                 + 2236*sin(2*d-2*sun) - 2120*sin(sun+2*moon) - 2069*sin(2*sun)
                 + 2048*sin(2*d-2*sun-moon) - 1773*sin(2*d+moon-2*f) - 1595*sin(2*d+2*f)
                 + 3958*sin(a1) + 1962*sin(l-f) + 318*sin(a2))
    extra_lat = (9266*sin(2*d+moon-f) + 8822*sin(2*moon-f) + 8216*sin(2*d-sun-f)
                 + 4324*sin(2*d-2*moon-f) + 4200*sin(2*d+moon+f)
                 - 3359*sin(2*d+sun-f) + 2463*sin(2*d-sun-moon+f)
                 + 2211*sin(2*d-sun+f) + 2065*sin(2*d-sun-moon-f)
                 - 1870*sin(sun-moon-f) + 1828*sin(4*d-moon-f) - 1794*sin(sun+f)
                 - 1749*sin(3*f) - 1565*sin(sun-moon+f) - 1491*sin(d+f)
                 - 1475*sin(sun+moon+f) - 1410*sin(sun+moon-f) - 1344*sin(sun-f)
                 - 1335*sin(d-f) + 1107*sin(3*moon+f) + 1021*sin(4*d-f)
                 - 2235*sin(l) + 382*sin(a3) + 175*sin(a1-f) + 175*sin(a1+f)
                 + 127*sin(l-moon) - 115*sin(l+moon))
    extra_distance = (48.888*cos(sun) - 3.149*cos(2*f) + 246.158*cos(2*d-2*moon)
                      - 152.138*cos(2*d-sun-moon) - 170.733*cos(2*d+moon)
                      - 204.586*cos(2*d-sun) - 129.620*cos(sun-moon)
                      + 108.743*cos(d) + 104.755*cos(sun+moon))
    return (math.radians(lon + extra_lon*1e-6), math.radians(lat + extra_lat*1e-6),
            distance + extra_distance)


def calculate_moon_phase(dt):
    """Geocentric longitude cycle, increasing from new (0) through full (0.5)."""
    dt = as_utc(dt)
    lon, _, _ = _lunar_ecliptic(dt)
    sun_lon = _sun_longitude(calculate_julian_date(dt) - 2451545.0)
    return ((lon - sun_lon) % math.tau) / math.tau


def calculate_moon_illumination(dt):
    """Illuminated fraction based on the Sun–Moon–Earth phase angle."""
    dt = as_utc(dt)
    _, lat, distance = _lunar_ecliptic(dt)
    elongation_cos = math.cos(lat) * math.cos(math.tau * calculate_moon_phase(dt))
    days = calculate_julian_date(dt) - 2451545.0
    g = math.radians(357.529 + 0.98560028*days)
    sun_km = 149597870.7 * (1.00014 - 0.01671*math.cos(g) - 0.00014*math.cos(2*g))
    ratio = distance/sun_km
    phase_cos = (ratio-elongation_cos) / math.sqrt(1 + ratio*ratio - 2*ratio*elongation_cos)
    return max(0.0, min(1.0, (1 + phase_cos)/2))


def _lunar_equatorial(dt):
    """True equator of date, radians and geocentric distance in km."""
    lon, lat, distance = _lunar_ecliptic(dt)
    psi, eps, deps = _nutation(calculate_julian_date(dt) - 2451545.0)
    x = math.cos(lon + psi)*math.cos(lat)
    y, z = _rotate(math.sin(lon + psi)*math.cos(lat), math.sin(lat), eps + deps)
    return math.atan2(y, x) % math.tau, math.atan2(z, math.hypot(x, y)), distance


@lru_cache(maxsize=2048)
def _lunar_observer(dt, latitude, longitude, elevation):
    """Subtract the WGS84 observer vector in the local east/north/up frame."""
    ra, dec, distance = _lunar_equatorial(dt)
    psi, eps, deps = _nutation(calculate_julian_date(dt) - 2451545.0)
    lst = calculate_lst(dt, longitude) + psi*math.cos(eps+deps)
    alt, az = _horizontal_coordinates(ra, dec, latitude, lst)
    h, a = math.radians(alt), math.radians(az)
    sin_phi, cos_phi = math.sin(latitude), math.cos(latitude)
    e2 = 0.00669437999014
    n = 6378.137 / math.sqrt(1 - e2*sin_phi**2)
    east = distance * math.cos(h)*math.sin(a)
    north = distance * math.cos(h)*math.cos(a) + n*e2*sin_phi*cos_phi
    up = distance * math.sin(h) - n*(1-e2*sin_phi**2) - elevation/1000
    proj = math.hypot(east, north)
    return (math.degrees(math.atan2(up, proj)), math.degrees(math.atan2(east, north)) % 360,
            math.hypot(up, proj))


def _observer_moon(dt):
    from config.settings import OBSERVER
    elevation = getattr(OBSERVER, 'elevation', 0.)
    return _lunar_observer(as_utc(dt), OBSERVER.lat, OBSERVER.lon, elevation)


def calculate_moon_position(dt, *, refraction=True):
    """Topocentric lunar centre, altitude and azimuth in degrees."""
    from config.settings import OBSERVER
    alt, az, _ = _observer_moon(dt)
    if refraction:
        alt = apply_enhanced_atmospheric_refraction(alt, getattr(OBSERVER, 'elevation', 0.))
    return alt, az


def moon_upper_limb_altitude(dt):
    """USNO rise/set convention. Topocentric coordinates already include parallax."""
    alt, _, distance = _observer_moon(dt)
    semidiameter = math.degrees(math.asin(1737.4/distance))
    return alt + semidiameter + 34/60


def calculate_moon_interference_radius(moon_phase, obj_magnitude, sky_brightness):
    """
    Calculate the radius of moon interference based on multiple factors.
    
    Parameters:
    - moon_phase: 0-1 where 0=new moon, 0.5=full moon
    - obj_magnitude: Visual magnitude of the object
    - sky_brightness: Bortle scale (1-9)
    
    Returns:
    - Interference radius in degrees
    """
    # Base radius calculation based on moon phase
    if moon_phase >= 0.875 or moon_phase <= 0.125:  # New Moon ±0.125
        base_radius = 20
    elif 0.375 <= moon_phase <= 0.625:  # Full Moon ±0.125
        base_radius = 60
    elif 0.25 <= moon_phase < 0.375 or 0.625 < moon_phase <= 0.75:  # Quarter Moons
        base_radius = 40
    else:  # Crescent Moons
        base_radius = 30
    
    # Magnitude factor (fainter objects are more affected)
    # Normalize magnitude to a factor between 1.0 and 2.0
    # mag_factor = min(2.0, max(1.0, obj_magnitude / 8.0))
    mag_factor = min(2.0, max(1.0, (obj_magnitude / 8.0))) if obj_magnitude is not None else 2.0
    
    # Sky brightness factor (light pollution makes moon interference worse)
    # In Bortle 9 skies, interference is much more significant
    sky_factor = (sky_brightness / 5.0) ** 1.5  # Exponential effect for high Bortle
    
    # Calculate final radius
    radius = base_radius * mag_factor * sky_factor
    
    # Ensure minimum and maximum reasonable values
    # Maximum increased for very bright moon in light-polluted skies
    radius = min(90.0, max(15.0, radius))
    
    return radius


def is_near_moon(obj_alt, obj_az, moon_alt, moon_az, obj_magnitude, dt):
    """
    Enhanced moon proximity check taking into account moon phase and object brightness.
    """
    # Skip check if moon is below horizon
    if moon_alt < 0:
        return False
    
    # Import here to avoid circular imports during refactoring
    from config.settings import BORTLE_INDEX
    
    # Calculate moon phase
    moon_phase = calculate_moon_phase(dt)
    
    # Calculate interference radius based on conditions
    radius = calculate_moon_interference_radius(
        moon_phase=moon_phase,
        obj_magnitude=obj_magnitude,
        sky_brightness=BORTLE_INDEX
    )
    
    # Convert coordinates to radians
    obj_alt = math.radians(90 - obj_alt)    # Convert to co-latitude
    obj_az = math.radians(obj_az)
    moon_alt = math.radians(90 - moon_alt)  # Convert to co-latitude
    moon_az = math.radians(moon_az)
    
    # Calculate angular separation using spherical trig
    dlon = moon_az - obj_az
    cos_d = (math.cos(moon_alt) * math.cos(obj_alt) +
             math.sin(moon_alt) * math.sin(obj_alt) * math.cos(dlon))
    cos_d = min(1.0, max(-1.0, cos_d))  # Ensure value is in valid range
    
    # Convert to degrees
    separation = math.degrees(math.acos(cos_d))
    
    return separation < radius


def get_moon_phase_icon(phase):
    """
    Get moon phase icon and name based on phase value.
    Phase is a decimal from 0.0 to 1.0, where:
    0.0 = New Moon
    0.5 = Full Moon
    1.0 = New Moon (completing the cycle)
    
    The phase represents the progression through the lunar cycle:
    - 0.0 to 0.5: Waxing (increasing illumination)
    - 0.5 to 1.0: Waning (decreasing illumination)
    """
    # Normalize phase to [0, 1] range
    phase = phase % 1.0
    
    if phase < 0.03125 or phase >= 0.96875:  # New Moon ±1/32
        return "🌑", "New Moon"
    elif phase < 0.21875:  # Waxing Crescent (1/32 to 7/32)
        return "🌒", "Waxing Crescent"
    elif phase < 0.28125:  # First Quarter (7/32 to 9/32)
        return "🌓", "First Quarter"
    elif phase < 0.46875:  # Waxing Gibbous (9/32 to 15/32)
        return "🌔", "Waxing Gibbous"
    elif phase < 0.53125:  # Full Moon (15/32 to 17/32)
        return "🌕", "Full Moon"
    elif phase < 0.71875:  # Waning Gibbous (17/32 to 23/32)
        return "🌖", "Waning Gibbous"
    elif phase < 0.78125:  # Last Quarter (23/32 to 25/32)
        return "🌗", "Last Quarter"
    else:  # Waning Crescent (25/32 to 31/32)
        return "🌘", "Waning Crescent"


# Phase 2: Enhanced coordinate transformation and twilight functions

def calculate_altaz_precise(dt, observer_lat, observer_lon, ra, dec, precision_mode=None, include_refraction=True):
    """
    Calculate altitude and azimuth coordinates with optional high precision.
    
    This function provides coordinate transformation from equatorial (RA/Dec) to 
    horizontal (Alt/Az) coordinates with configurable precision and atmospheric corrections.
    
    Args:
        dt: UTC datetime for the observation
        observer_lat: Observer latitude in radians
        observer_lon: Observer longitude in radians
        ra: Right ascension in radians
        dec: Declination in radians
        precision_mode: Optional precision mode ('standard', 'high', 'auto')
        include_refraction: Whether to apply atmospheric refraction corrections
        
    Returns:
        Dictionary with altitude/azimuth coordinates or tuple for standard mode
    """
    # Determine effective precision mode
    effective_mode = _get_effective_precision_mode(precision_mode)
    
    if effective_mode == 'high':
        try:
            from .precision.high_precision import calculate_precise_altaz
            return calculate_precise_altaz(dt, observer_lat, observer_lon, ra, dec, include_refraction)
        except ImportError as e:
            logger.warning("High-precision modules not available: %s", e)
            # Fall back to standard calculation
    
    # Standard calculation (simplified)
    lst = calculate_lst(dt, observer_lon, precision_mode='standard')
    hour_angle = lst - ra
    
    # Basic spherical trigonometry
    sin_alt = (math.sin(dec) * math.sin(observer_lat) + 
               math.cos(dec) * math.cos(observer_lat) * math.cos(hour_angle))
    altitude = math.asin(max(-1.0, min(1.0, sin_alt)))
    
    cos_alt = math.cos(altitude)
    if abs(cos_alt) < 1e-10:
        azimuth = 0.0
    else:
        sin_az = -math.sin(hour_angle) * math.cos(dec) / cos_alt
        cos_az = (math.sin(dec) - math.sin(altitude) * math.sin(observer_lat)) / (cos_alt * math.cos(observer_lat))
        azimuth = math.atan2(sin_az, cos_az)
        azimuth = azimuth % (2 * math.pi)
    
    # Apply basic atmospheric refraction if requested
    if include_refraction and altitude > math.radians(-1.0):
        # Simple refraction approximation
        altitude_deg = math.degrees(altitude)
        if altitude_deg > 5:
            refraction_arcmin = 1.02 / math.tan(math.radians(altitude_deg + 10.3/(altitude_deg + 5.11)))
            altitude += math.radians(refraction_arcmin / 60.0)
    
    return {
        'altitude': altitude,
        'azimuth': azimuth,
        'altitude_geometric': altitude,
        'hour_angle': hour_angle
    }


TWILIGHT_ALTITUDES = {'civil': -6.0, 'nautical': -12.0, 'astronomical': -18.0}


class NoSolarEventError(RuntimeError):
    """The Sun does not cross the chosen altitude during this observing night."""


def _solar_crossing(start, end, latitude, longitude, altitude, rising, precision_mode):
    """Find a directed altitude crossing in a bounded UTC interval."""
    high = PRECISION_AVAILABLE and should_use_high_precision(precision_mode)

    def above(instant):
        return _solar_position(instant, latitude, longitude, high)[0] >= altitude

    left = start
    was_above = above(left)
    while left < end:
        right = min(left + timedelta(minutes=5), end)
        is_above = above(right)
        if was_above != is_above and is_above == rising:
            # Return the first instant on the new side of the crossing.
            while right - left > timedelta(microseconds=1):
                mid = left + (right - left) / 2
                if above(mid) == rising:
                    right = mid
                else:
                    left = mid
            return right
        left, was_above = right, is_above
    direction = 'rising' if rising else 'setting'
    raise NoSolarEventError(
        f"No {direction} solar crossing at {altitude:g}° between {start} and {end}."
    )


def solar_night(date, altitude, precision_mode=None):
    """Return local dusk and dawn for a site's evening date and solar altitude.

    Localise both noons independently. The intervening night can include a
    missing or repeated civil hour, so search only on the UTC timeline.
    """
    from config.settings import OBSERVER
    zone = get_local_timezone()
    if isinstance(date, datetime):
        if date.tzinfo is not None:
            date = date.astimezone(zone)
        date = date.date()

    def noon(day):
        return localize(datetime.combine(day, time(12)), zone).astimezone(UTC)

    start = noon(date)
    end = noon(date + timedelta(days=1))
    dusk = _solar_crossing(start, end, OBSERVER.lat, OBSERVER.lon, altitude, False, precision_mode)
    dawn = _solar_crossing(dusk, end, OBSERVER.lat, OBSERVER.lon, altitude, True, precision_mode)
    return dusk.astimezone(zone), dawn.astimezone(zone)


def find_configured_twilight(date, precision_mode=None):
    """Find configured dusk and following dawn for the given local evening."""
    from config.settings import TWILIGHT_TYPE
    if TWILIGHT_TYPE not in TWILIGHT_ALTITUDES:
        raise ValueError(f"Invalid twilight type: {TWILIGHT_TYPE}")
    return solar_night(date, TWILIGHT_ALTITUDES[TWILIGHT_TYPE], precision_mode)


def observing_night(now):
    """Return the full ongoing observing night, or the next one after dawn."""
    local = localize(now)
    if local.hour < 12:
        try:
            previous = find_configured_twilight(local.date() - timedelta(days=1))
        except NoSolarEventError:
            pass  # The first night after midnight sun may start this evening.
        else:
            if as_utc(local) < as_utc(previous[1]):
                return previous
    return find_configured_twilight(local.date())


def find_astronomical_twilight(date):
    """Legacy alias for the configured twilight calculation."""
    return find_configured_twilight(date)


def find_twilight(dt, observer_lat, observer_lon, twilight_type='civil', event_type='sunset', precision_mode=None):
    """Find one twilight event in UTC, using the supplied coordinates in radians.

    The date identifies the local solar day. Anchor the search at mean solar
    noon for this longitude, independent of the configured observing site.
    """
    if twilight_type not in TWILIGHT_ALTITUDES:
        raise ValueError(f"Invalid twilight type: {twilight_type}")
    if event_type not in ('sunrise', 'sunset', 'dawn', 'dusk'):
        raise ValueError(f"Invalid event type: {event_type}")
    day = dt.date() if isinstance(dt, datetime) else dt
    noon = datetime.combine(day, time(12), tzinfo=UTC) - timedelta(minutes=4 * math.degrees(observer_lon))
    rising = event_type in ('sunrise', 'dawn')
    start = noon - timedelta(days=1) if rising else noon
    return _solar_crossing(
        start, start + timedelta(days=1), observer_lat, observer_lon,
        TWILIGHT_ALTITUDES[twilight_type], rising, precision_mode,
    )


def transform_coordinates(dt, observer_lat, observer_lon, input_coords, input_system, output_system, 
                         precision_mode=None, include_corrections=True):
    """
    Transform between different astronomical coordinate systems with optional high precision.
    
    This function provides coordinate transformations between equatorial, horizontal,
    and other coordinate systems with configurable precision and corrections.
    
    Args:
        dt: UTC datetime for the transformation
        observer_lat: Observer latitude in radians
        observer_lon: Observer longitude in radians
        input_coords: Input coordinates dictionary
        input_system: Input coordinate system ('equatorial', 'horizontal', 'ecliptic')
        output_system: Output coordinate system ('equatorial', 'horizontal', 'ecliptic')
        precision_mode: Optional precision mode ('standard', 'high', 'auto')
        include_corrections: Whether to include atmospheric refraction and parallax
        
    Returns:
        Dictionary with transformed coordinates
    """
    # Determine effective precision mode
    effective_mode = _get_effective_precision_mode(precision_mode)
    
    if effective_mode == 'high':
        try:
            from .precision.high_precision import calculate_precise_coordinate_transformation
            return calculate_precise_coordinate_transformation(
                dt, observer_lat, observer_lon, input_coords, input_system, output_system, include_corrections
            )
        except ImportError as e:
            logger.warning("High-precision modules not available: %s", e)
            # Fall back to standard calculation
    
    # Standard coordinate transformation (basic implementation)
    if input_system == output_system:
        return input_coords.copy()
    
    if input_system == 'equatorial' and output_system == 'horizontal':
        ra = input_coords['ra']
        dec = input_coords['dec']
        return calculate_altaz_precise(dt, observer_lat, observer_lon, ra, dec, 
                             precision_mode='standard', include_refraction=include_corrections)
    
    elif input_system == 'horizontal' and output_system == 'equatorial':
        # Basic horizontal to equatorial transformation
        altitude = input_coords['altitude']
        azimuth = input_coords['azimuth']
        
        lst = calculate_lst(dt, observer_lon, precision_mode='standard')
        
        # Basic spherical trigonometry (reverse transformation)
        sin_dec = (math.sin(altitude) * math.sin(observer_lat) + 
                  math.cos(altitude) * math.cos(observer_lat) * math.cos(azimuth))
        dec = math.asin(max(-1.0, min(1.0, sin_dec)))
        
        cos_dec = math.cos(dec)
        if abs(cos_dec) < 1e-10:
            hour_angle = 0.0
        else:
            sin_ha = -math.sin(azimuth) * math.cos(altitude) / cos_dec
            cos_ha = (math.sin(altitude) - math.sin(dec) * math.sin(observer_lat)) / (cos_dec * math.cos(observer_lat))
            hour_angle = math.atan2(sin_ha, cos_ha)
        
        ra = lst - hour_angle
        ra = ra % (2 * math.pi)
        
        return {
            'ra': ra,
            'dec': dec,
            'hour_angle': hour_angle
        }
    
    else:
        raise ValueError(f"Transformation from {input_system} to {output_system} not implemented in standard mode")


def normalize_ra(ra: float) -> float:
    """Normalize RA to 0-360 range"""
    return ra % 360


def get_dso_color_and_category(obj: Dict, use_colors: bool = True) -> Tuple[str, str]:
    """Get color and category name for a DSO object"""
    if not use_colors:
        return '#FF0000', 'Deep Sky Objects'
    
    category = obj.get("category", "unknown").lower()
    
    if any(x in category for x in ['galaxy']):
        return '#4682B4', 'Galaxies'
    elif any(x in category for x in ['nebula']):
        return '#BA55D3', 'Nebulae'  
    elif any(x in category for x in ['cluster']):
        return '#FFA500', 'Clusters'
    else:
        return '#FF8C00', 'Other Objects'


def separate_stars_and_dso(objects: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
    """Separate star objects from actual deep sky objects"""
    stars_in_objects = []
    actual_dso = []
    
    for obj in objects:
        category = obj.get("category", "").lower()
        obj_type = obj.get("type", "").lower()
        
        if "star" in category or obj_type == "star":
            stars_in_objects.append(obj)
        else:
            actual_dso.append(obj)
    
    return stars_in_objects, actual_dso 

def apply_precession_correction(ra_j2000, dec_j2000, dt):
    """Rotate J2000 radians to the mean equator of date (IAU 1976)."""
    t = (calculate_julian_date(dt) - 2451545.0) / 36525.0
    # NASA GEONS Mathematical Specifications, equations 3.2-10 to 3.2-12.
    zeta = math.radians((2306.2181 + (0.30188 + 0.017998 * t) * t) * t / 3600)
    z = math.radians((2306.2181 + (1.09468 + 0.018203 * t) * t) * t / 3600)
    theta = math.radians((2004.3109 - (0.42665 + 0.041833 * t) * t) * t / 3600)
    x = math.cos(dec_j2000) * math.cos(ra_j2000 + zeta)
    y = math.cos(dec_j2000) * math.sin(ra_j2000 + zeta)
    s = math.sin(dec_j2000)
    x_new = math.cos(theta) * x - math.sin(theta) * s
    z_new = math.sin(theta) * x + math.cos(theta) * s
    return (math.atan2(y, x_new) + z) % math.tau, math.atan2(z_new, math.hypot(x_new, y))


def apply_nutation_correction(ra, dec, dt):
    """
    Apply nutation correction for higher accuracy
    
    Args:
        ra: Right ascension in radians
        dec: Declination in radians  
        dt: Observation datetime (UTC)
        
    Returns:
        (ra_corrected, dec_corrected) in radians
    """
    from .time_utils import calculate_julian_date
    
    # Calculate time since J2000.0
    jd = calculate_julian_date(dt)
    T = (jd - 2451545.0) / 36525.0
    
    # Calculate lunar ascending node longitude
    omega = 125.04452 - 1934.136261 * T + 0.0020708 * T * T + T * T * T / 450000.0
    omega_rad = math.radians(omega % 360.0)
    
    # Calculate Sun's mean longitude
    L = 280.4665 + 36000.7698 * T
    L_rad = math.radians(L % 360.0)
    
    # Nutation in longitude and obliquity (simplified)
    delta_psi = -17.20 * math.sin(omega_rad) - 1.32 * math.sin(2 * L_rad)  # arcseconds
    delta_epsilon = 9.20 * math.cos(omega_rad) + 0.57 * math.cos(2 * L_rad)  # arcseconds
    
    # Convert to radians
    delta_psi_rad = math.radians(delta_psi / 3600.0)
    delta_epsilon_rad = math.radians(delta_epsilon / 3600.0)
    
    # Mean obliquity of ecliptic
    epsilon_0 = 23.439291 - 0.0130042 * T - 0.00000164 * T * T + 0.00000504 * T * T * T
    epsilon_rad = math.radians(epsilon_0)
    
    # Apply nutation corrections (simplified)
    # Full implementation would require coordinate transformations
    delta_ra = delta_psi_rad * (math.cos(epsilon_rad) + math.sin(epsilon_rad) * math.sin(ra) * math.tan(dec))
    delta_dec = delta_psi_rad * math.sin(epsilon_rad) * math.cos(ra)
    
    return ra + delta_ra, dec + delta_dec 