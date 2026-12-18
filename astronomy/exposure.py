"""Signal-to-noise integration for diffuse features, in detected electrons.

See documentation/EXPOSURE.md for the model assumptions and reference checks.
The only external inputs are the selected rig, target and actual sky windows.
"""
import math
from bisect import bisect_right
from datetime import timedelta

from .celestial import calculate_moon_position, calculate_moon_illumination
from .coordinates import parse_fov_dimensions
from .moon_sky import mag_to_nl, nl_to_mag, moon_nl, airmass
from .time_utils import as_utc

EXTINCTION = .172
NPIX = 9


def zero_photons():
    """AB=0, flat f_nu through a 430–690 nm top-hat, photons/m²/s."""
    return 3631e-26 * math.log(690/430) / 6.62607015e-34


def seconds_for_snr(snr, source, sky, dark, read_noise, frame, npix=NPIX):
    """Invert the CCD equation for a stack, before whole-frame rounding.

    Source is e-/s over npix. Sky and dark are e-/s/pixel. Read noise is
    RMS e-/pixel per sub. Each sub contributes a separate read variance.
    """
    if (not all(map(math.isfinite, (snr, source, sky, dark, read_noise, frame, npix)))
            or min(snr, source, frame, npix) <= 0 or min(sky, dark, read_noise) < 0):
        raise ValueError('Check the SNR, electron rates, pixel count and exposure time.')
    return (snr / source)**2 * (source + npix * (sky + dark + read_noise**2 / frame))


def _feature(obj, prefs, surfaces):
    """Return broad-band equivalent flux and a description of its uncertainty."""
    kind = (getattr(obj, 'object_type', '') or '').lower()
    override = surfaces.get(obj.name)
    warnings = []
    if override is not None:
        surface = override
        method = 'Custom feature'
    else:
        fields = parse_fov_dimensions(obj.fov)
        if len(fields) == 1:
            w, h = fields[0]
            method = 'Catalogue mean'
        else:
            w = h = .25
            method = 'Assumed size'
            warnings.append('Unknown angular size. A 15′ diameter is assumed for the signal.')
        surface = obj.magnitude + 2.5 * math.log10(math.pi/4 * w * h * 3600**2)
        if kind in ('open_cluster', 'globular_cluster', 'dark_nebula'):
            warnings.append('A field average cannot predict star saturation or dust contrast.')
        if surface > 26:
            warnings.append('Very low mean brightness. Use a feature brightness in Logbook to refine the estimate.')
    spectrum = prefs['spectrum']
    if spectrum == 'auto':
        spectrum = 'line' if kind in ('emission_nebula','planetary_nebula','nebula','supernova_remnant') else 'continuum'
        if kind == 'nebula' and prefs['filter'] != 'astro':
            warnings.append('Unspecified nebula assumed to emit lines. Check the spectrum in Setup.')
    filt = prefs['filter']
    sky_trans = prefs['bandNm'] / 260
    trans = sky_trans
    if spectrum == 'line':
        trans = {'astro':1., 'vis':.35, 'cls':.9, 'dual':.85}[filt]
        if filt == 'vis':
            warnings.append('VIS can suppress Hα. Check the installed filter.')
    elif filt == 'dual':
        warnings.append('Dual band removes most continuum light. Consider broadband for this target.')
    return dict(surface=surface, method=method, spectrum='Emission lines' if spectrum == 'line' else 'Continuum',
                transmission=trans, skyTransmission=sky_trans, warnings=warnings)


def _sky(obj, t, zenith):
    """Moonless and lunar sky in linear units at the actual pointing."""
    from astronomy import calculate_altaz
    alt, az = calculate_altaz(obj,t)
    ma, mz = calculate_moon_position(t)
    x = airmass(alt)
    base = zenith * x * 10**(-.4*EXTINCTION*(x-1))
    extra = 0.
    if ma > 0 and alt > 0:
        a, b = math.radians(alt), math.radians(ma)
        cos = math.sin(a)*math.sin(b) + math.cos(a)*math.cos(b)*math.cos(math.radians(az-mz))
        rho = math.degrees(math.acos(max(-1., min(1., cos))))
        extra = moon_nl(calculate_moon_illumination(t), ma, alt, rho, EXTINCTION)
    return x, base, extra


def _samples(obj, sqm):
    zenith = mag_to_nl(sqm)
    for a, b in getattr(obj, 'visibility_periods', ()):
        a, b = as_utc(a), as_utc(b)
        while a < b:
            end = min(a + timedelta(minutes=5), b)
            yield (a, end, *_sky(obj, a+(end-a)/2, zenith))
            a = end


