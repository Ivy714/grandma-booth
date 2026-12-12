"""
四色記憶遊戲。遊戲規則與難度表來自同學寫的 memory_game.py（Engine 就是他的邏輯），
這裡把它包成專案約定的 GameSession（見 core/models.py），讓畫面可以每一幀輪詢。

難度（以同學的設計為準）：
  - 序列是「累積式」：開頭 4 個，每一關再加 1 個，同一串序列越來越長
    → 第 1 關 5 個、第 10 關 14 個
  - 亮燈 / 熄燈秒數依關卡遞減，見 TIMINGS
  - 沒有作答時限

對外提供：
    MemoryGame        符合 GameSession 的遊戲（沒有參數就能建立）
    get_partners(r)   依 game/unlock_rules.json 決定可合照的對象
    get_intro_line()  依 game/dialogue.json 抽一句開場台詞
"""
import json
import random

from config import COLOR_NAMES, PARTNER_ORDER, PARTNERS, PROJECT_DIR
from core.models import (
    GameResult, PHASE_FAILED, PHASE_FINISHED, PHASE_INPUT, PHASE_INTRO, PHASE_LEVEL_PASS,
    PHASE_SHOWING,
)

GAME_DIR = PROJECT_DIR / "game"

# 第 1 至 10 關，每組依序為「亮燈」與「熄燈」秒數。（同學的難度設計）
TIMINGS = ((1.0, 0.5), (1.0, 0.5), (0.9, 0.3), (0.9, 0.3),
           (0.8, 0.3), (0.8, 0.3), (0.7, 0.3), (0.6, 0.3),
           (0.5, 0.3), (0.4, 0.3))
START_LENGTH = 4        # 開頭 4 個，第 1 關開始時再加 1 個
TOTAL_LEVELS = len(TIMINGS)
FAIL_HOLD = 1.5         # 答錯後停多久，讓阿嬤罵人
CLEAR_HOLD = 1.2        # 通關後停多久，讓阿嬤稱讚
AUTOPLAY_INTERVAL = 0.25

# 同學的程式用「紅、藍、綠、黃」當 0 到 3 的編號；專案其他地方一律用顏色名稱。
ENGINE_COLORS = ("red", "blue", "green", "yellow")
assert set(ENGINE_COLORS) == set(COLOR_NAMES)


# ============================================================== 遊戲核心（同學的邏輯）
class Engine:
    """時間單位為秒。update(now) 每幀呼叫，press(color, now) 在按鈕按下時呼叫。"""

    def __init__(self, nickname="玩家", rng=None):
        self.rng = rng or random
        self.nickname = nickname
        self.phase = "ready"
        self.sequence = []
        self.light = None
        self.position = 0
        self.passed = 0
        self.result = None
        self.due = 0
        self.started = 0

    def start(self, now):
        self.started = now
        self.sequence = [self.rng.randrange(4) for _ in range(START_LENGTH)]
        self.passed = 0
        self.result = None
        self.next_round(now)

    def next_round(self, now):
        self.sequence.append(self.rng.randrange(4))
        self.position = 0
        self.light = None
        self.phase = "prepare"
        self.due = now + 0.85

    def update(self, now):
        if self.phase in ("ready", "input", "end") or now < self.due:
            return
        if self.phase == "passed":
            self.next_round(now)
        elif self.phase in ("prepare", "gap"):
            if self.position == len(self.sequence):
                self.phase = "input"
                self.position = 0
            else:
                self.light = self.sequence[self.position]
                self.phase = "flash"
                self.due = now + TIMINGS[self.passed][0]
        elif self.phase == "flash":
            self.light = None
            self.position += 1
            self.phase = "gap"
            self.due = now + TIMINGS[self.passed][1]

    def press(self, color, now):
        if self.phase != "input":
            return
        if color != self.sequence[self.position]:
            self.finish(now, "wrong")
        else:
            self.position += 1
            if self.position == len(self.sequence):
                self.passed += 1
                if self.passed == TOTAL_LEVELS:
                    self.finish(now, "cleared")
                else:
                    self.phase = "passed"
                    self.due = now + 0.85

    def finish(self, now, reason):
        self.phase = "end"
        self.light = None
        self.result = dict(nickname=self.nickname, highest_cleared_level=self.passed,
                           cleared=reason == "cleared",
                           failed_level=None if reason == "cleared" else self.passed + 1,
                           elapsed_seconds=round(now - self.started, 2), reason=reason)


