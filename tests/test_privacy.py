import os
import tempfile
import unittest
from pathlib import Path

from core.privacy import cleanup_expired, cleanup_originals


class PrivacyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.captures = root / 'captures'
        self.cards = root / 'cards'
        self.session = self.captures / 'session_20261212_140000'
        self.session.mkdir(parents=True)
        self.cards.mkdir()
        self.usb = root / 'usb_sim'
        self.usb.mkdir()
        self.now = 1800000000

    def file(self, path, age=0):
        path.write_bytes(b'test')
        os.utime(path, (self.now - age, self.now - age))
        return path

    def test_exact_originals_only(self):
        shot = self.file(self.session / 'shot_1.jpg')
        other = self.file(self.session / 'shot_2.jpg')
        usb = self.file(self.usb / 'shot_1.jpg')
        self.assertEqual(cleanup_originals([shot, usb], self.captures), 1)
        self.assertFalse(shot.exists())
        self.assertTrue(other.exists())
        self.assertTrue(usb.exists())

    def test_expired_only(self):
        old = self.file(self.session / 'shot_1.jpg', 90000)
        new = self.file(self.session / 'shot_2.jpg', 100)
        card = self.file(self.cards / 'card_20261212_140000_player.jpg', 90000)
        recent = self.file(self.cards / 'card_20261212_150000_player.jpg', 100)
        keep = self.file(self.cards / '.gitkeep', 90000)
        usb = self.file(self.usb / card.name, 90000)
        unknown = self.file(self.session / 'other.jpg', 90000)
        self.assertEqual(cleanup_expired(self.captures, self.cards, self.now), 2)
        self.assertFalse(old.exists())
        self.assertFalse(card.exists())
        for path in (new, recent, keep, usb, unknown):
            self.assertTrue(path.exists())

    def test_empty_session_removed(self):
        shot = self.file(self.session / 'shot_1.jpg')
        cleanup_originals([shot], self.captures)
        self.assertFalse(self.session.exists())

    def test_missing_dirs(self):
        self.assertEqual(cleanup_expired(self.captures / 'missing',
                                         self.cards / 'missing'), 0)

    def test_reject_outside_path(self):
        outside = self.file(self.usb / 'shot_1.jpg')
        self.assertEqual(cleanup_originals([outside], self.captures), 0)
        self.assertTrue(outside.exists())


if __name__ == '__main__':
    unittest.main()
