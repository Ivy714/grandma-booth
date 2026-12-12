"""Shared LED/button interface; GPIO is initialized only in real mode."""
from queue import Queue, Empty
from time import monotonic, sleep
from config import COLORS, LED_PINS, BUTTON_PINS, SIM_KEYS, BOUNCE_TIME


class Hardware:
    def __init__(self, sim=False):
        self.sim = sim
        self.led_state = dict.fromkeys(COLORS, False)
        self._queue = Queue()
        self._leds = {}
        self._buttons = {}
        self._held = set()
        self._closed = False
        if not sim:
            from gpiozero import LED, Button
            try:
                for color, pin in LED_PINS.items():
                    self._leds[color] = LED(pin, initial_value=False)
                for name, pin in BUTTON_PINS.items():
                    button = Button(pin, pull_up=True, bounce_time=BOUNCE_TIME)
                    self._buttons[name] = button
                    button.when_pressed = lambda n=name: self._queue.put(n)
            except Exception:
                self.close()
                raise

    def led_on(self, color):
        self._set_led(color, True)

    def led_off(self, color):
        self._set_led(color, False)

    def _set_led(self, color, state):
        if self._closed:
            raise RuntimeError('Hardware closed')
        if color not in self.led_state:
            raise ValueError(f'Unknown color: {color}')
        if not self.sim:
            self._leds[color].on() if state else self._leds[color].off()
        self.led_state[color] = state
        if self.sim:
            print(f'LED {color}: {"ON" if state else "OFF"}', flush=True)

    def all_off(self):
        for color in COLORS:
            self.led_off(color)

    def feed_event(self, event):
        """A's pygame event loop forwards KEYDOWN/KEYUP here in sim mode."""
        if not self.sim or self._closed:
            return
        import pygame
        if event.type not in (pygame.KEYDOWN, pygame.KEYUP):
            return
        name = SIM_KEYS.get(pygame.key.name(event.key))
        if name is None:
            return
        if event.type == pygame.KEYUP:
            self._held.discard(name)
        elif name not in self._held:
            self._held.add(name)
            self._queue.put(name)

    def clear_buttons(self):
        while True:
            try:
                self._queue.get_nowait()
            except Empty:
                return

    def read_button(self, timeout=0, pump=None):
        """Return color/start or None. pump is optional UI event-loop callback."""
        end = None if timeout is None else monotonic() + max(0, timeout)
        while not self._closed:
            if pump:
                pump()
            try:
                return self._queue.get_nowait()
            except Empty:
                if end is not None and monotonic() >= end:
                    return None
                sleep(0.01)
        return None

    def wait_start(self, timeout=None, pump=None):
        end = None if timeout is None else monotonic() + max(0, timeout)
        while not self._closed:
            remaining = None if end is None else max(0, end - monotonic())
            value = self.read_button(remaining, pump)
            if value == 'start':
                return True
            if value is None or (end is not None and monotonic() >= end):
                return False
        return False

    def close(self):
        if self._closed:
            return
        self._closed = True
        for button in self._buttons.values():
            button.close()
        for led in self._leds.values():
            led.off()
            led.close()
        self.led_state = dict.fromkeys(COLORS, False)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
