
import pygame
from config import SCREEN_WIDTH, SCREEN_HEIGHT, FPS
from ui.screens import WelcomeScreen


pygame.init()

screen = pygame.display.set_mode(
    (SCREEN_WIDTH, SCREEN_HEIGHT)
)

pygame.display.set_caption("阿嬤！我有咧聽啦！")

clock = pygame.time.Clock()

welcome_screen = WelcomeScreen()

running = True

while running:

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        next_state = welcome_screen.handle_event(event)

        if next_state:
            print("準備切換畫面：", next_state)

    welcome_screen.draw(screen)

    pygame.display.flip()

    clock.tick(FPS)

pygame.quit()
