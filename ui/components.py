"""
像素風 UI 元件：文字（漫畫描邊）、按鈕、對話框、關卡指示、色塊、背景效果。
全部用 pygame.draw 畫，不需要圖檔。字型一律不抗鋸齒，維持像素邊緣。
"""
import math

import pygame

from config import (
    COLORS, FONT_BOLD, FONT_PIXEL, FONT_REGULAR, LED_COLORS, LED_LABELS,
    SCREEN_HEIGHT, SCREEN_WIDTH,
)

INK = COLORS["ink"]
_fonts = {}


def font(kind="pixel", size=22):
    """kind：pixel（俐方體，字級用 11 的倍數）、body、bold。同樣的字型只載入一次。"""
    key = (kind, size)
    if key not in _fonts:
        path = {"pixel": FONT_PIXEL, "body": FONT_REGULAR, "bold": FONT_BOLD}[kind]
        _fonts[key] = pygame.font.Font(path, size)
    return _fonts[key]


def reset_fonts():
    """pygame.quit() 之後，舊的 Font 物件就失效了，再使用會當機。重新初始化前要清掉快取。"""
    _fonts.clear()


def shade(color, k):
    """k < 1 變暗，k > 1 變亮。"""
    return tuple(max(0, min(255, int(c * k))) for c in color[:3])


def draw_text(surface, text, fnt, color, center=None, topleft=None, midleft=None, midright=None,
              outline=None, shadow=None, aa=False):
    """outline：漫畫字的黑邊顏色；shadow：往右下偏移 2px 的陰影顏色。回傳文字的 Rect。"""
    base = fnt.render(text, aa, color)
    rect = base.get_rect()
    if center:
        rect.center = center
    elif topleft:
        rect.topleft = topleft
    elif midleft:
        rect.midleft = midleft
    elif midright:
        rect.midright = midright
    if shadow:
        surface.blit(fnt.render(text, aa, shadow), rect.move(2, 2))
    if outline:
        edge = fnt.render(text, aa, outline)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, -2), (-2, 2), (2, 2)):
            surface.blit(edge, rect.move(dx, dy))
    surface.blit(base, rect)
    return rect


def wrap_text(text, fnt, max_width):
    """逐字換行（中文沒有空格）；保留 \\n。"""
    lines = []
    no_line_start = "，。！？、；：）」』…～,.!?"      # 這些標點不能出現在行首，寧可那一行多擠一個字
    for para in text.split("\n"):
        line = ""
        for ch in para:
            if fnt.size(line + ch)[0] > max_width and line and ch not in no_line_start:
                lines.append(line)
                line = ch
            else:
                line += ch
        lines.append(line)
    return lines


# ---------------------------------------------------------------- 按鈕
class PixelButton:
    """街機按鈕。點下去會「按下」，手指在按鈕上放開才算點擊。"""

    def __init__(self, x, y, width, height, text, color=None, font_size=22, text_color=None):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color or COLORS["primary"]
        self.text_color = text_color or INK
        self.font = font("pixel", font_size)
        self.enabled = True
        self.pressed = False

    def draw(self, surface):
        r = self.rect
        base = self.color if self.enabled else COLORS["disabled"]
        pygame.draw.rect(surface, INK, r)                              # 黑色外框
        inner = r.inflate(-6, -6)
        if self.pressed and self.enabled:
            face = inner.move(0, 3)
            face.height -= 3
            pygame.draw.rect(surface, shade(base, 0.6), inner)
            pygame.draw.rect(surface, base, face)
        else:
            pygame.draw.rect(surface, shade(base, 0.6), inner)        # 底部深色厚度
            face = pygame.Rect(inner.x, inner.y, inner.w, inner.h - 5)
            pygame.draw.rect(surface, base, face)
            pygame.draw.rect(surface, shade(base, 1.3), (face.x, face.y, face.w, 3))   # 上緣反光
        color = self.text_color if self.enabled else COLORS["panel"]
        draw_text(surface, self.text, self.font, color, center=face.center)

    def handle_event(self, event):
        """回傳 True 代表「這次事件完成了一次點擊」。"""
        if not self.enabled:
            self.pressed = False
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.pressed = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            was, self.pressed = self.pressed, False
            return was and self.rect.collidepoint(event.pos)
        return False


Button = PixelButton        # 舊程式 `from ui.components import Button` 仍然可用


