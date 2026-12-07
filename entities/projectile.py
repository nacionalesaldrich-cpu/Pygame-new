"""Projectiles: player and enemy bullets with pierce, homing, trails, effects."""
import math
import random

import pygame

from entities.entity import Entity
from engine.asset_manager import AssetManager


class Projectile:
    def __init__(self, x, y, angle, speed, damage, crit, friendly=True,
                 kind="bullet", color=(255, 230, 160), pierce=0, effect="none",
                 homing=False, life=1.6, radius=2):
        self.x = x
        self.y = y
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.angle = angle
        self.damage = damage
        self.crit = crit
        self.friendly = friendly
        self.kind = kind
        self.color = color
        self.pierce = pierce
        self.effect = effect
        self.homing = homing
        self.life = life
        self.radius = radius
        self.dead = False
        self.hit_targets = set()
        am = AssetManager.get()
        self.sprite = am.projectile("magic" if kind == "magic" else "bullet", color)

    def update(self, dt, room, ox, oy, enemies=None, player=None):
        self.life -= dt
        if self.life <= 0:
            self.dead = True
            return
        if self.homing and self.friendly and enemies:
            nearest = None
            nd = 130.0
            for e in enemies:
                if e.dead:
                    continue
                d = math.hypot(e.x - self.x, e.y - self.y)
                if d < nd:
                    nd = d
                    nearest = e
            if nearest:
                desired = math.atan2(nearest.y - self.y, nearest.x - self.x)
                diff = (desired - self.angle + math.pi) % (2 * math.pi) - math.pi
                self.angle += max(-4 * dt, min(4 * dt, diff))
                sp = math.hypot(self.vx, self.vy)
                self.vx = math.cos(self.angle) * sp
                self.vy = math.sin(self.angle) * sp
        self.x += self.vx * dt
        self.y += self.vy * dt
        # wall collision
        if room.is_solid(self.x, self.y, ox, oy):
            self.dead = True
            if room.break_rubble(self.x, self.y, ox, oy):
                pass  # destroyed a breakable
        # out of room bounds (with margin for doorways)
        if not (-24 < self.x - ox < room.w + 24 and -24 < self.y - oy < room.h + 24):
            self.dead = True

    def draw(self, surf, cam):
        if self.dead:
            return
        sx, sy = cam.world_to_screen(self.x, self.y)
        if -8 <= sx <= surf.get_width() + 8 and -8 <= sy <= surf.get_height() + 8:
            img = self.sprite
            if self.kind == "bullet":
                img = pygame.transform.rotate(self.sprite, -math.degrees(self.angle))
            surf.blit(img, (sx - img.get_width() // 2, sy - img.get_height() // 2))
            # glow for crits
            if self.crit:
                surf.fill((255, 200, 80), (sx - 1, sy - 1, 2, 2))
