"""Profiles are the only record of what was sent, so they have to round-trip."""
import tempfile
import unittest
from pathlib import Path

from ak820studio import protocol as P
from ak820studio.profiles import Store


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "profiles.json"
        self.store = Store(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_defaults(self):
        self.assertEqual(self.store.settings.mode, 7)
        self.assertEqual(self.store.custom, {})
        self.assertFalse(self.store.lights_off)

    def test_remember_and_reload(self):
        settings = P.LightSettings(mode=8, brightness=2, speed=3, direction=1, color=1)
        self.store.remember(settings=settings, custom={15: (255, 0, 0), 16: (0, 255, 0)})
        again = Store(self.path)
        self.assertEqual(again.settings, settings)
        self.assertEqual(again.custom, {15: (255, 0, 0), 16: (0, 255, 0)})

    def test_named_profiles(self):
        self.store.settings = P.LightSettings(mode=1)
        self.store.custom = {15: (1, 2, 3)}
        self.store.save_profile("Ripple")
        self.assertEqual(self.store.names(), ["Ripple"])
        settings, custom = self.store.load_profile("Ripple")
        self.assertEqual(settings.mode, 1)
        self.assertEqual(custom, {15: (1, 2, 3)})

    def test_profile_requires_a_name(self):
        with self.assertRaises(ValueError):
            self.store.save_profile("   ")

    def test_bad_file_does_not_crash(self):
        self.path.write_text("{not json", encoding="utf-8")
        store = Store(self.path)
        self.assertEqual(store.settings.mode, 7)

    def test_bad_custom_entries_are_dropped(self):
        self.path.write_text('{"custom": {"15": [1,2,3], "999": [1,2,3], "x": [1,2,3]}}',
                             encoding="utf-8")
        store = Store(self.path)
        self.assertEqual(store.custom, {15: (1, 2, 3)})


if __name__ == "__main__":
    unittest.main()
