
import pygame
from config import COLORS, FONT_BOLD


class Button:

    def __init__(self, x, y, width, height, text):
        # 按鈕位置與大小
        self.rect = pygame.Rect(x, y, width, height)

        # 按鈕文字
        self.text = text

        # 按鈕狀態
        self.clicked = False

        # 載入按鈕字型
        self.font = pygame.font.Font(FONT_BOLD, 24)

    def draw(self, screen):
        # 判斷滑鼠是否移入
        mouse_pos = pygame.mouse.get_pos()
        hovered = self.rect.collidepoint(mouse_pos)

        # 決定按鈕顏色
        if self.clicked:
            color = COLORS["success"]
        elif hovered:
            color = (255, 119, 119)
        else:
            color = COLORS["primary"]

        # 繪製按鈕
        pygame.draw.rect(
            screen,
            color,
            self.rect,
            border_radius=8
        )

        # 繪製文字
        text_color = (
            COLORS["background"]
            if self.clicked
            else COLORS["text"]
        )

        text_surface = self.font.render(
            self.text,
            True,
            text_color
        )

        text_rect = text_surface.get_rect(
            center=self.rect.center
        )

        screen.blit(text_surface, text_rect)

    def handle_event(self, event):
        # 處理滑鼠點擊
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.rect.collidepoint(event.pos):
                self.clicked = True
                return True

        return False
