"""
接好線之後的第一個檢查（C 負責，在 Pi 上執行）：

    python tools/hardware_check.py

1. 依序點亮四顆顏色 LED 與白色開始燈，每顆亮 1 秒。請確認「顏色」與「位置」都對。
2. 接著等你按按鈕：按哪一顆就印出名稱，並點亮對應顏色的 LED；按開始鍵會讓白燈閃一下。
   按 Ctrl+C 結束。

腳位來自 config.py。如果程式說某個腳位是螢幕在用的，表示接線和 config 不一致，先不要通電。
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import COLOR_NAMES, GPIO_BUTTONS, GPIO_LEDS, GPIO_START_BUTTON, GPIO_START_LED  # noqa: E402
from core.hardware import Hardware  # noqa: E402

LABEL = {"red": "紅", "yellow": "黃", "blue": "藍", "green": "綠"}


def main():
    hw = Hardware()
    print("腳位（BCM）：", {c: GPIO_LEDS[c] for c in COLOR_NAMES}, "按鈕", GPIO_BUTTONS,
          "開始鍵", GPIO_START_BUTTON, "開始燈", GPIO_START_LED)
    try:
        for color in COLOR_NAMES:
            print(f"請確認「{LABEL[color]}色」LED 亮起…")
            hw.show(color)
            time.sleep(1)
        hw.show(None)
        print("請確認「白色開始燈」亮起…")
        hw.set_start_led(True)
        time.sleep(1)
        hw.set_start_led(False)

        print("\n現在請依序按下每一顆按鈕（Ctrl+C 結束）")
        pressed, last_start = set(), 0.0
        while True:
            for name in hw.poll():
                if name == "start":
                    print("開始鍵 OK")
                    hw.set_start_led(True)
                    last_start = time.monotonic()
                else:
                    print(f"{LABEL[name]}色按鈕 OK")
                    hw.show(name)
                    pressed.add(name)
                    if len(pressed) == len(COLOR_NAMES):
                        print("四顆色鍵都按過了！")
            if last_start and time.monotonic() - last_start > 0.3:
                hw.set_start_led(False)
                last_start = 0.0
            time.sleep(0.01)
    except KeyboardInterrupt:
        print("\n結束")
    finally:
        hw.close()


if __name__ == "__main__":
    main()
