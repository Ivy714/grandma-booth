"""
像素角色。目前是用程式「畫」出來的暫代版，讓畫面有人物可以先排版；
正式角色請自己畫成 PNG 放到 assets/characters/，檔名規則：

    pixel_grandma_normal.png / pixel_grandma_happy.png / pixel_grandma_angry.png

只要檔案存在，就會自動取代這裡畫的版本，程式不用改。
"""
import pygame

from config import CHARACTERS_DIR, COLORS

INK = (45, 30, 40)
HAIR, HAIR_SHADE = (214, 214, 222), (160, 160, 178)
SKIN, BLUSH = (255, 216, 176), (255, 150, 150)
SHIRT, SHIRT_LIGHT, FLOWER = (235, 85, 125), (255, 228, 236), (255, 205, 60)
PANTS, SHOE, GOLD = (140, 85, 55), (130, 40, 60), (255, 205, 60)
BASE_W, BASE_H = 40, 50

_cache = {}


def _outline(surface, color):
    """沿著不透明像素外圍描一圈 1px 黑邊，像素畫常用的做法。"""
    w, h = surface.get_size()
    src = surface.copy()
    for y in range(h):
        for x in range(w):
            if src.get_at((x, y)).a == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and src.get_at((nx, ny)).a > 0:
                        surface.set_at((x, y), color)
                        break


def _px(surface, pts, color):
    for x, y in pts:
        surface.set_at((x, y), color)


def _draw_grandma(expression):
    s = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
    d = pygame.draw
    # 頭髮：一團灰色的捲髮
    for cx, cy, r in ((20, 12, 11), (10, 15, 6), (30, 15, 6), (14, 6, 6), (26, 6, 6), (20, 4, 6)):
        d.circle(s, HAIR, (cx, cy), r)
    for x, y in ((12, 8), (18, 5), (25, 8), (9, 15), (31, 15), (21, 10), (15, 12), (27, 12)):
        _px(s, [(x, y), (x + 1, y), (x, y + 1)], HAIR_SHADE)
    # 臉、耳朵、耳環
    d.ellipse(s, SKIN, (10, 14, 20, 19))
    d.circle(s, SKIN, (9, 24), 2)
    d.circle(s, SKIN, (31, 24), 2)
    _px(s, [(9, 27), (9, 28), (31, 27), (31, 28)], GOLD)
    # 襯衫（花襯衫）
    d.polygon(s, SHIRT, [(11, 33), (29, 33), (33, 43), (7, 43)])
    for y in range(34, 43):
        for x in range(9, 32):
            if s.get_at((x, y)) == SHIRT and (x * 3 + y * 5) % 9 == 0:
                _px(s, [(x, y), (x + 1, y)], SHIRT_LIGHT if (x + y) % 2 else FLOWER)
    # 手
    d.circle(s, SKIN, (6, 41), 3)
    d.circle(s, SKIN, (34, 41), 3)
    # 褲子與鞋子
    d.polygon(s, PANTS, [(10, 43), (30, 43), (31, 48), (9, 48)])
    d.line(s, (105, 62, 40), (20, 44), (20, 48))
    _px(s, [(10, 49), (11, 49), (12, 49), (13, 49), (27, 49), (28, 49), (29, 49), (30, 49)], SHOE)

    # 臉部表情
    eye = (35, 25, 35)
    brow = (90, 90, 100)
    mouth, inner = (200, 50, 60), (255, 130, 140)
    if expression == "happy":
        for ex in (14, 24):
            _px(s, [(ex, 23), (ex + 1, 22), (ex + 2, 22), (ex + 3, 23)], eye)   # ^ ^ 瞇瞇眼
        _px(s, [(14, 19), (15, 19), (16, 19), (24, 19), (25, 19), (26, 19)], brow)
        d.rect(s, mouth, (17, 27, 7, 4))
        d.rect(s, inner, (18, 29, 5, 2))
        _px(s, [(12, 26), (13, 26), (12, 27), (13, 27), (27, 26), (28, 26), (27, 27), (28, 27)], BLUSH)
    elif expression == "angry":
        _px(s, [(13, 17), (14, 17), (15, 18), (16, 18), (17, 19), (18, 19)], brow)       # 倒八眉
        _px(s, [(27, 17), (26, 17), (25, 18), (24, 18), (23, 19), (22, 19)], brow)
        d.rect(s, eye, (15, 21, 3, 3))
        d.rect(s, eye, (23, 21, 3, 3))
        _px(s, [(16, 30), (17, 29), (18, 28), (19, 28), (20, 28), (21, 28), (22, 28), (23, 29), (24, 30)], mouth)
        _px(s, [(12, 26), (13, 26), (27, 26), (28, 26)], BLUSH)
        # 漫畫的「青筋」符號
        red = (230, 50, 50)
        _px(s, [(33, 3), (34, 3), (33, 4), (35, 5), (36, 5), (35, 6), (36, 4), (37, 4)], red)
        _px(s, [(34, 7), (35, 7), (34, 8), (36, 8), (37, 8), (36, 9)], red)
    else:  # normal
        d.rect(s, eye, (15, 21, 2, 3))
        d.rect(s, eye, (24, 21, 2, 3))
        _px(s, [(14, 19), (15, 19), (16, 19), (17, 19), (24, 19), (25, 19), (26, 19), (27, 19)], brow)
        _px(s, [(18, 29), (19, 29), (20, 29), (21, 29), (22, 29)], mouth)
        _px(s, [(12, 26), (13, 26), (27, 26), (28, 26)], BLUSH)

    _outline(s, INK)
    return s


