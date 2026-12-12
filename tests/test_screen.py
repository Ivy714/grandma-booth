"""畫面狀態機（沒有螢幕也能跑）：整個流程、閒置回首頁、每個畫面都能畫出來。"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests._common import PROJECT_DIR  # noqa: F401

import pygame

from main import App


class FakeHardware:
    """代替 core.hardware.Hardware：可以塞進「按下的按鈕」，並記錄 LED 被怎麼控制。"""

    def __init__(self):
        self.queue, self.shown, self.start_leds, self.closed = [], [], [], False

    def poll(self, now):
        events, self.queue = self.queue, []
        return events

    def show(self, color):
        self.shown.append(color)

    def set_start_led(self, on):
        self.start_leds.append(on)

    def close(self):
        self.closed = True


class FlowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        # 所有會寫檔的地方都改到暫存資料夾，測試不會弄髒專案
        self.patches = [
            mock.patch("booth.composer.CARDS_DIR", d / "cards"),
            mock.patch("ui.screens.CAPTURES_DIR", d / "captures"),
            mock.patch("booth.usb_export.USB_SIM_DIR", d / "usb_sim"),
            mock.patch("booth.usb_export.find_usb_mounts", return_value=[]),
        ]
        for p in self.patches:
            p.start()
        self.dir = d
        self.app = App(sim=True, scale=1, autoplay=True, fail_at=4)

    def tearDown(self):
        self.app.shutdown()
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def run_until(self, state, seconds=300, dt=0.1):
        for _ in range(int(seconds / dt)):
            if self.app.state == state:
                return
            self.app.step(dt)
        self.fail(f"沒有走到 {state}，目前停在 {self.app.state}")

    def test_full_flow(self):
        app = self.app
        self.assertEqual(app.state, "WELCOME")
        app.click(app.screens["WELCOME"].buttons["start"].rect.center)
        self.assertEqual(app.state, "BRIEFING")
        app.click(app.screens["BRIEFING"].buttons["skip"].rect.center)
        app.step(5)                                              # 讓打字機跑完
        app.click(app.screens["BRIEFING"].buttons["go"].rect.center)
        self.assertEqual(app.state, "PLAY")
        self.run_until("RESULT")
        self.assertEqual(app.ctx["result"].fail_level, 4)
        app.click(app.screens["RESULT"].buttons["next"].rect.center)
        self.assertEqual(app.state, "CHOOSE_PARTNER")
        screen = app.screens["CHOOSE_PARTNER"]
        self.assertTrue(screen.buttons["grandma"].enabled)
        self.assertTrue(screen.buttons["lucky"].enabled)
        self.assertTrue(screen.buttons["classic"].enabled)
        self.assertFalse(screen.buttons["idol_v"].enabled)       # 第 4 關失敗：解鎖阿嬤與雙美編框，偶像 V 還是鎖著
        app.click(screen.buttons["idol_v"].rect.center)          # 點未解鎖的按鈕不會有反應
        self.assertEqual(app.state, "CHOOSE_PARTNER")
        app.click(screen.buttons["grandma"].rect.center)
        self.assertEqual(app.state, "BOOTH")
        self.run_until("CARD")
        card = app.screens["CARD"]
        card.worker.join(timeout=30)
        app.step(0.1)
        self.assertTrue(card.finished)
        self.assertIsNone(card.error)
        self.assertTrue(card.card_path.exists())
        self.assertTrue(card.export.ok)
        self.assertEqual(len(list((self.dir / "captures").rglob("shot_*.jpg"))), 4)   # 4 格 4 張
        app.click(card.buttons["done"].rect.center)
        self.assertEqual(app.state, "WELCOME")
        self.assertEqual(app.ctx, {})                             # 上一位玩家的資料已清掉

    def test_idle_returns_to_welcome(self):
        app = self.app
        app.change_state("LEADERBOARD")
        app.step(1000)
        self.assertEqual(app.state, "WELCOME")

    def test_playing_does_not_time_out(self):
        app = self.app
        app.change_state("PLAY")
        app.step(1000)                         # PLAY 沒有閒置逾時（遊戲自己會結束）
        self.assertNotEqual(app.state, "WELCOME")

    def test_keyboard_start(self):
        app = self.app
        app.step(0.1, [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)])
        self.assertEqual(app.state, "BRIEFING")

    def test_button_press_state_resets(self):
        """舊版 bug：按過一次的按鈕會永遠停在按下狀態。"""
        app = self.app
        btn = app.screens["WELCOME"].buttons["board"]
        app.click(btn.rect.center)
        self.assertFalse(btn.pressed)

    def test_every_screen_draws(self):
        app = self.app
        from core.models import GameResult
        result = GameResult(max_level=6, fail_level=6, duration_sec=40)
        app.ctx["session"] = None
        contexts = {
            "RESULT": {"result": result},
            "CHOOSE_PARTNER": {"result": result},
            "BOOTH": {"partner_id": "lucky", "result": result},
        }
        for name in app.screens:
            if name == "CARD":
                continue                                            # CARD 由 test_full_flow 覆蓋
            app.change_state(name, **contexts.get(name, {}))
            app.step(0.1)
            self.assertEqual(app.canvas.get_size(), (480, 320))

    # ---------------------------------------------------------------- 實體按鈕與 LED
    def test_physical_start_button_works_and_start_led_follows_screen(self):
        app = self.app
        app.services.hardware = hw = FakeHardware()
        app.step(0.1)
        self.assertTrue(hw.start_leds[-1])                       # 首頁：白色開始燈亮
        hw.queue.append("start")
        app.step(0.1)
        self.assertEqual(app.state, "BRIEFING")
        for _ in range(5):
            app.step(5)
            hw.queue.append("start")
            app.step(0.1)
        app.step(5)
        hw.queue.append("start")
        app.step(0.1)
        self.assertEqual(app.state, "PLAY")
        app.step(0.1)
        self.assertFalse(hw.start_leds[-1])                      # 遊戲中：開始燈熄滅

    def test_leds_mirror_the_sequence_and_physical_buttons_play_the_game(self):
        from game.memory_game import ENGINE_COLORS
        app = self.app
        app.change_state("PLAY")
        session = app.screens["PLAY"].session
        app.services.hardware = hw = FakeHardware()
        for _ in range(400):                                     # 播放題目：LED 要跟著亮
            app.step(0.05)
            if session.phase == "input":
                break
        lit = [c for c in hw.shown if c]
        self.assertTrue(lit)
        self.assertTrue(set(lit) <= set(ENGINE_COLORS))
        seq = session._engine.sequence                           # 用實體按鈕答第一個
        hw.queue.append(ENGINE_COLORS[seq[0]])
        app.step(0.05)
        self.assertEqual(session.input_progress[0], 1)

    def test_shutdown_closes_hardware(self):
        hw = FakeHardware()
        self.app.services.hardware = hw
        self.app.shutdown()
        self.assertTrue(hw.closed)
        # tearDown 會再 shutdown 一次，不能因為重複關閉而出錯
        self.app.services.hardware = None


if __name__ == "__main__":
    unittest.main()
