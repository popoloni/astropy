"""Headless tests of the retained Kivy gesture and theme managers."""

import importlib.util
import math
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


class _Vector:
    """The small subset of kivy.vector.Vector used for touch coordinates."""

    def __init__(self, pos):
        self.x, self.y = pos

    def __sub__(self, other):
        return _Vector((self.x - other.x, self.y - other.y))

    def length(self):
        return math.hypot(self.x, self.y)

    def distance(self, other):
        return (self - other).length()


def _load(name):
    # A private module per test keeps Kivy doubles and theme singletons out
    # of the app's package namespace, even if a real Kivy is already loaded.
    path = Path(__file__).resolve().parents[1] / 'mobile_app' / 'utils' / (name + '.py')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _UXTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = SimpleNamespace(user_data_dir=directory.name)
        self.clock, self.log = Mock(), Mock()
        with patch.dict(sys.modules, {
            'kivy': SimpleNamespace(),
            'kivy.event': SimpleNamespace(EventDispatcher=object),
            'kivy.properties': SimpleNamespace(NumericProperty=float, BooleanProperty=bool),
            'kivy.clock': SimpleNamespace(Clock=self.clock),
            'kivy.vector': SimpleNamespace(Vector=_Vector),
            'kivy.logger': SimpleNamespace(Logger=self.log),
            'kivy.app': SimpleNamespace(App=SimpleNamespace(get_running_app=lambda: app)),
        }):
            self.gestures = _load('gesture_manager')
            self.themes = _load('theme_manager')
        self.manager = self.gestures.GestureManager()

    def touch(self, dx=0, start=1):
        touch = SimpleNamespace(id=1, pos=(200, 80), time_start=start, time_end=start + 0.25)
        self.manager.on_touch_down(touch)
        touch.pos = (200 + dx, 80)
        self.manager.on_touch_move(touch)
        self.manager.on_touch_up(touch)


class TestGestureManager(_UXTest):
    def test_gesture_manager_creation(self):
        self.assertEqual(self.manager.touches, {})
        self.assertEqual(self.manager.swipe_threshold, 100)
        self.assertEqual(self.manager.long_press_time, 0.8)
        self.assertEqual(self.manager.double_tap_time, 0.3)

    def test_sensitivity_configuration(self):
        self.manager.swipe_threshold = 125
        self.manager.long_press_time = 1.0
        self.manager.double_tap_time = 0.5
        swipe, double = Mock(), Mock()
        self.manager.register_gesture('swipe_left', swipe)
        self.manager.register_gesture('double_tap', double)
        self.touch(-120)
        swipe.assert_not_called()
        self.touch(-130)
        swipe.assert_called_once()
        self.touch(start=2)
        self.touch(start=2.4)
        double.assert_called_once()
        self.assertEqual(self.clock.schedule_once.call_args.args[1], 1.0)

    def test_callback_registration(self):
        callback = Mock()
        self.manager.register_gesture('swipe_left', callback)
        self.assertEqual(self.manager.gesture_callbacks['swipe_left'], [callback])
        self.touch(-150)
        self.manager.unregister_gesture('swipe_left', callback)
        self.touch(-150)
        callback.assert_called_once()
        self.assertEqual(self.manager.touches, {})


class TestThemeManager(_UXTest):
    def setUp(self):
        super().setUp()
        self.theme = self.themes.ThemeManager()

    def test_theme_manager_creation(self):
        self.assertEqual(self.theme.get_current_theme(), 'light')
        self.assertIn(self.theme.current_theme, self.theme.themes)

    def test_available_themes(self):
        themes = self.theme.get_available_themes()
        self.assertIsInstance(themes, list)
        self.assertTrue({'light', 'dark', 'red'} <= {t['id'] for t in themes})
        self.assertTrue(self.theme.set_theme('red'))
        self.assertTrue(self.theme.is_red_theme())
        self.assertTrue(self.theme.is_dark_theme())

    def test_theme_switching(self):
        callback = Mock()
        self.theme.register_theme_callback(callback)
        self.assertTrue(self.theme.set_theme('dark'))
        callback.assert_called_once_with('light', 'dark')
        self.assertEqual(self.theme.current_theme, 'dark')
        self.assertEqual(self.themes.ThemeManager().current_theme, 'dark')
        self.assertTrue(self.theme.set_theme('light'))
        self.assertEqual(self.theme.current_theme, 'light')

    def test_invalid_theme(self):
        self.assertFalse(self.theme.set_theme('invalid_theme'))
        self.assertEqual(self.theme.current_theme, 'light')

    def test_color_retrieval(self):
        for theme in self.theme.themes:
            self.theme.set_theme(theme)
            color = self.theme.get_color('background_primary')
            self.assertIsInstance(color, (list, tuple))
            self.assertEqual(len(color), 4)
            self.assertTrue(all(0 <= value <= 1 for value in color))

    def test_theme_metadata(self):
        for theme in self.theme.get_available_themes():
            for field in ('id', 'name', 'description'):
                self.assertIsInstance(theme[field], str)
                self.assertTrue(theme[field])
            self.assertIs(theme['current'], theme['id'] == self.theme.current_theme)


