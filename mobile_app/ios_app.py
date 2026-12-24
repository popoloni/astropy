"""Local iOS interface. No Kivy, subprocesses, hosted resources or package installs."""
from io import BytesIO
import sys
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path
import secrets
from threading import Thread, Event, Lock
from config import session
from mobile_app import geolocation, preferences, mini_sync
from mobile_app.preferences import display_file, red_enabled, set_display
from urllib.parse import parse_qs, urlsplit

from analysis.night_plan import build_night_plan
from astronomy.celestial import calculate_moon_illumination
from astronomy import calculate_altaz, calculate_moon_position, get_moon_phase_icon
from astronomy.celestial import NoSolarEventError, TWILIGHT_ALTITUDES
from astronomy.time_utils import as_utc, utc_to_local
from config import settings
from config.session import (SCOPES, SITES, DEFAULTS, DEFAULT_SCOPE, selection as _selection,
                            update_setup, number)
from analysis import night_plan, plan_export
from astronomy.calibration import fit_profile, direction

HERE = Path(__file__).resolve().parent
SCRIPTS = ('planner.js', 'wiki.js', 'sky.js', 'photo.js', 'balcony.js', 'charts.js', 'field.js',
           'night_files.js', 'orion.js', 'observatories.js', 'tz.js', 'geolocation.js')
# The CLI can keep its own defaults (including an EQ-capable telescope).
# Also support an old config.json that predates the two iOS settings.
_mobile = settings.CONFIG.get('ios', {})
_site = _mobile.get('default_location', 'milano')
_scope = _mobile.get('default_scope', 'vespera_passenger')
OPTIONS = {
    **DEFAULTS,
    'location': _site if _site in SITES else DEFAULTS['location'],
    'scope': _scope if _scope in SCOPES else DEFAULT_SCOPE,
    'locations': {k: v['name'] for k, v in SITES.items()},
    'scopes': {k: v['name'] for k, v in SCOPES.items()},
    'instruments': SCOPES,
}


def _clock(t):
    return utc_to_local(t).strftime('%H:%M %Z') if t is not None else None


def _options():
    current = session.directory_options(session.read_store())
    return {**OPTIONS, **current, 'pythonista': _pythonista(),
            'preferences': preferences.read(current['observatories'])['preferences']}