# ============================================================== 台詞與解鎖規則（JSON 可以自己改）
DEFAULT_DIALOGUE = {
    "prologue": [],
    "intro": ["欸！過來！去幫阿嬤買菜，順序要記好喔！", "孫啊～阿嬤今天要買菜，燈的順序給我記好！"],
    "watch": ["看清楚喔！", "眼睛睜大一點！", "別眨眼～"],
    "input": ["換你了！", "換你了～阿嬤看著你！"],
    "pass": ["哎唷～算你厲害！", "有喔有喔，沒白疼你！", "這樣才對嘛！", "阿嬤就知道你行！"],
    "fail": {
        "early": ["蛤？這麼簡單也會錯！", "你是在放空喔！"],
        "mid": ["唉，阿嬤的菜咧？", "差一點點而已啦～"],
        "late": ["可惜啦！阿嬤都替你緊張！", "快成功了你怎麼手滑！"],
    },
}
DEFAULT_RULES = {
    "fail": [
        {"levels": [1, 3], "partners": ["grandma"]},
        {"levels": [4, 7], "partners": ["grandma", "idol_a"]},
        {"levels": [8, 10], "partners": ["grandma", "idol_a", "idol_b"]},
    ],
    "passed": ["grandma", "idol_a", "idol_b"],
}


def _load_json(name):
    """讀 game/ 底下的 JSON；檔案不存在、是空的、或格式錯誤都回傳 None（改用預設值）。"""
    try:
        text = (GAME_DIR / name).read_text(encoding="utf-8").strip()
        return json.loads(text) if text else None
    except (OSError, ValueError):
        return None


def load_dialogue():
    loaded = _load_json("dialogue.json")
    merged = dict(DEFAULT_DIALOGUE)
    if isinstance(loaded, dict):
        for key, value in loaded.items():
            if key in merged and value:
                merged[key] = value
    return merged


def pick_line(dialogue, key, rng, level=1):
    value = dialogue.get(key) or DEFAULT_DIALOGUE[key]
    if isinstance(value, dict):                      # 失敗台詞可以依關卡分 early / mid / late
        bucket = "early" if level <= 3 else "mid" if level <= 7 else "late"
        value = value.get(bucket) or [line for lines in value.values() for line in lines]
    return rng.choice(list(value)) if value else ""


def get_intro_line():
    return pick_line(load_dialogue(), "intro", random)


def get_partners(result):
    """依解鎖規則回傳可合照的對象 id（照 config.PARTNER_ORDER 排序，一定至少有阿嬤）。"""
    rules = _load_json("unlock_rules.json")
    if not isinstance(rules, dict):
        rules = DEFAULT_RULES
    ids = []
    if result.passed:
        ids = rules.get("passed") or DEFAULT_RULES["passed"]
    else:
        for entry in rules.get("fail", []):
            try:
                low, high = entry["levels"]
                if low <= (result.fail_level or 0) <= high:
                    ids = entry["partners"]
                    break
            except (KeyError, TypeError, ValueError):
                continue
    ordered = [pid for pid in PARTNER_ORDER if pid in ids and pid in PARTNERS]
    return ordered or ["grandma"]


