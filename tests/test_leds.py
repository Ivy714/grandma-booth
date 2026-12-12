import argparse
from pathlib import Path
import sys
from time import sleep
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import COLORS
from core.hardware import Hardware


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sim', action='store_true')
    args = parser.parse_args()
    with Hardware(sim=args.sim) as hw:
        for color in COLORS:
            print('Testing', color)
            hw.led_on(color)
            assert hw.led_state[color]
            sleep(0.5)
            hw.led_off(color)
            assert not hw.led_state[color]
        assert not any(hw.led_state.values())
    print('LED test complete (physical light requires visual verification).')


if __name__ == '__main__':
    main()
