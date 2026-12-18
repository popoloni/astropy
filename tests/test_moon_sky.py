"""Published and boundary checks for the lunar exposure input."""

import math
import unittest

from astronomy.moon_sky import airmass, mag_to_nl, moon_nl, nl_to_mag


def illuminated(phase_deg):
    return (1 + math.cos(math.radians(phase_deg))) / 2


class MoonBackgroundTests(unittest.TestCase):
    def test_sky_units(self):
        self.assertAlmostEqual(mag_to_nl(21.587), 79.0, delta=0.01)
        for mag in (16.5, 19.0, 21.587, 22.0):
            self.assertAlmostEqual(nl_to_mag(mag_to_nl(mag)), mag)
        self.assertAlmostEqual(airmass(90), 1.0)
        self.assertAlmostEqual(airmass(0), 5.0)
        with self.assertRaises(ValueError):
            nl_to_mag(0)

    def test_krisciunas_schaefer_table_2(self):
        # Published model results (PASP 103, p. 1038). Moon 30° high.
        # Each row gives phase angle, separation, nL and delta V.
        for phase, rho, nl, delta_v in (
            (30, 30, 1160, -2.87),
            (30, 60, 530, -2.22),
            (60, 5, 3364, -3.67),
            (60, 120, 381, -1.49),
            (90, 5, 1351, -2.73),
            (90, 60, 99, -0.88),
            (90, 90, 82, -0.71),
            (120, 30, 63, -0.58),
        ):
            with self.subTest(phase=phase, rho=rho):
                alt = 90 - abs(60 - rho)
                moon = moon_nl(illuminated(phase), 30, alt, rho)
                self.assertAlmostEqual(moon, nl, delta=0.5)
                x = airmass(alt)
                dark = mag_to_nl(21.587) * x * 10**(-0.4 * 0.172 * (x - 1))
                change = nl_to_mag(dark + moon) - nl_to_mag(dark)
                self.assertAlmostEqual(change, delta_v, delta=0.005)

    def test_krisciunas_schaefer_table_1_observations(self):
        # All eight measurements on 4 January 1991, measured k=0.116.
        # Compare fractional RMS as in section 5, not a per-sample bound.
        residuals = []
        for phase, z_moon, z_target, rho, observed in (
            (48, 82, 17, 68, 206),
            (48, 80, 38, 45, 380),
            (48, 78, 30, 53, 354),
            (49, 77, 52, 24, 1087),
            (49, 76, 13, 69, 281),
            (49, 74, 61, 16, 1255),
            (49, 72, 68, 9, 1557),
            (49, 71, 11, 69, 329),
        ):
            predicted = moon_nl(illuminated(phase), 90 - z_moon, 90 - z_target, rho, 0.116)
            residuals.append((observed - predicted) / observed)
        rms = math.sqrt(sum(x*x for x in residuals) / len(residuals))
        self.assertAlmostEqual(rms, 0.230, delta=0.001)

    def test_no_contribution(self):
        for alt in (-30, 0):
            self.assertEqual(moon_nl(1, alt, 60, 90), 0)
            self.assertEqual(moon_nl(1, 60, alt, 90), 0)
        self.assertEqual(moon_nl(0, 60, 60, 30), 0)
        self.assertEqual(moon_nl(1, 60, 60, 30, 0), 0)

    def test_opposition(self):
        # Eq. 20 gives 1089.86 nL at zero phase before the 35% surge.
        full = moon_nl(1, 30, 90, 60)
        self.assertAlmostEqual(full, 1089.86 * 1.35, delta=0.01)
        self.assertGreater(full, moon_nl(illuminated(3), 30, 90, 60))
        self.assertGreater(moon_nl(illuminated(3), 30, 90, 60),
                           moon_nl(illuminated(7), 30, 90, 60))

    def test_separation_and_altitude(self):
        on_disk = moon_nl(1, 40, 40, 0)
        self.assertTrue(math.isfinite(on_disk))
        self.assertEqual(on_disk, moon_nl(1, 40, 40, 0.25))
        self.assertGreater(on_disk, moon_nl(1, 40, 40, 5))
        self.assertGreater(moon_nl(1, 40, 40, 5), moon_nl(1, 40, 40, 60))
        self.assertGreater(moon_nl(1, 40, 40, 60), moon_nl(1, 5, 40, 60))

    def test_reject_invalid_geometry_or_units(self):
        for args in ((50, 20, 45, 45), (1, 100, 45, 45), (1, 20, 45, -1),
                     (1, 20, 45, 45, -0.1), (1, 20, 45, math.nan)):
            with self.assertRaises(ValueError):
                moon_nl(*args)


if __name__ == '__main__':
    unittest.main()
