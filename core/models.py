"""
三個人之間的「介面約定」。這個檔案改動前，必須 A、B、C 三人同意。

- GameResult：遊戲結束時產生的結果（B 提供，A 的拍貼與畫面使用）
- GameSession：一場遊戲的「非阻塞」介面（B 實作，A 的畫面每一幀輪詢）

為什麼 GameSession 不是一個會卡住的 run_game()？
  畫面要在遊戲進行時持續更新（倒數、LED 鏡像、阿嬤對話）。如果遊戲函式一直卡著，
  pygame 的畫面與觸控會凍結。所以改成：畫面每一幀呼叫 update(dt)，再讀取目前狀態。
  真實硬體版的 GameSession（B）自己讀實體按鈕；press() 則讓「觸控螢幕上的色塊」
  與「模擬模式的鍵盤」也能輸入，兩邊可以同時使用。
"""
from dataclasses import asdict, dataclass
from typing import Optional

# 遊戲階段（GameSession.phase 的可能值）
PHASE_INTRO = "intro"          # 開場，阿嬤交代任務
PHASE_SHOWING = "showing"      # LED 正在依序播放，玩家要看
PHASE_INPUT = "input"          # 換玩家按按鈕
PHASE_LEVEL_PASS = "level_pass"  # 這關答對，短暫停留
PHASE_FAILED = "failed"        # 答錯或超時，短暫停留
PHASE_FINISHED = "finished"    # 整場結束，result 已經可以讀

COLORS = ("red", "yellow", "blue", "green")


@dataclass
class GameResult:
    nickname: str = "玩家"
    max_level: int = 0                  # 最高抵達的關卡（從 1 開始）
    passed: bool = False                # 是否通關（十關全過）
    fail_level: Optional[int] = None    # 失敗的關卡，通關則為 None
    duration_sec: float = 0.0

    def to_dict(self):
        return asdict(self)


class GameSession:
    """
    B 實作這個類別（或任何有相同屬性與方法的物件）。A 的畫面只依賴下面這些。

    屬性（唯讀）：
        total_levels : int            總關卡數，預設 10
        level        : int            目前關卡（1 開始）
        phase        : str            PHASE_* 其中之一
        flash_color  : str | None     phase == showing 時，目前亮的顏色；否則 None
        input_progress : tuple[int,int]  (已輸入幾個, 這關總共要輸入幾個)
        message      : str            目前要顯示的阿嬤台詞（可為空字串）
        result       : GameResult | None   phase == finished 時才有值

    方法：
        start()        開始一場遊戲
        update(dt)     推進時間，dt 單位是秒；畫面每一幀都會呼叫
        press(color)   玩家按了某個顏色（觸控色塊或模擬鍵盤呼叫）；
                       實體按鈕由 B 的程式自己讀，不必經過這裡
    """

    total_levels = 10
    level = 1
    phase = PHASE_INTRO
    flash_color = None
    input_progress = (0, 0)
    message = ""
    result = None

    def start(self):
        raise NotImplementedError

    def update(self, dt):
        raise NotImplementedError

    def press(self, color):
        raise NotImplementedError
