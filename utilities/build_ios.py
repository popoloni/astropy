"""Build the portable iOS project without personal settings or desktop dependencies."""
import ast
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = 'AstroScope_Balcony'
DESKTOP = {'astropy', 'astroplan', 'ephem', 'erfa', 'scipy', 'numpy', 'skyfield',
           'matplotlib', 'kivy', 'pandas', 'playwright', 'pytest'}


def files():
    yield from ('config.json', 'scope_data.json', 'utilities/__init__.py', 'utilities/time_sim.py')
    for item in ('main.py', 'ios_app.py', 'preferences.py', 'wiki.js', '__init__.py', 'requirements.txt', 'README.md',
                 'night_files.py', 'night_files.js', 'mini_sync.py', 'vaonis.py', 'orion.py', 'orion_library.py', 'orion.js',
                 'dwarf_wire.py', 'dwarf_transfer.py',
                 'planner.html', 'planner.js', 'field.js', 'sky.js', 'charts.js',
                 'balcony.js', 'photo.js', 'observatories.js', 'geolocation.js', 'geolocation.py',
                 'tz.js', 'tz-LICENSE.txt'):
        yield 'mobile_app/' + item
    for name in ('BALCONY', 'IMAGING', 'INSTRUMENTS', 'PHOTO', 'EXPOSURE', 'GAIN_FILTER_SOURCES', 'MOON_SKY'):
        yield 'documentation/' + name + '.md'
    for guide in ('README.md', 'importazione-ios-telescopi.md', 'piani-notturni.md'):
        yield 'documentation/night-plans/' + guide
    # Older setup and balcony lessons are still referenced from the phone docs.
    yield 'documentation/guide/AstroScope_Guide.pdf'
    for language in ('EN', 'IT'):
        yield f'documentation/guide/AstroScope_Mini_Sync_RC4_{language}.pdf'
        for model in ('DWARF_Mini', 'Vespera_Passengers'):
            for ext in ('md', 'svg', 'pdf'):
                yield f'documentation/guide/{model}_{language}.{ext}'
    for folder in ('config','catalogs','astronomy','models','analysis'):
        for file in (ROOT / folder).rglob('*.py'):
            if '__pycache__' not in file.parts:
                yield file.relative_to(ROOT).as_posix()
    for name in ('objects.json','objects.csv','simbad-objects.json',
                 'constellations.json','nebula-paths.json'):
        yield 'catalogs/' + name


def check(file):
    if file.suffix != '.py':
        return
    code = ast.parse(file.read_text(encoding='utf-8'), filename=str(file), feature_version=(3,10))
    for node in ast.walk(code):
        if isinstance(node, ast.Import):
            modules = [i.name for i in node.names]
        elif isinstance(node, ast.ImportFrom):
            modules = [node.module or '']
        else:
            continue
        for module in modules:
            if module.split('.')[0] in DESKTOP:
                raise ValueError(f'Unexpected desktop dependency {module} in {file}')


def phone_settings():
    """Keep package-level defaults consistent with the mobile Setup screen."""
    config = json.loads((ROOT / 'config.json').read_text(encoding='utf-8'))
    scopes = json.loads((ROOT / 'scope_data.json').read_text(encoding='utf-8'))
    mobile = config.get('ios', {})
    for entries, key in ((config['locations'], mobile.get('default_location', 'milano')),
                         (scopes, mobile.get('default_scope', 'vespera_passenger'))):
        if key not in entries:
            raise ValueError(f'Unknown iOS default {key!r}')
        for name, entry in entries.items():
            entry['default'] = name == key
    return {'config.json': config, 'scope_data.json': scopes}


def build(output):
    paths = sorted(files())
    settings = phone_settings()
    for name in paths:
        check(ROOT / name)
    with ZipFile(output, 'w', compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name in paths:
            if name in settings:
                archive.writestr(PACKAGE + '/' + name, json.dumps(settings[name], indent=2) + '\n')
            else:
                archive.write(ROOT / name, PACKAGE + '/' + name)
    print(f'{len(paths)} files in {output}')


if __name__ == '__main__':
    build(Path.cwd() / (PACKAGE + '_iOS.zip'))
