"""
接好線之後的第一個檢查（C 負責，在 Pi 上執行）：

    python tools/hardware_check.py

1. 依序點亮四顆顏色 LED（紅、黃、藍、綠），每顆亮 1 秒。請確認「顏色」與「位置」都對。
2. 接著等你按按鈕：按哪一顆就印出名稱，並點亮對應顏色的 LED；按白色開始鍵會印出「開始鍵 OK」。
   按 Ctrl+C 結束。

腳位來自 config.py。如果程式說某個腳位是螢幕在用的，表示接線和 config 不一致，先不要通電。
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import COLOR_NAMES, GPIO_BUTTONS, GPIO_LEDS, GPIO_START_BUTTON  # noqa: E402
from core.hardware import Hardware  # noqa: E402

LABEL = {"red": "紅", "yellow": "黃", "blue": "藍", "green": "綠"}


def main():
    hw = Hardware()
    print("腳位（BCM）：", {c: GPIO_LEDS[c] for c in COLOR_NAMES}, "按鈕", GPIO_BUTTONS,
          "開始鍵", GPIO_START_BUTTON)
    try:
        for color in COLOR_NAMES:
            print(f"請確認「{LABEL[color]}色」LED 亮起…")
            hw.show(color)
            time.sleep(1)
        hw.show(None)

        print("\n現在請依序按下每一顆按鈕（包含白色開始鍵，Ctrl+C 結束）")
        pressed = set()
        while True:
            for name in hw.poll():
                if name == "start":
                    print("開始鍵 OK")
                    pressed.add("start")
                else:
                    print(f"{LABEL[name]}色按鈕 OK")
                    hw.show(name)
                    pressed.add(name)
                if len(pressed) == len(COLOR_NAMES) + 1:
                    print("五顆按鈕（四色鍵 + 開始鍵）都按過了！")
            time.sleep(0.01)
    except KeyboardInterrupt:
        print("\n結束")
    finally:
        hw.close()


if __name__ == "__main__":
    main()