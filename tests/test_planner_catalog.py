"""Catalog regressions shared by the night script and the iOS launcher."""

from math import degrees

from catalogs import get_object_by_name, get_objects_from_catalog, merge_catalogs
from config import settings
from models import CelestialObject


def test_csv_reads_configured_file_outside_project(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(settings, "USE_CSV_CATALOG", True)
    monkeypatch.setattr(settings, "CATALOGNAME", "catalogs/objects.csv")
    monkeypatch.setattr(settings, "MERGING_CATALOGS", False)
    monkeypatch.setattr(settings, "MIN_TOTAL_AREA", 225)
    objects = get_objects_from_catalog()

    # Neither Sharpless object is in the built-in fallback. Hyphens distinguish IDs.
    assert get_object_by_name("SH2-101", objects).name == "SH2-101"
    assert get_object_by_name("SH2-155", objects).name == "SH2-155"
    assert get_object_by_name("SH2-140", objects).magnitude is None
    assert get_object_by_name("M1", objects) is None
    m2 = get_object_by_name("M2", objects)
    assert degrees(m2.ra) == 323.25
    assert abs(degrees(m2.dec) + 49 / 60) < 1e-8
    assert all(obj.total_area >= 225 / 3600 for obj in objects)


def test_json_honors_area_and_preserves_coordinates(monkeypatch):
    monkeypatch.setattr(settings, "USE_CSV_CATALOG", False)
    monkeypatch.setattr(settings, "MERGING_CATALOGS", False)
    monkeypatch.setattr(settings, "MIN_TOTAL_AREA", 225)
    objects = get_objects_from_catalog()
    assert all(obj.total_area >= 225 / 3600 for obj in objects)
    m31 = get_object_by_name("NGC 224", objects)
    assert get_object_by_name("M31", objects) is m31
    assert get_object_by_name("SH2-140", objects).magnitude is None
    assert abs(degrees(m31.ra) - 10.675) < 1e-8
    assert abs(degrees(m31.dec) - 41.267) < 1e-8
    assert sum(obj.name.startswith(("M 24", "M24 ")) for obj in objects) == 1

    monkeypatch.setattr(settings, "MERGING_CATALOGS", True)
    merged = get_objects_from_catalog()
    assert get_object_by_name("M1", merged) is not None
    assert get_object_by_name("NGC 1909", merged) is get_object_by_name("IC 2118", merged)
    assert sum("2118" in obj.name for obj in merged) == 1
    assert len(merged) > len(objects)


def test_merge_keeps_first_match_and_distinguishes_group_from_components():
    def target(name):
        return CelestialObject(name, 1, 2)

    sources = [target("M31 / NGC 224"), target("NGC 104 (47 Tucanae)"),
               target("NGC884_869"), target("NGC 869")]
    builtins = [target("NGC 224"), target("NGC 104/C106 47 Tucanae"),
                target("NGC 869/884/C14 Double Cluster"), target("NGC 884")]
    assert merge_catalogs(sources, builtins) == sources + [builtins[-1]]


def test_missing_csv_falls_back_to_builtins(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "USE_CSV_CATALOG", True)
    monkeypatch.setattr(settings, "MERGING_CATALOGS", False)
    monkeypatch.setattr(settings, "CATALOGNAME", str(tmp_path / "missing.csv"))
    assert get_object_by_name("M31", get_objects_from_catalog()) is not None
