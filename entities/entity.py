"""Base entity: position, radius, velocity, status effects, world collision."""
import math

import settings as S
from combat.status_effects import StatusContainer


class Entity:
    def __init__(self, x, y, radius=5):
        self.x = float(x)
        self.y = float(y)
        self.radius = radius
        self.vx = 0.0
        self.vy = 0.0
        self.knock_x = 0.0
        self.knock_y = 0.0
        self.dead = False
        self.status = StatusContainer()
        self.facing = 1  # 1 right, -1 left

    @property
    def pos(self):
        return (self.x, self.y)

    def apply_knockback(self, dx, dy, power):
        l = math.hypot(dx, dy)
        if l > 0.01:
            self.knock_x += dx / l * power
            self.knock_y += dy / l * power

    def move_with_collision(self, dt, room, ox, oy):
        """Move with axis-separated collision against solid tiles."""
        # knockback decays
        self.x += self.knock_x * dt
        self.y += self.knock_y * dt
        self.knock_x *= max(0, 1 - 8 * dt)
        self.knock_y *= max(0, 1 - 8 * dt)

        dx = self.vx * dt
        dy = self.vy * dt
        r = self.radius
        # X axis
        nx = self.x + dx
        if room.is_solid(nx + math.copysign(r, dx), self.y, ox, oy) or \
           room.is_solid(nx + math.copysign(r, dx), self.y - r * 0.6, ox, oy) or \
           room.is_solid(nx + math.copysign(r, dx), self.y + r * 0.6, ox, oy):
            nx = self.x
        self.x = nx
        # Y axis
        ny = self.y + dy
        if room.is_solid(self.x, ny + math.copysign(r, dy), ox, oy) or \
           room.is_solid(self.x - r * 0.6, ny + math.copysign(r, dy), ox, oy) or \
           room.is_solid(self.x + r * 0.6, ny + math.copysign(r, dy), ox, oy):
            ny = self.y
        self.y = ny

    def update_status(self, dt):
        """Returns list of (kind, dot_damage) applied this frame."""
        return self.status.update(dt)

    def center(self):
        return (self.x, self.y)
