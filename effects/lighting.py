"""Lighting: dark alpha overlay with radial light holes. Cache gradient sprites per radius."""
import math

import pygame

import settings as S


class LightMap:
    def __init__(self):
        self.lights = []
        self._hole_cache = {}

    def add(self, x, y, radius, intensity=1.0):
        self.lights.append((x, y, radius, intensity))

    def _hole(self, radius, intensity):
        """SRCALPHA surface whose alpha is the amount of darkness to REMOVE."""
        r = max(2, int(radius))
        key = (r, round(intensity, 2))
        if key in self._hole_cache:
            return self._hole_cache[key]
        size = r * 2
        s = pygame.Surface((size, size), pygame.SRCALPHA)
        max_alpha = min(200, int(200 * intensity))
        for y in range(size):
            for x in range(size):
                d = math.hypot(x - r, y - r) / r
                if d < 1.0:
                    a = int(max_alpha * (1.0 - d) ** 1.5)
                    if a > 0:
                        s.set_at((x, y), (0, 0, 0, a))
        self._hole_cache[key] = s
        return s

    def render(self, surf, cam, ambient=175):
        overlay = pygame.Surface((S.INTERNAL_W, S.INTERNAL_H), pygame.SRCALPHA)
        overlay.fill((6, 4, 10, ambient))
        ox, oy = cam.offset
        for (x, y, r, inten) in self.lights:
            hole = self._hole(r, inten)
            hx = int(x - ox - r)
            hy = int(y - oy - r)
            overlay.blit(hole, (hx, hy), special_flags=pygame.BLEND_RGBA_SUB)
        surf.blit(overlay, (0, 0))
        self.lights.clear()

