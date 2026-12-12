"""紀念卡合成與相框視窗偵測（不需要任何硬體）。  python -m unittest discover -s tests -v"""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from tests._common import make_photos

from PIL import Image, ImageDraw

from booth import composer
from config import FRAMES, FRAMES_DIR
from core.models import GameResult

try:
    from tools import make_frame_json
except ImportError:
    make_frame_json = None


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
        spec = composer.load_frame_spec("classic")
        photos = make_photos(self.dir, len(spec.windows))
        out = composer.make_card(photos, "classic", GameResult(nickname="小明", fail_level=5),
                                 "阿嬤", out_dir=self.dir)
        self.assertTrue(out.exists())
        card = Image.open(out)
        self.assertEqual(card.size, spec.size)
        # 第一個視窗左上角附近應該是第一張照片的底色（紅），不是相框
        x, y, w, h = spec.windows[0]
        r, g, b = card.getpixel((x + 120, y + 120))
        self.assertGreater(r, 200)
        self.assertLess(b, 160)

    def test_each_frame_can_make_a_card(self):
        for frame_id in FRAMES:
            n = len(composer.load_frame_spec(frame_id).windows)
            out = composer.make_card(make_photos(self.dir, n), frame_id, out_dir=self.dir,
                                     filename=f"{frame_id}.jpg")
            self.assertTrue(out.exists(), frame_id)

    def test_grandma_card_preserves_character_and_shows_photo(self):
        spec = composer.load_frame_spec("grandma")
        self.assertEqual(len(spec.windows), 4)
        photos = make_photos(self.dir, 4)
        out = composer.make_card(
            photos, "grandma", out_dir=self.dir, filename="grandma.jpg"
        )
        card = Image.open(out)
        frame = Image.open(spec.png_path).convert("RGBA")
        x, y, w, h = spec.windows[0]
        # 右下方無貼紙遮擋的透明處應透出第一張測試照片的紅色底色
        open_pos = (x + w - 120, y + h - 120)
        self.assertEqual(frame.getpixel(open_pos)[3], 0)
        photo_px = card.getpixel(open_pos)
        self.assertGreater(photo_px[0], 200)
        self.assertLess(photo_px[2], 160)
        # 左下方阿嬤插畫為不透明像素，合成後應完整保留在照片上層
        char_pos = (x + 180, y + h - 80)
        char_rgba = frame.getpixel(char_pos)
        self.assertEqual(char_rgba[3], 255)
        card_char_px = card.getpixel(char_pos)
        for ch_card, ch_frame in zip(card_char_px, char_rgba[:3]):
            self.assertAlmostEqual(ch_card, ch_frame, delta=12)

    def test_wrong_photo_count_is_rejected(self):
        with self.assertRaises(ValueError):
            composer.make_card(make_photos(self.dir, 2), "classic", out_dir=self.dir)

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


@unittest.skipIf(make_frame_json is None, "需要安裝 numpy 與 scipy 才能測試相框偵測工具")
class FrameDetectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_grandma_frame_detects_four_windows_without_corner_fragments(self):
        png_path = FRAMES_DIR / "frame_grandma.png"
        _, windows = make_frame_json.detect_windows(png_path)
        self.assertEqual(len(windows), 4)
        for _, _, w, _ in windows:
            self.assertGreater(w, 400)

    def test_supports_different_window_counts_with_corner_cutouts(self):
        # 建立 2 格相框 + 1 個模擬角色貼邊切出的狹窄角落，確認不會硬性限制成 4 格
        png_path = self.dir / "frame_two.png"
        img = Image.new("RGBA", (600, 900), (255, 220, 180, 255))
        draw = ImageDraw.Draw(img)
        draw.rectangle([100, 80, 500, 380], fill=(0, 0, 0, 0))
        draw.rectangle([100, 460, 500, 760], fill=(0, 0, 0, 0))
        draw.rectangle([100, 600, 145, 760], fill=(0, 0, 0, 0))
        img.save(png_path)

        _, windows = make_frame_json.detect_windows(png_path)
        self.assertEqual(len(windows), 2)

    def test_regenerating_json_preserves_text_boxes_and_color(self):
        png_copy = self.dir / "frame_grandma.png"
        shutil.copy2(FRAMES_DIR / "frame_grandma.png", png_copy)
        json_copy = png_copy.with_suffix(".json")
        preset = {
            "size": [100, 100],
            "windows": [],
            "text_boxes": {"result": [20, 30, 200, 40]},
            "text_color": [12, 34, 56],
        }
        json_copy.write_text(json.dumps(preset, ensure_ascii=False), encoding="utf-8")

        rc = make_frame_json.main([str(png_copy)])
        self.assertEqual(rc, 0)
        saved = json.loads(json_copy.read_text(encoding="utf-8"))
        self.assertEqual(len(saved["windows"]), 4)
        self.assertEqual(saved["text_boxes"], {"result": [20, 30, 200, 40]})
        self.assertEqual(saved["text_color"], [12, 34, 56])


if __name__ == "__main__":
    unittest.main()