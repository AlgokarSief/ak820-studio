"""The key-to-LED map has to stay a real 75% board with 108 addressable LEDs."""
import unittest

from ak820studio import layout


class LayoutTests(unittest.TestCase):
    def test_key_count(self):
        self.assertEqual(len(layout.KEYS), 82)          # 75% with the right-hand column

    def test_led_indices_are_unique_and_in_range(self):
        leds = [k.led for k in layout.KEYS]
        self.assertEqual(len(leds), len(set(leds)))
        for led in leds:
            self.assertGreaterEqual(led, 0)
            self.assertLess(led, layout.LED_COUNT)

    def test_keys_and_side_slots_cover_every_led(self):
        self.assertEqual(sorted(list(layout.KEYS_BY_LED) + list(layout.SIDE_LEDS)),
                         list(range(layout.LED_COUNT)))

    def test_right_hand_column_present(self):
        labels = {k.label for k in layout.KEYS}
        for label in ("Del", "Home", "PgUp", "PgDn", "End", "Esc", "F12"):
            self.assertIn(label, labels)

    def test_arrows_present(self):
        labels = [k.label for k in layout.KEYS]
        for arrow in ("\u2190", "\u2193", "\u2191", "\u2192"):
            self.assertIn(arrow, labels)

    def test_geometry_is_sane(self):
        x0, y0, x1, y1 = layout.content_bounds()
        self.assertLess(x0, x1)
        self.assertLess(y0, y1)
        for key in layout.KEYS:
            x, y, w, h = key.rect
            self.assertGreaterEqual(w, 20)
            self.assertGreaterEqual(h, 20)

    def test_knob_slot_is_free(self):
        # the knob sits where a 15th key would be on the top row
        top_row = [k for k in layout.KEYS if k.row == 0]
        self.assertEqual(len(top_row), 14)              # Esc..F12, Del
        self.assertTrue(all(k.rect[0] < 530 for k in top_row))


if __name__ == "__main__":
    unittest.main()
