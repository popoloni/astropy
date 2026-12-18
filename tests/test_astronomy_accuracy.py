#!/usr/bin/env python3
"""Astronomy accuracy test using astropy as ground truth"""

import sys
import os
import math
import pytz
from datetime import datetime, timedelta
from unittest.mock import patch

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import our functions
from astronomy import (
    calculate_julian_date, calculate_sun_position, calculate_moon_position,
    find_configured_twilight, find_visibility_window, calculate_visibility_duration,
)
from config import settings
from models import Observer, CelestialObject

# Import astropy for comparison
from astropy.time import Time
from astropy.coordinates import EarthLocation, AltAz, get_sun, get_body, SkyCoord
from astropy import units as u, __version__ as astropy_version
from astropy.utils import iers


def _location():
    observer = settings.OBSERVER
    return EarthLocation(lat=observer.lat_deg * u.deg,
                         lon=observer.lon_deg * u.deg,
                         height=observer.elevation * u.m)


def _horizontal(body, time, location):
    # Use the IERS data distributed with Astropy, even on offline machines.
    with iers.conf.set_temp("auto_download", False):
        return body.transform_to(AltAz(obstime=time, location=location))


def _measure_julian_date():
    """Test Julian Date calculation"""
    print("=== Testing Julian Date Calculation ===")
    
    test_dates = [
        datetime(2024, 1, 15, 12, 0, 0, tzinfo=pytz.UTC),
        datetime(2024, 7, 15, 12, 0, 0, tzinfo=pytz.UTC),
        datetime(2025, 6, 17, 14, 30, 0, tzinfo=pytz.UTC),
    ]
    
    errors = []
    for test_date in test_dates:
        our_jd = calculate_julian_date(test_date)
        astropy_time = Time(test_date)
        astropy_jd = astropy_time.jd
        error = abs(our_jd - astropy_jd)
        errors.append(error)
        
        print(f"Date: {test_date}")
        print(f"  Our JD:     {our_jd:.6f}")
        print(f"  Astropy JD: {astropy_jd:.6f}")
        print(f"  Error:      {error:.8f} days ({error*24*3600:.3f} seconds)")
    
    max_error = max(errors)
    avg_error = sum(errors) / len(errors)
    
    print(f"\nJulian Date Summary:")
    print(f"  Max error: {max_error:.8f} days ({max_error*24*3600:.3f} seconds)")
    print(f"  Avg error: {avg_error:.8f} days ({avg_error*24*3600:.3f} seconds)")
    
    return max_error < 1e-6, max_error, avg_error

def _measure_sun_position():
    """Test Sun position calculation"""
    print("\n=== Testing Sun Position Calculation ===")
    
    location = _location()
    
    test_dates = [
        datetime(2024, 1, 15, 12, 0, 0, tzinfo=pytz.UTC),
        datetime(2024, 7, 15, 12, 0, 0, tzinfo=pytz.UTC),
        datetime(2025, 6, 17, 14, 30, 0, tzinfo=pytz.UTC),
    ]
    
    errors = []
    for test_date in test_dates:
        our_alt, our_az = calculate_sun_position(test_date)
        
        astropy_time = Time(test_date)
        astropy_sun = get_sun(astropy_time)
        astropy_altaz = _horizontal(astropy_sun, astropy_time, location)
        astropy_alt = astropy_altaz.alt.degree
        astropy_az = astropy_altaz.az.degree
        
        # Calculate angular separation
        error = angular_separation(our_alt, our_az, astropy_alt, astropy_az)
        errors.append(error)
        
        print(f"Date: {test_date}")
        print(f"  Our Sun:     Alt={our_alt:.3f}°, Az={our_az:.3f}°")
        print(f"  Astropy Sun: Alt={astropy_alt:.3f}°, Az={astropy_az:.3f}°")
        print(f"  Error:       {error:.3f}° ({error*60:.1f} arcmin)")
    
    max_error = max(errors)
    avg_error = sum(errors) / len(errors)
    
    print(f"\nSun Position Summary:")
    print(f"  Max error: {max_error:.3f}° ({max_error*60:.1f} arcmin)")
    print(f"  Avg error: {avg_error:.3f}° ({avg_error*60:.1f} arcmin)")
    
    return max_error < 0.1, max_error, avg_error

