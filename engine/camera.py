"""Camera with smooth follow, bounds clamping, and screen shake."""
import math
import random

import settings as S


class Camera:
    def __init__(self, view_w, view_h):
        self.x = 0.0
        self.y = 0.0
        self.view_w = view_w
        self.view_h = view_h
        self.bounds = None  # (w, h) of world
        self.shake_time = 0.0
        self.shake_power = 0.0
        self._offset = [0.0, 0.0]

    def set_bounds(self, w, h):
        self.bounds = (w, h)

    def snap_to(self, x, y):
        self.x = x - self.view_w / 2
        self.y = y - self.view_h / 2
        self._clamp()

    def follow(self, tx, ty, dt, speed=8.0):
        self.x = S.lerp(self.x, tx - self.view_w / 2, min(1.0, speed * dt))
        self.y = S.lerp(self.y, ty - self.view_h / 2, min(1.0, speed * dt))
        self._clamp()

    def _clamp(self):
        if self.bounds:
            bw, bh = self.bounds
            self.x = S.clamp(self.x, 0, max(0, bw - self.view_w))
            self.y = S.clamp(self.y, 0, max(0, bh - self.view_h))

    def shake(self, power, duration):
        self.shake_power = max(self.shake_power, power)
        self.shake_time = max(self.shake_time, duration)

    def update(self, dt):
        if self.shake_time > 0:
            self.shake_time -= dt
            p = self.shake_power * (self.shake_time + 0.01)
            self._offset[0] = random.uniform(-p, p)
            self._offset[1] = random.uniform(-p, p)
            if self.shake_time <= 0:
                self.shake_power = 0
                self._offset = [0.0, 0.0]
        else:
            self._offset = [0.0, 0.0]

    @property
    def offset(self):
        """Integer top-left offset for rendering."""
        return (int(self.x + self._offset[0]), int(self.y + self._offset[1]))

    def world_to_screen(self, wx, wy):
        ox, oy = self.offset
        return (int(wx - ox), int(wy - oy))

    def screen_to_world(self, sx, sy):
        ox, oy = self.offset
        return (sx + ox, sy + oy)
