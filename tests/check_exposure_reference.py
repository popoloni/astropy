"""Desktop oracle for the exposure solver. Run python -m tests.check_exposure_reference.

Requires NumPy and Astropy only on the test machine. This checks the rate-to-time
arithmetic and ideal band integral. It cannot verify a telescope's throughput,
read noise, spectral response, object brightness or local sky conditions.

References
https://docs.astropy.org/en/stable/api/astropy.stats.signal_to_noise_oir_ccd.html
https://docs.astropy.org/en/stable/api/astropy.units.spectral_density.html
"""
from itertools import product
import json
import math

import astropy
from astropy import units as u
from astropy.stats import signal_to_noise_oir_ccd
import numpy as np

from astronomy.exposure import seconds_for_snr, zero_photons
from astronomy.visibility import _round_up_count


def photon_reference():
    """Integrate flat F_nu numerically, using Astropy to convert flux units."""
    nodes, weights = np.polynomial.legendre.leggauss(32)
    wavelengths = (560 + 130 * nodes) * u.nm
    density = (3631 * u.Jy).to(
        u.photon / (u.s * u.m**2 * u.nm),
        equivalencies=u.spectral_density(wavelengths),
    )
    return float((130 * u.nm * (density * weights).sum()).to_value(
        u.photon / (u.s * u.m**2)))


def check_case(goal, source, sky, dark, read_noise, frame, npix):
    """Treat independent read variances per sub as one equivalent read variance."""
    def forward(n):
        return float(signal_to_noise_oir_ccd(
            n * frame, source, sky, dark, read_noise * math.sqrt(n), npix))

    seconds = seconds_for_snr(goal, source, sky, dark, read_noise, frame, npix)
    if not math.isfinite(seconds) or seconds <= 0:
        raise AssertionError(f'Invalid integration time {seconds}')
    exact = forward(seconds / frame)
    frames = max(1, _round_up_count(seconds / frame))
    achieved = forward(frames)
    previous = forward(frames - 1) if frames > 1 else 0
    # Allow round-off when the mathematical solution is exactly N frames.
    if (not math.isclose(exact, goal, rel_tol=2e-13)
            or achieved < goal * (1 - 2e-13) or previous >= goal * (1 - 2e-13)):
        raise AssertionError(dict(
            goal=goal, source=source, sky=sky, dark=dark, read_noise=read_noise,
            frame=frame, npix=npix, seconds=seconds, frames=frames,
            exact=exact, achieved=achieved, previous=previous))
    return abs(exact - goal) / goal


def validate():
    photons = photon_reference()
    model = zero_photons()
    if not math.isclose(model, photons, rel_tol=2e-13):
        raise AssertionError((photons, model))
    grid = product(
        (3, 5, 10, 20),             # requested S/N
        (0.02, 0.5, 5, 250),       # source e-/s across the aperture
        (0, 0.05, 2, 50),          # sky e-/s/pixel
        (0, 0.02, 0.8),            # dark e-/s/pixel
        (0, 1.2, 3.5, 8),          # read e-/pixel/sub
        (1, 10, 15, 30, 90, 180),  # seconds per sub
        (1, 9, 25),                # aperture pixels
    )
    errors = [check_case(*case) for case in grid]
    return dict(
        astropy=astropy.__version__,
        reference='astropy.stats.signal_to_noise_oir_ccd',
        cases=len(errors), minimal_frame_checks=len(errors),
        max_relative_snr_error=max(errors),
        photon_reference='astropy.units.spectral_density, 32-point Gauss-Legendre',
        passband_nm=[430, 690], flux_jy=3631,
        photons_per_s_m2=photons, photon_relative_error=abs(model - photons) / photons,
        passed=True,
    )


if __name__ == '__main__':
    print(json.dumps(validate(), indent=2, allow_nan=False))