def get_grandma(expression="normal", scale=3):
    key = ("grandma", expression, scale)
    if key in _cache:
        return _cache[key]
    custom = CHARACTERS_DIR / f"pixel_grandma_{expression}.png"
    if custom.exists():
        img = pygame.image.load(str(custom)).convert_alpha()
        h = BASE_H * scale
        img = pygame.transform.scale(img, (int(img.get_width() * h / img.get_height()), h))
    else:
        img = pygame.transform.scale(_draw_grandma(expression), (BASE_W * scale, BASE_H * scale))
    _cache[key] = img
    return img


_STAR = [
    "....#....",
    "....#....",
    "...###...",
    "#########",
    ".#######.",
    "..#####..",
    "..##.##..",
    ".##...##.",
    ".#.....#.",
]
_HEART = [
    ".##...##.",
    "####.####",
    "#########",
    "#########",
    ".#######.",
    "..#####..",
    "...###...",
    "....#....",
]
_CLOVER = [
    ".##...##.",
    "####.####",
    ".###.###.",
    "...###...",
    ".###.###.",
    "####.####",
    ".##.#.##.",
    "....#....",
    "...##....",
]
_CAMERA = [
    "...###...",
    ".#######.",
    "#########",
    "###...###",
    "###.#.###",
    "###...###",
    "#########",
    "#########",
]
_LOCK = [
    "..#####..",
    ".##...##.",
    ".#.....#.",
    "#########",
    "#########",
    "####.####",
    "####.####",
    "#########",
]


def _grid_icon(rows, color, scale):
    h, w = len(rows), len(rows[0])
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == "#":
                s.set_at((x, y), color)
    _outline(s, COLORS["ink"])      # 描邊會超出原本大小，先放大畫布
    return pygame.transform.scale(s, (w * scale, h * scale))


def get_icon(name, scale=3, color=None):
    key = ("icon", name, scale, color)
    if key in _cache:
        return _cache[key]
    if name == "grandma":
        face = _draw_grandma("normal").subsurface((6, 0, 28, 34))
        img = pygame.transform.scale(face, (28 * scale, 34 * scale))
    elif name == "star":
        img = _grid_icon(_STAR, color or (255, 209, 102), scale)
    elif name == "heart":
        img = _grid_icon(_HEART, color or (232, 93, 93), scale)
    elif name == "clover":
        img = _grid_icon(_CLOVER, color or (135, 195, 255), scale)
    elif name == "camera":
        img = _grid_icon(_CAMERA, color or (235, 235, 240), scale)
    elif name == "lock":
        img = _grid_icon(_LOCK, color or (160, 165, 190), scale)
    else:
        raise KeyError(name)
    _cache[key] = img
    return img