def _measure_moon_position():
    """Test Moon position calculation"""
    print("\n=== Testing Moon Position Calculation ===")
    
    location = _location()
    
    test_dates = [
        datetime(2024, 1, 15, 12, 0, 0, tzinfo=pytz.UTC),
        datetime(2024, 7, 15, 12, 0, 0, tzinfo=pytz.UTC),
        datetime(2025, 6, 17, 14, 30, 0, tzinfo=pytz.UTC),
    ]
    
    errors = []
    for test_date in test_dates:
        our_alt, our_az = calculate_moon_position(test_date, refraction=False)
        
        astropy_time = Time(test_date)
        astropy_moon = get_body("moon", astropy_time, location)
        astropy_altaz = _horizontal(astropy_moon, astropy_time, location)
        astropy_alt = astropy_altaz.alt.degree
        astropy_az = astropy_altaz.az.degree
        
        # Calculate angular separation
        error = angular_separation(our_alt, our_az, astropy_alt, astropy_az)
        errors.append(error)
        
        print(f"Date: {test_date}")
        print(f"  Our Moon:     Alt={our_alt:.3f}°, Az={our_az:.3f}°")
        print(f"  Astropy Moon: Alt={astropy_alt:.3f}°, Az={astropy_az:.3f}°")
        print(f"  Error:        {error:.3f}° ({error*60:.1f} arcmin)")
    
    max_error = max(errors)
    avg_error = sum(errors) / len(errors)
    
    print(f"\nMoon Position Summary:")
    print(f"  Max error: {max_error:.3f}° ({max_error*60:.1f} arcmin)")
    print(f"  Avg error: {avg_error:.3f}° ({avg_error*60:.1f} arcmin)")
    
    # Both sides now measure the topocentric geometric centre in vacuum.
    return max_error < 0.02, max_error, avg_error


def angular_separation(alt1, az1, alt2, az2):
    """Calculate angular separation between two positions"""
    alt1_rad = math.radians(alt1)
    az1_rad = math.radians(az1)
    alt2_rad = math.radians(alt2)
    az2_rad = math.radians(az2)
    
    cos_sep = (math.sin(alt1_rad) * math.sin(alt2_rad) + 
               math.cos(alt1_rad) * math.cos(alt2_rad) * math.cos(az2_rad - az1_rad))
    cos_sep = max(-1.0, min(1.0, cos_sep))
    
    return math.degrees(math.acos(cos_sep))

def test_julian_date():
    passed, error, _ = _measure_julian_date()
    assert passed, f"Maximum Julian date error {error:.8f} days"


def test_sun_position():
    passed, error, _ = _measure_sun_position()
    assert passed, f"Maximum solar position error {error:.4f} degrees"


def test_moon_position():
    passed, error, _ = _measure_moon_position()
    assert passed, f"Maximum lunar position error {error:.4f} degrees"


def test_civil_twilight_at_clock_changes():
    """Bracket each Italian solar crossing independently in absolute time."""
    for lat, lon in ((43.521567, 11.486436), (45.516667, 9.216667)):
        with patch.multiple(settings, OBSERVER=Observer(lat, lon),
                            TIMEZONE="Europe/Rome", TWILIGHT_TYPE="civil"):
            for day in ("2026-03-28", "2026-06-21", "2026-10-24", "2026-12-17"):
                evening = datetime.fromisoformat(day).date()
                dusk, dawn = find_configured_twilight(evening)
                assert dusk.date() == evening
                assert dawn.date() == evening + timedelta(days=1)
                # Compare both sides of each expected crossing. A reversed
                # crossing, missed day, or stale UTC offset must fail.
                delta = timedelta(seconds=15)
                times = Time([dusk - delta, dusk + delta, dawn - delta, dawn + delta])
                alt = _horizontal(get_sun(times), times, _location()).alt.degree
                assert alt[0] > -6 > alt[1], (day, lat, dusk, alt)
                assert alt[2] < -6 < alt[3], (day, lat, dawn, alt)


