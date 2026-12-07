"""Player controller: movement, combat, dodge, skills, weapon handling, animations."""
import math
import random

import pygame

import settings as S
from entities.entity import Entity
from combat.weapons import Weapon
from combat.status_effects import StatusContainer
from engine.asset_manager import AssetManager
from characters.abilities import apply_skill


class PlayerStats:
    """Aggregated stats from character base + talents + relics + mastery."""

    def __init__(self, char_data, talent_tree, relics, mastery_ranks):
        self.base = char_data["stats"]
        self.talents = talent_tree
        self.relics = relics          # list of relic stat dicts
        self.mastery = mastery_ranks  # list of per_level dicts
        self.cache = {}
        self.rebuild()

    def rebuild(self):
        b = dict(self.base)
        # talents
        for stat in ("dmg_mult", "crit_chance", "crit_mult", "atk_speed", "mag_mult",
                     "max_hp", "armor", "damage_taken", "speed", "dodge_cd_mult",
                     "dodge_dist", "dodge_iframes", "gold_mult", "loot_mult", "shop_cost"):
            b[stat] = self.talents.bonus_for(stat) + b.get(stat, 0 if stat != "damage_taken" else 0)
        # relics
        for r in self.relics:
            for k, v in r.items():
                if k in ("revive", "chain_mod"):
                    b[k] = True if isinstance(v, bool) else b.get(k, 0) + v
                else:
                    b[k] = b.get(k, 0) + v
        # mastery
        for m in self.mastery:
            for k, v in m.items():
                b[k] = b.get(k, 0) + v
        # defaults
        b.setdefault("dmg_mult", 1.0)
        b.setdefault("crit_chance", 0.10)
        b.setdefault("crit_mult", 1.6)
        b.setdefault("atk_speed", 0.0)
        b.setdefault("mag_mult", 0.0)
        b.setdefault("reload_mult", 0.0)
        b.setdefault("speed", 95)
        b.setdefault("armor", 0)
        b.setdefault("max_hp", 100)
        b.setdefault("damage_taken", 0.0)
        b.setdefault("dodge_cd_mult", 0.0)
        b.setdefault("dodge_dist", 0.0)
        b.setdefault("dodge_iframes", 0.0)
        b.setdefault("gold_mult", 0.0)
        b.setdefault("loot_mult", 0.0)
        b.setdefault("shop_cost", 0.0)
        b.setdefault("lifesteal", 0.0)
        b.setdefault("thorns", 0.0)
        b.setdefault("low_hp_dmg", 0.0)
        b.setdefault("low_hp_def", 0.0)
        b.setdefault("execute_dmg", 0.0)
        b.setdefault("fire_mult", 0.0)
        b.setdefault("slow_power", 0.0)
        b.setdefault("slow_dur", 0.0)
        b.setdefault("echo_shot", 0.0)
        b.setdefault("elemental_mult", 1.0)
        b.setdefault("magic_mult", 0.0)
        b.setdefault("magic_extra", 0)
        b.setdefault("shield", 0)
        b.setdefault("shield_regen", 0)
        b.setdefault("damage_taken_mult", 0.0)
        self.cache = b

    def get(self, key, default=0):
        return self.cache.get(key, default)


