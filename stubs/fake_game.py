"""
假的遊戲（GameSession 的替身）。規則極度簡化，只是為了讓畫面流程能跑：

- 每關的序列長度 = 關卡 + 1（第 1 關 2 個，第 10 關 11 個），好玩測試比較快
- 玩家用鍵盤 R / Y / B / G 或觸控色塊輸入
- autoplay=True 時自動答題，直到 fail_at 那一關故意答錯（測試與截圖用）

真正的規則（序列長度 6 到 15、速度表）是 B 與 C 的工作，這裡不要複製。
"""
import random

from core.models import (
    COLORS, GameResult, PHASE_FAILED, PHASE_FINISHED, PHASE_INPUT, PHASE_INTRO,
    PHASE_LEVEL_PASS, PHASE_SHOWING,
)

PASS_LINES = ["哎唷～算你厲害！", "有喔有喔，沒白疼你！", "這樣才對嘛！"]
FAIL_LINES = ["蛤？這樣也會忘！", "你是在放空喔！", "唉，阿嬤的菜咧？"]
INTRO_LINE = "欸！過來！去幫阿嬤買菜，順序要記好喔！"


class FakeGame:
    total_levels = 10

    def __init__(self, autoplay=False, fail_at=None, nickname="玩家", seed=None):
        self.autoplay = autoplay
        self.fail_at = fail_at          # 例如 5：自動模式在第 5 關故意答錯；None = 全部答對
        self.nickname = nickname
        self.rng = random.Random(seed)
        self.level = 1
        self.phase = PHASE_INTRO
        self.flash_color = None
        self.input_progress = (0, 0)
        self.message = ""
        self.result = None
        self._seq = []
        self._show_index = 0
        self._timer = 0.0
        self._entered = 0
        self._elapsed = 0.0
        self._auto_timer = 0.0

    # ---------------------------------------------------------------- 介面
    def start(self):
        self.level = 1
        self.result = None
        self._elapsed = 0.0
        self.message = INTRO_LINE
        self._begin_level()

    def update(self, dt):
        if self.phase == PHASE_FINISHED:
            return
        self._elapsed += dt
        self._timer += dt

        if self.phase == PHASE_SHOWING:
            # 每個顏色亮 0.45 秒，間隔 0.2 秒
            slot = self._timer / 0.65
            idx = int(slot)
            if idx >= len(self._seq):
                self.flash_color = None
                self.phase = PHASE_INPUT
                self._timer = 0.0
                self._entered = 0
                self.input_progress = (0, len(self._seq))
                self.message = "換你了！"
            else:
                self.flash_color = self._seq[idx] if (slot - idx) < 0.7 else None

        elif self.phase == PHASE_INPUT and self.autoplay:
            self._auto_timer += dt
            if self._auto_timer >= 0.25:
                self._auto_timer = 0.0
                want = self._seq[self._entered]
                if self.fail_at == self.level and self._entered == len(self._seq) - 1:
                    want = next(c for c in COLORS if c != want)   # 故意按錯
                self.press(want)

        elif self.phase == PHASE_LEVEL_PASS and self._timer >= 1.2:
            self.level += 1
            self._begin_level()

        elif self.phase == PHASE_FAILED and self._timer >= 1.5:
            self._finish(passed=False)

    def press(self, color):
        if self.phase != PHASE_INPUT or color not in COLORS:
            return
        if color != self._seq[self._entered]:
            self.phase = PHASE_FAILED
            self._timer = 0.0
            self.message = self.rng.choice(FAIL_LINES)
            return
        self._entered += 1
        self.input_progress = (self._entered, len(self._seq))
        if self._entered == len(self._seq):
            if self.level >= self.total_levels:
                self._finish(passed=True)
            else:
                self.phase = PHASE_LEVEL_PASS
                self._timer = 0.0
                self.message = self.rng.choice(PASS_LINES)

    # ---------------------------------------------------------------- 內部
    def _begin_level(self):
        self._seq = [self.rng.choice(COLORS) for _ in range(self.level + 1)]
        self.phase = PHASE_SHOWING
        self._timer = 0.0
        self._auto_timer = 0.0
        self.flash_color = None
        self.input_progress = (0, len(self._seq))
        if self.level > 1:
            self.message = "看清楚喔！"

    def _finish(self, passed):
        self.result = GameResult(
            nickname=self.nickname,
            max_level=self.level,
            passed=passed,
            fail_level=None if passed else self.level,
            duration_sec=round(self._elapsed, 1),
        )
        self.phase = PHASE_FINISHED
        self.message = self.rng.choice(PASS_LINES if passed else FAIL_LINES)


def fake_partners(result):
    """假的解鎖規則：越晚失敗，可以選的對象越多。真正規則在 B 的 unlock_rules.json。"""
    if result.passed or (result.fail_level or 0) >= 8:
        return ["grandma", "idol_a", "idol_b"]
    if (result.fail_level or 0) >= 4:
        return ["grandma", "idol_a"]
    return ["grandma"]


def fake_top_scores(limit=5):
    rows = [
        {"nickname": "阿華", "max_level": 10, "passed": True, "duration_sec": 98.2},
        {"nickname": "小美", "max_level": 9, "passed": False, "duration_sec": 91.4},
        {"nickname": "大雄", "max_level": 7, "passed": False, "duration_sec": 70.0},
        {"nickname": "阿財", "max_level": 5, "passed": False, "duration_sec": 52.3},
        {"nickname": "路人甲", "max_level": 3, "passed": False, "duration_sec": 30.8},
    ]
    return rows[:limit]