def test_after_midnight_visibility_against_astropy():
    """Check rise, end and elapsed duration including the repeated October hour."""
    # Cavriglia, strict 315°–90° opening. All four targets first enter
    # after local midnight, including M81 before the autumn clock rollback.
    cases = (
        ("2026-03-28", "M39", 21.535, 48.433),
        ("2026-06-21", "M31", 0.712, 41.269),
        ("2026-10-24", "M81", 9.926, 69.067),
        ("2026-12-17", "M51", 13.497, 47.195),
    )
    with patch.multiple(settings, OBSERVER=Observer(43.521567, 11.486436),
                        TIMEZONE="Europe/Rome", TWILIGHT_TYPE="civil",
                        MIN_ALT=35, MAX_ALT=85, MIN_AZ=315, MAX_AZ=90):
        for day, name, ra, dec in cases:
            evening = datetime.fromisoformat(day).date()
            dusk, dawn = find_configured_twilight(evening)
            obj = CelestialObject(name, ra, dec)
            periods = find_visibility_window(obj, dusk, dawn, use_margins=False)
            assert len(periods) == 1, (name, periods)
            start, end = periods[0]
            assert start.date() == evening + timedelta(days=1)
            assert end == dawn
            # Compare apparent to apparent, then interpolate the altitude
            # crossing so neither result is quantized to a whole minute.
            utc_start = dusk.astimezone(pytz.UTC)
            minutes = math.ceil((dawn.astimezone(pytz.UTC) - utc_start).total_seconds() / 60)
            times = Time(utc_start) + u.Quantity(range(minutes), u.min)
            target = SkyCoord(ra=ra * u.hourangle, dec=dec * u.deg, frame="icrs")
            with iers.conf.set_temp("auto_download", False):
                altaz = target.transform_to(AltAz(
                    obstime=times, location=_location(), pressure=1010*u.hPa,
                    temperature=15*u.deg_C, obswl=0.55*u.micron))
            alt, az = altaz.alt.degree, altaz.az.degree
            visible = (alt >= 35) & (alt <= 85) & ((az >= 315) | (az <= 90))
            assert visible.any(), name
            i = int(visible.argmax())
            assert i > 0 and alt[i-1] < 35 <= alt[i]
            offset = i - 1 + (35-alt[i-1])/(alt[i]-alt[i-1])
            expected = utc_start + timedelta(minutes=float(offset))
            assert abs(start - expected) < timedelta(seconds=5), (name, start, expected)
            expected_s = (dawn.astimezone(pytz.UTC)-expected).total_seconds()
            assert abs(calculate_visibility_duration(periods)*3600-expected_s) < 5


