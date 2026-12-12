"""
八個畫面。每個畫面都遵守同一組規則（見 Screen），main.py 的狀態機不需要知道細節。

    handle_event(event) / on_start_key() / on_color(color) / update(dt)
        回傳 None（留在這個畫面）、"STATE"、或 ("STATE", {傳給下一個畫面的資料})
"""
import threading
from datetime import datetime

import pygame
from PIL import Image

from booth.composer import load_frame_spec, make_card
from booth.usb_export import export_card
from config import (
    CAPTURES_DIR, COLORS, COUNTDOWN_SECONDS, PARTNER_ORDER, PARTNERS, SCREEN_HEIGHT, SCREEN_WIDTH,
)
from core.models import (
    PHASE_FAILED, PHASE_FINISHED, PHASE_INPUT, PHASE_LEVEL_PASS, PHASE_SHOWING,
)
from ui import sprites
from ui.components import (
    ColorPads, PixelButton, draw_bubble, draw_grid_floor, draw_level_dots, draw_stars,
    draw_text, font, wrap_text,
)

W, H = SCREEN_WIDTH, SCREEN_HEIGHT
INK = COLORS["ink"]
CX = W // 2


class Screen:
    idle_timeout = False        # True：閒置太久會自動回首頁
    start_led = False           # True：這個畫面按「開始鍵」有作用，實體白色開始燈就亮

    def __init__(self, app):
        self.app = app
        self.t = 0.0            # 進入這個畫面後經過的秒數
        self.buttons = {}       # 名稱 -> PixelButton（測試與截圖會用到）

    def enter(self, **ctx):
        self.t = 0.0

    def exit(self):
        pass

    def handle_event(self, event):
        return None

    def on_start_key(self):
        return None

    def on_color(self, color):
        return None

    def update(self, dt):
        self.t += dt
        return None

    def led_color(self):
        """目前要讓哪一顆實體 LED 亮（顏色名稱或 None）。"""
        return None

    def draw(self, surface):
        raise NotImplementedError

    # ---- 共用繪圖小工具
    @staticmethod
    def title(surface, text, y=28, size=33, color=None):
        draw_text(surface, text, font("pixel", size), color or COLORS["secondary"],
                  center=(CX, y), outline=INK, shadow=COLORS["primary"])


# ============================================================== 1. 首頁
class WelcomeScreen(Screen):
    start_led = True

    def __init__(self, app):
        super().__init__(app)
        self.buttons = {
            "start": PixelButton(250, 150, 210, 56, "開始遊戲"),
            "board": PixelButton(250, 218, 210, 40, "排行榜", color=COLORS["panel_light"],
                                 text_color=COLORS["text"]),
        }

    def handle_event(self, event):
        if self.buttons["start"].handle_event(event):
            return "BRIEFING"
        if self.buttons["board"].handle_event(event):
            return "LEADERBOARD"
        return None

    def on_start_key(self):
        return "BRIEFING"

    def draw(self, s):
        s.fill(COLORS["background"])
        draw_stars(s, self.t)
        draw_grid_floor(s, self.t)
        self.title(s, "阿嬤！我有咧聽啦！", y=46)
        draw_text(s, "GRANDMA MEMORY CHALLENGE", font("pixel", 11), COLORS["success"], center=(CX, 84))
        bob = 3 if int(self.t * 3) % 2 else 0                      # 像素角色上下抖動
        s.blit(sprites.get_grandma("normal", 3), (50, 118 + bob))
        for b in self.buttons.values():
            b.draw(s)
        if int(self.t * 2) % 2 == 0:                               # 閃爍的 PRESS START
            draw_text(s, "PRESS START", font("pixel", 22), COLORS["white"], center=(355, 288),
                      outline=INK)


