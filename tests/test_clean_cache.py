"""The suggested cleanup command must preserve observation data and other projects."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1] / 'utilities'


class CleanupTests(unittest.TestCase):
    def test_preview_and_remove_from_another_directory(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work) / 'my project'
            scripts = root / 'utilities'
            scripts.mkdir(parents=True)
            for name in ('clean_cache.py', 'clean.sh'):
                shutil.copy(TOOLS / name, scripts)
            caches = ['config/__pycache__/x.pyc', 'old.pyc', '.pytest_cache/stale']
            keep = ['observatory.json', 'astroscope-display.json', 'data.bak', 'logs/session.log',
                    '.venv/a.pyc', 'some-env/pyvenv.cfg', 'some-env/test.pyc', '.git/x.pyc',
                    'subproject/.git/config', 'subproject/a.pyc', '../external/x.pyc',
                    '../.matplotlib/fontlist.json']
            for name in caches + keep:
                item = root / name
                item.parent.mkdir(parents=True, exist_ok=True)
                item.write_text('keep')
            if sys.platform != 'win32':
                (root / '.mypy_cache').symlink_to(Path(work) / 'external', target_is_directory=True)
                (root / 'external').symlink_to(Path(work) / 'external', target_is_directory=True)
            launch = [sys.executable, '-S', scripts / 'clean_cache.py']
            if shutil.which('sh') and sys.platform != 'win32':
                launch = ['sh', scripts / 'clean.sh']
            preview = subprocess.check_output(launch + ['--dry-run'], cwd=work, text=True)
            self.assertIn('__pycache__', preview)
            self.assertTrue(all((root / p).is_file() for p in caches))
            subprocess.check_output(launch, cwd=work)
            self.assertFalse(any((root / p).exists() for p in caches))
            self.assertTrue(all((root / p).read_text() == 'keep' for p in keep))
            self.assertEqual(subprocess.check_output(launch, cwd=work), b'')
