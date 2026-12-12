import argparse
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import COLORS
from core.hardware import Hardware


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sim', action='store_true')
    args = parser.parse_args()
    pygame = None
    try:
        with Hardware(sim=args.sim) as hw:
            if args.sim:
                import pygame
                pygame.init()
                screen = pygame.display.set_mode((480, 160))
                pygame.display.set_caption('Button test: R Y B G Enter')
                font = pygame.font.Font(None, 30)
            def pump():
                if pygame is not None:
                    for event in pygame.event.get():
                        if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                            raise KeyboardInterrupt
                        hw.feed_event(event)
            pending = set((*COLORS, 'start'))
            print('Press R Y B G Enter (or physical buttons).')
            while pending:
                if pygame is not None:
                    screen.fill((25, 25, 25))
                    screen.blit(font.render('Press: ' + ' '.join(sorted(pending)), True, (255,255,255)), (10, 55))
                    pygame.display.flip()
                key = hw.read_button(timeout=0.1, pump=pump)
                if key:
                    print('Button:', key, flush=True)
                    pending.discard(key)
            print('All five buttons detected: OK')
    except KeyboardInterrupt:
        print('Test cancelled')
    finally:
        if pygame is not None:
            pygame.quit()


if __name__ == '__main__':
    main()
