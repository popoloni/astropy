"""One user-requested GPS sample from Pythonista. No geocoding or storage."""
import math
from threading import Lock
import time

# Pythonista shares one location manager across requests.
_sampling = Lock()


def _finite(value):
    return type(value) in (float, int) and math.isfinite(value)


def _sample(fix):
    """Reject placeholder, invalid and stale fixes, including cached previous sites."""
    if not isinstance(fix, dict):
        return None
    lat, lon, stamp = (fix.get(key) for key in ('latitude', 'longitude', 'timestamp'))
    if not (_finite(lat) and -90 <= lat <= 90 and _finite(lon) and -180 <= lon <= 180
            and _finite(stamp) and -5 <= time.time() - stamp <= 30):
        return None
    result = dict(latitude=lat, longitude=lon)
    accuracy = fix.get('horizontal_accuracy')
    if accuracy is not None:
        if not _finite(accuracy) or accuracy < 0:
            return None
        result['accuracy'] = accuracy
    altitude, vertical = fix.get('altitude'), fix.get('vertical_accuracy')
    if _finite(altitude) and -500 <= altitude <= 9000 and _finite(vertical) and vertical >= 0:
        result['elevation'] = round(altitude)
    return result


def current_position():
    """Fetch one recent fix, waiting briefly for authorization and acquisition."""
    try:
        import location  # Pythonista only. Importing it can prompt for permission.
    except ImportError:
        return {'native': False}
    if not _sampling.acquire(blocking=False):
        raise ValueError('A location request is already in progress.')
    try:
        try:
            location.start_updates()
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                sample = _sample(location.get_location())
                if sample is not None:
                    return sample
                time.sleep(.25)
            authorized = location.is_authorized()
        finally:
            location.stop_updates()
    except Exception as exc:
        raise ValueError('Pythonista could not read your location. Enter coordinates manually.') from exc
    finally:
        _sampling.release()
    if not authorized:
        raise ValueError('Allow location access for Pythonista or enter coordinates manually.')
    raise ValueError('No recent GPS reading. Try again or enter coordinates manually.')
