"""
相機。畫面只依賴這個介面，所以「模擬相機」與「真實相機」可以隨時互換：

    camera = make_camera(sim=True)     # 沒有硬體：動畫測試畫面
    camera.start()
    surface = camera.get_frame()       # 每一幀呼叫，回傳 pygame.Surface（RGB，未鏡像）
    camera.capture(path)               # 拍照存成 JPG
    camera.stop()

PiCamera 是依 picamera2 官方用法寫的，但「還沒有在實機測試過」。
Pi 到手後請照 docs/pi-first-run.md 的步驟驗證，特別是顏色（紅藍是否對調）與 FPS。
"""
import math
import time
from pathlib import Path

import pygame
from PIL import Image, ImageOps

from config import FONT_PIXEL


class Camera:
    size = (640, 480)

    def start(self):
        pass

    def stop(self):
        pass

    def get_frame(self):
        raise NotImplementedError

    def capture(self, path):
        raise NotImplementedError


# ------------------------------------------------------------------ 模擬相機
class SimCamera(Camera):
    """動畫測試畫面。拍照時把「當下那一幀」存成 JPG，每一張的底色不同，方便辨認 4 格。"""

    def __init__(self, size=(640, 480)):
        self.size = size
        self._t0 = time.monotonic()
        self._shots = 0
        self._font = None
        self._frame = None

    def get_frame(self):
        w, h = self.size
        t = time.monotonic() - self._t0
        surf = pygame.Surface((w, h))
        hue = (self._shots * 70 + 20) % 360
        top = pygame.Color(0)
        top.hsva = (hue, 45, 95, 100)
        bottom = pygame.Color(0)
        bottom.hsva = ((hue + 40) % 360, 70, 70, 100)
        for y in range(0, h, 4):                       # 垂直漸層（每 4 列畫一次，省效能）
            k = y / h
            c = tuple(int(top[i] * (1 - k) + bottom[i] * k) for i in range(3))
            pygame.draw.rect(surf, c, (0, y, w, 4))
        cx = int(w / 2 + math.sin(t * 1.6) * w * 0.28)   # 移動的圓：用來看預覽有沒有卡
        cy = int(h / 2 + math.cos(t * 1.1) * h * 0.18)
        pygame.draw.circle(surf, (255, 255, 255), (cx, cy), 46)
        pygame.draw.circle(surf, (30, 30, 50), (cx - 16, cy - 8), 6)
        pygame.draw.circle(surf, (30, 30, 50), (cx + 16, cy - 8), 6)
        pygame.draw.arc(surf, (30, 30, 50), (cx - 22, cy - 6, 44, 32), math.pi * 1.1, math.pi * 1.9, 4)
        if self._font is None:
            self._font = pygame.font.Font(FONT_PIXEL, 22)
        label = self._font.render(f"SIM CAMERA  #{self._shots + 1}  {t:5.1f}s", False, (255, 255, 255))
        surf.blit(label, (14, 12))
        self._frame = surf
        return surf

    def capture(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        frame = self._frame or self.get_frame()
        raw = pygame.image.tostring(frame, "RGB")
        img = Image.frombytes("RGB", frame.get_size(), raw)
        ImageOps.mirror(img).save(path, quality=92)
        self._shots += 1
        return path


# ------------------------------------------------------------------ 真實相機（未實測）
class PiCamera(Camera):
    # picamera2 的 "RGB888" 在記憶體中的排列其實是 B, G, R。
    # 若實機畫面紅藍顏色對調，把這個改成 False。
    SWAP_RB = True

    def __init__(self, size=(1024, 768)):
        from picamera2 import Picamera2          # 只在 Pi 上才需要

        self.size = size
        self._cam = Picamera2()
        config = self._cam.create_preview_configuration(
            main={"size": size, "format": "RGB888"}
        )
        self._cam.configure(config)
        self._started = False

    def start(self):
        if not self._started:
            self._cam.start()
            self._started = True

    def stop(self):
        if self._started:
            self._cam.stop()
            self._started = False

    def get_frame(self):
        arr = self._cam.capture_array("main")
        if self.SWAP_RB:
            arr = arr[:, :, ::-1]
        h, w = arr.shape[:2]
        return pygame.image.frombuffer(arr.tobytes(), (w, h), "RGB")

    def capture(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        # 預覽與拍照共用同一組設定，不需要切換模式，拍照不會有延遲
        self._cam.capture_file(str(path))
        with Image.open(path) as img:
            ImageOps.mirror(img).save(path, quality=92)
        return path


def make_camera(sim=False):
    """正式模式（sim=False）強制初始化 Picamera2，失敗時明確拋出錯誤並停止。"""
    if sim:
        return SimCamera()
    try:
        return PiCamera()
    except Exception as exc:
        raise RuntimeError(
            f"[camera] 實體相機初始化失敗（請確認 CSI 排線方向與鬆緊、已安裝 python3-picamera2，且 config.txt 未關閉 vc4-kms-v3d）：{exc}"
        ) from exc
