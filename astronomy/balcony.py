"""Sky apertures in the true local horizontal frame. Standard library only.

Azimuth increases eastward from north. Dimensions are centimetres for the
physical opening and degrees for angular limits. Camera position angle is
measured from increasing azimuth towards increasing altitude. A positive
margin always SHRINKS the usable patch. Physical planes account separately
for the finite objective and movement of the pupil during tracking.
"""

from bisect import bisect_right
from functools import lru_cache
from math import asin, atan, atan2, cos, degrees, hypot, isfinite, radians, sin, sqrt, tan


def _number(value, label, lo, hi):
    try:
        n = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f'Enter a number for {label}.') from None
    if isinstance(value, bool) or not isfinite(n) or not lo <= n <= hi:
        raise ValueError(f'{label} must be between {lo:g} and {hi:g}.')
    return n


def _rows(rows, size, minimum, maximum, label):
    if (
        not isinstance(rows, (tuple, list))
        or not minimum <= len(rows) <= maximum
        or any(not isinstance(row, (tuple, list)) or len(row) != size for row in rows)
    ):
        raise ValueError(f'{label} needs {minimum}–{maximum} points with {size} numbers each.')
    return [
        [_number(p, label, 0, 360 if i == 0 else 90) for i, p in enumerate(row)] for row in rows
    ]


def _wrap(a):
    return (a + 180) % 360 - 180


def _block(vertices):
    """Unwrap neighbouring azimuths and index the polygon by its bounding box."""
    points = [vertices[0]]
    for az, alt in vertices[1:]:
        delta = _wrap(az - points[-1][0])
        if abs(delta) == 180:
            raise ValueError('Split any exclusion edge spanning 180° into shorter segments.')
        points.append((points[-1][0] + delta, alt))
    if abs(points[-1][0] - points[0][0]) >= 180:
        raise ValueError('An exclusion must close without encircling the zenith.')
    xs, ys = zip(*points)
    edges = list(zip(points, points[1:] + points[:1]))
    area = sum(x * b - a * y for (x, y), (a, b) in edges)
    if abs(area) < 1e-10 or max(xs) - min(xs) >= 360:
        raise ValueError('An exclusion must enclose a nonzero patch of sky.')
    return min(xs), max(xs), min(ys), max(ys), edges


def _intersects(block, left, right, low, high):
    """Test the whole angular box, including a post inside the footprint."""
    x0, x1, y0, y1, edges = block
    if low > y1 or high < y0:
        return False
    # Try all overlapping copies at the 0/360° seam.
    x = x1 - (x1 - left) % 360
    while x + (right - left) >= x0:
        end = x + (right - left)
        inside = False
        for (u, v), (s, t) in edges:
            if min(u, s) <= end and max(u, s) >= x and min(v, t) <= high and max(v, t) >= low:
                if s == u:
                    return True
                a = v + (t - v) * (max(min(u, s), x) - u) / (s - u)
                b = v + (t - v) * (min(max(u, s), end) - u) / (s - u)
                if min(a, b) <= high and max(a, b) >= low:
                    return True
            if (v > low) != (t > low) and x < u + (s - u) * (low - v) / (t - v):
                inside = not inside
        if inside:
            return True
        x -= 360
    return False


@lru_cache(maxsize=256)
def _field(width, height):
    if not (0 < width < 180 and 0 < height < 180):
        raise ValueError('Camera fields must lie between 0° and 180°.')
    x, y = tan(radians(width / 2)), tan(radians(height / 2))
    return x, y, degrees(atan(hypot(x, y)))


@lru_cache(maxsize=256)
def _sweep(native, width, height):
    """Bound rotating Alt/Az frames around the extreme tile pointings.

    A mosaic grid can follow the celestial axes while each individual
    sensor remains oriented to the horizon. Triangle inequality on the
    sphere gives a safe radius even if the two rotations are unrelated.
    """
    dw = max(0.0, width - native[0])
    dh = max(0.0, height - native[1])
    radius = degrees(atan(hypot(tan(radians(dw / 2)), tan(radians(dh / 2)))))
    return radius + _field(*native)[2]


def _spread(alt, radius):
    """Azimuth half-span of a circle on the sphere, including pole crossings."""
    if abs(alt) + radius >= 90:
        return 180
    return degrees(asin(min(1.0, sin(radians(radius)) / cos(radians(alt)))))


