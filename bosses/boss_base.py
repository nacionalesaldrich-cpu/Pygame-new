"""Boss base: multi-phase state machine with attack patterns and telegraphed attacks."""
import math
import random

import pygame

import settings as S
from entities.entity import Entity
from engine.asset_manager import AssetManager


class Boss(Entity):
    STATES = ("intro", "idle", "attack", "special", "phase_shift", "enraged", "defeated")

    def __init__(self, bid, data, x, y, scene, tier_scale=1.0):
        super().__init__(x, y, data.get("size", 16))
        am = AssetManager.get()
        self.bid = bid
        self.data = data
        self.name = data["name"]
        self.lore = data.get("lore", "")
        color = tuple(data["color"])
        self.sprite = am.boss_sprite(bid, color, data.get("size", 16))
        self.max_hp = int(data["hp"] * tier_scale)
        self.hp = self.max_hp
        self.speed = data["speed"]
        self.dmg = data["dmg"] * (1 + (tier_scale - 1) * 0.4)
        self.gold = data["gold"]
        self.attack_names = data.get("attacks", [])
        self.max_phases = data.get("phases", 2)
        self.phase = 1
        self.scene = scene
        self.state = "intro"
        self.state_t = 0.0
        self.attack_cd = 1.5
        self.hurt_flash = 0.0
        self.enraged = False
        self.telegraphs = []  # (x, y, radius, time, kind) warnings
        self.intro_t = 2.5
        self.defeat_t = 0.0

    # ---------- state machine ----------
    def update(self, dt, player, room, ox, oy):
        self.state_t += dt
        self.hurt_flash = max(0, self.hurt_flash - dt)
        if self.state == "defeated":
            self.defeat_t += dt
            return
        if self.state == "intro":
            self.intro_t -= dt
            if self.intro_t <= 0:
                self.state = "idle"
                self.state_t = 0
            return
        # phase check
        frac = self.hp / self.max_hp
        want_phase = 1 + int((1 - frac) * self.max_phases)
        if want_phase > self.phase and self.state != "phase_shift":
            self.phase = min(self.max_phases, want_phase)
            self.state = "phase_shift"
            self.state_t = 0
            self._on_phase_shift()
            return
        if self.state == "phase_shift":
            if self.state_t > 1.2:
                self.state = "enraged" if self.phase >= self.max_phases else "idle"
                self.state_t = 0
                self.attack_cd = 0.8
            return
        # movement toward player, keeping distance for ranged phases
        if not player.dead:
            self._move(dt, player)
        self.attack_cd -= dt * (1 + 0.3 * (self.phase - 1))
        if self.state == "idle" and self.attack_cd <= 0:
            self._choose_attack(player)
        elif self.state in ("attack", "special", "enraged"):
            self._run_attack(dt, player)
        # update telegraphs
        for t in self.telegraphs[:]:
            t[3] -= dt
            if t[3] <= 0:
                self.telegraphs.remove(t)
                self._telegraph_fire(t, player)

    def _move(self, dt, player):
        dx = player.x - self.x
        dy = player.y - self.y
        d = math.hypot(dx, dy)
        if d > 80:
            l = d or 1
            self.vx = dx / l * self.speed
            self.vy = dy / l * self.speed
        else:
            # strafe
            self.vx = -dy / (d or 1) * self.speed * 0.5
            self.vy = dx / (d or 1) * self.speed * 0.5
        if dx:
            self.facing = 1 if dx > 0 else -1
        self.move_with_collision(dt, self.scene.current_room, self.scene.room_ox, self.scene.room_oy)

    def _on_phase_shift(self):
        self.scene.audio.play("boss_roar")
        self.scene.cam.shake(6, 0.6)
        self.scene.particles.emit(self.x, self.y, 30, tuple(self.data["color"]), 110, 0.7)
        self.vx = self.vy = 0

    def _choose_attack(self, player):
        self.state = "special" if random.random() < 0.3 * self.phase else "attack"
        self.state_t = 0
        self._attack_i = random.randrange(max(1, len(self.attack_names)))
        self._attack_done = False

    def _run_attack(self, dt, player):
        an = self.attack_names[self._attack_i] if self.attack_names else "slam"
        if self.state_t > 0.5 and not self._attack_done:
            self._attack_done = True
            self._execute_attack(an, player)
        if self.state_t > 1.1:
            self.state = "idle"
            self.state_t = 0
            self.attack_cd = max(0.4, 1.6 - 0.3 * self.phase)

    # ---------- attack implementations ----------
    def _execute_attack(self, an, player):
        p = self.scene.player
        ang = math.atan2(p.y - self.y, p.x - self.x)
        col = tuple(self.data["color"])

        def proj(angle, speed, dmg=None, color=None, effect="none"):
            self.scene.spawn_projectile(self.x, self.y, angle, speed,
                                        int(dmg or self.dmg), False, friendly=False,
                                        color=color or col, effect=effect)

        if an in ("slam", "ground_pound", "wall_crush"):
            self.scene.cam.shake(7, 0.4)
            self.scene.particles.emit(self.x, self.y, 20, col, 100, 0.5)
            d = math.hypot(p.x - self.x, p.y - self.y)
            if d < 70:
                p.take_damage(int(self.dmg), self.x, self.y, source=self)
        elif an in ("root_spikes", "bone_volley", "fire_spit", "ice_shards",
                    "void_beams", "void_lance", "abyss_burst", "flame_lance"):
            n = 5 + self.phase * 2
            spread = math.radians(50)
            for i in range(n):
                proj(ang + (i - n / 2) * spread / n, 150 + self.phase * 15)
            if an == "ice_shards":
                # slow shards
                for i in range(3):
                    proj(ang + random.uniform(-0.4, 0.4), 120, effect="slow")
        elif an in ("charge", "dash"):
            self.apply_knockback(math.cos(ang), math.sin(ang), 260)
            self.scene.particles.emit(self.x, self.y, 12, col, 60, 0.4)
        elif an == "summon":
            sid = self.data.get("summons")
            if sid:
                from enemies.enemy_factory import EnemyFactory
                for i in range(2 + self.phase):
                    a = random.uniform(0, math.tau)
                    e = EnemyFactory.create(sid, self.x + math.cos(a) * 40,
                                             self.y + math.sin(a) * 40, self.scene, 1.2)
                    if e:
                        self.scene.enemies.append(e)
                        self.scene.particles.emit(e.x, e.y, 6, (220, 130, 180), 40, 0.4)
        elif an in ("lava_ring", "blizzard", "ash_wave", "gravity_well"):
            # telegraphed ring attacks around the boss
            for i in range(10):
                a = i / 10 * math.tau
                self.telegraphs.append([self.x + math.cos(a) * 55, self.y + math.sin(a) * 55,
                                         14, 0.9, an])
            self.scene.cam.shake(3, 0.5)
        elif an == "shadow_clone":
            for i in range(2):
                a = random.uniform(0, math.tau)
                proj(a, 130)
                proj(a + 2.1, 130)
        else:
            proj(ang, 170)

    def _telegraph_fire(self, t, player):
        x, y, r, _, kind = t
        p = self.scene.player
        self.scene.particles.emit(x, y, 12, (255, 160, 60), 80, 0.4)
        d = math.hypot(p.x - x, p.y - y)
        if d < r + 8:
            p.take_damage(int(self.dmg * 0.8), x, y, source=self)

    # ---------- damage ----------
    def take_damage(self, amount, sx, sy, source=None, dot=False):
        if self.dead or self.state == "intro":
            return 0
        amt = amount
        amt = max(1, int(round(amt)))
        self.hp -= amt
        self.hurt_flash = 0.12
        self.last_hit_t = 0.0
        self.scene.particles.damage(self.x, self.y, amt, False)
        if self.hp <= 0:
            self.hp = 0
            self.die()
        return amt

    def die(self):
        self.dead = True
        self.state = "defeated"
        self.defeat_t = 0
        self.scene.audio.play("explosion")
        self.scene.audio.stop_music()
        self.scene.cam.shake(8, 1.0)
        self.scene.particles.emit(self.x, self.y, 40, tuple(self.data["color"]), 120, 1.2)
        self.scene.on_boss_defeated(self)

    # ---------- rendering ----------
    def draw(self, surf, cam):
        if self.state == "defeated":
            t = min(1.0, self.defeat_t / 1.2)
            img = self.sprite.copy()
            img.set_alpha(int(255 * (1 - t)))
            if int(self.defeat_t * 10) % 2 == 0:
                img = pygame.transform.flip(img, True, False)
        else:
            img = self.sprite
            if self.hurt_flash > 0:
                img = img.copy()
                img.fill((255, 255, 255), special_flags=pygame.BLEND_RGBA_MULT)
        sx, sy = cam.world_to_screen(self.x, self.y)
        surf.blit(img, (sx - img.get_width() // 2, sy - img.get_height() // 2))
        # telegraph circles
        for (x, y, r, t, kind) in self.telegraphs:
            tsx, tsy = cam.world_to_screen(x, y)
            warn = (255, 120, 60) if t < 0.35 else (255, 220, 120)
            pygame.draw.circle(surf, warn, (tsx, tsy), r, 2)