# ============================================================== 對外的 GameSession
class MemoryGame:
    """
    符合 core.models.GameSession。畫面每一幀呼叫 update(dt)，再讀取屬性。
    autoplay / fail_at 是開發用：自動答題，並在指定關卡故意答錯（截圖與示範用）。
    """
    total_levels = TOTAL_LEVELS

    def __init__(self, nickname="玩家", seed=None, autoplay=False, fail_at=None):
        self.rng = random.Random(seed)
        self._engine = Engine(nickname, rng=self.rng)
        self._dialogue = load_dialogue()
        self.autoplay, self.fail_at = autoplay, fail_at
        self._clock = 0.0
        self._hold = None               # ("failed" 或 "cleared", 到什麼時間為止)
        self._finished = False
        self._result = None
        self._auto_timer = 0.0
        self._last_engine_phase = None
        self.message = ""

    # ---------------------------------------------------------------- GameSession 介面
    def start(self):
        self._clock = 0.0
        self._hold, self._finished, self._result = None, False, None
        self._auto_timer, self._last_engine_phase = 0.0, None
        self._engine.start(0.0)
        self._sync()

    def update(self, dt):
        if self._finished:
            return
        self._clock += dt
        self._engine.update(self._clock)
        if self.autoplay and self.phase == PHASE_INPUT:
            self._auto_timer += dt
            if self._auto_timer >= AUTOPLAY_INTERVAL:
                self._auto_timer = 0.0
                self._autoplay_press()
        self._sync()

    def press(self, color):
        if color not in COLOR_NAMES or self._finished:
            return
        self._engine.press(ENGINE_COLORS.index(color), self._clock)
        self._sync()

    # ---------------------------------------------------------------- 唯讀屬性
    @property
    def level(self):
        return max(1, min(self._engine.passed + 1, TOTAL_LEVELS))

    @property
    def phase(self):
        if self._finished:
            return PHASE_FINISHED
        if self._hold:
            return PHASE_FAILED if self._hold[0] == "failed" else PHASE_LEVEL_PASS
        return {"ready": PHASE_INTRO, "prepare": PHASE_SHOWING, "flash": PHASE_SHOWING,
                "gap": PHASE_SHOWING, "input": PHASE_INPUT,
                "passed": PHASE_LEVEL_PASS}.get(self._engine.phase, PHASE_INTRO)

    @property
    def flash_color(self):
        e = self._engine
        return ENGINE_COLORS[e.light] if e.phase == "flash" and e.light is not None else None

    @property
    def input_progress(self):
        e = self._engine
        if e.phase in ("input", "passed", "end"):
            return (e.position, len(e.sequence))
        return (0, len(e.sequence))

    @property
    def result(self):
        return self._result

    # ---------------------------------------------------------------- 內部
    def _say(self, key):
        self.message = pick_line(self._dialogue, key, self.rng, level=self.level)

    def _sync(self):
        """引擎狀態改變時：換台詞、處理答錯 / 通關的停頓、產生結果。"""
        e = self._engine
        if e.phase != self._last_engine_phase:
            self._last_engine_phase = e.phase
            if e.phase == "prepare":
                self._say("watch")
            elif e.phase == "input":
                self._say("input")
            elif e.phase == "passed":
                self._say("pass")
            elif e.phase == "end" and self._hold is None:
                if e.result["reason"] == "wrong":
                    self._hold = ("failed", self._clock + FAIL_HOLD)
                    self._say("fail")
                else:
                    self._hold = ("cleared", self._clock + CLEAR_HOLD)
                    self._say("pass")
        if self._hold and self._clock >= self._hold[1]:
            self._finish()

    def _finish(self):
        r = self._engine.result
        cleared = r["cleared"]
        self._result = GameResult(
            nickname=r["nickname"],
            max_level=TOTAL_LEVELS if cleared else r["failed_level"],   # 專案定義：抵達的關卡
            passed=cleared,
            fail_level=None if cleared else r["failed_level"],
            duration_sec=r["elapsed_seconds"],
        )
        self._hold, self._finished = None, True

    def _autoplay_press(self):
        e = self._engine
        want = e.sequence[e.position]
        if self.fail_at == self.level and e.position == len(e.sequence) - 1:
            want = (want + 1) % 4                    # 故意按錯
        self.press(ENGINE_COLORS[want])
