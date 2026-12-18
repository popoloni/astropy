"""
Utility functions for working with celestial objects.
"""

import re
from functools import lru_cache


def normalize_object_name(name):
    """
    Normalize object name for comparison by extracting catalog prefix and number.
    Example: 'NGC 6888 (Crescent Nebula)' -> ('ngc', '6888')
    """
    # Match the leading identifier only. Removing all spaces first would
    # incorrectly turn "NGC 104 (47 Tucanae)" into NGC 10447.
    name = name.strip().casefold()
    group = re.match(r"ngc\s*(\d+(?:\s*[/_]\s*\d+)+)", name)
    if group:
        # The double cluster is listed as both NGC884_869 and NGC 869/884.
        numbers = sorted(re.findall(r"\d+", group[1]))
        return ("ngc", "_".join(numbers))
    match = re.match(r"(ngc|ic|m|sh2-|sh|collinder|melotte|barnard)\s*(\d+[a-z]?)\b", name)
    if match:
        return match.groups()
    return (re.sub(r"[\s()\-]", "", name), "")


def catalog_identifiers(name):
    """Return all catalog aliases while keeping composite targets distinct."""
    parts = [name] + name.split("/")[1:]
    return {key for key in map(normalize_object_name, parts) if key[1]}


def are_same_object(name1, name2):
    """Compare object names by catalog identifier, including aliases."""
    return bool(catalog_identifiers(name1) & catalog_identifiers(name2))


@lru_cache(maxsize=1)
def _common_names():
    """Build the built-in name lookup once, not once per catalog row."""
    # Import here to avoid circular imports
    from .messier import get_messier_catalog
    from .dso import get_additional_dso
    
    common_names = {}
    for obj in get_messier_catalog() + get_additional_dso():
        last = obj.name.split("/")[-1]
        match = re.match(r"(?:[A-Za-z]+\s*)?\d+\s+(.+)", last)
        if match:
            for identifier in catalog_identifiers(obj.name):
                common_names[identifier] = match[1]
    return common_names


def enrich_object_name(name):
    """Append the common name for the primary catalog designation, if known."""
    common_names = _common_names()
    for part in [name] + name.split("/")[1:]:
        common = common_names.get(normalize_object_name(part))
        if common and common not in name:
            return f"{name} ({common})"
    return name


def get_object_by_name(name, catalog=None):
    """Find object in catalog by name"""
    if catalog is None:
        from .catalog_manager import get_objects_from_catalog
        catalog = get_objects_from_catalog()
    
    ids = catalog_identifiers(name)
    for obj in catalog:
        if ids and ids & catalog_identifiers(obj.name):
            return obj
        if not ids and obj.name.casefold().startswith(name.casefold()):
            return obj
    return None


def get_objects_by_type(obj_type, catalog=None):
    """Get objects of specific type from catalog"""
    if catalog is None:
        from .catalog_manager import get_objects_from_catalog
        catalog = get_objects_from_catalog()
    
    type_keywords = {
        'galaxy': ['galaxy', 'galaxies'],
        'nebula': ['nebula', 'nebulae'],
        'cluster': ['cluster'],
        'globular': ['globular'],
        'open': ['open cluster'],
        'planetary': ['planetary']
    }
    
    keywords = type_keywords.get(obj_type.lower(), [])
    return [obj for obj in catalog 
            if any(keyword.lower() in obj.name.lower() 
                  for keyword in keywords)]


def sort_objects_by_size(objects):
    """Sort objects by apparent size (FOV area)"""
    return sorted(objects, key=lambda x: x.total_area, reverse=True)


def sort_objects_by_altitude(objects, time=None):
    """Sort objects by current altitude"""
    # Import here to avoid circular imports
    from astronomy import calculate_altaz, get_local_timezone
    from datetime import datetime
    
    if time is None:
        time = datetime.now(get_local_timezone())
    
    def get_altitude(obj):
        alt, _ = calculate_altaz(obj, time)
        return alt
    
    return sorted(objects, key=get_altitude, reverse=True) 