def main():
    print("🌟 ASTRONOMY FUNCTION ACCURACY TESTING")
    print(f"Using Astropy v{astropy_version} as Ground Truth")
    print("="*60)
    
    results = []
    
    try:
        jd_passed, jd_max, jd_avg = _measure_julian_date()
        sun_passed, sun_max, sun_avg = _measure_sun_position()
        moon_passed, moon_max, moon_avg = _measure_moon_position()
        test_civil_twilight_at_clock_changes()
        test_after_midnight_visibility_against_astropy()
        
        results = [
            ("Julian Date", jd_passed, jd_max, jd_avg),
            ("Sun Position", sun_passed, sun_max, sun_avg),
            ("Moon Position", moon_passed, moon_max, moon_avg)
        ]
        
        print("\n" + "="*60)
        print("COMPREHENSIVE ACCURACY REPORT")
        print("="*60)
        
        for test_name, passed, max_err, avg_err in results:
            status = "✅ PASSED" if passed else "❌ FAILED"
            if test_name == "Julian Date":
                print(f"{test_name}: {status}")
                print(f"  Max error: {max_err:.8f} days ({max_err*24*3600:.3f} seconds)")
                print(f"  Avg error: {avg_err:.8f} days ({avg_err*24*3600:.3f} seconds)")
            else:
                print(f"{test_name}: {status}")
                print(f"  Max error: {max_err:.3f}° ({max_err*60:.1f} arcmin)")
                print(f"  Avg error: {avg_err:.3f}° ({avg_err*60:.1f} arcmin)")
        
        all_passed = all(result[1] for result in results)
        print(f"\nOverall: {'✅ ALL TESTS PASSED' if all_passed else '❌ SOME TESTS FAILED'}")
        
        # Generate detailed assessment
        print("\n" + "="*60)
        print("ACCURACY ASSESSMENT & RECOMMENDATIONS")
        print("="*60)
        
        print("\n📊 ACCURACY LEVELS:")
        print(f"Julian Date: {'✅ EXCELLENT' if jd_max < 1e-6 else '⚠️ NEEDS IMPROVEMENT'}")
        print(f"  - Sub-second accuracy achieved: {jd_max*24*3600:.3f}s max error")
        
        if sun_max < 0.1:
            sun_status = "✅ EXCELLENT"
        elif sun_max < 0.5:
            sun_status = "✅ GOOD"
        elif sun_max < 2.0:
            sun_status = "⚠️ ACCEPTABLE"
        else:
            sun_status = "❌ POOR"
        
        print(f"Sun Position: {sun_status}")
        print(f"  - Angular accuracy: {sun_max*60:.1f} arcmin max error")
        
        if moon_max < 0.5:
            moon_status = "✅ EXCELLENT"
        elif moon_max < 2.0:
            moon_status = "✅ GOOD"
        elif moon_max < 5.0:
            moon_status = "⚠️ ACCEPTABLE"
        else:
            moon_status = "❌ POOR"
            
        print(f"Moon Position: {moon_status}")
        print(f"  - Angular accuracy: {moon_max*60:.1f} arcmin max error")
        
        print("\n🔧 IMPROVEMENT RECOMMENDATIONS:")
        if sun_max > 0.5:
            print("- Sun Position: Consider implementing VSOP87 theory for higher accuracy")
        if moon_max > 2.0:
            print("- Moon Position: Consider implementing ELP2000 lunar theory")
        if sun_max > 0.1 or moon_max > 1.0:
            print("- Consider adding atmospheric refraction corrections")
            print("- Consider adding nutation and aberration corrections")
        
        print("\n📈 FUNCTION COVERAGE:")
        tested_functions = [
            "calculate_julian_date", "calculate_sun_position", "calculate_moon_position"
        ]
        for func in tested_functions:
            print(f"  ✅ {func}")
        
        print(f"\nTotal functions tested: {len(tested_functions)}")
        print("Additional functions available for testing:")
        print("  - calculate_moon_phase, calculate_altaz, coordinate conversions")
        
        # Save results to JSON
        import json
        report_data = {
            "test_results": {
                "julian_date": {"max_error_days": float(jd_max), "avg_error_days": float(jd_avg), "passed": bool(jd_passed)},
                "sun_position": {"max_error_degrees": float(sun_max), "avg_error_degrees": float(sun_avg), "passed": bool(sun_passed)},
                "moon_position": {"max_error_degrees": float(moon_max), "avg_error_degrees": float(moon_avg), "passed": bool(moon_passed)}
            },
            "overall_passed": bool(all_passed),
            "test_date": str(datetime.now()),
            "astropy_version": astropy_version
        }
        
        path = os.path.join(os.path.dirname(__file__), 'astronomy_accuracy_report.json')
        with open(path, 'w') as f:
            json.dump(report_data, f, indent=2)
        
        print(f"\n💾 Detailed results saved to: {path}")
        return 0 if all_passed else 1
        
    except Exception as e:
        print(f"❌ Test execution failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