class Balcony:
    """Compile and validate a snapshot for a single site, telescope and mount."""

    def __init__(self, profile, site, instrument, mount='altaz'):
        if not isinstance(profile, dict):
            raise ValueError('A balcony profile must be an object.')
        self.profile = p = dict(profile)
        self.mode = p.setdefault('mode', 'rect')
        if self.mode not in ('rect', 'mask', 'physical'):
            raise ValueError('Choose rect, mask or physical geometry.')
        if mount not in ('altaz', 'eq'):
            raise ValueError('Choose Alt/Az or EQ.')
        self.mount = mount
        phi = radians(site['latitude'])
        self.sp, self.cp = sin(phi), cos(phi)
        self.native = tuple(instrument['native_fov_deg'])
        _field(*self.native)
        self.margin = p['margin'] = _number(p.get('margin', 0), 'Margin', 0, 20)
        self.roll = p['roll'] = _number(p.get('roll', 0), 'Camera roll', -360, 360)
        limits = p.get('limits')
        if limits is None:
            limits = [
                site.get(k, v)
                for k, v in zip(
                    ('min_altitude', 'max_altitude', 'min_azimuth', 'max_azimuth'), (0, 90, 0, 360)
                )
            ]
        if not isinstance(limits, (tuple, list)) or len(limits) != 4:
            raise ValueError('Expected lower and upper altitude, start and end azimuth.')
        p['limits'] = [_number(v, 'Limit', 0, 90 if i < 2 else 360) for i, v in enumerate(limits)]
        self.low, self.high, self.start, stop = p['limits']
        self.span = 360 if stop - self.start == 360 else (stop - self.start) % 360
        self.planes = []
        if self.mode == 'rect':
            if self.low >= self.high or not self.span:
                raise ValueError(
                    'Check altitude range and azimuth span. Use 0–360° for all azimuths.'
                )
        elif self.mode == 'physical':
            self._physical(p, instrument)
        else:
            self._mask(p)
        blocks = p.setdefault('blocks', [])
        if not isinstance(blocks, list) or len(blocks) > 64:
            raise ValueError('Expected a list of up to 64 exclusion polygons.')
        p['blocks'] = [_rows(b, 2, 3, 512, 'Exclusion') for b in blocks]
        self.blocks = [_block(b) for b in p['blocks']]

    def _physical(self, p, instrument):
        self.heading = p['heading'] = _number(p.get('heading'), 'True heading', 0, 360)
        depth = p['depth'] = _number(p.get('depth'), 'Setback', 0.01, 100000)
        movement = p['movement'] = _number(p.get('movement', 0), 'Lens movement', 0, 10000)
        radius = movement + instrument['aperture_mm'] / 20
        self.depths = {}
        for edge in ('left', 'right', 'top', 'bottom'):
            value = p[edge] = _number(
                p.get(edge), edge, -100000 if edge == 'bottom' else 0.01, 100000
            )
            key = edge + 'Depth'
            d = self.depths[edge] = _number(p.get(key, depth), key, 0.01, 100000)
            if key in p:
                p[key] = d
            if d <= radius:
                raise ValueError('Each setback must exceed lens movement plus objective radius.')
            # Half spaces in a right / forward / up frame at the pupil.
            x, y, z, name = {
                'left': (d, value, 0, 'Left wall'),
                'right': (-d, value, 0, 'Right wall'),
                'top': (0, value, -d, 'Ceiling'),
                'bottom': (0, -value, d, 'Railing'),
            }[edge]
            norm = hypot(value, d)
            clearance = degrees(asin(radius / norm)) + self.margin
            self.planes.append((x / norm, y / norm, z / norm, clearance, name))
        if p['top'] / self.depths['top'] <= p['bottom'] / self.depths['bottom']:
            raise ValueError('The ceiling must be above the lower edge when seen from the lens.')
        self.start = self.heading - degrees(atan(p['left'] / self.depths['left']))
        self.span = self.heading + degrees(atan(p['right'] / self.depths['right'])) - self.start

    def _mask(self, p):
        samples = p['mask'] = _rows(p.get('mask'), 3, 2, 1000, 'Sky outline')
        self.start = samples[0][0]
        self.azs, self.lows, self.highs = [], [], []
        for i, (az, lo, hi) in enumerate(samples):
            x = (az - self.start) % 360
            if i and x == 0:
                x = 360
            if i and x <= self.azs[-1]:
                raise ValueError('Order outline samples clockwise, crossing north at most once.')
            if hi < lo:
                raise ValueError('Each outline point needs lower altitude ≤ upper altitude.')
            self.azs.append(x)
            self.lows.append(lo)
            self.highs.append(hi)
        self.span = self.azs[-1]
        if self.span == 360 and samples[0][1:] != samples[-1][1:]:
            raise ValueError('A closed 360° outline requires matching first and last heights.')

    def _heights(self, x):
        j = max(1, min(len(self.azs) - 1, bisect_right(self.azs, x)))
        f = (x - self.azs[j - 1]) / (self.azs[j] - self.azs[j - 1])
        return (
            self.lows[j - 1] * (1 - f) + self.lows[j] * f,
            self.highs[j - 1] * (1 - f) + self.highs[j] * f,
        )

    def bounds(self, az):
        """Raw lower/upper altitude at an azimuth, before exclusions and frame."""
        x = (az - self.start) % 360
        if x > self.span:
            return None
        if self.mode == 'rect':
            return self.low, self.high
        if self.mode == 'mask':
            return self._heights(x)
        c = cos(radians(az - self.heading))
        p = self.profile
        return (
            max(0.0, degrees(atan(c * p['bottom'] / self.depths['bottom']))),
            degrees(atan(c * p['top'] / self.depths['top'])),
        )

    def angle(self, alt, az):
        """Horizontal sensor axis CCW from +az towards +alt, in degrees."""
        if self.mount != 'eq':
            return self.roll
        a, h = radians(az), radians(alt)
        # Projection of the north celestial pole onto local tangent axes.
        return self.roll + degrees(
            atan2(self.cp * sin(a), cos(h) * self.sp - sin(h) * self.cp * cos(a))
        )

    def _basis(self, alt, az):
        """Basis with horizontal axes aligned to the central direction."""
        h, r = radians(alt), radians(self.angle(alt, az))
        ch, sh, cr, sr = cos(h), sin(h), cos(r), sin(r)
        return (0.0, ch, sh), (cr, -sr * sh, sr * ch), (-sr, -cr * sh, cr * ch)

    def corners(self, alt, az, fov=None):
        """Return the four sky corners in cyclic [azimuth, altitude] order."""
        w, h, _ = _field(*(fov or self.native))
        basis = self._basis(alt, az)
        return [[a % 360, b] for a, b in _vertices(az, basis, -w, w, -h, h)]

    def _outline_test(self, left, right, low, high):
        """Returns a reason if an azimuth/altitude box intersects an obstruction."""
        if self.mode != 'physical':
            x = (left - self.start) % 360
            end = x + (right - left)
            if self.span < 360 and end > self.span:
                return 'Left limit' if x > self.span and x >= 180 else 'Right limit'
            if self.mode == 'rect':
                if low < self.low:
                    return 'Lower limit'
                if high > self.high and self.high < 90:
                    return 'Upper limit'
            else:
                ranges = ((x, 360), (0, end - 360)) if end > 360 else ((x, end),)
                for a, b in ranges:
                    l1, h1 = self._heights(a)
                    l2, h2 = self._heights(b)
                    if low < max(l1, l2):
                        return 'Lower outline'
                    if high > min(h1, h2) and min(h1, h2) < 90:
                        return 'Upper outline'
                    # A narrow notch can fall entirely between two corners.
                    for j in range(bisect_right(self.azs, a), bisect_right(self.azs, b)):
                        if low < self.lows[j]:
                            return 'Lower outline'
                        if high > self.highs[j] and self.highs[j] < 90:
                            return 'Upper outline'
        if low < 0:
            return 'Horizon'
        for i, block in enumerate(self.blocks):
            if _intersects(block, left, right, low, high):
                return f'Exclusion {i + 1}'
        return ''

    def _planes_test(self, alt, az, w, h, sweep=0.0):
        # A spherical rectangle is a gnomonic quadrilateral. Its normalised
        # corner vectors span its interior. With nonnegative inward clearance,
        # four plane tests therefore cover edges and every interior ray.
        a = radians(az - self.heading)
        sa, ca = sin(a), cos(a)
        basis = self._basis(alt, az)
        scale = sqrt(1 + w * w + h * h)
        nearby = False
        for x, y, z, clear, name in self.planes:
            u, v = x * ca - y * sa, y * ca + x * sa
            c, dx, dy = [u * r + v * f + z * k for r, f, k in basis]
            clearance = clear + sweep
            nearest = c if sweep else (c - abs(dx * w) - abs(dy * h)) / scale
            if clearance >= 90 or nearest < sin(radians(clearance)):
                return name, False
            if nearest < sin(radians(min(90, clearance + 0.28))):
                nearby = True
        return '', nearby

    def _box_test(self, az, basis, x0, x1, y0, y1, depth=0):
        """Bound each footprint cell and refine only ambiguous overlaps.

        A small conservative remainder is kept at unresolved edges. This
        catches posts wholly inside the frame and narrow outline notches.
        """
        vertices = _vertices(az, basis, x0, x1, y0, y1)
        left, right, low, high = _extents(az, basis, vertices, x0, x1, y0, y1)
        extra = _spread(max(abs(low), abs(high)), self.margin) if self.margin else 0
        if right - left + 2 * extra >= 360:
            left, right = az - 180, az + 180
        else:
            left, right = left - extra, right + extra
        reason = self._outline_test(left, right, low - self.margin, high + self.margin)
        if not reason or self.mode == 'rect' and not self.blocks:
            return reason
        if depth >= 5:
            return reason
        for a, b in vertices:
            # Buffer each point too, so near misses terminate early.
            pad = _spread(b, self.margin) if self.margin else 0
            if self._outline_test(a - pad, a + pad, b - self.margin, b + self.margin):
                return reason
        xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
        for xs, xe in ((x0, xm), (xm, x1)):
            for ys, ye in ((y0, ym), (ym, y1)):
                hit = self._box_test(az, basis, xs, xe, ys, ye, depth + 1)
                if hit:
                    return hit
        return ''

    def classify(self, alt, az, fov=None):
        """Return (clear, partial or blocked, reason). Only clear is schedulable."""
        status, reason, _ = self.sample(alt, az, fov)
        return status, reason

    def sample(self, alt, az, fov=None):
        """Also flag passages near an edge for finer time sampling."""
        if alt < 0:
            return 'blocked', 'Horizon', False
        limits = self.bounds(az)
        if limits is None:
            x = (az - self.start) % 360
            left = 360 - x < x - self.span
            if self.mode == 'physical':
                return 'blocked', 'Left wall' if left else 'Right wall', False
            return 'blocked', 'Left limit' if left else 'Right limit', False
        if alt < limits[0]:
            return 'blocked', 'Railing' if self.planes else 'Lower limit', False
        if alt > limits[1]:
            return 'blocked', 'Ceiling' if self.planes else 'Upper limit', False
        for i, b in enumerate(self.blocks):
            if _intersects(b, az, az, alt, alt):
                return 'blocked', f'Exclusion {i + 1}', False

        width, height = fov or self.native
        w, h, r = _field(width, height)
        sweep = 0.0
        if self.mount == 'altaz' and (width > self.native[0] or height > self.native[1]):
            r = sweep = _sweep(self.native, width, height)
        nearby = False
        if self.planes:
            failure, nearby = self._planes_test(alt, az, w, h, sweep)
            if failure:
                return 'partial', failure, False
            if not self.blocks and alt >= r + self.margin + 0.28:
                return 'clear', '', nearby

        # A half-diagonal enclosing circle is cheap, prevents unnecessary
        # corner work in the interior, and stays valid through a field turn.
        radius = r + self.margin + 0.28
        ext = _spread(alt, radius)
        if not self._outline_test(az - ext, az + ext, alt - radius, alt + radius):
            return 'clear', '', nearby
        if sweep:
            radius = sweep + self.margin
            ext = _spread(alt, radius)
            reason = self._outline_test(az - ext, az + ext, alt - radius, alt + radius)
        else:
            reason = self._box_test(az, self._basis(alt, az), -w, w, -h, h)
        return ('partial' if reason else 'clear'), reason, True


