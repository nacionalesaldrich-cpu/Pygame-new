"""Audio manager: procedural sound synthesis, tolerant of missing audio hardware."""
import math
import random
import struct
import io
import os

import pygame

import settings as S


class AudioManager:
    _instance = None

    def __init__(self):
        self.enabled = True
        self.sfx_volume = 0.5
        self.music_volume = 0.4
        self.sounds = {}
        self.current_music = None
        self.music_loop = None
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
        except pygame.error:
            self.enabled = False
        self._build_sounds()

    @classmethod
    def get(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _tone(self, freqs, dur, vol=0.6, kind="sine", decay=True):
        """Render one or more frequencies into a Sound; freqs may contain (freq, delay)."""
        rate = 22050
        n = int(rate * dur)
        frames = bytearray()
        import array
        buf = array.array("h")
        for i in range(n):
            t = i / rate
            s = 0.0
            for spec in freqs:
                f, delay = (spec, 0.0) if isinstance(spec, (int, float)) else spec
                if t >= delay:
                    if kind == "square":
                        s += (1.0 if math.sin(2 * math.pi * f * t) > 0 else -1.0) * 0.4
                    elif kind == "noise":
                        s += random.uniform(-1, 1)
                    else:
                        s += math.sin(2 * math.pi * f * t)
            env = max(0.0, 1.0 - t / dur) if decay else 1.0
            v = int(max(-1, min(1, s * env * vol)) * 32767)
            buf.append(v)
            buf.append(v)
        snd = pygame.mixer.Sound(buffer=buf.tobytes())
        return snd

    def _build_sounds(self):
        if not self.enabled:
            return
        try:
            defs = {
                "shoot": ([(620, 0), (880, 0.02)], 0.08, 0.35, "square"),
                "shoot_heavy": ([(220, 0), (140, 0.01)], 0.15, 0.5, "square"),
                "melee": ([(300, 0), (150, 0.03)], 0.12, 0.4, "noise"),
                "hit": ([(180, 0)], 0.07, 0.4, "noise"),
                "hurt": ([(160, 0), (90, 0.05)], 0.18, 0.55, "square"),
                "enemy_die": ([(200, 0), (120, 0.05), (70, 0.1)], 0.22, 0.45, "square"),
                "coin": ([(900, 0), (1350, 0.05)], 0.12, 0.4, "sine"),
                "reload": ([(400, 0), (500, 0.08)], 0.18, 0.3, "square"),
                "empty": ([(200, 0)], 0.06, 0.25, "square"),
                "pickup": ([(520, 0), (700, 0.04), (900, 0.08)], 0.15, 0.4, "sine"),
                "ui_click": ([(700, 0)], 0.05, 0.3, "sine"),
                "ui_hover": ([(500, 0)], 0.03, 0.2, "sine"),
                "levelup": ([(440, 0), (550, 0.08), (660, 0.16)], 0.3, 0.5, "sine"),
                "boss_roar": ([(90, 0), (60, 0.2), (45, 0.4)], 0.8, 0.6, "noise"),
                "explosion": ([(100, 0), (55, 0.05), (35, 0.12)], 0.4, 0.6, "noise"),
                "door": ([(240, 0), (180, 0.06)], 0.15, 0.35, "square"),
                "dodge": ([(800, 0), (400, 0.05)], 0.12, 0.3, "sine"),
                "skill": ([(500, 0), (640, 0.05), (780, 0.1)], 0.25, 0.45, "sine"),
                "victory": ([(520, 0), (660, 0.15), (780, 0.3), (1040, 0.45)], 0.8, 0.5, "sine"),
                "defeat": ([(400, 0), (330, 0.2), (260, 0.4), (180, 0.6)], 1.0, 0.5, "sine"),
                "purchase": ([(700, 0), (900, 0.07)], 0.14, 0.4, "sine"),
                "error": ([(150, 0), (120, 0.06)], 0.15, 0.35, "square"),
            }
            for name, (freqs, dur, vol, kind) in defs.items():
                self.sounds[name] = self._tone(freqs, dur, vol, kind)
        except Exception:
            self.enabled = False

    def play(self, name, volume=None):
        if not self.enabled or name not in self.sounds:
            return
        v = self.sfx_volume if volume is None else volume
        try:
            self.sounds[name].set_volume(v)
            self.sounds[name].play()
        except Exception:
            pass

    def set_music(self, track_name, loop_data=None):
        """Music is generated as a long ambient loop; regenerating per track name."""
        if not self.enabled:
            return
        if self.current_music == track_name and self.music_loop:
            return
        self.stop_music()
        try:
            base = {"menu": 110, "dungeon": 82, "boss": 65, "victory": 131, "defeat": 98}.get(track_name, 100)
            rate = 22050
            dur = 4.0
            n = int(rate * dur)
            import array
            buf = array.array("h")
            chord = [1.0, 1.25, 1.5]
            for i in range(n):
                t = i / rate
                s = 0.0
                for c in chord:
                    s += math.sin(2 * math.pi * base * c * t) * 0.2
                # simple melody blips
                beat = t % 1.0
                if beat < 0.4:
                    s += math.sin(2 * math.pi * base * 2 * t) * 0.15
                env = 0.6 + 0.4 * math.sin(2 * math.pi * t / dur)
                v = int(max(-1, min(1, s * env)) * 32767)
                buf.append(v)
                buf.append(v)
            snd = pygame.mixer.Sound(buffer=buf.tobytes())
            self.music_loop = snd.play(loops=-1, fade_ms=600)
            self.current_music = track_name
        except Exception:
            self.enabled = self.enabled

    def stop_music(self):
        if self.music_loop:
            try:
                self.music_loop.fadeout(400)
            except Exception:
                pass
        self.music_loop = None
        self.current_music = None

    def set_volumes(self, sfx, music):
        self.sfx_volume = sfx
        self.music_volume = music
        if self.music_loop:
            try:
                self.music_loop.set_volume(music)
            except Exception:
                pass
