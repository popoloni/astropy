"""Headless integration checks for the optional Kivy prototype.

The iOS launchers use the web interface, tested in test_ios_night_plan.
Reuse the existing scoped host doubles. No system-wide module replacements.
"""
import ast
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

if __package__:
    from .test_ux_features import _UXTest
else:
    from test_ux_features import _UXTest


class TestPrototypeIntegration(_UXTest):
    def test_imports(self):
        for module, names in [
            (self.gestures, ('GestureManager', 'SwipeableWidget', 'AstronomyGestures')),
            (self.themes, ('ThemeManager', 'ThemedWidget', 'get_theme_manager')),
        ]:
            for name in names:
                self.assertTrue(callable(getattr(module, name)))

    def test_theme_manager(self):
        manager = self.themes.get_theme_manager()
        self.assertIs(manager, self.themes.get_theme_manager())
        original = manager.current_theme
        themes = manager.get_available_themes()
        self.assertGreaterEqual(len(themes), 3)
        for theme in themes:
            if theme['id'] != original:
                self.assertTrue(manager.set_theme(theme['id']))
                self.assertEqual(self.themes.get_theme_manager().current_theme, theme['id'])
                self.assertEqual(len(manager.get_color('background_primary')), 4)
                self.assertTrue(manager.set_theme(original))

    def test_gesture_manager(self):
        widget = SimpleNamespace(gesture_manager=self.manager)
        add, remove = Mock(), Mock()
        self.gestures.AstronomyGestures.setup_target_gestures(
            widget, {'add_to_planned': add, 'remove': remove})
        self.touch(180)
        add.assert_called_once()
        remove.assert_not_called()
        self.touch(-180, start=3)
        remove.assert_called_once()

    def test_screen_integration(self):
        # Validate the optional screen's actual imports without starting a GUI.
        src = Path(__file__).resolve().parents[1]/'mobile_app/screens/targets_screen.py'
        found = set()
        modules = {'utils.gesture_manager': self.gestures, 'utils.theme_manager': self.themes}
        for node in ast.walk(ast.parse(src.read_text(encoding='utf-8'))):
            if isinstance(node, ast.ImportFrom) and node.module in modules:
                found.add(node.module)
                for entry in node.names:
                    self.assertTrue(hasattr(modules[node.module], entry.name))
        self.assertEqual(found, set(modules))


if __name__ == '__main__':
    unittest.main()