def _estimate(obj, prefs, instrument, frame, surface, samples):
    feature = _feature(obj, prefs, surface)
    solid_angle = (206.264806 * instrument['pixel_size_um'] / instrument['focal_length_mm'])**2
    area = math.pi * (instrument['aperture_mm']/2000)**2
    zero = zero_photons() * area * solid_angle * prefs['throughput']
    signal = zero * 10**(-.4*feature['surface']) * feature['transmission']
    sky_zero = zero * feature['skyTransmission']
    # Combine independent sub-exposures using inverse variance. SNR², not
    # magnitudes or integration times, adds across different sky conditions.
    total = weight = no_moon = light = background = 0.
    rates = []
    sky_sum = 0.
    for a, b, x, base, extra in samples:
        length = (b-a).total_seconds() if a is not None else 1.
        source = NPIX * signal * 10**(-.4*EXTINCTION*x)
        def rate(sky):
            return 1 / seconds_for_snr(prefs['snr'], source, sky, prefs['dark'], prefs['readNoise'], frame)
        electrons = sky_zero * 10**(-.4*nl_to_mag(base+extra))
        sky_sum += length * electrons
        value = rate(electrons)
        rates.append((a, b, value))
        weight += length * value
        no_moon += length * rate(sky_zero * 10**(-.4*nl_to_mag(base)))
        total += length
        light += length * source / NPIX
        background += length * (base + extra)
    # Reference duration where read noise reduces SNR by 5% vs a noiseless
    # read, for a faint source at the mean sky level (no tracking model).
    sky_rate = sky_sum / total
    t95 = prefs['readNoise']**2 / ((.95**-2 - 1) * (sky_rate + prefs['dark']))
    return dict(feature, raw=total/weight, moonFactor=no_moon/weight, skyRate=sky_rate, sub95=t95,
                background=nl_to_mag(background/total), sourceRate=light/total), rates


def estimate(obj, opts, frame):
    """Per-panel goal. A group must reach its faintest member's goal."""
    prefs = opts['exposure']
    samples = list(_samples(obj, prefs['sqm']))
    if not samples:
        # A standalone optical comparison without an observing window.
        samples = [(None, None, 1., mag_to_nl(prefs['sqm']), 0.)]
    members = getattr(obj, 'objects', None)
    candidates = members if members and obj.name not in opts['surfaces'] else [obj]
    estimates = []
    for member in candidates:
        if member.magnitude is None and member.name not in opts['surfaces']:
            continue
        model, rates = _estimate(member, prefs, opts['instrument'], frame, opts['surfaces'], samples)
        estimates.append((model, rates, member.name))
    model, rates, name = max(estimates, key=lambda e:e[0]['raw'])
    if members and name != obj.name:
        model['warnings'].append('Shared exposure set by ' + name + ' at the group centre.')
        if len(estimates) < len(members):
            model['warnings'].append('Members without a magnitude have no signal estimate.')
    return model, rates


class IntegrationCurve:
    """Cumulative fractions of the SNR² goal, sampled in absolute UTC.

    Each frame cycle covers every panel. The ledger contains seconds only,
    so historical frames are credited at the current night's mean quality.
    """
    def __init__(self, rates, panels, raw, logged):
        self.need = max(0., 1 - logged / (raw * panels))
        self.start = []
        self.rate = []
        self.prefix = []
        acc = 0.
        for a,b,r in rates:
            self.start.append(a)
            self.rate.append(r / panels)
            self.prefix.append(acc)
            acc += (b-a).total_seconds() * self.rate[-1]
            self.start.append(b)
            self.rate.append(0.)
            self.prefix.append(acc)

    def at(self, t):
        t = as_utc(t)
        i = bisect_right(self.start,t) - 1
        if i < 0:
            return 0.
        return self.prefix[i] + self.rate[i] * (t-self.start[i]).total_seconds()

    def fraction(self, a, b):
        if not self.need:
            return 1.
        return max(0., (self.at(b) - self.at(a)) / self.need)

    def cycles(self, a, b, step, backwards=False):
        """Minimum complete cycles reaching the goal within this clear block."""
        cap = (b-a)//step
        if not cap:
            return None
        def fits(n):
            start, end = (b-n*step,b) if backwards else (a,a+n*step)
            return self.fraction(start,end) >= 1 - 1e-11
        if not fits(cap):
            return None
        lo, hi = 1, cap
        while lo < hi:
            mid = (lo+hi)//2
            if fits(mid):
                hi = mid
            else:
                lo = mid + 1
        return lo
