"""Enemy entity: base implementation for all enemy types with FSM-driven behavior."""
import math
import random

import pygame

import settings as S
from entities.entity import Entity
from engine.asset_manager import AssetManager


class Enemy(Entity):
    def __init__(self, eid, data, x, y, scene, tier_scale=1.0):
        super().__init__(x, y, data.get("size", 6))
        am = AssetManager.get()
        self.eid = eid
        self.data = data
        self.type = data["type"]
        self.name = data["name"]
        color = tuple(data["color"])
        self.frames = am.enemy_frames(eid, color, data.get("size", 6))
        self.anim = "idle"
        self.anim_t = 0.0
        self.frame_i = 0
        self.max_hp = int(data["hp"] * tier_scale)
        self.hp = self.max_hp
        self.speed = data["speed"]
        self.dmg = data["dmg"] * (1 + (tier_scale - 1) * 0.5)
        self.armor = data.get("armor", 0)
        self.gold = int(data["gold"] * (1 + (tier_scale - 1) * 0.5))
        self.xp = data["xp"]
        self.attack_cd = 0.0
        self.scene = scene
        self.hurt_flash = 0.0
        self.tier_scale = tier_scale
        self.elite = False
        from enemies.enemy_ai import EnemyAI
        self.ai = EnemyAI(self)
        self.burning = False
        self.last_hit_t = 99.0

    def make_elite(self):
        self.elite = True
        self.max_hp = int(self.max_hp * 2.2)
        self.hp = self.max_hp
        self.dmg *= 1.4
        self.gold *= 3
        self.radius += 1

    def update(self, dt, player, room, ox, oy):
        if self.dead:
            return
        self.last_hit_t += dt
        self.attack_cd = max(0, self.attack_cd - dt)
        self.hurt_flash = max(0, self.hurt_flash - dt)
        self.ai.update(dt, player, room, ox, oy)
        self.move_with_collision(dt, room, ox, oy)
        for kind, dmg in self.update_status(dt):
            self.hp -= dmg
        if self.hp <= 0:
            self.die(player)
            return
        if self.type == "melee" and self.attack_cd <= 0 and not player.dead:
            d = math.hypot(player.x - self.x, player.y - self.y)
            if d < self.radius + player.radius + 2:
                player.take_damage(int(self.dmg), self.x, self.y, source=self)
                self.attack_cd = self.data.get("atk_cd", 1.0)
                self.apply_knockback(self.x - player.x, self.y - player.y, 60)
        self.anim_t += dt
        moving = abs(self.vx) + abs(self.vy) > 5
        self.anim = "walk" if moving else "idle"
        if self.anim_t > 0.18:
            self.anim_t = 0
            self.frame_i = (self.frame_i + 1) % 4

    def perform_attack(self, player):
        d = self.data
        self.attack_cd = d.get("atk_cd", 1.0)
        self.anim = "attack"
        ang = math.atan2(player.y - self.y, player.x - self.x)
        if self.type == "ranged":
            n = d.get("volley", 1)
            spread_shots = d.get("spread_shots", 1)
            pspeed = d.get("pspeed", 170)
            if n > 1:
                for i in range(n):
                    a = ang + (i - (n - 1) / 2) * 0.18
                    self._fire(a, pspeed)
            elif spread_shots > 1:
                for i in range(spread_shots):
                    a = ang + (i - (spread_shots - 1) / 2) * 0.35
                    self._fire(a, pspeed)
            else:
                self._fire(ang, pspeed)
        elif self.type == "melee":
            reach = d.get("atk_range", 16)
            dist = math.hypot(player.x - self.x, player.y - self.y)
            if dist < reach + self.radius + player.radius:
                player.take_damage(int(self.dmg), self.x, self.y, source=self)
        elif self.type == "special":
            if d.get("explode"):
                self._explode(player)
            elif d.get("summons"):
                self._summon()

    def _fire(self, ang, pspeed):
        col = tuple(self.data["color"])
        self.scene.spawn_projectile(self.x, self.y, ang, pspeed,
                                    int(self.dmg), False, friendly=False, color=col)

    def _explode(self, player):
        self.scene.audio.play("explosion")
        self.scene.cam.shake(5, 0.3)
        self.scene.particles.emit(self.x, self.y, 24, (255, 180, 60), 90, 0.5)
        d = math.hypot(player.x - self.x, player.y - self.y)
        if d < 40:
            player.take_damage(int(self.dmg), self.x, self.y, source=self)
        self.hp = 0
        self.die(player, silent=True)

    def _summon(self):
        cap = self.data.get("summon_max", 3)
        count = sum(1 for e in self.scene.enemies
                    if not e.dead and not e.data.get("summons") and not e.data.get("explode"))
        if count < cap + 3:
            sid = self.data["summons"]
            ang = random.uniform(0, math.tau)
            nx = self.x + math.cos(ang) * 24
            ny = self.y + math.sin(ang) * 24
            from enemies.enemy_factory import EnemyFactory
            e = EnemyFactory.create(sid, nx, ny, self.scene, self.tier_scale)
            if e:
                self.scene.enemies.append(e)
                self.scene.particles.emit(nx, ny, 8, (220, 130, 180), 40, 0.4)

    def take_damage(self, amount, sx, sy, source=None, dot=False, elemental=False):
        if self.dead:
            return 0
        bonus = 1.0
        if source and getattr(source, "char_id", "") == "shadow" and self.last_hit_t > 2.0:
            bonus = 1.5
        if source and self.hp < 0.3 * self.max_hp:
            bonus *= 1.0 + source.stats.get("execute_dmg", 0)
        amt = amount * bonus
        if self.armor:
            amt *= 100.0 / (100.0 + self.armor * 8.0)
        amt = max(1, int(round(amt)))
        self.hp -= amt
        self.last_hit_t = 0.0
        self.hurt_flash = 0.15
        self.apply_knockback(self.x - sx, self.y - sy, 40)
        self.scene.particles.damage(self.x, self.y, amt, False)
        self.scene.particles.burst(self.x, self.y, tuple(self.data["color"]), 4)
        if self.ai.state in ("idle", "patrol"):
            self.ai.state = "chase"
        if self.hp <= 0:
            self.die(self.scene.player)
        return amt

    def die(self, player=None, silent=False):
        if self.dead:
            return
        self.dead = True
        if not silent:
            self.scene.audio.play("enemy_die")
            self.scene.particles.burst(self.x, self.y, tuple(self.data["color"]), 14)
        self.scene.on_enemy_death(self, player or self.scene.player)

    def draw(self, surf, cam):
        if self.dead:
            return
        frames = self.frames.get(self.anim if self.anim in self.frames else "idle")
        img = frames[self.frame_i % len(frames)]
        sx, sy = cam.world_to_screen(self.x, self.y)
        if self.facing < 0:
            img = pygame.transform.flip(img, True, False)
        if self.hurt_flash > 0:
            img = img.copy()
            img.fill((255, 255, 255), special_flags=pygame.BLEND_RGBA_MULT)
        surf.blit(img, (sx - img.get_width() // 2, sy - img.get_height() // 2))
        if self.elite or self.type == "special":
            if self.elite:
                top = sy - img.get_height() // 2 - 11
                pygame.draw.polygon(surf, (255, 210, 80), [(sx, top), (sx - 3, top - 4), (sx + 3, top - 4)])
            w = 20
            frac = max(0.0, self.hp / self.max_hp)
            top = sy - img.get_height() // 2 - 5
            pygame.draw.rect(surf, (50, 12, 14), (sx - w // 2, top, w, 3))
            pygame.draw.rect(surf, (210, 60, 60), (sx - w // 2, top, int(w * frac), 3))

