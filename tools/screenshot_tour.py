"""
不用螢幕、不用硬體，把整個遊戲流程走一遍並存下每個畫面的截圖。
給美術（A）排版與確認風格，也可以貼到簡報。

    python tools/screenshot_tour.py              # 截圖存到 screenshots/
    python tools/screenshot_tour.py out_folder   # 指定資料夾
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # 沒有視窗也能跑
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from main import App  # noqa: E402


def advance(app, seconds, step=0.1):
    for _ in range(int(seconds / step)):
        app.step(step)


def tour(out_dir="screenshots", fail_at=3):
    app = App(sim=True, scale=1, autoplay=True, fail_at=fail_at, shots_dir=out_dir)
    shot = lambda name: app.save_screenshot(name)       # noqa: E731

    advance(app, 1.0)
    app.click(app.screens["WELCOME"].buttons["start"].rect.center)          # 首頁 → 任務
    advance(app, 1.5)
    shot("01b_BRIEFING_typing")
    app.click(app.screens["BRIEFING"].buttons["skip"].rect.center)
    advance(app, 5)
    app.click(app.screens["BRIEFING"].buttons["go"].rect.center)            # 任務 → 遊戲
    # 遊戲：每個階段都截一張
    seen = set()
    for _ in range(4000):
        app.step(0.1)
        if app.state == "PLAY":
            phase = app.screens["PLAY"].session.phase
            if phase not in seen and app.screens["PLAY"].t > 0.3:
                seen.add(phase)
                shot(f"03_PLAY_{phase}")
        if app.state == "RESULT":
            break
    advance(app, 1.0)
    shot("04_RESULT_fail")
    app.click(app.screens["RESULT"].buttons["next"].rect.center)
    advance(app, 0.6)
    shot("05_CHOOSE_PARTNER")
    app.click(app.screens["CHOOSE_PARTNER"].partner_buttons["grandma"].rect.center)
    for _ in range(300):                                                    # 拍貼：途中截圖
        app.step(0.1)
        b = app.screens["BOOTH"]
        if app.state == "BOOTH" and b.phase == "countdown" and int(b.pt) == 1 and "06a" not in seen:
            seen.add("06a"); shot("06a_BOOTH_countdown")
        if app.state == "BOOTH" and b.phase == "review" and "06b" not in seen:
            seen.add("06b"); shot("06b_BOOTH_review")
        if app.state == "CARD":
            break
    card = app.screens["CARD"]
    shot("07a_CARD_composing")
    card.worker.join(timeout=20)          # 紀念卡在背景執行緒做，用真實時間等它
    advance(app, 0.5)
    shot("07_CARD")
    app.click(app.screens["CARD"].buttons["done"].rect.center)
    advance(app, 0.3)
    app.click(app.screens["WELCOME"].buttons["board"].rect.center)
    advance(app, 0.6)
    shot("08_LEADERBOARD")
    app.shutdown()


if __name__ == "__main__":
    tour(sys.argv[1] if len(sys.argv) > 1 else "screenshots")
    print("完成，截圖在", sys.argv[1] if len(sys.argv) > 1 else "screenshots")
