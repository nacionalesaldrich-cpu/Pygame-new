"""Companion entities: engineer's deployable turret."""
import math

import pygame

import settings as S


class Turret:
    def __init__(self, x, y, scene):
        self.x = x
        self.y = y
        self.scene = scene
        self.cooldown = 0.0
        self.life = 8.0
        self.angle = 0.0

    def update(self, dt):
        self.cooldown -= dt
        # find nearest enemy
        best = None
        bd = 160.0
        for e in self.scene.enemies:
            if e.dead:
                continue
            d = math.hypot(e.x - self.x, e.y - self.y)
            if d < bd:
                bd = d
                best = e
        if best:
            self.angle = math.atan2(best.y - self.y, best.x - self.x)
            if self.cooldown <= 0:
                self.cooldown = 0.4
                self.scene.spawn_projectile(self.x, self.y, self.angle, 300, 10, False,
                                            friendly=True, color=(140, 230, 200))
                self.scene.particles.emit(self.x, self.y, 2, (140, 230, 200), 40, 0.15)

    def draw(self, surf, cam):
        sx, sy = cam.world_to_screen(self.x, self.y)
        pygame.draw.rect(surf, (90, 100, 105), (sx - 5, sy - 2, 10, 7))
        pygame.draw.rect(surf, (120, 200, 180), (sx - 5, sy - 4, 10, 3))
        # barrel
        bx = int(math.cos(self.angle) * 8)
        by = int(math.sin(self.angle) * 8)
        pygame.draw.line(surf, (70, 75, 80), (sx, sy - 1), (sx + bx, sy - 1 + by), 2)
