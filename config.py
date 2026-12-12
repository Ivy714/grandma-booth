from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCREEN_SIZE = (480, 320)
COLORS = ('red', 'yellow', 'blue', 'green')
LED_PINS = dict(zip(COLORS, (5, 6, 12, 13)))
BUTTON_PINS = dict(zip((*COLORS, 'start'), (19, 16, 26, 20, 21)))
SIM_KEYS = {'r': 'red', 'y': 'yellow', 'b': 'blue', 'g': 'green', 'return': 'start'}
BOUNCE_TIME = 0.05
MQTT_HOST = 'localhost'
MQTT_PORT = 1883
DB_PATH = ROOT / 'data' / 'plays.db'
