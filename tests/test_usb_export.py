import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests._common import make_photos

from booth import usb_export


class UsbExportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.card = make_photos(self.dir, 1)[0]
        self.usb = self.dir / "usb"
        self.usb.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_copies_into_usb(self):
        r = usb_export.export_card(self.card, mounts=[self.usb])
        self.assertTrue(r.ok, r.message)
        self.assertTrue((self.usb / usb_export.SUBDIR / self.card.name).exists())

    def test_no_usb_in_real_mode_fails_politely(self):
        with mock.patch.object(usb_export, "find_usb_mounts", return_value=[]):
            r = usb_export.export_card(self.card, sim=False)
        self.assertFalse(r.ok)
        self.assertIn("USB", r.message)

    def test_no_usb_in_sim_mode_uses_usb_sim(self):
        sim_dir = self.dir / "usb_sim"
        with mock.patch.object(usb_export, "find_usb_mounts", return_value=[]), \
                mock.patch.object(usb_export, "USB_SIM_DIR", sim_dir):
            r = usb_export.export_card(self.card, sim=True)
        self.assertTrue(r.ok)
        self.assertTrue((sim_dir / usb_export.SUBDIR / self.card.name).exists())

    def test_missing_card_file(self):
        r = usb_export.export_card(self.dir / "nope.jpg", mounts=[self.usb])
        self.assertFalse(r.ok)

    def test_find_usb_mounts_ignores_system_partitions_and_plain_folders(self):
        root = self.dir / "media"
        (root / "pi" / "MY_USB").mkdir(parents=True)
        (root / "pi" / "rootfs").mkdir()
        # 這些只是普通資料夾、不是「已掛載」，所以不該被當成隨身碟
        self.assertEqual(usb_export.find_usb_mounts(roots=[str(root)]), [])
        with mock.patch("os.path.ismount", side_effect=lambda p: Path(p).name in ("MY_USB", "rootfs")):
            found = usb_export.find_usb_mounts(roots=[str(root)])
        self.assertEqual([p.name for p in found], ["MY_USB"])


if __name__ == "__main__":
    unittest.main()
