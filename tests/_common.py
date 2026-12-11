"""所有測試共用：讓 import 找得到專案、在沒有螢幕的電腦上也能跑 pygame。"""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))


def make_photos(folder, count=4, size=(640, 480)):
    """產生 count 張顏色不同的假照片，回傳路徑清單。"""
    from PIL import Image, ImageDraw

    colors = [(240, 120, 120), (120, 180, 240), (140, 220, 160), (240, 210, 130), (200, 150, 230)]
    paths = []
    for i in range(count):
        img = Image.new("RGB", size, colors[i % len(colors)])
        ImageDraw.Draw(img).ellipse((size[0] // 3, size[1] // 4, size[0] * 2 // 3, size[1] * 3 // 4), fill=(255, 255, 255))
        p = Path(folder) / f"photo_{i + 1}.jpg"
        img.save(p, quality=90)
        paths.append(p)
    return paths