# ============================================================== 2. 阿嬤交代任務
class BriefingScreen(Screen):
    start_led = True
    CPS = 18

    def __init__(self, app):
        super().__init__(app)
        self.buttons = {
            "go": PixelButton(235, 252, 225, 52, "下一句", color=COLORS["success"], font_size=19),
            "skip": PixelButton(12, 272, 138, 36, "跳過劇情", color=COLORS["panel_light"], font_size=17, text_color=COLORS["text"]),
        }
        self.bubble = pygame.Rect(160, 40, 300, 142)
        self.text = ""

    def enter(self, **ctx):
        super().enter()
        from game.memory_game import load_dialogue
        self.lines = list(load_dialogue().get("prologue", []))
        self.lines.append(self.app.services.intro_line())
        self.index = 0
        for button in self.buttons.values():
            button.pressed = False
        self._page()

    def _page(self):
        self.t = 0.0
        self.text = self.lines[self.index]
        last = self.index == len(self.lines) - 1
        self.buttons["go"].text = "出發！" if last else ("阿嬤！我有咧聽啦！" if self.index == len(self.lines) - 2 else "下一句")
        self.buttons["skip"].enabled = not last

    def _shown(self):
        return min(len(self.text), int(self.t * self.CPS))

    def _complete(self):
        self.t = len(self.text) / self.CPS + 0.01

    def _advance(self):
        if self._shown() < len(self.text):
            self._complete()
            return None
        if self.index == len(self.lines) - 1:
            return "PLAY"
        self.index += 1
        self._page()
        return None

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and self.bubble.collidepoint(event.pos):
            self._complete()
        if self.buttons["skip"].handle_event(event):
            self.index = len(self.lines) - 1
            self._page()
            return None
        if self.buttons["go"].handle_event(event):
            return self._advance()
        return None

    def on_start_key(self):
        return self._advance()

    def draw(self, s):
        s.fill(COLORS["background"])
        draw_stars(s, self.t, count=16)
        expressions = ("angry", "normal", "angry", "normal", "normal", "happy")
        s.blit(sprites.get_grandma(expressions[min(self.index, 5)], 3), (22, 128))
        draw_text(s, f"{self.index + 1} / {len(self.lines)}", font("pixel", 16), COLORS["text"], center=(310, 20))
        draw_bubble(s, self.bubble, self.text, tail="left", shown_chars=self._shown(), font_size=22)
        hint = "記住燈的順序，再按對應的顏色！答錯即結束。"
        if self.index >= len(self.lines) - 2:
            for i, line in enumerate(wrap_text(hint, font("pixel", 18), 300)):
                draw_text(s, line, font("pixel", 18), COLORS["secondary"], topleft=(160, 201 + i * 22))
        self.buttons["go"].draw(s)
        if self.buttons["skip"].enabled:
            self.buttons["skip"].draw(s)