# ---------------------------------------------------------------- 對話框
def draw_bubble(surface, rect, text, tail="left", burst=False, shown_chars=None, font_size=22):
    """
    漫畫對話框。tail：'left' / 'right' / None，尾巴在底部朝向說話的人。
    burst=True 是「爆炸框」，阿嬤罵人時用。shown_chars 用來做逐字出現的打字機效果。
    回傳是否已經把文字全部顯示完。
    """
    rect = pygame.Rect(rect)
    fill = (255, 232, 120) if burst else (255, 255, 255)
    if burst:
        cx, cy = rect.center
        rx, ry = rect.w / 2 + 6, rect.h / 2 + 6
        pts = []
        for i in range(24):
            a = i * math.pi / 12
            k = 1.0 if i % 2 == 0 else 0.84
            pts.append((cx + math.cos(a) * rx * k, cy + math.sin(a) * ry * k))
        pygame.draw.polygon(surface, INK, [(x, y) for x, y in pts], 0)
        shrunk = [(cx + (x - cx) * 0.95, cy + (y - cy) * 0.93) for x, y in pts]
        pygame.draw.polygon(surface, fill, shrunk, 0)
    else:
        pygame.draw.rect(surface, INK, rect.inflate(6, 6))
        pygame.draw.rect(surface, fill, rect)
        if tail:
            tx = rect.left + 26 if tail == "left" else rect.right - 26
            pts = [(tx, rect.bottom + 1), (tx + (-18 if tail == "left" else 18), rect.bottom + 16), (tx + 18 * (1 if tail == "left" else -1), rect.bottom + 1)]
            pygame.draw.polygon(surface, INK, [(x, y + 3) for x, y in pts])
            pygame.draw.polygon(surface, fill, pts)

    fnt = font("pixel", font_size)
    inset = 64 if burst else 24                   # 爆炸框邊緣有尖刺，文字要縮進去
    text_w = rect.w - inset
    lines = wrap_text(text, fnt, text_w)
    line_h = fnt.get_linesize() + 2
    y = rect.centery - (len(lines) * line_h) // 2
    remaining = len(text) if shown_chars is None else shown_chars
    for line in lines:
        if remaining <= 0:
            break
        part = line[:remaining]
        remaining -= len(line)
        x = rect.x + inset // 2
        if burst:                                  # 爆炸框的字置中
            x = rect.centerx - fnt.size(line)[0] // 2
        surface.blit(fnt.render(part, False, INK), (x, y))
        y += line_h
    return shown_chars is None or shown_chars >= len(text.replace("\n", "")) + text.count("\n")


# ---------------------------------------------------------------- 關卡指示 / 色塊
def draw_level_dots(surface, level, total, topleft, size=14, gap=4, blink=False):
    x, y = topleft
    for i in range(1, total + 1):
        r = pygame.Rect(x + (i - 1) * (size + gap), y, size, size)
        if i < level:
            color = COLORS["success"]
        elif i == level:
            color = COLORS["secondary"] if not blink else shade(COLORS["secondary"], 0.6)
        else:
            color = COLORS["panel_light"]
        pygame.draw.rect(surface, INK, r.inflate(4, 4))
        pygame.draw.rect(surface, color, r)


class ColorPads:
    """四個色塊：既是「LED 的畫面鏡像」，也能用觸控當按鈕。"""

    def __init__(self, center_x, y, size=64, gap=12):
        self.size = size
        total = 4 * size + 3 * gap
        x0 = center_x - total // 2
        from config import COLOR_NAMES
        self.rects = {
            name: pygame.Rect(x0 + i * (size + gap), y, size, size)
            for i, name in enumerate(COLOR_NAMES)
        }
        self.pressed = None

    def draw(self, surface, lit=None, enabled=False):
        for name, r in self.rects.items():
            base = LED_COLORS[name]
            on = name == lit or name == self.pressed
            color = base if on else shade(base, 0.38)
            pygame.draw.rect(surface, INK, r.inflate(8, 8))
            pygame.draw.rect(surface, color, r)
            pygame.draw.rect(surface, shade(color, 1.35), (r.x, r.y, r.w, 5))
            pygame.draw.rect(surface, shade(color, 0.7), (r.x, r.bottom - 5, r.w, 5))
            if on:
                pygame.draw.rect(surface, (255, 255, 255), r.inflate(-14, -14), 3)
            label = font("pixel", 22).render(LED_LABELS[name], False, INK if on else shade(base, 0.7))
            surface.blit(label, label.get_rect(center=r.center))

    def handle_event(self, event, enabled=True):
        """回傳被點到的顏色名稱，或 None。"""
        if not enabled:
            self.pressed = None
            return None
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for name, r in self.rects.items():
                if r.collidepoint(event.pos):
                    self.pressed = name
                    return name
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.pressed = None
        return None


# ---------------------------------------------------------------- 背景效果
def make_scanlines():
    """CRT 掃描線：每隔一列蓋一條半透明黑線。只建立一次，之後每幀直接貼上。"""
    s = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    for y in range(0, SCREEN_HEIGHT, 2):
        pygame.draw.line(s, (0, 0, 0, 38), (0, y), (SCREEN_WIDTH, y))
    return s


def draw_grid_floor(surface, t, horizon=200):
    """復古的透視格線地板，會慢慢往前捲動。"""
    w, h = surface.get_size()
    color = (60, 50, 120)
    pygame.draw.rect(surface, (30, 24, 64), (0, horizon, w, h - horizon))
    for i in range(-10, 11):                                   # 往消失點收斂的直線
        x_bottom = w / 2 + i * 70
        pygame.draw.line(surface, color, (w / 2 + i * 8, horizon), (x_bottom, h), 1)
    for k in range(8):                                         # 橫線：越近間距越大
        f = ((k + (t * 0.6) % 1) / 8) ** 2
        y = horizon + f * (h - horizon)
        pygame.draw.line(surface, color, (0, y), (w, y), 1)
    pygame.draw.line(surface, (255, 120, 200), (0, horizon), (w, horizon), 2)


def draw_stars(surface, t, count=28, height=190):
    for i in range(count):
        x = (i * 97 + 31) % SCREEN_WIDTH
        y = (i * 53 + 17) % height
        on = ((t * 2 + i * 0.37) % 2) < 1.4
        c = (255, 243, 214) if i % 3 else (255, 209, 102)
        if on:
            pygame.draw.rect(surface, c, (x, y, 2, 2))