def _json_object(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError('Duplicate field in JSON. Check the original file.')
        data[key] = value
    return data


def _reject_constant(_):
    raise ValueError('Use finite numbers in JSON.')


def _decode(data):
    return json.loads(data, object_pairs_hook=_json_object, parse_constant=_reject_constant)


def _payload(plan, catalog, revision, record):
    """Keep clock labels separate from UTC minute offsets in every chart."""
    start, end = as_utc(plan.start), as_utc(plan.end)
    step = timedelta(minutes=max(1, settings.TRAJECTORY_INTERVAL_MINUTES))

    def minutes(t):
        return round((as_utc(t) - start).total_seconds() / 60, 7)

    def interval(a, b):
        return [minutes(a), minutes(b), _clock(a), _clock(b)]

    def slot(a, b, obj):
        from analysis.imaging import slot_progress
        return [minutes(a), minutes(b), utc_to_local(a).strftime('%H:%M:%S %Z'),
                utc_to_local(b).strftime('%H:%M:%S %Z'), obj.name, slot_progress(obj,a,b)]

    def track(a, b, obj=None):
        t, finish = as_utc(a), as_utc(b)
        samples = []
        while True:
            alt, az = calculate_altaz(obj, t) if obj else calculate_moon_position(t)
            samples.append([minutes(t), round(alt, 2), round(az, 2), _clock(t)])
            if t >= finish:
                return samples
            t = min(t + step, finish)

    def basic(obj):
        field = getattr(obj, 'field_size', None)
        im = getattr(obj, 'imaging', None) or {}
        return dict(
            name=obj.name, type=obj.object_type or 'Unknown', mag=obj.magnitude, fov=obj.fov,
            ra=math.degrees(obj.ra), dec=math.degrees(obj.dec),
            imaging=dict(im, field=im.get('field') or field or [settings.SCOPE_FOV_WIDTH, settings.SCOPE_FOV_HEIGHT]),
            windows=[interval(a,b) for a,b in getattr(obj,'visibility_periods',[])],
            exits=getattr(obj,'exit_reasons',[]))

    def target(obj):
        exposure, frames, panels = obj.required_exposure or (None, None, None)
        return dict(
            **basic(obj),
            hours=obj.visibility_hours, multi=obj.is_multi_night_candidate,
            exposure=exposure, frames=frames, panels=panels,
            nightTrack=track(start,end,obj),
            moon=[interval(a, b) for a, b in obj.moon_influence_periods],
            tracks=[track(a, b, obj) for a, b in obj.visibility_periods],
            members=[target(m) for m in getattr(obj, 'objects', ())],
            # The mosaic grid shows simultaneous tracks. A member's own
            # detail view still includes its entire standalone night.
            sharedTracks=[[track(a, b, m) for a, b in obj.visibility_periods]
                          for m in getattr(obj, 'objects', ())])

    ticks = []
    t = start.replace(second=0, microsecond=0) + timedelta(minutes=1)
    while t < end:
        if utc_to_local(t).minute == 0:
            ticks.append([minutes(t), _clock(t)])
        t += timedelta(minutes=1)
    return dict(
        profile=settings.BALCONY.profile, revision=revision, hasPrevious='previous' in record,
        pythonista=_pythonista(), nativeLinks=_pythonista() or _juno(),
        siteId=settings.DEFAULT_LOCATION_ID, scopeId=settings.DEFAULT_SCOPE_ID,
        position=settings.DEFAULT_LOCATION['position'], balcony=settings.DEFAULT_LOCATION['balcony'],
        aperture=settings.APERTURE, latitude=settings.LATITUDE, longitude=settings.LONGITUDE,
        bortle=settings.BORTLE_INDEX, elevation=settings.ELEVATION,
        startUTC=start.timestamp(), endUTC=end.timestamp(), mount=settings.IMAGING['mount'],
        imaging={k:v for k,v in settings.IMAGING.items() if not k.startswith('_')},
        mosaicEnabled=settings.MOSAIC_ENABLED,
        observations=record.get('observations',[]), log=record.get('log',[]),
        catalog=[basic(o) for o in catalog],
        date=plan.evening.isoformat(), site=settings.DEFAULT_LOCATION['name'],
        scope=settings.SCOPE_NAME, twilight=settings.TWILIGHT_TYPE, timezone=settings.TIMEZONE,
        limits=[settings.MIN_ALT, settings.MAX_ALT, settings.MIN_AZ, settings.MAX_AZ],
        scopeFov=[settings.SCOPE_FOV_WIDTH, settings.SCOPE_FOV_HEIGHT],
        mosaicFov=[settings.MOSAIC_FOV_WIDTH, settings.MOSAIC_FOV_HEIGHT],
        start=_clock(start), end=_clock(end), minutes=minutes(end), ticks=ticks,
        sunset=_clock(plan.sunset) or '—', sunrise=_clock(plan.sunrise) or '—',
        moon=dict(phase=get_moon_phase_icon(plan.moon_phase)[1],
                  illumination=round(100 * calculate_moon_illumination(plan.start)),
                  rise=_clock(plan.moon_rise), set=_clock(plan.moon_set), track=track(start, end)),
        count=len(plan.visible),
        targets=[target(o) for o in sorted(plan.targets, key=lambda x: as_utc(x.visibility_periods[0][0]))],
        schedules={mode.value: [slot(a, b, o) for a, b, o in slots]
                   for mode, slots in plan.schedules.items()},
        report=plan.report)


class NightResult(dict):
    """Keep export data server-side only, with the original bounded job."""
    snapshots = None


@mini_sync.with_planning
def calculate(params):
    evening = date.fromisoformat(params['date']) if params.get('date') else None
    with _selection(params, active=True) as (revision, record), mini_sync.profile():
        catalog = night_plan.get_objects_from_catalog()
        plan = build_night_plan(
            evening, objects=catalog, use_margins=False, mosaic=settings.MOSAIC_ENABLED,
            multi_night=settings.IMAGING['multi_night'], no_duplicates=params.get('dedup', '1') == '1')
        result = NightResult(_payload(plan, catalog, revision, record))
        if settings.DEFAULT_SCOPE_ID in (plan_export.MINI, plan_export.PASSENGER):
            result.snapshots = plan_export.freeze(plan, revision)
            if settings.DEFAULT_SCOPE_ID == plan_export.PASSENGER:
                # Server-only provenance: do not change legacy draft equality.
                result.vaonis_refs = {
                    mode.value: {i: getattr(obj, 'vaonis_ref', None)
                                 for i, (_, _, obj) in enumerate(slots, 1)}
                    for mode, slots in plan.schedules.items()}
                # Only a homogeneous group can become a single manual target.
                # Retain this information outside saved astroscope.night/1 files.
                result.member_kinds = {
                    mode.value: {i: [member.object_type for member in obj.objects]
                                 for i, (_, _, obj) in enumerate(slots, 1)
                                 if getattr(obj, 'objects', None)}
                    for mode, slots in plan.schedules.items()}
                result['passengerDays'] = {
                    mode: [[date.fromisoformat(t[:10]).strftime('%d/%m') for t in row['local']]
                           for row in snap['blocks']]
                    for mode, snap in result.snapshots.items()}
            result.site = (settings.LATITUDE, settings.LONGITUDE, settings.DEFAULT_LOCATION['name'])
        return result


def pick_photo():
    # The user selects a single file through the host's UI. Nothing is stored.
    try:
        import photos
    except ImportError:
        raise ValueError('Use the image file chooser on this host.')
    image = photos.pick_image()
    if image is None:
        raise ValueError('No image selected.')
    image.thumbnail((4096,4096))
    result=BytesIO()
    image.convert('RGB').save(result, format='JPEG', quality=96)
    return result.getvalue()


class _PlanRequests:
    """Let slow phones poll without starting the calculation again.

    One calculation can run at a time (settings are shared). Retain a few
    completed responses so a dropped connection can retrieve its own result.
    Every new user action gets a new identifier, even on the same evening.
    """
    def __init__(self):
        self.lock = Lock()
        self.jobs = {}

    def poll(self, key, params, wait=1.5):
        if not key or len(key) > 96:
            raise ValueError('Invalid night request.')
        with self.lock:
            if key not in self.jobs:
                # A second page can also use this server. Don't queue threads
                # behind the configuration lock while an earlier job runs.
                if any(not task[1].is_set() for task in self.jobs.values()):
                    return None
                if len(self.jobs) >= 3:
                    del self.jobs[next(iter(self.jobs))]
                ready, result = Event(), []

                def compute():
                    try:
                        result.append(calculate(params))
                    except Exception as exc:
                        result.append(exc)
                    finally:
                        ready.set()

                Thread(target=compute, daemon=True).start()
                self.jobs[key] = (params, ready, result)
            original, ready, result = self.jobs[key]
            if params != original:
                raise ValueError('Start a new request after changing settings.')
        if not ready.wait(wait):
            return None
        if isinstance(result[0], Exception):
            raise result[0]
        return result[0]


def _pythonista():
    return hasattr(sys.modules.get('ui'), 'WebView')


def _juno():
    return sys.platform in ('ios', 'iphoneos') or 'juno' in sys.modules


def open_article(url):
    """External handoff for iOS WebViews that do not support new windows."""
    if (not isinstance(url, str) or len(url) > 2048 or not url.isascii()
            or any(ord(char) <= 32 or ord(char) == 127 for char in url)
            or not url.startswith('https://en.wikipedia.org/wiki/')):
        raise ValueError('Choose an object on Wikipedia.')
    import webbrowser
    if _pythonista():
        opened = webbrowser.get('safari').open(url)
    elif _juno():
        opened = webbrowser.open_new(url)
    else:
        raise ValueError('Use the Wikipedia link in your browser.')
    if opened is False:
        raise ValueError('Unable to open Safari.')


class _Handler(BaseHTTPRequestHandler):
    """Serve fixed local resources and validated, profile-scoped changes on loopback."""
    def _send(self, value, status=200, mime=None):
        if isinstance(value, bytes):
            data, kind = value, mime or 'text/html'
        else:
            data, kind = json.dumps(value, allow_nan=False).encode(), 'application/json'
        self.send_response(status)
        self.send_header('Content-Type', kind + '; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy',
                         "default-src 'none'; script-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; style-src 'unsafe-inline'; "
                         "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlsplit(self.path)
        base = self.server.base
        try:
            for script in SCRIPTS:
                if path.path == base + script:
                    return self._send((HERE / script).read_bytes(), mime='application/javascript')
            if path.path == base:
                html = (HERE / 'planner.html').read_bytes()
                if red_enabled():
                    html = html.replace(b'<html lang="en">', b'<html lang="en" data-red>', 1)
                    html = html.replace(b'content="#081322"', b'content="#000000"', 1)
                self._send(html)
            elif path.path == base + 'simbad':
                self._send((HERE.parent/'catalogs'/'simbad-objects.json').read_bytes(), mime='application/json')
            elif path.path == base + 'constellations':
                self._send((HERE.parent/'catalogs'/'constellations.json').read_bytes(), mime='application/json')
            elif path.path == base + 'position':
                params = {k:v[-1] for k,v in parse_qs(path.query,max_num_fields=12).items()}
                with _selection(params, active=True):
                    t = datetime.fromtimestamp(number(params['time'],-2208988800,7258118400,'Time'), timezone.utc)
                    alt,az = direction(params['ra'],params['dec'],t)
                    self._send(dict(alt=alt,az=az))
            elif path.path == base + 'options':
                self._send(_options())
            elif path.path == base + 'plan':
                query = parse_qs(path.query, max_num_fields=12)
                params = {key: vals[-1] for key, vals in query.items()}
                params.setdefault('location', OPTIONS['location'])
                params.setdefault('scope', OPTIONS['scope'])
                key = self.headers.get('X-Night-Request')
                data = self.server.plans.poll(key, params) if key else calculate(params)
                if data is None:
                    return self._send({'pending': True}, 202)
                self._send(data)
            else:
                self._send({'error': 'Unknown planner page.'}, 404)
        except (BrokenPipeError, ConnectionResetError):
            pass  # The user closed the view while the calculation was running.
        except (ValueError, KeyError, TypeError, NoSolarEventError, OverflowError) as exc:
            self._send({'error': str(exc)}, 400)
        except Exception:
            import traceback
            traceback.print_exc()
            self._send({'error': 'Could not load the night. Check the project files and console.'}, 500)

    def do_POST(self):
        try:
            actions = ('edit', 'display', 'preferences', 'wikipedia', 'fit', 'photo',
                       'observatories', 'geolocation', 'night-files')
            if self.path not in (self.server.base + action for action in actions):
                return self._send({'error':'Unknown action.'},404)
            length = int(self.headers.get('Content-Length',0))
            limit = 16 * 1024 * 1024 if self.path.endswith('/observatories') else 512000
            if not 0 < length <= limit or self.headers.get_content_type() != 'application/json':
                return self._send({'error':f'Expected a JSON request up to {limit//1024} KiB.'},400)
            body = _decode(self.rfile.read(length))
            if not isinstance(body,dict):
                raise ValueError('Expected an object.')
            if self.path.endswith('/night-files'):
                if str(body.get('action', '')).startswith('orion-'):
                    # The optical device and the account are separate trust domains.
                    host = f'127.0.0.1:{self.server.server_port}'
                    if (self.headers.get('Host') != host or self.headers.get('Origin') != 'http://' + host
                            or self.headers.get('X-AstroScope-Profile') != 'Singularity'):
                        return self._send({'error':'Apri il planner locale per accedere a Singularity.'},403)
                    try:
                        data = self.server.transfers.handle(body, self.server.plans, _decode)
                    except ValueError as exc:
                        return self._send({'error':str(exc)},400)
                    except Exception:
                        # Do not log account data, provider responses or tracebacks.
                        return self._send({'error':'Verifica la sessione e la bozza in Singularity.'},400)
                    return self._send(data)
                try:
                    data = self.server.transfers.handle(body, self.server.plans, _decode)
                except (OSError, ConnectionError):
                    raise ValueError('Check local files or Wi-Fi. After sending, verify the receipt before retrying.')
                return self._send(data)
            if self.path.endswith('/geolocation'):
                return self._send(geolocation.current_position() if _pythonista() else {'native': False})
            if self.path.endswith('/observatories'):
                if body.get('action') == 'import' and isinstance(body.get('profile'), str):
                    body['profile'] = _decode(body['profile'])
                return self._send(session.manage_observatory(body))
            if self.path.endswith('/display'):
                set_display(body.get('red'))
                return self._send({'red': body['red']})
            if self.path.endswith('/preferences'):
                preferences.update(preferences=preferences.clean(body))
                return self._send({'saved': True})
            if self.path.endswith('/wikipedia'):
                open_article(body.get('url'))
                return self._send({'opened': True})
            if self.path.endswith('/photo'):
                return self._send(pick_photo(),mime='image/jpeg')
            params = body['setup']
            if not isinstance(params,dict) or not all(isinstance(params.get(k),str) for k in ('scope','location','mount')):
                raise ValueError('Select a complete telescope setup first.')
            if self.path.endswith('/fit'):
                with _selection(params, active=True) as (rev,record):
                    if rev != body['revision']:
                        raise ValueError('Refresh this night before refining the mask.')
                    profile=fit_profile(settings.BALCONY, record.get('observations',[]))
                    return self._send({'profile':profile})
            self._send(update_setup(params,body))
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (ValueError, KeyError, TypeError, OverflowError, IndexError, AttributeError, RecursionError) as e:
            self._send({'error':str(e)},400)
        except OSError:
            self._send({'error':'Unable to save. Keep the entire project in a writable folder.'},500)
        except Exception:
            import traceback
            traceback.print_exc()
            self._send({'error':'Could not process this change.'},500)

    def log_message(self, *args):
        pass


class _LocalServer(ThreadingHTTPServer):
    def server_close(self):
        try:
            if hasattr(self, 'transfers'):
                self.transfers.orion.close()
        finally:
            super().server_close()


def make_server():
    server = _LocalServer(('127.0.0.1', 0), _Handler)
    from mobile_app.night_files import Transfers
    server.transfers = Transfers()
    server.plans = _PlanRequests()
    server.base = '/' + secrets.token_urlsafe(16) + '/'
    server.url = f'http://127.0.0.1:{server.server_port}{server.base}'
    return server


def run():
    """Keep the loopback server alive until the Pythonista view closes or Juno stops."""
    with make_server() as server:
        print('AstroScope -', server.url, flush=True)
        try:
            import ui  # Built into Pythonista only
        except ImportError:
            ui = None
        if ui is not None and hasattr(ui, 'WebView'):
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                view = ui.WebView()
                view.name = 'AstroScope 1.5.0 beta 1 · RC5'
                view.background_color = '#000000'
                view.load_url(server.url)
                # Keep the host close button and avoid the bright title strip.
                try:
                    view.present('fullscreen', title_bar_color='#050405', title_color='#d74b48')
                except TypeError:
                    view.present('fullscreen')
                view.wait_modal()
            finally:
                server.shutdown()
                worker.join()
        else:
            import webbrowser
            # In Juno's script runner new=0 keeps the loopback planner in
            # Output. Only explicit article requests should leave the app.
            if _juno():
                webbrowser.open(server.url)
            else:
                webbrowser.open_new(server.url)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