class TestAstronomyGestures(_UXTest):
    def setUp(self):
        super().setUp()
        self.widget = SimpleNamespace(gesture_manager=self.manager)
        self.patterns = self.gestures.AstronomyGestures()

    def test_screen_gestures(self):
        app = Mock()
        self.patterns.setup_screen_navigation(self.widget, app)
        self.touch(150)
        self.touch(-150)
        self.touch(start=2)
        self.touch(start=2.2)
        app.go_back.assert_called_once_with()
        app.go_forward.assert_called_once_with()
        app.refresh_data.assert_called_once_with()

    def test_target_gestures_and_metadata(self):
        add, remove, details = Mock(), Mock(), Mock()
        self.patterns.setup_target_gestures(self.widget, {
            'add_to_planned': add, 'remove': remove, 'show_details': details,
        })
        self.touch(150)
        self.touch(-150)
        add.assert_called_once_with(dict(start_pos=(200, 80), end_pos=(350, 80),
                                         distance=150, velocity=600, direction=0))
        remove.assert_called_once_with(dict(start_pos=(200, 80), end_pos=(50, 80),
                                            distance=150, velocity=600, direction=180))
        self.manager.on_touch_down(SimpleNamespace(id=2, pos=(10, 20), time_start=3))
        self.clock.schedule_once.call_args.args[0](0.8)
        details.assert_called_once_with({'pos': (10, 20), 'duration': 0.8})

    def test_list_quick_action(self):
        quick_action = Mock()
        self.patterns.setup_list_gestures(self.widget, {'double_tap': quick_action})
        self.touch(start=1)
        quick_action.assert_not_called()
        self.touch(start=1.2)
        quick_action.assert_called_once_with({'pos': (200, 80), 'time': 1.45})


class TestIntegration(_UXTest):
    def test_theme_manager_singleton(self):
        self.assertIs(self.themes.get_theme_manager(), self.themes.get_theme_manager())

    def test_gesture_and_theme_compatibility(self):
        callback = Mock()
        self.manager.register_gesture('swipe_left', callback)
        theme = self.themes.get_theme_manager()
        self.assertTrue(theme.set_theme('dark'))
        self.touch(-150)
        callback.assert_called_once()


class TestErrorHandling(_UXTest):
    def test_gesture_manager_invalid_config(self):
        self.manager.register_gesture('invalid_key', Mock())
        self.assertNotIn('invalid_key', self.manager.gesture_callbacks)
        self.log.warning.assert_called_once()
        self.assertEqual(self.manager.swipe_threshold, 100)

    def test_theme_manager_missing_colors(self):
        color = self.themes.ThemeManager().get_color('nonexistent_color')
        self.assertEqual(color, (0.5, 0.5, 0.5, 1.0))

    def test_callback_error_handling(self):
        broken = Mock(side_effect=RuntimeError('Test error'))
        following = Mock()
        self.manager.register_gesture('swipe_left', broken)
        self.manager.register_gesture('swipe_left', following)
        self.touch(-150)
        broken.assert_called_once()
        self.log.error.assert_called_once()
        following.assert_called_once_with(broken.call_args.args[0])


def run_tests():
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    return unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()


if __name__ == '__main__':
    sys.exit(0 if run_tests() else 1)
