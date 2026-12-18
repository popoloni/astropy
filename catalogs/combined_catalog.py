"""
Combined catalog functions for merging different catalog sources.
Provides legacy functions for backward compatibility.
"""

from .messier import get_messier_catalog
from .dso import get_additional_dso
from .object_utils import catalog_identifiers


def get_combined_catalog():
    """Get combined catalog of all objects"""
    messier = get_messier_catalog()
    additional = get_additional_dso()
    return messier + additional


def merge_catalogs(csv_objects, builtin_objects):
    """Keep the first entry for each identifier, including slash-separated aliases."""
    merged = []
    seen = set()
    for catalog in (csv_objects, builtin_objects):
        for obj in catalog:
            # Free text and shared common names aren't unique catalog identifiers.
            keys = catalog_identifiers(obj.name) or {obj.name.casefold()}
            if seen.isdisjoint(keys):
                merged.append(obj)
            seen.update(keys)
    return merged


def favorite_identifiers():
    """When merging, built-in favorites are exempt from the source area cutoff.

    Keep the corresponding source record before filtering so a small target's
    coordinates cannot be replaced by a rounded or stale built-in fallback.
    """
    from config.settings import MERGING_CATALOGS

    if not MERGING_CATALOGS:
        return set()
    return {key for item in get_combined_catalog() for key in catalog_identifiers(item.name)}


def with_builtin_catalog(objects, source_available=True):
    """Supplement filtered catalog data with built-ins, or fall back if unavailable."""
    from config.settings import MERGING_CATALOGS

    if not source_available:
        return get_combined_catalog()
    builtins = get_combined_catalog() if MERGING_CATALOGS else []
    return merge_catalogs(objects, builtins)
