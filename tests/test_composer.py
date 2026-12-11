"""紀念卡合成（不需要任何硬體）。  python -m unittest discover -s tests -v"""
import tempfile
import unittest
from pathlib import Path

from tests._common import make_photos

from PIL import Image

from booth import composer
from config import FRAMES
from core.models import GameResult


class ComposerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_every_registered_frame_has_windows(self):
        for frame_id in FRAMES:
            spec = composer.load_frame_spec(frame_id)
            self.assertGreaterEqual(len(spec.windows), 1, frame_id)
            for x, y, w, h in spec.windows:       # 視窗不能超出相框
                self.assertLessEqual(x + w, spec.size[0])
                self.assertLessEqual(y + h, spec.size[1])

    def test_card_has_frame_size_and_photo_shows_through(self):
        spec = composer.load_frame_spec("default")
        photos = make_photos(self.dir, len(spec.windows))
        out = composer.make_card(photos, "default", GameResult(nickname="小明", fail_level=5),
                                 "阿嬤", out_dir=self.dir)
        self.assertTrue(out.exists())
        card = Image.open(out)
        self.assertEqual(card.size, spec.size)
        # 第一個視窗左上角附近應該是第一張照片的底色（紅），不是相框
        x, y, w, h = spec.windows[0]
        r, g, b = card.getpixel((x + 8, y + 8))
        self.assertGreater(r, 200)
        self.assertLess(b, 160)

    def test_each_frame_can_make_a_card(self):
        for frame_id in FRAMES:
            n = len(composer.load_frame_spec(frame_id).windows)
            out = composer.make_card(make_photos(self.dir, n), frame_id, out_dir=self.dir,
                                     filename=f"{frame_id}.jpg")
            self.assertTrue(out.exists(), frame_id)

    def test_wrong_photo_count_is_rejected(self):
        with self.assertRaises(ValueError):
            composer.make_card(make_photos(self.dir, 2), "default", out_dir=self.dir)

    def test_unknown_frame_is_rejected(self):
        with self.assertRaises(KeyError):
            composer.load_frame_spec("not_a_frame")

    def test_crop_to_fit_keeps_target_size(self):
        img = Image.new("RGB", (640, 480))
        self.assertEqual(composer.crop_to_fit(img, 423, 241).size, (423, 241))
        self.assertEqual(composer.crop_to_fit(img, 100, 500).size, (100, 500))

    def test_result_text(self):
        self.assertEqual(composer.result_text(GameResult(passed=True), "阿嬤"), "通關！｜阿嬤")
        self.assertEqual(composer.result_text(GameResult(fail_level=7)), "第7關陣亡")
        self.assertEqual(composer.result_text(None, "阿嬤"), "阿嬤")


if __name__ == "__main__":
    unittest.main()
