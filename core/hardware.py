"""
實體 LED 與按鈕（四色 LED、四色按鈕、白色開始燈、開始鍵）。腳位在 config.py。

    hw = make_hardware(sim=False)       # 沒有 Pi、沒接線時回傳 None，程式照常用鍵盤與觸控
    for event in hw.poll(now):          # 每一幀呼叫；event 是 "red" "yellow" "blue" "green" 或 "start"
        ...
    hw.show("red")                      # 同一時間只亮一顆顏色 LED；None 全部熄滅
    hw.set_start_led(True)              # 白色開始燈

按鈕要接地（GPIO 接按鈕一端，另一端接 GND），程式啟用內部上拉電阻，按下時讀到低電位。
LED 是高電位點亮，要串電阻。按下與放開都要穩定 25 毫秒才算數（防彈跳），長按只會送出一次。

gpiozero 只在真的建立 Hardware() 時才 import，所以沒有 gpiozero 的電腦也能跑測試。
"""
import time

from config import (
    COLOR_NAMES, GPIO_BUTTONS, GPIO_LEDS, GPIO_START_BUTTON, GPIO_START_LED, SCREEN_GPIO,
)

DEBOUNCE_SEC = 0.025
START = "start"


def validate_pins(leds, buttons, start_button, start_led=None):
    """接線前的保險：腳位不可重複、必須是 BCM 0–27、不可以用到螢幕的腳位。"""
    named = {f"{c} LED": p for c, p in leds.items()}
    named.update({f"{c} 按鈕": p for c, p in buttons.items()})
    named["開始鍵"] = start_button
    if start_led is not None:
        named["開始燈"] = start_led
    seen = {}
    for name, pin in named.items():
        if not isinstance(pin, int) or not 0 <= pin <= 27:
            raise ValueError(f"{name} 的腳位 {pin!r} 不是 BCM 0–27")
        if pin in SCREEN_GPIO:
            raise ValueError(f"{name} 用了 GPIO{pin}，那是螢幕使用的腳位，請換一個")
        if pin in seen:
            raise ValueError(f"{name} 和 {seen[pin]} 都用了 GPIO{pin}")
        seen[pin] = name


_UNSET = object()


class Hardware:
    def __init__(self, leds=None, buttons=None, start_button=None, start_led=_UNSET,
                 led_factory=None, button_factory=None):
        leds = dict(GPIO_LEDS if leds is None else leds)
        buttons = dict(GPIO_BUTTONS if buttons is None else buttons)
        start_button = GPIO_START_BUTTON if start_button is None else start_button
        start_led = GPIO_START_LED if start_led is _UNSET else start_led
        validate_pins(leds, buttons, start_button, start_led)

        if led_factory is None or button_factory is None:
            from gpiozero import LED, Button          # 只有在 Pi 上才會走到這裡
            led_factory = led_factory or LED
            button_factory = button_factory or (lambda pin: Button(pin, pull_up=True))

        self._leds = {c: led_factory(leds[c]) for c in COLOR_NAMES}
        self._start_led = led_factory(start_led) if start_led is not None else None
        self._buttons = {c: button_factory(buttons[c]) for c in COLOR_NAMES}
        self._buttons[START] = button_factory(start_button)
        t0 = time.monotonic()
        self._raw = {k: b.is_pressed for k, b in self._buttons.items()}
        self._stable = dict(self._raw)
        self._changed = {k: t0 for k in self._buttons}
        self._shown = None
        self._start_on = False

    def poll(self, now=None):
        """回傳這一次新按下的按鈕名稱清單（通常是空的）。"""
        now = time.monotonic() if now is None else now
        events = []
        for key, button in self._buttons.items():
            down = bool(button.is_pressed)
            if down != self._raw[key]:
                self._raw[key] = down
                self._changed[key] = now
            elif down != self._stable[key] and now - self._changed[key] >= DEBOUNCE_SEC:
                self._stable[key] = down
                if down:
                    events.append(key)
        return events

    def show(self, color):
        if color == self._shown:
            return
        if self._shown is not None:
            self._leds[self._shown].off()
        if color is not None:
            self._leds[color].on()
        self._shown = color

    def set_start_led(self, on):
        if self._start_led is None:
            return
        on = bool(on)
        if on != self._start_on:
            (self._start_led.on if on else self._start_led.off)()
            self._start_on = on

    def close(self):
        self.show(None)
        self.set_start_led(False)
        devices = [*self._leds.values(), *self._buttons.values()]
        if self._start_led is not None:
            devices.append(self._start_led)
        for device in devices:
            try:
                device.close()
            except Exception:
                pass


def make_hardware(sim=False):
    """正式模式（sim=False）強制初始化實體 GPIO，失敗時明確拋出錯誤並停止。"""
    if sim:
        return None
    try:
        return Hardware()
    except Exception as exc:
        raise RuntimeError(
            f"[hardware] 實體 GPIO 初始化失敗（請確認在 Raspberry Pi 5 執行、已安裝 python3-gpiozero 與 python3-lgpio，且腳位無衝突）：{exc}"
        ) from exc