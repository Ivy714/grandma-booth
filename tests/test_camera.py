import tempfile
import unittest
from pathlib import Path

from tests._common import PROJECT_DIR  # noqa: F401

import pygame
from PIL import Image

from booth.camera import SimCamera, make_camera


class SimCameraTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()

    def test_frame_and_capture(self):
        cam = make_camera(sim=True)
        self.assertIsInstance(cam, SimCamera)
        cam.start()
        frame = cam.get_frame()
        self.assertEqual(frame.get_size(), cam.size)
        with tempfile.TemporaryDirectory() as d:
            out = cam.capture(Path(d) / "sub" / "a.jpg")          # 會自動建立資料夾
            with Image.open(out) as img:
                self.assertEqual(img.size, cam.size)
        cam.stop()

    def test_each_shot_has_a_different_background(self):
        cam = SimCamera()
        first = cam.get_frame().get_at((5, 5))[:3]
        with tempfile.TemporaryDirectory() as d:
            cam.capture(Path(d) / "a.jpg")
        second = cam.get_frame().get_at((5, 5))[:3]
        self.assertNotEqual(first, second)


if __name__ == "__main__":
    unittest.main()