# ============================================================== 3. 遊戲中
class PlayScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.pads = ColorPads(CX, 104, size=64, gap=12)
        self.session = None
        self._tap = (None, 0.0)         # (顏色, 剩餘秒數)：點下色塊後短暫亮起
        self._last_level = 1

    def enter(self, **ctx):
        super().enter()
        self.session = self.app.services.new_game()
        self.app.ctx["session"] = self.session
        self.session.start()
        self._last_level = self.session.level
        self._tap = (None, 0.0)
        self._finished_sent = False
        self.app.services.publish("game/start", {"time": datetime.now().isoformat(timespec="seconds")})

    def _press(self, color):
        self._tap = (color, 0.15)
        self.session.press(color)

    def handle_event(self, event):
        if not self.app.sim:
            return None
        color = self.pads.handle_event(event, enabled=self.session.phase == PHASE_INPUT)
        if color:
            self._press(color)
        return None

    def on_color(self, color):
        if self.session.phase == PHASE_INPUT:
            self._press(color)
        return None

    def led_color(self):
        """LED 與畫面色塊亮同一種顏色：播放時是題目，按下時是玩家按的那一顆。"""
        if self.session is None:
            return None
        if self.session.phase == PHASE_SHOWING:
            return self.session.flash_color
        return self._tap[0] if self._tap[1] > 0 else None

    def update(self, dt):
        super().update(dt)
        s = self.session
        s.update(dt)
        self._tap = (self._tap[0], max(0.0, self._tap[1] - dt))
        if s.level != self._last_level:
            self.app.services.publish("game/level", {"level": self._last_level, "passed": True})
            self._last_level = s.level
        if s.phase == PHASE_FINISHED and not self._finished_sent:
            self._finished_sent = True
            result = s.result
            self.app.services.publish("game/level", {"level": self._last_level, "passed": bool(result.passed)})
            self.app.services.publish("game/result", result.to_dict())
            return ("RESULT", {"result": result})
        return None

    def draw(self, s):
        sess = self.session
        s.fill(COLORS["background"])
        draw_text(s, f"第 {sess.level} 關", font("pixel", 22), COLORS["text"], topleft=(12, 8), outline=INK)
        draw_level_dots(s, sess.level, sess.total_levels, (W - 12 - sess.total_levels * 18, 12),
                        blink=sess.phase == PHASE_INPUT and int(self.t * 3) % 2 == 0)

        status = {
            PHASE_SHOWING: ("看清楚！", COLORS["secondary"]),
            PHASE_INPUT: (f"換你了！ {sess.input_progress[0]} / {sess.input_progress[1]}", COLORS["success"]),
            PHASE_LEVEL_PASS: ("答對了！", COLORS["success"]),
            PHASE_FAILED: ("答錯了…", COLORS["danger"]),
        }.get(sess.phase, ("準備…", COLORS["text"]))
        draw_text(s, status[0], font("pixel", 33), status[1], center=(CX, 70), outline=INK)

        self.pads.draw(s, lit=self.led_color())

        done, need = sess.input_progress                           # 輸入進度的小方塊
        if need and sess.phase in (PHASE_INPUT, PHASE_LEVEL_PASS, PHASE_FAILED):
            x0 = CX - need * 14 // 2
            for i in range(need):
                c = COLORS["success"] if i < done else COLORS["panel_light"]
                pygame.draw.rect(s, INK, (x0 + i * 14 - 1, 186, 12, 12))
                pygame.draw.rect(s, c, (x0 + i * 14, 187, 10, 10))

        expression = {PHASE_FAILED: "angry", PHASE_LEVEL_PASS: "happy"}.get(sess.phase, "normal")
        s.blit(sprites.get_grandma(expression, 2), (10, 214))
        if sess.message:
            draw_bubble(s, (104, 218, 364, 66), sess.message, tail="left",
                        burst=sess.phase == PHASE_FAILED, font_size=22)


# ============================================================== 4. 結果
class ResultScreen(Screen):
    idle_timeout = True
    start_led = True

    def __init__(self, app):
        super().__init__(app)
        self.buttons = {"next": PixelButton(170, 262, 290, 46, "選擇合照對象", color=COLORS["secondary"])}
        self.result = None
        self.line = ""

    def enter(self, result=None, **ctx):
        super().enter()
        self.result = result
        session = self.app.ctx.get("session")
        self.line = (session.message if session else "") or ("太強了！" if result and result.passed else "再接再厲！")
        self.buttons["next"].pressed = False

    def handle_event(self, event):
        if self.buttons["next"].handle_event(event):
            return ("CHOOSE_PARTNER", {"result": self.result})
        return None

    def on_start_key(self):
        return ("CHOOSE_PARTNER", {"result": self.result})

    def draw(self, s):
        r = self.result
        passed = bool(r and r.passed)
        s.fill(COLORS["background"])
        draw_stars(s, self.t, count=20)
        shake = (int(self.t * 30) % 3 - 1) * 2 if (not passed and self.t < 0.7) else 0   # 失敗時畫面抖一下
        big = "通關！" if passed else "GAME OVER"
        draw_text(s, big, font("pixel", 44), COLORS["secondary"] if passed else COLORS["danger"],
                  center=(CX + shake, 48), outline=INK, shadow=COLORS["primary"])
        if r:
            sub = "十關全部通過！" if passed else f"止步於第 {r.fail_level} 關"
            draw_text(s, sub, font("pixel", 22), COLORS["text"], center=(CX, 92), outline=INK)
            draw_text(s, f"用時 {r.duration_sec:.0f} 秒", font("pixel", 22), COLORS["success"],
                      center=(CX, 120), outline=INK)
        s.blit(sprites.get_grandma("happy" if passed else "angry", 3), (24, 150))
        draw_bubble(s, (166, 146, 300, 98), self.line, tail="left", burst=not passed)
        self.buttons["next"].draw(s)


