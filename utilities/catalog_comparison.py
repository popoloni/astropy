#!/usr/bin/env python3
"""Compare the effective CSV and JSON planner catalogs by object identifier."""
import math
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from catalogs.csv_catalog import get_objects_from_csv
from catalogs.json_catalog import get_objects_from_json
from catalogs.object_utils import catalog_identifiers, get_object_by_name, normalize_object_name


def compare_coordinates(ra1, dec1, ra2, dec2, threshold=0.1):
    """Great-circle separation in degrees. RA inputs are hours and Dec is degrees."""
    delta_ra = math.radians((ra1 - ra2) * 15)
    dec1, dec2 = math.radians(dec1), math.radians(dec2)
    h = (math.sin((dec1 - dec2) / 2) ** 2
         + math.cos(dec1) * math.cos(dec2) * math.sin(delta_ra / 2) ** 2)
    separation = math.degrees(2 * math.asin(math.sqrt(min(1.0, h))))
    return separation <= threshold, separation


def _separation(a, b):
    return compare_coordinates(a.ra_degrees / 15, a.dec_degrees,
                               b.ra_degrees / 15, b.dec_degrees)[1]


def _keys(name):
    return catalog_identifiers(name) or {normalize_object_name(name.split("/")[0])}


def find_matching_objects(csv_objects, json_objects):
    """Pair rows once. Use distance only to break ties between shared names."""
    matches, csv_unmatched = [], []
    remaining = [(obj, _keys(obj.name)) for obj in json_objects]
    for obj in csv_objects:
        keys = _keys(obj.name)
        candidates = [i for i, (_, other) in enumerate(remaining) if keys & other]
        if not candidates:
            csv_unmatched.append(obj)
            continue
        index = min(candidates, key=lambda i: _separation(obj, remaining[i][0]))
        matches.append((obj, remaining.pop(index)[0]))
    return matches, csv_unmatched, [obj for obj, _ in remaining]


def compare_catalogs(*, examples=False):
    """Summarize agreement between loaded catalogs, including any built-in rows."""
    csv_objects, json_objects = get_objects_from_csv(), get_objects_from_json()
    if not csv_objects or not json_objects:
        raise ValueError("Both catalogs must contain objects for comparison.")
    matches, csv_only, json_only = find_matching_objects(csv_objects, json_objects)
    print(f"\n{len(matches)} matched pairs · {len(csv_only)} CSV only · {len(json_only)} JSON only")
    for label, rows in (("CSV", csv_objects), ("JSON", json_objects)):
        print(f"{label} · {len(rows)} targets · {sum(bool(obj.fov) for obj in rows)} with field sizes")
    print("The CSV stores coordinates to whole minutes. Small offsets are expected.")
    coord_errors = []
    magnitude_errors = []
    type_mismatches = []
    magnitude_count = type_count = 0
    for a, b in matches:
        separation = _separation(a, b)
        if separation > 0.01:
            coord_errors.append(f"{a.name} / {b.name} · {separation:.4f}°")
        if a.magnitude is not None and b.magnitude is not None:
            magnitude_count += 1
            if abs(a.magnitude - b.magnitude) > 1:
                magnitude_errors.append(f"{a.name} · {a.magnitude} vs {b.magnitude}")
        if a.object_type and b.object_type:
            type_count += 1
            if a.object_type != b.object_type:
                type_mismatches.append(f"{a.name} · {a.object_type} vs {b.object_type}")

    for description, differences, count in (
        ("Coordinate separation above 0.01°", coord_errors, len(matches)),
        ("Magnitude difference above 1", magnitude_errors, magnitude_count),
        ("Different object types", type_mismatches, type_count),
    ):
        print(f"\n{description} · {len(differences)} of {count} compared")
        for example in differences[:5]:
            print(f"  {example}")

    for label, rows in (("CSV", csv_only), ("JSON", json_only)):
        if rows:
            print(f"\nSample rows unique to {label}")
            for obj in rows[:5]:
                print(f"  {obj.name}")

    if examples:
        _show_examples(csv_objects, json_objects)

    return {
        'csv_count': len(csv_objects),
        'json_count': len(json_objects),
        'matches': len(matches),
        'csv_unmatched': len(csv_only),
        'json_unmatched': len(json_only),
        'coord_errors': len(coord_errors),
        'magnitude_errors': len(magnitude_errors),
        'type_mismatches': len(type_mismatches),
    }


def test_specific_objects():
    """Show cross-catalog offsets for a few familiar objects."""
    _show_examples(get_objects_from_csv(), get_objects_from_json())


def _show_examples(csv_objects, json_objects):
    print("\nSample coordinate separations between catalogs")
    for name in ('M31', 'M42', 'M13', 'M57', 'NGC 253'):
        a, b = get_object_by_name(name, csv_objects), get_object_by_name(name, json_objects)
        if a and b:
            print(f"  {name} · {_separation(a, b):.4f}°")
        else:
            print(f"  {name} · missing from {'CSV' if not a else 'JSON'}")


if __name__ == "__main__":
    compare_catalogs(examples=True)
