"""Particle system with pooling and floating damage numbers."""
import random
import math

import pygame

import settings as S


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size", "grav")

    def __init__(self, x, y, vx, vy, life, color, size=2, grav=0):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.life = self.max_life = life
        self.color = color
        self.size = size
        self.grav = grav

    def update(self, dt):
        self.life -= dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += self.grav * dt
        self.vx *= (1 - 2 * dt)
        self.vy *= (1 - 2 * dt)
        return self.life > 0

    def draw(self, surf, ox, oy):
        t = self.life / self.max_life
        r = max(1, int(self.size * t))
        surf.fill(self.color, (int(self.x - ox - r / 2), int(self.y - oy - r / 2), r, r))


class DamageNumber:
    def __init__(self, x, y, text, color, crit=False):
        self.x = x + random.uniform(-4, 4)
        self.y = y
        self.text = text
        self.color = color
        self.crit = crit
        self.life = 0.8
        self.vy = -40 if not crit else -55

    def update(self, dt):
        self.life -= dt
        self.y += self.vy * dt
        self.vy *= (1 - 3 * dt)
        return self.life > 0

    def draw(self, surf, ox, oy, font, font_big):
        alpha = int(255 * min(1.0, self.life / 0.4))
        f = font_big if self.crit else font
        img = f.render(self.text, False, self.color)
        img.set_alpha(alpha)
        surf.blit(img, (int(self.x - ox - img.get_width() / 2), int(self.y - oy)))


class ParticleSystem:
    MAX_PARTICLES = 400

    def __init__(self):
        self.particles = []
        self.damage_numbers = []

    def emit(self, x, y, count, color, speed=60, life=0.4, size=2, grav=0):
        for _ in range(min(count, self.MAX_PARTICLES - len(self.particles))):
            ang = random.uniform(0, math.tau)
            sp = random.uniform(0.3, 1.0) * speed
            self.particles.append(Particle(x, y, math.cos(ang) * sp, math.sin(ang) * sp,
                                            life * random.uniform(0.6, 1.2), color, size, grav))

    def burst(self, x, y, color, count=8):
        self.emit(x, y, count, color, speed=90, life=0.35, size=3)

    def trail(self, x, y, color):
        if len(self.particles) < self.MAX_PARTICLES:
            self.particles.append(Particle(x, y, random.uniform(-8, 8), random.uniform(-8, 8),
                                            0.25, color, 2))

    def damage(self, x, y, amount, crit=False):
        col = (255, 230, 120) if crit else (255, 120, 110)
        self.damage_numbers.append(DamageNumber(x, y - 8, str(amount), col, crit))

    def heal(self, x, y, amount):
        self.damage_numbers.append(DamageNumber(x, y - 8, "+%d" % amount, (120, 230, 120)))

    def update(self, dt):
        self.particles = [p for p in self.particles if p.update(dt)]
        self.damage_numbers = [d for d in self.damage_numbers if d.update(dt)]

    def draw(self, surf, cam, font, font_big):
        ox, oy = cam.offset
        for p in self.particles:
            p.draw(surf, ox, oy)
        for d in self.damage_numbers:
            d.draw(surf, ox, oy, font, font_big)

    def clear(self):
        self.particles.clear()
        self.damage_numbers.clear()
