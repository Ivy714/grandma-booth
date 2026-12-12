"""Optional, non-blocking arcade audio; no dependency on game rules."""
import time
import pygame
from config import COUNTDOWN_SECONDS, PROJECT_DIR
from core.models import PHASE_INPUT, PHASE_FAILED, PHASE_LEVEL_PASS, PHASE_SHOWING

BGM_ENABLED = True
SFX_ENABLED = True
BGM_VOLUME = 0.25
SFX_VOLUME = 0.65
CHALLENGE_VOLUME = 0.15
DUCK_FACTOR = 0.35
DUCK_HOLD_SEC = 0.08
LED_SOUND_ENABLED = True
TURN_SOUND_ENABLED = True
SOUNDS = PROJECT_DIR / "assets" / "sounds"
TRACKS = {"WELCOME": "arcade_jump", "LEADERBOARD": "arcade_jump",
          "BRIEFING": "cute_bounce", "CHOOSE_PARTNER": "cute_bounce",
          "BOOTH": "cute_bounce", "CARD": "cute_bounce"}

class AudioManager:
    def __init__(self):
        self.ready = False
        self.owned = False
        self.track = None
        self.requested_track = None
        self.effects = {}
        self.previous = None
        self.failed_sound = False
        self.duck_until = 0.0
        self.last_volume = None
        if not (BGM_ENABLED or SFX_ENABLED):
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
                self.owned = True
            self.ready = True
            for name in ("start", "click", "turn", "red", "yellow", "blue", "green", "correct", "wrong", "level_up", "victory", "unlock", "countdown", "shutter", "complete"):
                try:
                    sound = pygame.mixer.Sound(str(SOUNDS / (name + ".wav")))
                    sound.set_volume(SFX_VOLUME)
                    self.effects[name] = sound
                except (pygame.error, OSError):
                    pass
        except (pygame.error, OSError) as exc:
            print(f"[audio] 音訊停用：{exc}")

    def play(self, name):
        if self.ready and SFX_ENABLED and name in self.effects:
            try:
                sound = self.effects[name]
                channel = sound.play()
                if channel is not None:
                    self.duck_until = max(self.duck_until, time.monotonic() + sound.get_length() + DUCK_HOLD_SEC)
                    self._update_volume()
            except (pygame.error, OSError):
                pass

    def _update_volume(self):
        if not self.ready or not self.track:
            return
        base = CHALLENGE_VOLUME if self.track in ("bgm_watch", "bgm_input") else BGM_VOLUME
        volume = base * DUCK_FACTOR if time.monotonic() < self.duck_until else base
        if volume != self.last_volume:
            try:
                pygame.mixer.music.set_volume(volume)
                self.last_volume = volume
            except (pygame.error, OSError):
                pass

    def music(self, track):
        if not self.ready or track == self.requested_track:
            return
        self.requested_track = track
        try:
            pygame.mixer.music.stop()
            self.track = None
            if track and BGM_ENABLED:
                pygame.mixer.music.load(str(SOUNDS / (track + ".wav")))
                self.track = track
                self.last_volume = None
                self._update_volume()
                pygame.mixer.music.play(-1)
        except (pygame.error, OSError):
            self.track = None

    def enter(self, state, screen):
        self.previous = None
        self.music(TRACKS.get(state))
        if state == "BRIEFING":
            self.play("start")
        elif state == "PLAY":
            self.failed_sound = False
        elif state == "RESULT":
            if screen.result and screen.result.passed:
                self.play("victory")
            elif not self.failed_sound:
                self.play("wrong")
        elif state == "CHOOSE_PARTNER" and len(screen.available) > 1:
            self.play("unlock")
        self.observe(state, screen)

    def observe(self, state, screen):
        if not self.ready:
            return
        if state == "PLAY" and screen.session is not None:
            s = screen.session
            phase, level, progress, flash = s.phase, s.level, s.input_progress[0], s.flash_color
            self.music(None)  # 闖關全程不播放背景音樂，保留提示音
            current = (state, phase, level, progress, flash)
            old = self.previous
            if old and old[0] == state:
                if phase == PHASE_INPUT and old[1] == PHASE_SHOWING and TURN_SOUND_ENABLED:
                    self.play("turn")
                if phase == PHASE_FAILED and old[1] != phase:
                    self.play("wrong")
                    self.failed_sound = True
                elif level != old[2]:
                    self.play("level_up")
                elif phase == PHASE_INPUT and old[1] == phase and progress > old[3]:
                    self.play("correct")
                if LED_SOUND_ENABLED and phase == PHASE_SHOWING and flash and flash != old[4]:
                    self.play(flash)
        elif state == "BOOTH":
            phase = screen.phase
            number = max(1, COUNTDOWN_SECONDS - int(screen.pt)) if phase == "countdown" else None
            current = (state, phase, number, len(screen.photos))
            old = self.previous
            if not screen.error:
                if phase == "countdown" and (not old or old[:3] != current[:3]):
                    self.play("countdown")
                if old and old[0] == state and len(screen.photos) > old[3]:
                    self.play("shutter")
        elif state == "CARD":
            current = (state, bool(screen.thumb is not None and screen.finished and not screen.error))
            if current[1] and current != self.previous:
                self.play("complete")
        elif state == "BRIEFING":
            current = (state, screen.index)
            if self.previous and current != self.previous:
                self.play("click")
        else:
            current = (state,)
        self.previous = current
        self._update_volume()

    def close(self):
        if self.ready:
            try:
                pygame.mixer.music.stop()
                for sound in self.effects.values():
                    sound.stop()
                if self.owned:
                    pygame.mixer.quit()
            except (pygame.error, OSError):
                pass
        self.ready = False
