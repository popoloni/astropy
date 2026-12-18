"""Optics and mount regressions. Works with python -S and no third-party modules."""
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from analysis.telescope_analysis import (
    TargetType, calculate_exposure_recommendation, calculate_fov_compatibility,
    calculate_pixel_scale, export_telescope_data, get_default_telescope,
    get_telescope_database,
)
from config import settings


ROOT = Path(__file__).resolve().parents[1]
OPTICS = json.loads((ROOT / "scope_data.json").read_text(encoding="utf-8"))


def diagonal(field):
    """Separation of opposite rays in a centred, rectilinear image."""
    x, y = [math.tan(math.radians(v) / 2) for v in field]
    return math.degrees(math.acos((1 - x*x - y*y) / (1 + x*x + y*y)))


class InstrumentTests(unittest.TestCase):
    def test_published_fields(self):
        for key, sensor, field in (
            ("vespera_1", "IMX462", [1.6, 0.9]),
            ("vespera_passenger", "IMX585", [2.4, 1.8]),
            ("vespera_2", "IMX585", [2.5, 1.4]),
            ("vespera_pro", "IMX676", [1.6, 1.6]),
            ("seestar_s50", "IMX462", [0.73, 1.29]),
            ("seestar_s30", "IMX662", 2.46),
            ("dwarf_2", "IMX415", 3.72),
            ("dwarf_3", "IMX678", 3.38),
            ("dwarf_mini", "IMX662", 2.45),
        ):
            with self.subTest(scope=key):
                row = OPTICS[key]
                self.assertEqual(row["sensor_model"], "Sony " + sensor)
                if isinstance(field, list):
                    self.assertEqual(row["native_fov_deg"], field)
                else:
                    self.assertAlmostEqual(diagonal(row["native_fov_deg"]), field, places=4)
        passenger = OPTICS["vespera_passenger"]
        self.assertEqual(passenger["resolution_px"], [2880, 2160])
        self.assertEqual(passenger["sensor_array_px"], [3840, 2160])
        self.assertEqual(passenger["mosaic_fov_deg"], [4.16, 4.16])
        mini = OPTICS["dwarf_mini"]
        self.assertEqual(mini["pixel_size_um"], 2.9)
        self.assertAlmostEqual(calculate_pixel_scale("dwarf_mini"), 3.988, places=3)
        self.assertAlmostEqual(calculate_pixel_scale("vespera_passenger"), 2.991, places=3)
        self.assertEqual(mini["wide_angle"]["sensor_model"], "OmniVision OS02K10")
        self.assertAlmostEqual(diagonal(mini["wide_angle"]["native_fov_deg"]), 50.59, places=4)

    def test_geometry_and_capabilities_across_all_models(self):
        db = get_telescope_database()
        self.assertEqual(set(db), set(OPTICS))
        self.assertEqual(len(db), 9)
        self.assertEqual([k for k, s in db.items() if s.default], ["dwarf_mini"])
        self.assertEqual(get_default_telescope(), ("dwarf_mini", db["dwarf_mini"]))
        for key, scope in db.items():
            with self.subTest(scope=key):
                self.assertAlmostEqual(scope.focal_length_mm / scope.aperture_mm,
                                       scope.focal_ratio, places=3)
                for i, size in enumerate(scope.sensor_size_mm):
                    self.assertAlmostEqual(size, scope.resolution_px[i] * scope.pixel_size_um / 1000)
                    # Manufacturer fields and nominal focal length both involve rounding.
                    angle = 2 * math.degrees(math.atan2(size, 2 * scope.focal_length_mm))
                    self.assertLess(abs(angle - scope.native_fov_deg[i]), 0.06)
                    self.assertGreaterEqual(scope.mosaic_fov_deg[i], scope.native_fov_deg[i])
                self.assertAlmostEqual(diagonal(scope.native_fov_deg), scope.diagonal_fov_deg,
                                       places=4)
                self.assertEqual(set(scope.mounts), set(scope.exposure_limits))
                self.assertEqual(scope.max_exposure_sec, max(scope.exposure_limits.values()))
                for mount in scope.mounts:
                    rec = calculate_exposure_recommendation(key, TargetType.GALAXY, mount=mount,
                                                            session_duration_min=2.5)
                    self.assertLessEqual(rec.single_exposure_sec, scope.exposure_limits[mount])
                    self.assertLessEqual(rec.single_exposure_sec * rec.total_frames, 150)
                    self.assertGreater(rec.total_frames, 0)

    def test_mini_and_dwarf3_mosaics_need_eq(self):
        for key in ("dwarf_mini", "dwarf_3"):
            native, mosaic = [OPTICS[key][k] for k in ("native_fov_deg", "mosaic_fov_deg")]
            self.assertEqual([round(x * 1.8, 6) for x in native], mosaic)
            size = min(native) * 60 + 1
            self.assertFalse(calculate_fov_compatibility(key, size, mount="altaz"))
            self.assertTrue(calculate_fov_compatibility(key, size, mount="eq"))
            self.assertFalse(calculate_fov_compatibility(key, size, False, mount="eq"))
        self.assertFalse(calculate_fov_compatibility("vespera_passenger", 1, mount="eq"))

    def test_recalculate_after_mount_change(self):
        for mount, limit in (("altaz", 15), ("eq", 180), ("altaz", 15)):
            plan = dict(instrument=OPTICS["dwarf_mini"], mount=mount)
            with patch.object(settings, "IMAGING", plan, create=True):
                rec = calculate_exposure_recommendation("dwarf_mini", TargetType.GALAXY)
                self.assertEqual(rec.single_exposure_sec, limit)
                self.assertEqual(calculate_fov_compatibility("dwarf_mini", 90), mount == "eq")
                # The mini's mode must never leak to a comparison instrument.
                self.assertTrue(calculate_fov_compatibility("vespera_passenger", 90))
        with self.assertRaises(ValueError):
            calculate_exposure_recommendation("vespera_passenger", TargetType.GALAXY, mount="eq")

    def test_export_and_legacy_copy_keep_mounts_crops_and_wide_cameras(self):
        bundled = ROOT / "mobile_app" / "scope_data.json"
        self.assertEqual(OPTICS, json.loads(bundled.read_text(encoding="utf-8")))
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "export.json"
            self.assertTrue(export_telescope_data(out))
            self.assertEqual(json.loads(out.read_text(encoding="utf-8")), OPTICS)


if __name__ == "__main__":
    unittest.main()
