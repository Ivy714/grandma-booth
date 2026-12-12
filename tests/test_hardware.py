"""實體 LED 與按鈕的邏輯（用假的 gpiozero 物件，不需要 Pi）。"""
import unittest

from tests._common import PROJECT_DIR  # noqa: F401

from config import GPIO_BUTTONS, GPIO_LEDS, GPIO_START_BUTTON, GPIO_START_LED, SCREEN_GPIO
from core.hardware import Hardware, make_hardware, validate_pins


class FakeLED:
    def __init__(self, pin):
        self.pin, self.lit, self.closed = pin, False, False

    def on(self):
        self.lit = True

    def off(self):
        self.lit = False

    def close(self):
        self.closed = True


class FakeButton:
    def __init__(self, pin):
        self.pin, self.is_pressed = pin, False

    def close(self):
        pass


def make():
    return Hardware(led_factory=FakeLED, button_factory=FakeButton)


class PinValidationTest(unittest.TestCase):
    def test_default_pins_are_valid_and_avoid_the_screen(self):
        self.assertIsNone(GPIO_START_LED)
        self.assertEqual(GPIO_START_BUTTON, 20)
        validate_pins(GPIO_LEDS, GPIO_BUTTONS, GPIO_START_BUTTON, GPIO_START_LED)
        used = {*GPIO_LEDS.values(), *GPIO_BUTTONS.values(), GPIO_START_BUTTON}
        self.assertEqual(len(used), 9)
        self.assertFalse(used & SCREEN_GPIO)

    def test_screen_pin_is_rejected(self):
        leds = dict(GPIO_LEDS, yellow=17)          # GPIO17 是觸控中斷
        with self.assertRaisesRegex(ValueError, "螢幕"):
            validate_pins(leds, GPIO_BUTTONS, GPIO_START_BUTTON, GPIO_START_LED)

    def test_duplicate_pin_is_rejected(self):
        buttons = dict(GPIO_BUTTONS, red=GPIO_LEDS["red"])
        with self.assertRaisesRegex(ValueError, "都用了"):
            validate_pins(GPIO_LEDS, buttons, GPIO_START_BUTTON, GPIO_START_LED)

    def test_out_of_range_pin_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_pins(GPIO_LEDS, GPIO_BUTTONS, 40, GPIO_START_LED)

    def test_make_hardware_is_none_in_sim_mode(self):
        self.assertIsNone(make_hardware(sim=True))


class ButtonTest(unittest.TestCase):
    def test_buttons_use_configured_pins(self):
        hw = make()
        color_pins = {c: b.pin for c, b in hw._buttons.items() if c != "start"}
        self.assertEqual(color_pins, GPIO_BUTTONS)
        self.assertEqual(hw._buttons["start"].pin, GPIO_START_BUTTON)

    def test_press_is_reported_once_after_debounce(self):
        hw = make()
        hw._buttons["red"].is_pressed = True
        self.assertEqual(hw.poll(0.00), [])
        self.assertEqual(hw.poll(0.01), [])             # 還沒穩定 25 毫秒
        self.assertEqual(hw.poll(0.03), ["red"])
        self.assertEqual(hw.poll(0.50), [])             # 長按不會重複送出

    def test_bounce_is_ignored(self):
        hw = make()
        b = hw._buttons["blue"]
        b.is_pressed = True
        hw.poll(0.000)
        b.is_pressed = False                           # 彈跳：很快又放開
        hw.poll(0.010)
        b.is_pressed = True
        hw.poll(0.020)
        self.assertEqual(hw.poll(0.030), [])            # 從 0.020 起才 10 毫秒
        self.assertEqual(hw.poll(0.050), ["blue"])      # 只算一次

    def test_press_release_press_gives_two_events(self):
        hw = make()
        b = hw._buttons["green"]
        events = []
        for t, down in ((0.0, True), (0.05, True), (0.1, False), (0.15, False), (0.2, True), (0.25, True)):
            b.is_pressed = down
            events += hw.poll(t)
        self.assertEqual(events, ["green", "green"])

    def test_start_button(self):
        hw = make()
        hw._buttons["start"].is_pressed = True
        hw.poll(0.0)
        self.assertEqual(hw.poll(0.05), ["start"])


class LedTest(unittest.TestCase):
    def test_only_one_color_lit_at_a_time(self):
        hw = make()
        hw.show("red")
        self.assertTrue(hw._leds["red"].lit)
        hw.show("blue")
        self.assertFalse(hw._leds["red"].lit)
        self.assertTrue(hw._leds["blue"].lit)
        hw.show(None)
        self.assertFalse(any(led.lit for led in hw._leds.values()))

    def test_no_start_led_when_disabled(self):
        hw = make()
        self.assertIsNone(hw._start_led)
        hw.set_start_led(True)
        hw.set_start_led(False)

    def test_leds_use_configured_pins(self):
        hw = make()
        self.assertEqual({c: led.pin for c, led in hw._leds.items()}, GPIO_LEDS)

    def test_close_turns_everything_off(self):
        hw = make()
        hw.show("green")
        hw.close()
        self.assertFalse(any(led.lit for led in hw._leds.values()))
        self.assertTrue(all(led.closed for led in hw._leds.values()))


if __name__ == "__main__":
    unittest.main()