class Player(Entity):
    def __init__(self, char_id, save, talent_tree, dungeon_scene):
        am = AssetManager.get()
        self.char_id = char_id
        self.char_data = am.data["characters"][char_id]
        self.color = tuple(self.char_data["color"])
        super().__init__(0, 0, S.PLAYER_RADIUS)
        self.frames = am.character_frames(char_id, self.color)
        self.anim = "idle"
        self.anim_t = 0.0
        self.frame_i = 0
        self.scene = dungeon_scene
        # relics and mastery
        relic_stats = [dict(r) for r in dungeon_scene.relic_stats]
        mastery = []
        mdata = self.char_data.get("mastery", [])
        ranks = save.get("mastery", {}).get(char_id, {})
        for i, m in enumerate(mdata):
            rank = ranks.get(m["name"], 0)
            for _ in range(rank):
                mastery.append(m["per_level"])
        self.stats = PlayerStats(self.char_data, talent_tree, relic_stats, mastery)
        self.max_hp = int(self.stats.get("max_hp"))
        self.hp = self.max_hp
        self.shield = int(self.stats.get("shield"))
        self.shield_timer = 0.0
        self.armor = self.stats.get("armor")
        # weapons
        self.weapons = []
        self.weapon_i = 0
        self.add_weapon(self.char_data["start_weapon"])
        # skill
        self.skill_cd = 0.0
        self.skill_active = 0.0  # remaining duration of active skill
        self.skill_name = self.char_data["skill"]["name"]
        self.skill_cd_max = self.char_data["skill"]["cooldown"] * max(0.25, 1 + self.stats.get("skill_cd_mult", 0))
        # dodge
        self.dodge_cd = 0.0
        self.dodge_t = 0.0
        self.dodge_dir = (1, 0)
        # invulnerability
        self.iframes = 0.0
        self.hurt_flash = 0.0
        self.invisible = 0.0
        self.regen_burst_t = 0.0
        self.regen_burst_rate = 0.0
        self.revived = False
        # run stats
        self.coins = 0
        self.gold_kill_bonus = 1.0
        # turret for engineer
        self.turret = None
        self.turret_time = 0.0
        # passive flags
        self.passive = self.char_data["passive"]["name"]
        self.recent_hits = {}  # enemy id -> time since hit (for Opportunist)

    @property
    def weapon(self):
        return self.weapons[self.weapon_i] if self.weapons else None

    def add_weapon(self, wid):
        w = Weapon(wid)
        if len(self.weapons) < 2:
            self.weapons.append(w)
            self.weapon_i = len(self.weapons) - 1
        else:
            self.weapons[self.weapon_i] = w
        return w

    def switch_weapon(self):
        if len(self.weapons) > 1:
            self.weapon_i = 1 - self.weapon_i
            self.scene.audio.play("ui_click")

    # ---------- main update ----------
    def update(self, dt, input, room, room_ox, room_oy):
        st = self.stats
        self.iframes = max(0, self.iframes - dt)
        self.hurt_flash = max(0, self.hurt_flash - dt)
        self.invisible = max(0, self.invisible - dt)
        self.dodge_cd = max(0, self.dodge_cd - dt)
        self.skill_cd = max(0, self.skill_cd - dt)
        if self.skill_active > 0:
            self.skill_active -= dt
        if self.passive == "Field Repair" and self.hp < self.max_hp:
            self.hp = min(self.max_hp, self.hp + 0.5 * dt)
        if self.regen_burst_t > 0:
            self.regen_burst_t -= dt
            self.hp = min(self.max_hp, self.hp + self.regen_burst_rate * dt)
        if self.shield < st.get("shield"):
            self.shield_timer += dt
            if self.shield_timer >= max(1, st.get("shield_regen")):
                self.shield = int(st.get("shield"))
                self.shield_timer = 0
        for k in list(self.recent_hits):
            self.recent_hits[k] += dt
            if self.recent_hits[k] > 4:
                del self.recent_hits[k]
        # dodge movement
        if self.dodge_t > 0:
            self.dodge_t -= dt
            speed = S.DODGE_SPEED * (1 + st.get("dodge_dist"))
            self.vx = self.dodge_dir[0] * speed
            self.vy = self.dodge_dir[1] * speed
        else:
            dx, dy = input.move_vec
            speed = st.get("speed")
            if dx or dy:
                l = math.hypot(dx, dy)
                self.vx = dx / l * speed
                self.vy = dy / l * speed
                self.anim = "walk"
                if dx:
                    self.facing = 1 if dx > 0 else -1
            else:
                self.vx = self.vy = 0
                self.anim = "idle"
        self.move_with_collision(dt, room, room_ox, room_oy)
        hz = room.hazard_at(self.x, self.y, room_ox, room_oy)
        if hz and self.iframes <= 0 and self.dodge_t <= 0:
            if hz == "lava":
                self.take_damage(12, self.x, self.y - 4, source=None, dot=True)
            elif hz == "poison":
                self.status.apply("poison", 2.5, 3)
            elif hz == "spikes":
                self.take_damage(8, self.x, self.y - 4, source=None, dot=True)
        # Route damage-over-time through the normal damage pipeline so
        # shields, revive effects, defeat handling, and death state stay consistent.
        for kind, dmg in self.update_status(dt):
            if self.dead:
                break
            self.take_damage(dmg, self.x, self.y, source=None, dot=True)
        self.anim_t += dt
        rate = 8 if self.anim == "walk" else 3
        if self.anim_t > 1 / rate:
            self.anim_t = 0
            self.frame_i = (self.frame_i + 1) % max(1, len(self.frames.get(self.anim, [1])))
        if self.weapon:
            self.weapon.cooldown -= dt
            if self.weapon.reloading:
                self.weapon.reload_timer -= dt
                if self.weapon.reload_timer <= 0:
                    self.weapon.ammo = self.mag_for(self.weapon)
        if self.turret:
            self.turret.update(dt)
            self.turret_time -= dt
            if self.turret_time <= 0:
                self.turret = None

    def mag_for(self, weapon):
        if weapon.mag_size:
            return max(1, int(weapon.mag_size * (1 + self.stats.get("mag_mult"))))
        return 0

    def try_dodge(self, input):
        if self.dodge_cd > 0 or self.dodge_t > 0:
            return False
        dx, dy = input.move_vec
        if not (dx or dy):
            mwx, mwy = self.scene.mouse_world
            dx = mwx - self.x
            dy = mwy - self.y
        l = math.hypot(dx, dy)
        if l < 0.01:
            dx, dy, l = 1, 0, 1
        self.dodge_dir = (dx / l, dy / l)
        self.dodge_t = S.DODGE_TIME
        self.iframes = max(self.iframes, S.DODGE_IFRAMES + self.stats.get("dodge_iframes"))
        self.dodge_cd = S.DODGE_COOLDOWN * (1 + self.stats.get("dodge_cd_mult"))
        self.anim = "dodge"
        self.scene.audio.play("dodge")
        self.scene.particles.emit(self.x, self.y, 6, (200, 200, 220), 40, 0.3)
        return True

    def start_reload(self):
        w = self.weapon
        if w and not w.reloading and w.mag_size and w.ammo < self.mag_for(w):
            w.reload_timer = w.reload_time * (1 + self.stats.get("reload_mult"))
            self.scene.audio.play("reload")
            return True
        return False

    def fire(self, aim_angle):
        w = self.weapon
        if not w or w.reloading or w.cooldown > 0:
            return
        if w.mag_size and w.ammo <= 0:
            self.scene.audio.play("empty")
            self.start_reload()
            return
        st = self.stats
        fire_mult = 1.0 + st.get("atk_speed")
        if self.skill_active > 0 and self.char_id == "gunslinger":
            fire_mult *= 2.0
        w.cooldown = 1.0 / max(0.05, w.rate * fire_mult)
        self.anim = "attack"
        self.anim_t = 0.0
        if w.cat == "melee":
            self._melee_swing(aim_angle, w)
        else:
            self._shoot(aim_angle, w)
        if w.mag_size:
            w.ammo -= 1
            if w.ammo <= 0:
                self.start_reload()

    def _shoot(self, aim, w):
        st = self.stats
        count = w.pcount
        if w.cat == "magic" and st.get("magic_extra"):
            count += int(st.get("magic_extra"))
        elemental = w.cat == "magic"
        colors = {"fire": (255, 140, 60), "ice": (140, 210, 255), "lightning": (255, 240, 140),
                  "poison": (150, 220, 90), "arcane": (200, 150, 255)}
        color = colors.get(w.data.get("sub", ""), (255, 230, 160))
        proj_kind = "magic" if elemental else "bullet"
        pierce = 2 if w.effect == "pierce" else 0
        homing = w.effect == "homing"
        spread = w.data.get("spread", 0)
        for i in range(count):
            if count == 1:
                ang = aim
            else:
                t = (i / (count - 1)) - 0.5
                ang = aim + math.radians(spread * 2 * t)
            dmg, crit = self._compute_hit(w, elemental)
            self.scene.spawn_projectile(
                self.x, self.y, ang, w.data["pspeed"] * random.uniform(0.95, 1.05),
                dmg, crit, friendly=True, kind=proj_kind, color=color,
                pierce=pierce, effect=w.effect, homing=homing)
        if st.get("echo_shot") and random.random() < st.get("echo_shot"):
            ang = aim + random.uniform(-0.1, 0.1)
            dmg, crit = self._compute_hit(w, elemental)
            self.scene.spawn_projectile(self.x, self.y, ang, w.data["pspeed"], int(dmg * 0.6), crit,
                                        friendly=True, kind=proj_kind, color=color,
                                        pierce=pierce, effect=w.effect, homing=homing)
        mx = self.x + math.cos(aim) * 8
        my = self.y + math.sin(aim) * 8
        self.scene.particles.emit(mx, my, 4, (255, 220, 140), 70, 0.12, 2)
        self.scene.audio.play("shoot_heavy" if w.cat in ("shotgun", "sniper") else "shoot")
        self.scene.cam.shake(1.5, 0.08)

    def _melee_swing(self, aim, w):
        dmg, crit = self._compute_hit(w, False)
        reach = w.data.get("range", 24)
        for _ in range(6):
            a = aim + random.uniform(-0.6, 0.6)
            self.scene.particles.emit(self.x + math.cos(a) * reach * 0.7,
                                      self.y + math.sin(a) * reach * 0.7, 2, (220, 220, 230), 30, 0.2)
        self.scene.melee_attacks.append({"x": self.x, "y": self.y, "angle": aim,
                                         "range": reach, "dmg": dmg, "crit": crit,
                                         "effect": w.effect, "t": 0.12, "hit": set()})
        self.scene.audio.play("melee")

    def _compute_hit(self, w, elemental):
        st = self.stats
        crit_chance = st.get("crit_chance")
        if self.char_id == "gunslinger" and w.cat != "melee":
            crit_chance += 0.10
        mult = st.get("dmg_mult")
        if elemental:
            mult *= 1.2 if self.char_id == "arcanist" else 1.0
            mult *= (st.get("elemental_mult") or 1.0)
        if self.char_id == "warden":
            mult += 0.2 * self.armor / max(1, 1)  # Stalwart: 20% of armor as bonus damage
        if self.hp < 0.4 * self.max_hp:
            mult *= 1 + st.get("low_hp_dmg")
        if self.hp < 0.3 * self.max_hp and self.char_id == "warden":
            mult *= 1 + st.get("low_hp_dmg")
        crit = random.random() < min(0.95, crit_chance)
        total = w.dmg * mult
        if crit:
            total *= st.get("crit_mult")
        return max(1, int(round(total))), crit

    def take_damage(self, amount, sx, sy, source=None, dot=False):
        if self.dead:
            return 0
        if self.iframes > 0 and not dot:
            return 0
        if self.dodge_t > 0 and not dot:
            return 0
        if self.invisible > 0 and not dot:
            return 0
        st = self.stats
        amt = float(amount)
        if self.char_id == "vanguard" and self.hp > self.max_hp * 0.5:
            amt *= 0.85
        amt *= (1.0 + st.get("damage_taken"))
        if self.hp < 0.3 * self.max_hp:
            amt *= (1.0 - st.get("low_hp_def"))
        if self.armor > 0 and not dot:
            amt *= 100.0 / (100.0 + self.armor * 8.0)
        amt = max(1, int(round(amt)))
        if self.shield > 0:
            absorbed = min(self.shield, amt)
            self.shield -= absorbed
            amt -= absorbed
            self.scene.particles.emit(self.x, self.y, 5, (150, 200, 255), 50, 0.3)
        if amt <= 0:
            return 0
        self.hp -= amt
        # Damage-over-time should still respect shields and defeat/revive logic,
        # but must not spam hit sounds, camera shake, or hurt animations every frame.
        if not dot:
            self.iframes = S.HURT_IFRAMES
            self.hurt_flash = 0.2
            self.anim = "hurt"
            self.regen_burst_t = 5.0
            self.regen_burst_rate = st.get("regen_burst", 0)
            self.scene.audio.play("hurt")
            self.scene.cam.shake(3, 0.2)
            self.scene.particles.burst(self.x, self.y, (255, 80, 70), 10)
            self.scene.particles.damage(self.x, self.y, amt, False)
        if not dot and source is not None and st.get("thorns") and hasattr(source, "take_damage"):
            source.take_damage(int(st.get("thorns")), self.x, self.y, source=self, dot=True)
        if self.hp <= 0:
            if st.get("revive") and not self.revived:
                self.revived = True
                self.hp = int(self.max_hp * 0.5)
                self.iframes = 2.0
                self.scene.particles.emit(self.x, self.y, 30, (255, 200, 80), 100, 0.8)
            else:
                self.hp = 0
                self.die()
        return amt

    def die(self):
        self.dead = True
        self.anim = "death"
        self.anim_t = 0
        self.frame_i = 0
        self.scene.on_player_death()

    def activate_skill(self):
        if self.skill_cd > 0 or self.dead:
            return False
        self.skill_cd = self.skill_cd_max
        if self.char_id == "gunslinger":
            self.skill_active = 4.0
        apply_skill(self.char_id, self)
        self.scene.audio.play("skill")
        return True

    def heal(self, amount):
        old = self.hp
        self.hp = min(self.max_hp, self.hp + amount)
        if self.hp > old:
            self.scene.particles.heal(self.x, self.y, int(self.hp - old))

    # ---------- rendering ----------
    def draw(self, surf, cam):
        if self.anim == "death":
            frames = self.frames["death"]
            idx = min(len(frames) - 1, int(self.anim_t * 8))
            img = frames[idx]
        else:
            anim = self.anim
            if anim == "attack" and self.anim_t > 0.25:
                anim = "idle"
            frames = self.frames.get(anim, self.frames["idle"])
            if not frames:
                frames = self.frames["idle"]
            idx = self.frame_i % len(frames)
            img = frames[idx]
        sx, sy = cam.world_to_screen(self.x, self.y)
        if self.facing < 0:
            img = pygame.transform.flip(img, True, False)
        if self.invisible > 0:
            img = img.copy()
            img.set_alpha(90)
        if self.hurt_flash > 0:
            img = img.copy()
            img.fill((255, 60, 60), special_flags=pygame.BLEND_RGBA_MULT)
        surf.blit(img, (sx - 8, sy - 12))



