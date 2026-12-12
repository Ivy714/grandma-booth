"""
整合層（A 負責）。畫面不直接 import B 或 C 的程式，而是透過 Services 取用：

    services.new_game()              -> GameSession
    services.get_partners(result)    -> ["grandma", ...]
    services.get_top_scores(n)       -> [{"nickname", "max_level", "passed", "duration_sec"}, ...]
    services.publish(topic, payload) -> 發佈 MQTT 事件（失敗也不會讓遊戲卡住）
    services.save_play(...)          -> 寫入 SQLite（失敗也不會讓遊戲卡住）
    services.camera / services.hardware / services.sim

    services.hardware 是實體 LED 與按鈕（core/hardware.py）；沒有 Pi 或 --sim 時是 None，
    這時只靠鍵盤與觸控，程式照常運作。

B 的真實程式存在就優先使用，否則自動退回 stubs/ 的替身。B 需要提供的名稱：

    game/memory_game.py :  class MemoryGame（符合 core.models.GameSession）
                           def get_partners(result)        （選配）
                           def get_intro_line()            （選配）
    core/events.py      :  def publish(topic, payload)
    core/storage.py     :  def save_play(result, partner, photo_file)
                           def get_top_scores(limit)
"""
import importlib
import logging

from booth.camera import make_camera
from core.hardware import make_hardware
from stubs import fake_game

log = logging.getLogger("integration")


def _optional(module_name, attr):
    """取得 B 或 C 模組裡的某個名稱；模組是空的、不存在、或載入出錯都回傳 None。"""
    try:
        return getattr(importlib.import_module(module_name), attr, None)
    except Exception as exc:
        log.warning("無法載入 %s.%s：%r", module_name, attr, exc)
        return None


class Services:
    def __init__(self, sim=False, autoplay=False, fail_at=None):
        self.sim = sim
        self.autoplay = autoplay
        self.fail_at = fail_at
        if not self.sim and (self.autoplay or self.fail_at is not None):
            raise ValueError("正式硬體模式（未加 --sim）不可使用 --autoplay 或 --fail-at 模擬參數")
        self.camera = make_camera(sim)
        self.hardware = make_hardware(sim)
        self.using = {}
        self._warned = set()
        if not self.sim:
            self._verify_production_modules()

    def _verify_production_modules(self):
        """正式模式啟動檢查：確認遊戲邏輯、SQLite 與 MQTT 模組皆已實作，不可為空檔。"""
        required = [
            ("game.memory_game", "MemoryGame"),
            ("game.memory_game", "get_partners"),
            ("core.storage", "save_play"),
            ("core.storage", "get_top_scores"),
            ("core.events", "publish"),
        ]
        missing = [f"{mod}.{attr}" for mod, attr in required if _optional(mod, attr) is None]
        if missing:
            raise RuntimeError(
                f"[integration] 正式模式缺少必要模組或函式（請確認非 0 bytes 空檔）：{', '.join(missing)}"
            )
        
    def _note(self, name, source):
        if name not in self.using:
            self.using[name] = source
            print(f"[integration] {name}: {source}")

    # ------------------------------------------------------------ 遊戲
    def new_game(self):
        cls = _optional("game.memory_game", "MemoryGame")
        if cls is not None:
            self._note("game", "game.memory_game.MemoryGame")
            if self.sim:
                try:
                    return cls(autoplay=self.autoplay, fail_at=self.fail_at)
                except TypeError:
                    return cls()
            return cls()
        if not self.sim:
            raise RuntimeError("[integration] 無法載入 game.memory_game.MemoryGame")
        self._note("game", "替身 FakeGame")
        return fake_game.FakeGame(autoplay=self.autoplay, fail_at=self.fail_at)

    def intro_line(self):
        fn = _optional("game.memory_game", "get_intro_line")
        if fn:
            try:
                return fn()
            except Exception as exc:
                log.warning("get_intro_line 失敗：%r", exc)
        return fake_game.INTRO_LINE
    
    def get_partners(self, result):
        fn = _optional("game.memory_game", "get_partners")
        if fn is not None:
            self._note("partners", "game.memory_game.get_partners")
            return list(fn(result))
        if not self.sim:
            raise RuntimeError("[integration] 無法載入 game.memory_game.get_partners")
        self._note("partners", "替身 fake_partners")
        return fake_game.fake_partners(result)

    def get_top_scores(self, limit=5):
        fn = _optional("core.storage", "get_top_scores")
        if fn is not None:
            self._note("scores", "core.storage.get_top_scores")
            return list(fn(limit))
        if not self.sim:
            raise RuntimeError("[integration] 無法載入 core.storage.get_top_scores")
        self._note("scores", "替身 fake_top_scores")
        return fake_game.fake_top_scores(limit)

    def save_play(self, result, partner, photo_file):
        fn = _optional("core.storage", "save_play")
        if fn is None:
            if not self.sim:
                raise RuntimeError("[integration] 無法載入 core.storage.save_play")
            return
        try:
            fn(result, partner, photo_file)
        except Exception as exc:
            log.error("SQLite save_play 寫入失敗（不中斷拍貼流程）：%r", exc)

    def publish(self, topic, payload):
        fn = _optional("core.events", "publish")
        if fn:
            try:
                fn(topic, payload)
            except Exception as exc:
                log.warning("MQTT 發佈失敗（不影響遊戲）：%r", exc)
