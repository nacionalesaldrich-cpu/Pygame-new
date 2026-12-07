"""Enemy AI: finite state machine controlling chase/attack/retreat/stun/dead."""
import math
import random

import settings as S


class EnemyAI:
    """State machine per enemy. States: idle, patrol, chase, attack, retreat, stunned, dead."""

    def __init__(self, enemy):
        self.e = enemy
        self.state = "idle"
        self.state_t = 0.0
        self.patrol_dir = random.uniform(0, math.tau)
        self.patrol_timer = random.uniform(1, 2)
        self.attack_windup = 0.0
        self.teleport_cd = 0.0

    def update(self, dt, player, room, ox, oy):
        e = self.e
        self.state_t += dt
        if e.dead:
            self.state = "dead"
            return
        if e.status.has("stun"):
            self.state = "stunned"
            e.vx = e.vy = 0
            return
        d = math.hypot(player.x - e.x, player.y - e.y) if not player.dead else 9999
        rng = e.data
        atk_range = rng.get("atk_range", 16)
        keep = rng.get("keep_dist", 90)

        if self.state == "idle":
            e.vx = e.vy = 0
            if d < 180:
                self.state = "chase"
        elif self.state == "patrol":
            self.patrol_timer -= dt
            if self.patrol_timer <= 0:
                self.patrol_timer = random.uniform(1, 2.5)
                self.patrol_dir = random.uniform(0, math.tau)
            e.vx = math.cos(self.patrol_dir) * e.speed * 0.4
            e.vy = math.sin(self.patrol_dir) * e.speed * 0.4
            if d < 180:
                self.state = "chase"
        elif self.state == "chase":
            if e.type == "ranged" or (e.type == "special" and rng.get("summons")):
                # maintain distance
                if d < keep * 0.7:
                    self._steer_away(player)
                elif d > rng.get("atk_range", 150):
                    self._steer_to(player)
                else:
                    e.vx = e.vy = 0
                if d < rng.get("atk_range", 150):
                    self.state = "attack"
            else:
                self._steer_to(player)
                if d < atk_range + e.radius:
                    self.state = "attack"
            # wandering teleport
            if rng.get("teleport") and d > 100:
                self.teleport_cd -= dt
                if self.teleport_cd <= 0:
                    self.teleport_cd = 2.5
                    self._teleport(player, room, ox, oy)
        elif self.state == "attack":
            e.vx = e.vy = 0
            if e.attack_cd > 0:
                break_out = self._maybe_retreat(d, keep)
                if break_out:
                    self.state = "retreat"
                elif d > (atk_range + 10 if e.type == "melee" else rng.get("atk_range", 150) + 20):
                    self.state = "chase"
            else:
                e.perform_attack(player)
                self.state = "retreat" if (e.type == "ranged" and random.random() < 0.5) else "chase"
        elif self.state == "retreat":
            self._steer_away(player)
            if self.state_t > 0.8 or d > keep * 1.3:
                self.state_t = 0
                self.state = "chase"
        elif self.state == "stunned":
            e.vx = e.vy = 0
            if not e.status.has("stun"):
                self.state = "chase"
        # default patrol trigger when player far
        if self.state == "idle" and self.state_t > 2:
            self.state = "patrol"

    def _steer_to(self, player):
        e = self.e
        dx = player.x - e.x
        dy = player.y - e.y
        l = math.hypot(dx, dy) or 1
        spd = e.speed * e.status.speed_mult()
        e.vx = dx / l * spd
        e.vy = dy / l * spd
        if dx:
            e.facing = 1 if dx > 0 else -1

    def _steer_away(self, player):
        e = self.e
        dx = e.x - player.x
        dy = e.y - player.y
        l = math.hypot(dx, dy) or 1
        spd = e.speed * e.status.speed_mult()
        e.vx = dx / l * spd
        e.vy = dy / l * spd

    def _maybe_retreat(self, d, keep):
        return self.e.type == "ranged" and d < keep * 0.5

    def _teleport(self, player, room, ox, oy):
        e = self.e
        ang = random.uniform(0, math.tau)
        dist = random.uniform(30, 70)
        nx = e.x + math.cos(ang) * dist
        ny = e.y + math.sin(ang) * dist
        if not room.is_solid(nx, ny, ox, oy):
            e.scene.particles.emit(e.x, e.y, 8, (180, 180, 230), 50, 0.3)
            e.x, e.y = nx, ny
            e.scene.particles.emit(nx, ny, 8, (180, 180, 230), 50, 0.3)
