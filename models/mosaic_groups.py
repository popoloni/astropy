"""
Mosaic group class representing collections of celestial objects.
"""

from functools import lru_cache
import math
import re


@lru_cache(maxsize=1024)
def _field_size(fov):
    """Read known angular dimensions in radians. Unknown sizes use the centre."""
    from astronomy.coordinates import parse_fov_dimensions
    dimensions = parse_fov_dimensions(fov)
    if not dimensions:
        return 0.0, 0.0
    # A list of fields lacks offsets. Enclose each one at the supplied centre.
    return tuple(math.radians(max(axis)) for axis in zip(*dimensions))


def mosaic_bounds(objects):
    """Centre in radians and required east-west/north-south spans in degrees.

    Exclude the largest empty arc between target centres so that a field can
    cross 0h. In the small-field approximation, RA distances scale with the
    cosine of declination. Include each target's axis-aligned footprint.
    """
    ras = sorted(obj.ra % math.tau for obj in objects)
    gaps = [b - a for a, b in zip(ras, ras[1:] + [ras[0] + math.tau])]
    gap_index = gaps.index(max(gaps))
    origin = ras[(gap_index + 1) % len(ras)]
    fields = [(obj, *_field_size(getattr(obj, "fov", None))) for obj in objects]
    bottom = min(obj.dec - height / 2 for obj, _, height in fields)
    top = max(obj.dec + height / 2 for obj, _, height in fields)
    center_dec = (bottom + top) / 2
    scale = max(1e-12, math.cos(center_dec))
    spans = [(((obj.ra % math.tau - origin) % math.tau) * scale, width)
             for obj, width, _ in fields]
    left = min(x - width / 2 for x, width in spans)
    right = max(x + width / 2 for x, width in spans)
    center_ra = (origin + (left + right) / (2 * scale)) % math.tau
    # Verify the proposed pointing in its own spherical offset frame, especially
    # near a pole. Use the same envelope for eligibility, exposure and clearance.
    width, height = right - left, top - bottom
    sin0, cos0 = math.sin(center_dec), math.cos(center_dec)
    for obj, w, h in fields:
        dx = obj.ra - center_ra
        proj = math.cos(obj.dec) * math.cos(dx)
        x = proj * cos0 + math.sin(obj.dec) * sin0
        y = math.cos(obj.dec) * math.sin(dx)
        z = math.sin(obj.dec) * cos0 - proj * sin0
        width = max(width, 2 * abs(math.atan2(y, x)) + w)
        height = max(height, 2 * abs(math.atan2(z, math.hypot(x, y))) + h)
    return center_ra, center_dec, math.degrees(width), math.degrees(height)


def _get_abbreviated_name(full_name):
    """Keep the number in spaced catalog names such as NGC 7000."""
    catalog = re.match(r"([A-Za-z]+)\s*(\d+(?:[/_-]\d+)*)", full_name)
    if catalog:
        return "".join(catalog.groups())
    return full_name.split("/")[0].split(" ")[0]


class MosaicGroup:
    """Class to represent a mosaic group of celestial objects that behaves like a single CelestialObject"""
    def __init__(self, objects, overlap_periods, group_id=None):
        from config import settings

        self.objects = objects
        self.overlap_periods = overlap_periods
        self.group_id = group_id or f"Group_{len(objects)}_objects"
        
        # Create composite properties
        self.name = self._create_group_name()
        self.ra, self.dec, width, height = mosaic_bounds(objects)
        self.ra_degrees = math.degrees(self.ra)
        self.dec_degrees = math.degrees(self.dec)
        self.magnitude = self._calculate_composite_magnitude()
        # A session plans only the member footprint. The original centre-only
        # comparison mode retains its fixed, full-preset composition.
        if not settings.IMAGING:
            width, height = settings.MOSAIC_FOV_WIDTH, settings.MOSAIC_FOV_HEIGHT
        # Match the stored instrument precision without scientific notation.
        self.fov = 'x'.join(f"{size:.6f}".rstrip('0').rstrip('.') + '°'
                            for size in (width, height))
        self.total_area = width * height
        self.required_exposure = None  # Will be calculated later
        
        # Mosaic-specific properties
        self.is_mosaic_group = True
        self.object_count = len(objects)
        self.visibility_periods = overlap_periods
        self.visibility_hours = self.calculate_total_overlap_duration()
        self.object_type = "Mosaic"
        
    def _create_group_name(self):
        """Create a descriptive name for the group"""
        object_names = [_get_abbreviated_name(obj.name) for obj in self.objects]
        return f"Mosaic: {', '.join(object_names)}"

    def _calculate_composite_magnitude(self):
        """Calculate composite magnitude of the group (average of brightest objects)"""
        valid_magnitudes = [obj.magnitude for obj in self.objects if obj.magnitude is not None]
        if not valid_magnitudes:
            return None
        
        # Use average of the two brightest objects (or just one if only one available)
        valid_magnitudes.sort()
        if len(valid_magnitudes) == 1:
            return valid_magnitudes[0]
        else:
            return sum(valid_magnitudes[:2]) / 2
    
    def get_individual_objects(self):
        """Return the individual objects in this group"""
        return self.objects
        
    def calculate_total_overlap_duration(self):
        """Calculate total overlap duration for this group"""
        from astronomy.visibility import calculate_visibility_duration
        return calculate_visibility_duration(self.overlap_periods)
