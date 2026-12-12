"""
程式入口與畫面狀態機（A 負責）。

    python main.py --sim                  # 沒有硬體：模擬相機、鍵盤代替按鈕（R/Y/B/G、Enter）
    python main.py --sim --autoplay       # 假遊戲自動答題，看畫面流程用
    python main.py --fullscreen           # 在 Pi 的螢幕上全螢幕執行

畫面狀態：
    WELCOME → BRIEFING → PLAY → RESULT → CHOOSE_PARTNER → BOOTH → CARD → WELCOME
    WELCOME ⇄ LEADERBOARD
"""
import argparse
import sys
import time
from pathlib import Path

import pygame

from config import FPS, IDLE_TIMEOUT_SEC, KEY_TO_COLOR, SCANLINES, SCREEN_HEIGHT, SCREEN_WIDTH
from integration import Services
from core.audio import AudioManager
from ui.components import make_scanlines, reset_fonts
from ui.screens import (
    BoothScreen, BriefingScreen, CardScreen, ChoosePartnerScreen, LeaderboardScreen,
    PlayScreen, ResultScreen, WelcomeScreen,
)


class App:
    def __init__(self, sim=False, fullscreen=False, scale=2, autoplay=False, fail_at=None, shots_dir=None):
        pygame.display.init()          # 不用 pygame.init()：不需要音訊，也避免 Pi 上的 ALSA 警告
        pygame.font.init()
        reset_fonts()
        self.sim = sim
        self.fullscreen = fullscreen
        self.scale = 1 if fullscreen else max(1, scale)
        flags = pygame.FULLSCREEN if fullscreen else 0
        size = (SCREEN_WIDTH * self.scale, SCREEN_HEIGHT * self.scale)
        self.window = pygame.display.set_mode(size, flags)
        pygame.display.set_caption("阿嬤！我有咧聽啦！")
        pygame.mouse.set_visible(not fullscreen)
        self.canvas = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.scanlines = make_scanlines() if SCANLINES else None

        self.audio = AudioManager()
        self.services = Services(sim=sim, autoplay=autoplay, fail_at=fail_at)
        self.ctx = {}                  # 各畫面之間傳遞的資料（結果、合照對象、照片、紀念卡…）
        self.shots_dir = Path(shots_dir) if shots_dir else None
        self._shot_index = 0
        self._shot_pending = None
        self.idle = 0.0
        self.running = True
        self.clock = pygame.time.Clock()
        self._closed = False

        self.screens = {
            "WELCOME": WelcomeScreen(self),
            "BRIEFING": BriefingScreen(self),
            "PLAY": PlayScreen(self),
            "RESULT": ResultScreen(self),
            "CHOOSE_PARTNER": ChoosePartnerScreen(self),
            "BOOTH": BoothScreen(self),
            "CARD": CardScreen(self),
            "LEADERBOARD": LeaderboardScreen(self),
        }
        self.state = None
        self.screen = None
        self.change_state("WELCOME")

    # ------------------------------------------------------------ 狀態切換
    def change_state(self, name, **ctx):
        if self.screen is not None:
            self.screen.exit()
        if name == "WELCOME":
            self.ctx = {}              # 回到首頁就清掉上一位玩家的資料
        self.ctx.update(ctx)
        self.state, self.screen = name, self.screens[name]
        self.idle = 0.0
        self.screen.enter(**ctx)
        self.audio.enter(name, self.screen)
        self._shot_pending = name

    def _apply(self, nxt):
        if not nxt:
            return
        if isinstance(nxt, tuple):
            self.change_state(nxt[0], **nxt[1])
        else:
            self.change_state(nxt)

    # ------------------------------------------------------------ 輸入
    def _to_logical(self, event):
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            x, y = event.pos
            return pygame.event.Event(event.type, pos=(x // self.scale, y // self.scale), button=event.button)
        return event

    def start_pressed(self):
        """實體開始鍵（或模擬模式鍵盤 Enter）。"""
        self.idle = 0.0
        self._apply(self.screen.on_start_key())

    def press_color(self, color):
        """實體四色按鈕（或模擬模式鍵盤 R/Y/B/G）。"""
        self.idle = 0.0
        self._apply(self.screen.on_color(color))
        self.audio.observe(self.state, self.screen)

    def click(self, pos):
        """程式碼模擬一次點擊（測試用），pos 是邏輯座標 480×320。"""
        for t in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            self._handle(pygame.event.Event(t, pos=pos, button=1))

    def _handle(self, event):
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE and not self.fullscreen:
                self.running = False
            elif event.key == pygame.K_F12:
                self.save_screenshot(f"manual_{int(time.time())}")
            elif self.sim:
                if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.start_pressed()
                else:
                    color = KEY_TO_COLOR.get(pygame.key.name(event.key))
                    if color:
                        self.press_color(color)
            return
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            self.idle = 0.0
            self._apply(self.screen.handle_event(event))
            self.audio.observe(self.state, self.screen)

    # ------------------------------------------------------------ 主迴圈
    def step(self, dt, events=()):
        for e in events:
            self._handle(self._to_logical(e))
        hw = self.services.hardware
        if hw is not None:                       # 實體按鈕：和模擬輸入走同一條路
            for name in hw.poll(time.monotonic()):
                if name == "start":
                    self.start_pressed()
                else:
                    self.press_color(name)
        self._apply(self.screen.update(dt))
        self.audio.observe(self.state, self.screen)
        self.idle += dt
        if self.screen.idle_timeout and self.idle >= IDLE_TIMEOUT_SEC:
            self.change_state("WELCOME")

        if hw is not None:                       # 實體 LED 跟著目前的畫面走
            hw.show(self.screen.led_color())
            hw.set_start_led(self.screen.start_led)
        self.screen.draw(self.canvas)
        if self.scanlines:
            self.canvas.blit(self.scanlines, (0, 0))
        self._present()
        if self.shots_dir and self._shot_pending and self.screen.t > 0.4:
            self.save_screenshot(f"{self._shot_index:02d}_{self._shot_pending}")
            self._shot_index += 1
            self._shot_pending = None
        return self.running

    def _present(self):
        if self.scale == 1:
            self.window.blit(self.canvas, (0, 0))
        else:
            pygame.transform.scale(self.canvas, self.window.get_size(), self.window)
        pygame.display.flip()

    def save_screenshot(self, name):
        folder = self.shots_dir or Path("screenshots")
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{name}.png"
        pygame.image.save(self.canvas, str(path))
        return path

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            self.step(dt, pygame.event.get())
        self.shutdown()

    def shutdown(self):
        if self._closed:
            return
        self._closed = True
        try:
            if hasattr(self.services.camera, "close"):
                self.services.camera.close()
            else:
                self.services.camera.stop()
        except Exception:
            pass
        try:
            if self.services.hardware is not None:
                self.services.hardware.close()
        finally:
            self.audio.close()
            reset_fonts()
            pygame.quit()


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="阿嬤！我有咧聽啦！")
    p.add_argument("--sim", action="store_true", help="模擬模式：模擬相機、USB 存到 usb_sim/，鍵盤 R/Y/B/G 與 Enter 代替按鈕")
    p.add_argument("--fullscreen", action="store_true", help="全螢幕（在 Pi 的小螢幕上使用）")
    p.add_argument("--scale", type=int, default=2, help="視窗模式的放大倍率，預設 2")
    p.add_argument("--autoplay", action="store_true", help="假遊戲自動答題")
    p.add_argument("--fail-at", type=int, default=None, help="配合 --autoplay：在第幾關故意答錯")
    p.add_argument("--shots", default=None, help="每個畫面自動存一張截圖到這個資料夾")
    return p.parse_args(argv)


if __name__ == "__main__":
    args = parse_args()
    app = None
    try:
        from core.privacy import cleanup_expired
        removed = cleanup_expired()
        print(f"[privacy] 已清理 {removed} 個過期照片檔案")

        app = App(
            sim=args.sim,
            fullscreen=args.fullscreen,
            scale=args.scale,
            autoplay=args.autoplay,
            fail_at=args.fail_at,
            shots_dir=args.shots,
        )
        app.run()
    except KeyboardInterrupt:
        print("\n[main] 收到中斷訊號，正在關閉硬體並離開...")
    except Exception as exc:
        print(f"\n[main] 啟動或執行失敗：{exc}", file=sys.stderr)
        sys.exit(1)
    finally:
        if app is not None:
            app.shutdown()
    sys.exit(0)