# ============================================================== 5. 選擇合照對象
class ChoosePartnerScreen(Screen):
    idle_timeout = True

    def __init__(self, app):
        super().__init__(app)
        self.result = None
        self.available = []
        self.partner_buttons = {}       # partner_id -> PixelButton

    def enter(self, result=None, **ctx):
        super().enter()
        self.result = result
        self.available = self.app.services.get_partners(result) if result else ["grandma"]
        n = len(PARTNER_ORDER)
        gap = 8
        row_h = min(54, (236 - gap * (n - 1)) // n)
        self.partner_buttons = {}
        self.buttons = {}
        for i, pid in enumerate(PARTNER_ORDER):
            unlocked = pid in self.available
            name = PARTNERS[pid]["name"]
            btn = PixelButton(
                90, 68 + i * (row_h + gap), 330, row_h,
                name if unlocked else f"{name}（未解鎖）",
                color=COLORS["primary"] if unlocked else COLORS["disabled"],
            )
            btn.enabled = unlocked
            self.partner_buttons[pid] = btn
            self.buttons[pid] = btn

    def handle_event(self, event):
        for pid, btn in self.partner_buttons.items():
            if btn.handle_event(event):
                return ("BOOTH", {"partner_id": pid, "result": self.result})
        return None

    def draw(self, s):
        s.fill(COLORS["background"])
        draw_stars(s, self.t, count=14)
        self.title(s, "跟誰合照？", y=30)
        for pid, btn in self.partner_buttons.items():
            btn.draw(s)
            if pid not in self.available:
                icon = sprites.get_icon("lock", 3)
            else:
                name = PARTNERS[pid]["icon"]
                icon = sprites.get_icon(name, 1 if name == "grandma" else 3)
            s.blit(icon, icon.get_rect(midleft=(btn.rect.x + 14, btn.rect.centery)))
        draw_text(s, "闖越多關，解鎖越多人！", font("pixel", 11), COLORS["success"], center=(CX, 308))


# ============================================================== 6. 拍貼
def _crop_to_aspect(surf, aspect):
    w, h = surf.get_size()
    if w / h > aspect:
        nw = int(h * aspect)
        return surf.subsurface(((w - nw) // 2, 0, nw, h))
    nh = int(w / aspect)
    return surf.subsurface((0, (h - nh) // 2, w, nh))


def _build_window_overlays(spec, target_size):
    """預先裁切每一格視窗對應的透明相框圖層，供拍照預覽即時疊加對位。"""
    if not getattr(spec, "png_path", None):
        return []
    try:
        frame_img = Image.open(spec.png_path).convert("RGBA")
    except Exception:
        return []
    overlays = []
    has_display = pygame.display.get_surface() is not None
    for wx, wy, ww, wh in spec.windows:
        crop = frame_img.crop((wx, wy, wx + ww, wy + wh)).resize(
            target_size, Image.Resampling.LANCZOS
        )
        surf = pygame.image.frombuffer(crop.tobytes(), crop.size, "RGBA")
        overlays.append(surf.convert_alpha() if has_display else surf)
    return overlays


class BoothScreen(Screen):
    READY, FLASH, REVIEW = 1.5, 0.18, 0.9

    def __init__(self, app):
        super().__init__(app)
        self.buttons = {"back": PixelButton(150, 250, 180, 44, "回首頁")}
        self.area = pygame.Rect(16, 40, 448, 232)
        self.overlays = []

    def enter(self, partner_id="grandma", result=None, **ctx):
        super().enter()
        self.partner_id, self.result = partner_id, result
        self.frame_id = PARTNERS[partner_id]["frame"]
        spec = load_frame_spec(self.frame_id)
        self.total = len(spec.windows)
        self.aspect = spec.windows[0][2] / spec.windows[0][3]
        self.photos, self.frame, self.review_img, self.error = [], None, None, None
        self.session_dir = CAPTURES_DIR / f"session_{datetime.now():%Y%m%d_%H%M%S}"
        # 預覽矩形：照相框視窗的比例縮放，置中，這樣預覽看到的 = 卡片上看到的
        aw, ah = self.area.size
        pw, ph = (aw, int(aw / self.aspect)) if aw / self.aspect <= ah else (int(ah * self.aspect), ah)
        self.preview = pygame.Rect(0, 0, pw, ph)
        self.preview.center = self.area.center
        self.overlays = _build_window_overlays(spec, self.preview.size)
        try:
            self.app.services.camera.start()
        except Exception as exc:
            self.error = f"相機啟動失敗：{exc}"
        self._goto("ready")

    def exit(self):
        try:
            self.app.services.camera.stop()
        except Exception:
            pass

    def _goto(self, phase):
        self.phase, self.pt = phase, 0.0

    def _capture(self):
        path = self.session_dir / f"shot_{len(self.photos) + 1}.jpg"
        try:
            self.app.services.camera.capture(path)
        except Exception as exc:
            self.error = f"拍照失敗：{exc}"
            return
        self.photos.append(path)
        img = Image.open(path).convert("RGB")
        self.review_img = pygame.image.frombuffer(img.tobytes(), img.size, "RGB")

    def handle_event(self, event):
        if self.error and self.buttons["back"].handle_event(event):
            return "WELCOME"
        return None

    def update(self, dt):
        super().update(dt)
        if self.error:
            return None
        self.pt += dt
        if self.phase in ("ready", "countdown"):
            try:
                self.frame = self.app.services.camera.get_frame()
            except Exception as exc:
                self.error = f"讀取相機畫面失敗：{exc}"
                return None
        if self.phase == "ready" and self.pt >= self.READY:
            self._goto("countdown")
        elif self.phase == "countdown" and self.pt >= COUNTDOWN_SECONDS:
            self._goto("flash")
            self._capture()
        elif self.phase == "flash" and self.pt >= self.FLASH:
            self._goto("review")
        elif self.phase == "review" and self.pt >= self.REVIEW:
            if len(self.photos) >= self.total:
                return ("CARD", {"photos": list(self.photos), "partner_id": self.partner_id,
                                 "result": self.result})
            self._goto("ready")
        return None

    def _blit_fit(self, s, surf, mirror):
        img = pygame.transform.scale(_crop_to_aspect(surf, self.aspect), self.preview.size)
        if mirror:
            img = pygame.transform.flip(img, True, False)
        s.blit(img, self.preview)

    def draw(self, s):
        s.fill(COLORS["background"])
        if self.error:
            draw_text(s, "糟糕！", font("pixel", 33), COLORS["danger"], center=(CX, 60), outline=INK)
            for i, line in enumerate(wrap_text(self.error, font("pixel", 22), 400)):
                draw_text(s, line, font("pixel", 22), COLORS["text"], center=(CX, 120 + i * 28))
            self.buttons["back"].draw(s)
            return
        n = len(self.photos)
        for i in range(self.total):                                    # 左上角：拍了幾張
            c = COLORS["success"] if i < n else COLORS["panel_light"]
            pygame.draw.rect(s, INK, (14 + i * 22, 12, 18, 18))
            pygame.draw.rect(s, c, (16 + i * 22, 14, 14, 14))
        shot = min(n + 1, self.total)
        draw_text(s, f"第 {shot} / {self.total} 張", font("pixel", 22), COLORS["text"], midright=(W - 14, 22),
                  outline=INK)
        pygame.draw.rect(s, INK, self.preview.inflate(8, 8))
        if self.phase in ("flash", "review") and n > 0:
            overlay_idx = min(n - 1, len(self.overlays) - 1)
        else:
            overlay_idx = min(n, len(self.overlays) - 1)
        overlay = self.overlays[overlay_idx] if overlay_idx >= 0 else None
        if self.phase == "review" and self.review_img is not None:
            self._blit_fit(s, self.review_img, mirror=False)
            if overlay is not None:
                s.blit(overlay, self.preview)
            draw_text(s, "OK!", font("pixel", 44), COLORS["secondary"], center=self.preview.center,
                      outline=INK, shadow=COLORS["primary"])
        elif self.frame is not None:
            self._blit_fit(s, self.frame, mirror=True)               # 預覽左右翻轉，像照鏡子
            if overlay is not None:
                s.blit(overlay, self.preview)
        for cx, cy in (self.preview.topleft, self.preview.topright, self.preview.bottomleft, self.preview.bottomright):
            pygame.draw.rect(s, COLORS["secondary"], (cx - 6, cy - 6, 12, 12), 3)   # 取景框四角
        if self.phase == "countdown":
            num = max(1, COUNTDOWN_SECONDS - int(self.pt))
            draw_text(s, str(num), font("pixel", 99), COLORS["secondary"], center=self.preview.center,
                      outline=INK, shadow=COLORS["primary"])
        hint = {"ready": f"和「{PARTNERS[self.partner_id]['name']}」擺好姿勢！", "countdown": "笑一個～",
                "flash": "", "review": ""}.get(self.phase, "")
        if hint:
            draw_text(s, hint, font("pixel", 22), COLORS["text"], center=(CX, 296), outline=INK)
        if self.phase == "flash":                                      # 閃光
            flash = pygame.Surface((W, H))
            flash.fill((255, 255, 255))
            flash.set_alpha(int(255 * max(0.0, 1 - self.pt / self.FLASH)))
            s.blit(flash, (0, 0))


# ============================================================== 7. 紀念卡
class CardScreen(Screen):
    idle_timeout = True
    start_led = True

    def __init__(self, app):
        super().__init__(app)
        self.buttons = {
            "usb": PixelButton(170, 170, 294, 44, "再試一次 USB", color=COLORS["secondary"]),
            "done": PixelButton(170, 226, 294, 52, "完成", color=COLORS["success"]),
        }

    def enter(self, photos=(), partner_id="grandma", result=None, **ctx):
        super().enter()
        self.card_path = self.export = self.thumb = self.error = None
        self.finished = False
        self.worker = threading.Thread(target=self._work, args=(list(photos), partner_id, result), daemon=True)
        self.worker.start()

    def _work(self, photos, partner_id, result):
        """在背景執行緒合成與複製，畫面才不會卡住。這裡只改這個物件的屬性，不碰 pygame。"""
        try:
            partner = PARTNERS[partner_id]
            self.card_path = make_card(
                photos,
                frame_id=partner["frame"],
                result=result,
                partner_name=partner["name"],
            )
                      
            self.export = export_card(self.card_path, sim=self.app.sim)
            svc = self.app.services
            svc.save_play(result, partner_id, self.card_path.name)
            svc.publish("photo/saved", {"file": self.card_path.name, "partner": partner_id})
        except Exception as exc:
            self.error = f"紀念卡製作失敗：{exc}"
        self.finished = True

    def update(self, dt):
        super().update(dt)
        if self.finished and self.thumb is None and self.card_path and not self.error:
            img = Image.open(self.card_path).convert("RGB")
            h = 290
            img = img.resize((max(1, int(img.width * h / img.height)), h), Image.Resampling.LANCZOS)
            self.thumb = pygame.image.frombuffer(img.tobytes(), img.size, "RGB")
        return None

    def handle_event(self, event):
        if not self.finished:
            return None
        if self.error:
            return "WELCOME" if self.buttons["done"].handle_event(event) else None
        if self.export and not self.export.ok and self.buttons["usb"].handle_event(event):
            self.export = export_card(self.card_path, sim=self.app.sim)       # 很快，直接同步重試
            return None
        if self.buttons["done"].handle_event(event):
            return "WELCOME"
        return None

    def on_start_key(self):
        return "WELCOME" if self.finished else None

    def draw(self, s):
        s.fill(COLORS["background"])
        if not self.finished:
            self.title(s, "製作紀念卡中…", y=110)
            bar = pygame.Rect(90, 170, 300, 24)                       # 不確定進度的跑馬燈
            pygame.draw.rect(s, INK, bar.inflate(6, 6))
            pygame.draw.rect(s, COLORS["panel"], bar)
            x = int(self.t * 200) % (bar.w + 60) - 60
            seg = pygame.Rect(bar.x + max(0, x), bar.y, min(60, bar.w - max(0, x), 60 + min(0, x)), bar.h)
            if seg.w > 0:
                pygame.draw.rect(s, COLORS["secondary"], seg)
            return
        if self.error:
            draw_text(s, "糟糕！", font("pixel", 33), COLORS["danger"], center=(CX, 60), outline=INK)
            for i, line in enumerate(wrap_text(self.error, font("pixel", 22), 400)):
                draw_text(s, line, font("pixel", 22), COLORS["text"], center=(CX, 120 + i * 28))
            self.buttons["done"].text = "回首頁"
            self.buttons["done"].draw(s)
            return
        if self.thumb:
            r = self.thumb.get_rect(topleft=(24, 14))
            pygame.draw.rect(s, INK, r.inflate(8, 8))
            s.blit(self.thumb, r)
        self.title(s, "紀念卡完成！", y=34, size=33)
        ok = self.export.ok
        draw_text(s, "● " + ("已存好" if ok else "沒存到"), font("pixel", 22),
                  COLORS["success"] if ok else COLORS["danger"], topleft=(170, 70), outline=INK)
        for i, line in enumerate(wrap_text(self.export.message, font("pixel", 22), 290)):
            draw_text(s, line, font("pixel", 22), COLORS["text"], topleft=(170, 100 + i * 26))
        draw_text(s, self.card_path.name, font("pixel", 11), COLORS["panel_light"], topleft=(170, 150))
        if not ok:
            self.buttons["usb"].draw(s)
        self.buttons["done"].text = "完成"
        self.buttons["done"].draw(s)


# ============================================================== 8. 排行榜
class LeaderboardScreen(Screen):
    idle_timeout = True
    start_led = True

    def __init__(self, app):
        super().__init__(app)
        self.buttons = {"back": PixelButton(150, 262, 180, 44, "返回")}
        self.rows = []

    def enter(self, **ctx):
        super().enter()
        self.rows = self.app.services.get_top_scores(5)

    def handle_event(self, event):
        return "WELCOME" if self.buttons["back"].handle_event(event) else None

    def on_start_key(self):
        return "WELCOME"

    def draw(self, s):
        s.fill(COLORS["background"])
        self.title(s, "排行榜", y=30)
        panel = pygame.Rect(40, 58, 400, 190)
        pygame.draw.rect(s, INK, panel.inflate(6, 6))
        pygame.draw.rect(s, COLORS["panel"], panel)
        if not self.rows:
            draw_text(s, "還沒有人挑戰過", font("pixel", 22), COLORS["text"], center=panel.center)
        for i, row in enumerate(self.rows[:5]):
            y = panel.y + 12 + i * 34
            color = [COLORS["secondary"], COLORS["text"], COLORS["primary"]][i] if i < 3 else COLORS["success"]
            level = "通關" if row.get("passed") else f"第{row.get('max_level', 0)}關"
            draw_text(s, f"{i + 1}", font("pixel", 22), color, topleft=(panel.x + 14, y))
            draw_text(s, str(row.get("nickname", "?")), font("pixel", 22), color, topleft=(panel.x + 56, y))
            draw_text(s, level, font("pixel", 22), color, topleft=(panel.x + 218, y))
            draw_text(s, f"{row.get('duration_sec', 0):.0f}s", font("pixel", 22), color, midright=(panel.right - 14, y + 11))
        self.buttons["back"].draw(s)