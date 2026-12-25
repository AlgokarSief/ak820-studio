"""The preview must cover the whole board and stay inside byte range."""
import unittest

from ak820studio import layout, preview, protocol as P


class PreviewTests(unittest.TestCase):
    def test_every_effect_produces_a_full_frame(self):
        settings = P.LightSettings()
        for effect in P.BUILTIN_EFFECTS:
            frame = preview.frame(effect.key, settings, 0.5)
            self.assertEqual(len(frame), layout.LED_COUNT, effect.key)
            for rgb in frame.values():
                self.assertEqual(len(rgb), 3)
                self.assertTrue(all(0 <= c <= 255 for c in rgb), effect.key)

    def test_custom_mode_shows_the_painted_map(self):
        custom = {15: (255, 0, 0)}
        self.assertEqual(preview.frame("custom", P.LightSettings(mode=24), 0.0, custom), custom)

    def test_brightness_scales_the_frame(self):
        dim = preview.frame("static", P.LightSettings(brightness=1, color=0), 0.0)
        bright = preview.frame("static", P.LightSettings(brightness=5, color=0), 0.0)
        self.assertLess(sum(sum(rgb) for rgb in dim.values()),
                        sum(sum(rgb) for rgb in bright.values()))


if __name__ == "__main__":
    unittest.main()