def _vertices(az, basis, x0, x1, y0, y1):
    """Four unwrapped sky coordinates in the tangent frame."""
    c, u, v = basis
    points = []
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        r = x * u[0] + y * v[0]
        f = c[1] + x * u[1] + y * v[1]
        z = c[2] + x * u[2] + y * v[2]
        points.append((az + degrees(atan2(r, f)), degrees(atan2(z, hypot(r, f)))))
    return points


def _extents(az, basis, vertices, x0, x1, y0, y1):
    """Exact altitude extrema, including interior edge maxima and a pole."""
    c, u, v = basis
    a, h = zip(*vertices)
    left, right, low, high = min(a), max(a), min(h), max(h)
    # A rotated sub-cell can cross the meridian opposite its parent.
    if right - left > 180:
        adjusted = [p if p >= az else p + 360 for p in a]
        left, right = min(adjusted), max(adjusted)
    if c[2] > 0 and x0 <= u[2] / c[2] <= x1 and y0 <= v[2] / c[2] <= y1:
        return az - 180, az + 180, low, 90.0
    for p, q, lo, hi, j, k in ((x0, x1, y0, y1, u[2], v[2]), (y0, y1, x0, x1, v[2], u[2])):
        for edge in (p, q):
            base = c[2] + edge * j
            if base:
                at = k * (1 + edge * edge) / base
                if lo < at < hi:
                    z = (base + at * k) / sqrt(1 + edge * edge + at * at)
                    h = degrees(asin(min(1.0, max(-1.0, z))))
                    low, high = min(low, h), max(high, h)
    return left, right, low, high
