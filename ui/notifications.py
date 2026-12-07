"""Notification system: queued on-screen messages and achievement popups."""
import pygame

import settings as S
from engine.asset_manager import AssetManager


class Notifications:
    def __init__(self):
        self.queue = []  # (text, color, life, y_offset)

    def add(self, text, color=S.COL_WHITE, duration=2.5):
        self.queue.append({"text": text, "color": color,
                           "life": duration, "max": duration})

    def update(self, dt):
        for n in self.queue[:]:
            n["life"] -= dt
            if n["life"] <= 0:
                self.queue.remove(n)

    def draw(self, surf, x=None):
        am = AssetManager.get()
        y = 44
        for n in self.queue:
            alpha = int(255 * min(1.0, n["life"] / 0.5))
            font = am.font(10, bold=True)
            img = font.render(n["text"], False, n["color"])
            bg = pygame.Surface((img.get_width() + 10, 14), pygame.SRCALPHA)
            bg.fill((10, 10, 16, min(200, alpha)))
            img.set_alpha(alpha)
            surf.blit(bg, (S.INTERNAL_W // 2 - bg.get_width() // 2, y))
            surf.blit(img, (S.INTERNAL_W // 2 - img.get_width() // 2, y + 1))
            y += 16
