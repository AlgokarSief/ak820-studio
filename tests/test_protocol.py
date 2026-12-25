"""Packet-level tests against the documented, hardware-verified protocol."""
import unittest

from ak820studio import protocol as P


class PacketTests(unittest.TestCase):
    def test_static_red_matches_hardware_log(self):
        # hw test log: static red = 07 06 04 03 00 00
        s = P.LightSettings(mode=7, brightness=5, speed=4, direction=0, color=0)
        packet = P.light_packet(s)
        self.assertEqual(packet[:10], bytes.fromhex("aa55cc33" + "07" + "0604030000"))
        self.assertEqual(len(packet), 64)
        self.assertEqual(packet[10:], bytes(54))

    def test_brightness_and_speed_are_sent_minus_one(self):
        packet = P.light_packet(P.LightSettings(mode=8, brightness=1, speed=1))
        self.assertEqual(packet[5], 8 - 1)
        self.assertEqual(packet[6], 0)
        self.assertEqual(packet[7], 0)

    def test_direction_left(self):
        packet = P.light_packet(P.LightSettings(mode=1, direction=P.DIRECTION_LEFT))
        self.assertEqual(packet[8], 1)

    def test_custom_sequence_order(self):
        packets = P.custom_sequence({15: (255, 0, 0)}, brightness=3)
        self.assertEqual(packets[0][4], P.CMD_SET_LIGHT)
        self.assertEqual(packets[0][5], P.MODE_CUSTOM - 1)
        self.assertEqual(packets[0][6], 2)
        self.assertEqual(packets[1][4], P.CMD_CUSTOM_PREPARE)
        self.assertEqual([p[4] for p in packets[2:]], [0xF6, 0xF7, 0xF8, 0xF9, 0xFA, 0xFB])

    def test_led_serialisation(self):
        chunks = P.rgb_chunks({0: (1, 2, 3), 17: (4, 5, 6), 18: (7, 8, 9), 107: (10, 11, 12)},
                              P.CUSTOM_CHUNK_BASE)
        self.assertEqual(len(chunks), 6)
        # LED 0 -> chunk 0 byte 0
        self.assertEqual(chunks[0][5:8], bytes((1, 2, 3)))
        # LED 17 -> last LED of chunk 0
        self.assertEqual(chunks[0][5 + 17 * 3:5 + 17 * 3 + 3], bytes((4, 5, 6)))
        # LED 18 -> first LED of chunk 1
        self.assertEqual(chunks[1][5:8], bytes((7, 8, 9)))
        # LED 107 -> last LED of chunk 5
        self.assertEqual(chunks[5][5 + 17 * 3:5 + 17 * 3 + 3], bytes((10, 11, 12)))

    def test_all_chunks_are_64_bytes(self):
        for packet in P.rgb_chunks({}, P.LIVE_CHUNK_BASE):
            self.assertEqual(len(packet), 64)
            self.assertEqual(packet[:4], P.MAGIC)

    def test_led_index_out_of_range(self):
        with self.assertRaises(ValueError):
            P.rgb_chunks({108: (1, 1, 1)}, P.CUSTOM_CHUNK_BASE)

    def test_status_reply_parsing(self):
        raw = P.MAGIC + bytes((P.CMD_STATUS, 0x64, 0x03)) + bytes(64 - 7)
        status = P.parse_status(raw)
        self.assertEqual(status.battery, 100)
        self.assertEqual(status.power_state, 3)
        self.assertEqual(status.power_state_name, "fully charged")
        self.assertTrue(status.charging)

    def test_status_ignores_impossible_battery(self):
        raw = P.MAGIC + bytes((P.CMD_STATUS, 0xFF, 0x02)) + bytes(64 - 7)
        self.assertIsNone(P.parse_status(raw).battery)

    def test_status_rejects_bad_reply(self):
        with self.assertRaises(P.ProtocolError):
            P.parse_status(b"\x00" * 64)
        with self.assertRaises(P.ProtocolError):
            P.parse_status(b"\x00" * 10)

    def test_destructive_commands_are_refused(self):
        for cmd in (P.CMD_RESET, 0x00, 0x01, 0x02, 0x0A):
            with self.assertRaises(P.UnsafePacket):
                P.assert_allowed(P.build(cmd))

    def test_verified_commands_pass_the_guard(self):
        for packet in (P.status_request(), P.light_packet(P.LightSettings()),
                       P.build(P.CMD_STREAM_BEGIN), P.build(P.CMD_CUSTOM_PREPARE)):
            P.assert_allowed(packet)

    def test_every_effect_mode_is_allowed_and_documented(self):
        self.assertEqual(len(P.BUILTIN_EFFECTS), 16)
        for effect in P.BUILTIN_EFFECTS:
            P.assert_allowed(P.light_packet(P.LightSettings(mode=effect.mode)))

    def test_settings_validation(self):
        with self.assertRaises(ValueError):
            P.LightSettings(mode=99).validate()
        with self.assertRaises(ValueError):
            P.LightSettings(brightness=6).validate()
        with self.assertRaises(ValueError):
            P.LightSettings(color=8).validate()

    def test_settings_round_trip(self):
        s = P.LightSettings(mode=3, brightness=2, speed=5, direction=1, color=4)
        self.assertEqual(P.LightSettings.from_dict(s.to_dict()), s)

    def test_hex_colour(self):
        self.assertEqual(P.parse_hex_color("#22d3ee"), (34, 211, 238))
        self.assertEqual(P.parse_hex_color("fff"), (255, 255, 255))
        with self.assertRaises(ValueError):
            P.parse_hex_color("nope")

    def test_describe_is_readable(self):
        self.assertIn("set lighting effect", P.describe(P.light_packet(P.LightSettings())))
        chunks = P.rgb_chunks({}, P.CUSTOM_CHUNK_BASE)
        self.assertIn("custom colours chunk 1/6", P.describe(chunks[0]))


if __name__ == "__main__":
    unittest.main()
