
import pygame
from config import (
    SCREEN_WIDTH,
    COLORS,
    FONT_BOLD,
    FONT_REGULAR
)
from ui.components import Button


class WelcomeScreen:

    def __init__(self):

        self.title_font = pygame.font.Font(
            FONT_BOLD, 36
        )

        self.subtitle_font = pygame.font.Font(
            FONT_REGULAR, 16
        )

        self.start_button = Button(
            140, 210, 200, 55,
            "開始遊戲"
        )

    def handle_event(self, event):

        if self.start_button.handle_event(event):
            return "BRIEFING"

        return None

    def draw(self, screen):

        screen.fill(COLORS["background"])

        # 主標題
        title = self.title_font.render(
            "阿嬤！", True,
            COLORS["secondary"]
        )

        screen.blit(
            title,
            title.get_rect(
                center=(SCREEN_WIDTH // 2, 75)
            )
        )

        # 副標題
        subtitle = self.title_font.render(
            "我有咧聽啦！", True,
            COLORS["text"]
        )

        screen.blit(
            subtitle,
            subtitle.get_rect(
                center=(SCREEN_WIDTH // 2, 125)
            )
        )

        # 英文裝飾
        tagline = self.subtitle_font.render(
            "GRANDMA MEMORY CHALLENGE",
            True,
            COLORS["success"]
        )

        screen.blit(
            tagline,
            tagline.get_rect(
                center=(SCREEN_WIDTH // 2, 165)
            )
        )

        # 開始按鈕
        self.start_button.draw(screen)
