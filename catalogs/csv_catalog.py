"""
CSV catalog reading and management functions.
"""

import csv
from pathlib import Path

from models import CelestialObject
from .object_utils import catalog_identifiers, enrich_object_name
from .combined_catalog import favorite_identifiers, with_builtin_catalog


def get_object_type(type_str):
    """Categorize object type from CSV string"""
    type_str = type_str.lower()
    
    if 'dark' in type_str:
        return 'dark_nebula'
    if 'neb' in type_str:
        if 'em neb' in type_str:
            return 'emission_nebula'
        elif 'ref neb' in type_str:
            return 'reflection_nebula'
        elif 'pl neb' in type_str or 'pi neb' in type_str:
            return 'planetary_nebula'
        else:
            return 'nebula'
    elif type_str.startswith('gal'):
        return 'galaxy'
    elif 'glob' in type_str or type_str == 'gl clus':
        return 'globular_cluster'
    elif 'open' in type_str or 'cl' in type_str:
        return 'open_cluster'
    else:
        return 'other'


def get_objects_from_csv():
    """Read the selected CSV independent of the launching app's working directory."""
    from astronomy.coordinates import parse_ra, parse_dec
    from config.settings import CATALOGNAME, MIN_TOTAL_AREA

    path = Path(__file__).resolve().parents[1] / CATALOGNAME
    favorites = favorite_identifiers()
    objects = []
    source_available = False
    try:
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file, delimiter=";")
            for row in reader:
                try:
                    # Keep hyphenated designations such as SH2-155 intact.
                    name = enrich_object_name(row["Object"].split(" - ")[0].strip())
                    ra_hours = parse_ra(row["RA"].strip()) / 15
                    dec = parse_dec(row["Dec"].strip())
                    fov = row.get("FOV", "").strip()
                    mag = row.get("Magnitude", "").strip()
                    # The supplied CSV uses 99.9 to indicate unknown magnitude.
                    magnitude = None if mag in ("", "-", "99.9") else float(mag)
                    obj = CelestialObject(name, ra_hours, dec, fov, magnitude,
                                          get_object_type(row.get("Type", "")))
                    obj.comments = row.get("Comments", "").strip()
                except (KeyError, AttributeError, ValueError) as error:
                    print(f"Skipping {path.name} line {reader.line_num}: {error}")
                    continue
                source_available = True
                # total_area is in square degrees, config is in square arcminutes.
                if (not fov or obj.total_area >= MIN_TOTAL_AREA / 3600
                        or favorites and not favorites.isdisjoint(catalog_identifiers(name))):
                    objects.append(obj)
    except (OSError, UnicodeError, csv.Error) as error:
        print(f"Could not load {path}: {error}")
    return with_builtin_catalog(objects, source_available)
