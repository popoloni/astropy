"""V-band sky brightness from Krisciunas & Schaefer (1991), PASP 103, 1033.

All angles are in degrees. Linear brightnesses in nanoLamberts can be added
before conversion back to magnitudes. See documentation/MOON_SKY.md.
"""

import math


def mag_to_nl(mag):
    """Convert V mag per square arcsecond to nanoLamberts (KS91 eq. 1)."""
    return 34.08 * math.exp(20.7233 - 0.92104 * mag)


def nl_to_mag(nl):
    """Convert positive nanoLamberts to V mag per square arcsecond."""
    return (20.7233 - math.log(nl / 34.08)) / 0.92104


def airmass(alt_deg):
    """KS91 eq. 3, with a limiting value of five at or below the horizon."""
    cos_alt = math.cos(math.radians(max(0.0, alt_deg)))
    return 1.0 / math.sqrt(1.0 - 0.96 * cos_alt * cos_alt)


def moon_nl(illumination, moon_alt, target_alt, separation, extinction=0.172):
    """Additional scattered moonlight in nanoLamberts at the target.

    Pass illuminated fraction (0 to 1), topocentric altitudes, angular
    separation and V-band extinction in magnitudes per airmass. A local wall
    hiding the Moon does not prevent scattering above the observatory.
    """
    if not 0 <= illumination <= 1 or not 0 <= separation <= 180:
        raise ValueError("Expected illumination 0–1 and Moon separation 0–180°")
    if not (-90 <= moon_alt <= 90 and -90 <= target_alt <= 90):
        raise ValueError("Expected altitudes between −90° and 90°")
    if not math.isfinite(extinction) or extinction < 0:
        raise ValueError("Expected non-negative finite V-band extinction")
    if moon_alt <= 0 or target_alt <= 0 or illumination == 0:
        return 0.0

    # Phase angle is zero at full Moon. Interpolate the opposition surge
    # between the endpoints given in section 3, correction (2).
    phase = math.degrees(math.acos(2 * illumination - 1))
    intensity = 10 ** (-0.4 * (3.84 + 0.026 * phase + 4e-9 * phase**4))
    if phase < 7:
        intensity *= 1 + 0.35 * (1 - phase / 7)

    # Eqs. 17–21. Bound the small-angle term at a nominal lunar radius.
    rho = max(0.25, separation)
    rayleigh = 10**5.36 * (1.06 + math.cos(math.radians(rho))**2)
    mie = 6.2e7 / rho**2 if rho < 10 else 10 ** (6.15 - rho / 40)
    # Eq. 15. Use expm1 to preserve precision at low extinction.
    tau = 0.4 * math.log(10) * extinction
    incoming = math.exp(-tau * airmass(moon_alt))
    scattered = -math.expm1(-tau * airmass(target_alt))
    return (rayleigh + mie) * intensity * incoming * scattered
