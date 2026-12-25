"""The probe must recognise the supported board and refuse everything else."""
import unittest

from ak820studio import devices


class DeviceTests(unittest.TestCase):
    def test_wired_and_dongle_are_supported(self):
        for vid, pid in ((0x1A2C, 0xA036), (0x1A2C, 0x8FFF)):
            ident = devices.identify(vid, pid)
            self.assertEqual(ident.status, "supported")
            self.assertTrue(ident.can_write)

    def test_connection_names(self):
        self.assertEqual(devices.identify(0x1A2C, 0xA036).connection, "USB cable")
        self.assertEqual(devices.identify(0x1A2C, 0x8FFF).connection, "2.4 GHz dongle")

    def test_he_boards_are_refused(self):
        for vid, pid in ((0x0C45, 0x8033), (0x0C45, 0xFEFC), (0x0416, 0x7372)):
            ident = devices.identify(vid, pid)
            self.assertEqual(ident.status, "he")
            self.assertFalse(ident.can_write)
            self.assertIn("factory-reset", ident.detail)

    def test_unknown_vendor_is_refused(self):
        ident = devices.identify(0x1234, 0x5678)
        self.assertEqual(ident.status, "unknown")
        self.assertFalse(ident.can_write)

    def test_no_device(self):
        self.assertEqual(devices.identify(None, None).status, "none")


if __name__ == "__main__":
    unittest.main()
