"""Dungeon scene: core gameplay loop - player, enemies, projectiles, rooms, boss."""
import math
import random

import pygame

import settings as S
from engine.scene_manager import Scene
from engine.asset_manager import AssetManager
from engine.camera import Camera
from entities.player import Player
from entities.projectile import Projectile
from entities.companion import Turret
from enemies.enemy_factory import EnemyFactory
from bosses.boss_data import create_boss
from dungeon.generator import DungeonGenerator
from dungeon.room import Room
from dungeon.minimap import Minimap
from items.pickups import Pickup, Chest
from items.loot_generator import LootGenerator
from systems.economy import Merchant
from effects.particles import ParticleSystem
from effects.lighting import LightMap
from ui.hud import HUD
from ui.notifications import Notifications


class DungeonScene(Scene):
    def __init__(self, game, char_id, region_id=0, seed=None):
        super().__init__(game)
        self.char_id = char_id
        self.region_id = region_id
        self.seed = seed or random.randrange(1 << 30)
        self.rng = random.Random(self.seed)
        am = AssetManager.get()
        # dungeon generation
        gen = DungeonGenerator(region_id, self.seed, game.talents.bonus_for("treasure_rooms"))
        self.dmap = gen.generate()
        self.current_room = self.dmap.start
        self.room_ox = 0
        self.room_oy = 0
        # player
        self.relic_stats = []
        self.relic_objects = []
        self.player = Player(char_id, game.save, game.talents, self)
        self._place_player_start()
        # entities
        self.enemies = []
        self.projectiles = []
        self.pickups = []
        self.chests = []
        self.melee_attacks = []
        self.boss = None
        self.merchant = None
        # systems
        self.cam = Camera(S.INTERNAL_W, S.INTERNAL_H)
        self.particles = ParticleSystem()
        self.lighting = LightMap()
        self.minimap = Minimap(self.dmap)
        self.hud = HUD(self)
        self.notifs = Notifications()
        self.loot_gen = LootGenerator(region_id, game.talents.bonus_for("loot_mult"))
        # audio
        self.audio = game.audio
        self.audio.set_music("dungeon")
        # state
        self.paused = False
        self.run_time = 0.0
        self.run_stats = {"kills": 0, "gold": 0, "weapons_found": [], "relics_found": [], "coins_spent": 0}
        self.interact_prompt = None
        self.door_target = None
        self.room_transitioning = False
        self.trans_dir = None
        self.trans_t = 0.0
        self.victory = False
        self.defeat = False
        # mouse tracking
        self.mouse_world = (0, 0)
        self.map_open = False

    def _place_player_start(self):
        if self.current_room:
            self.room_ox = 40
            self.room_oy = 40
            self.player.x = self.room_ox + self.current_room.w // 2
            self.player.y = self.room_oy + self.current_room.h - 48

    def enter(self):
        self.audio.set_music("dungeon")

    def spawn_projectile(self, x, y, angle, speed, damage, crit, friendly=True, kind="bullet", color=(255, 230, 160), pierce=0, effect="none", homing=False):
        p = Projectile(x, y, angle, speed, damage, crit, friendly, kind, color, pierce, effect, homing)
        self.projectiles.append(p)
        return p

    def notify(self, text, color=(240, 220, 160)):
        self.notifs.add(text, color)

    def gain_relic(self, rid):
        from items.relics import Relic
        r = Relic(rid)
        self.relic_objects.append(r)
        self.relic_stats.append(r.stats)
        self.notify("Relic: " + r.name, S.RARITY_COLORS[r.rarity])
        self.run_stats["relics_found"].append(rid)

    def check_solid(self, x, y):
        if self.current_room:
            return self.current_room.is_solid(x, y, self.room_ox, self.room_oy)
        return True

    # ---------- room management ----------
    def enter_room(self, room, from_dir=None):
        self.current_room = room
        room.visited = True
        self.enemies = []
        self.projectiles = []
        self.pickups = []
        self.melee_attacks = []
        self.chests = []
        self.boss = None
        self.merchant = None
        self.room_ox = 40
        self.room_oy = 40
        if from_dir == "N":
            self.player.x = self.room_ox + room.w // 2
            self.player.y = self.room_oy + room.h - 40
        elif from_dir == "S":
            self.player.x = self.room_ox + room.w // 2
            self.player.y = self.room_oy + 40
        elif from_dir == "W":
            self.player.x = self.room_ox + room.w - 40
            self.player.y = self.room_oy + room.h // 2
        elif from_dir == "E":
            self.player.x = self.room_ox + 40
            self.player.y = self.room_oy + room.h // 2
        else:
            self.player.x = self.room_ox + room.w // 2
            self.player.y = self.room_oy + room.h - 48
        if room.kind in ("combat", "elite", "miniboss") and not room.cleared:
            self.enemies = EnemyFactory.spawn_for_room(self, room, self.region_id, self.room_ox, self.room_oy)
        elif room.kind == "boss" and not room.cleared:
            self.boss = create_boss(self.region_id,
                                    self.room_ox + room.w // 2, self.room_oy + room.h // 2 - 20,
                                    self, 1.0 + self.region_id * 0.25)
            self.audio.set_music("boss")
            self.notify(self.boss.name, tuple(self.boss.data["color"]))
            self.cam.shake(4, 0.5)
        elif room.kind == "treasure" and not room.cleared:
            for i in range(2):
                self.chests.append(Chest(self.room_ox + room.w // 2 + (i - 0.5) * 40,
                                         self.room_oy + room.h // 2, 1))
            room.cleared = True
        elif room.kind == "shop" and not room.cleared:
            self.merchant = Merchant(self.region_id, self.game.talents.bonus_for("shop_cost"))
            room.cleared = True
        elif room.kind == "heal" and not room.cleared:
            self.pickups.append(Pickup("heart", self.room_ox + room.w // 2, self.room_oy + room.h // 2))
            room.cleared = True
        elif room.kind == "secret" and not room.cleared:
            for i in range(4):
                self.pickups.append(Pickup("coin", self.room_ox + room.w // 2 + (i - 1.5) * 14,
                                          self.room_oy + room.h // 2, 8))
            room.cleared = True
        self.cam.set_bounds(room.w + 80, room.h + 80)
        self.cam.snap_to(self.player.x, self.player.y)

    def room_cleared(self):
        room = self.current_room
        if room and room.kind in ("combat", "elite", "miniboss"):
            return not any(not e.dead for e in self.enemies)
        if room and room.kind == "boss":
            return self.boss is None or self.boss.dead
        return True

    def _check_doors(self):
        room = self.current_room
        if not self.room_cleared():
            return
        p = self.player
        for dir_char, exists in room.doors.items():
            if not exists:
                continue
            dx, dy = room.door_world_pos(dir_char)
            wx = self.room_ox + dx
            wy = self.room_oy + dy
            if math.hypot(p.x - wx, p.y - wy) < 20:
                opp = {"N": "S", "S": "N", "E": "W", "W": "E"}[dir_char]
                delta = {"N": (0, -1), "S": (0, 1), "E": (1, 0), "W": (-1, 0)}[dir_char]
                target = self.dmap.rooms.get((room.gx + delta[0], room.gy + delta[1]))
                if target:
                    self.audio.play("door")
                    self.enter_room(target, from_dir=opp)
                return

    def on_enemy_death(self, enemy, player):
        self.run_stats["kills"] += 1
        gold = self.loot_gen.drop_coin_value(enemy.gold, player.stats.get("gold_mult"))
        n = min(6, max(1, gold // 3))
        per = max(1, gold // n)
        for _ in range(n):
            self.pickups.append(Pickup("coin", enemy.x + random.uniform(-6, 6),
                                       enemy.y + random.uniform(-6, 6), per))
        if random.random() < 0.18 + player.stats.get("loot_mult"):
            r = random.random()
            if r < 0.5:
                self.pickups.append(Pickup("heart", enemy.x, enemy.y))
            elif r < 0.8:
                wid = self.loot_gen.drop_weapon()
                self.pickups.append(Pickup("weapon", enemy.x, enemy.y, wid))
            else:
                rid = self.loot_gen.drop_relic()
                self.pickups.append(Pickup("relic", enemy.x, enemy.y, rid))
        if not any(not e.dead for e in self.enemies):
            if self.current_room.kind in ("combat", "elite", "miniboss"):
                self.current_room.cleared = True
                self.notify("Room cleared!", (140, 220, 140))
                if self.current_room.kind == "elite":
                    self.game.save.data["talent_points"] += 1

    def on_boss_defeated(self, boss):
        self.run_stats["gold"] += boss.gold
        for _ in range(8):
            self.pickups.append(Pickup("coin", boss.x + random.uniform(-20, 20),
                                       boss.y + random.uniform(-20, 20), max(1, boss.gold // 8)))
        rid = self.loot_gen.drop_relic()
        self.pickups.append(Pickup("relic", boss.x, boss.y, rid))
        wid = self.loot_gen.drop_weapon()
        self.pickups.append(Pickup("weapon", boss.x + 20, boss.y, wid))
        self.current_room.cleared = True
        self.notify("BOSS DEFEATED: " + boss.name, (240, 200, 120))
        d = self.game.save.data
        if boss.bid not in d["bosses_discovered"]:
            d["bosses_discovered"].append(boss.bid)
        d["bosses_defeated"] += 1
        d["talent_points"] += 2
        self.game.save.save()
        self.boss_defeat_t = 2.0

    def on_player_death(self):
        if self.defeat:
            return
        self.defeat = True
        self.audio.stop_music()
        self.audio.play("defeat")
        result = {"victory": False, "time": self.run_time, "gold": self.player.coins,
                  "kills": self.run_stats["kills"], "boss": None,
                  "character": self.char_id,
                  "weapons": list(self.run_stats["weapons_found"]),
                  "relics": list(self.run_stats["relics_found"])}
        self.game.save.record_run(result)
        self.game.achievements.check_all()
        self.game.save.save()

    def _advance_region(self):
        if self.region_id >= len(S.REGIONS) - 1:
            # victory!
            self.victory = True
            self.audio.stop_music()
            self.audio.play("victory")
            result = {"victory": True, "time": self.run_time, "gold": self.player.coins,
                      "kills": self.run_stats["kills"],
                      "boss": self.boss.bid if self.boss else None,
                      "character": self.char_id,
                      "weapons": list(self.run_stats["weapons_found"]),
                      "relics": list(self.run_stats["relics_found"])}
            self.game.save.record_run(result)
            new_ach = self.game.achievements.check_all()
            for aid in new_ach:
                from progression.achievements import ACHIEVEMENTS
                self.notify("Achievement: " + ACHIEVEMENTS[aid]["name"], (240, 220, 160))
            self.game.save.save()
        else:
            # next region, new dungeon, keep player state
            self.region_id += 1
            gen = DungeonGenerator(self.region_id, self.seed + self.region_id * 997,
                                   self.game.talents.bonus_for("treasure_rooms"))
            self.dmap = gen.generate()
            self.minimap = Minimap(self.dmap)
            self.enemies = []
            self.projectiles = []
            self.pickups = []
            self.chests = []
            self.boss = None
            self.boss_defeat_t = 0
            self.enter_room(self.dmap.start, from_dir=None)
            self.notify("Entering " + S.REGIONS[self.region_id]["name"], (240, 220, 160))
            self.audio.set_music("dungeon")

    # ---------- input ----------
    def handle_event(self, event):
        if self.map_open:
            self.minimap.handle_event(event)
            if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION, pygame.MOUSEWHEEL):
                return
        if self.victory or self.defeat:
            from scenes.results_scene import ResultsScene
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_SPACE):
                self.game.scenes.replace(ResultsScene(self.game, self.victory, self.run_stats,
                                                      self.run_time, self.player.coins, self.char_id))
            return
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_m, pygame.K_TAB):
                self.map_open = not self.map_open
                self.minimap.open = self.map_open
                if self.map_open:
                    self.minimap.prepare_layout()
                return
            if self.map_open and event.key == pygame.K_ESCAPE:
                self.map_open = False
                self.minimap.open = False
                return
            if self.map_open:
                return
            if event.key == pygame.K_ESCAPE:
                from scenes.pause_scene import PauseScene
                self.game.scenes.push(PauseScene(self.game, self))
            elif event.key == pygame.K_SPACE and not self.player.dead:
                self.player.try_dodge(self.game.input)
            elif event.key == pygame.K_r:
                self.player.start_reload()
            elif event.key == pygame.K_q:
                self.player.activate_skill()
            elif event.key == pygame.K_1:
                self.player.weapon_i = 0
            elif event.key == pygame.K_2:
                if len(self.player.weapons) > 1:
                    self.player.weapon_i = 1
            elif event.key == pygame.K_x:
                self.player.switch_weapon()
            elif event.key == pygame.K_e:
                self._interact()

    def _interact(self):
        p = self.player
        for c in self.chests:
            if not c.opened and math.hypot(p.x - c.x, p.y - c.y) < 24:
                c.opened = True
                self.audio.play("pickup")
                wid = self.loot_gen.drop_weapon()
                self.pickups.append(Pickup("weapon", c.x, c.y - 6, wid))
                for i in range(3):
                    self.pickups.append(Pickup("coin", c.x + (i - 1) * 10, c.y + 6, 10))
                return
        if self.merchant:
            mx = self.room_ox + self.current_room.w // 2
            my = self.room_oy + self.current_room.h // 2
            if math.hypot(p.x - mx, p.y - my) < 60:
                for i, item in enumerate(self.merchant.items):
                    if not item[3] and p.coins >= self.merchant.price(i):
                        ok, msg = self.merchant.buy(i, p, self)
                        if ok:
                            return
                self.notify("Not enough coins", (220, 120, 110))

    # ---------- main update ----------
    def update(self, dt):
        if self.victory or self.defeat:
            return
        if self.map_open:
            return
        self.run_time += dt
        input = self.game.input
        mpos = pygame.mouse.get_pos()
        self.mouse_world = self.cam.screen_to_world(mpos[0] / S.SCALE, mpos[1] / S.SCALE)
        room = self.current_room
        if not self.player.dead:
            self.player.update(dt, input, room, self.room_ox, self.room_oy)
        if not self.player.dead and input.mouse_down(0) and room:
            aim = math.atan2(self.mouse_world[1] - self.player.y,
                             self.mouse_world[0] - self.player.x)
            self.player.fire(aim)
        if getattr(self, "boss_defeat_t", 0) > 0:
            self.boss_defeat_t -= dt
            if self.boss_defeat_t <= 0:
                self._advance_region()
                return
        for e in self.enemies:
            e.update(dt, self.player, room, self.room_ox, self.room_oy)
        self.enemies = [e for e in self.enemies if not e.dead]
        if self.boss and not self.boss.dead:
            self.boss.update(dt, self.player, room, self.room_ox, self.room_oy)
        targets = [e for e in self.enemies if not e.dead]
        if self.boss and not self.boss.dead:
            targets.append(self.boss)
        for pr in self.projectiles:
            pr.update(dt, room, self.room_ox, self.room_oy, targets, self.player)
        self._resolve_projectile_hits(targets)
        self.projectiles = [p for p in self.projectiles if not p.dead]
        self._resolve_melee(dt)
        for pk in self.pickups:
            pk.update(dt, self.player, self)
        self.pickups = [p for p in self.pickups if not p.dead]
        self.cam.follow(self.player.x, self.player.y, dt)
        self.cam.update(dt)
        self.particles.update(dt)
        self.notifs.update(dt)
        if not self.player.dead and room:
            self._check_doors()
        self.interact_prompt = None
        for c in self.chests:
            if not c.opened and math.hypot(self.player.x - c.x, self.player.y - c.y) < 24:
                self.interact_prompt = "Open chest"
        if self.merchant and not self.interact_prompt and room:
            mx = self.room_ox + room.w // 2
            my = self.room_oy + room.h // 2
            if math.hypot(self.player.x - mx, self.player.y - my) < 60:
                self.interact_prompt = "Buy item"

    def _resolve_projectile_hits(self, targets):
        for pr in self.projectiles:
            if pr.dead:
                continue
            if pr.friendly:
                for e in targets:
                    if e.dead or id(e) in pr.hit_targets:
                        continue
                    if math.hypot(e.x - pr.x, e.y - pr.y) < e.radius + pr.radius + 1:
                        pr.hit_targets.add(id(e))
                        e.take_damage(pr.damage, pr.x, pr.y, source=self.player)
                        self._apply_projectile_effect(pr, e)
                        self.particles.burst(pr.x, pr.y, pr.color, 3)
                        if pr.pierce > 0:
                            pr.pierce -= 1
                        else:
                            pr.dead = True
                            break
            else:
                p = self.player
                if not p.dead and math.hypot(p.x - pr.x, p.y - pr.y) < p.radius + pr.radius + 1:
                    p.take_damage(pr.damage, pr.x, pr.y, source=None)
                    pr.dead = True

    def _apply_projectile_effect(self, pr, e):
        if pr.effect in ("burn", "burning_edge"):
            e.status.apply("burn", 2.5, 4)
        elif pr.effect == "slow":
            e.status.apply("slow", 2.0, 0.4 + self.player.stats.get("slow_power", 0))
        elif pr.effect == "poison":
            e.status.apply("poison", 3.0, 3)
        elif pr.effect == "chain":
            best = None
            bd = 90
            for o in self.enemies:
                if o is e or o.dead:
                    continue
                d = math.hypot(o.x - pr.x, o.y - pr.y)
                if d < bd:
                    bd = d
                    best = o
            if best:
                best.take_damage(int(pr.damage * 0.5), pr.x, pr.y, source=self.player)
                self.particles.emit(best.x, best.y, 6, (255, 240, 140), 50, 0.2)

    def _resolve_melee(self, dt):
        for atk in self.melee_attacks:
            atk["t"] -= dt
            if atk["t"] <= 0:
                continue
            for e in self.enemies:
                if e.dead or id(e) in atk["hit"]:
                    continue
                d = math.hypot(e.x - atk["x"], e.y - atk["y"])
                if d < atk["range"] + e.radius:
                    ang = math.atan2(e.y - atk["y"], e.x - atk["x"])
                    diff = abs((ang - atk["angle"] + math.pi) % (2 * math.pi) - math.pi)
                    if diff < 1.1:
                        atk["hit"].add(id(e))
                        e.take_damage(atk["dmg"], atk["x"], atk["y"], source=self.player)
                        self._apply_melee_effect(atk, e)
                        self.audio.play("hit")
            if self.boss and not self.boss.dead and id(self.boss) not in atk["hit"]:
                d = math.hypot(self.boss.x - atk["x"], self.boss.y - atk["y"])
                if d < atk["range"] + self.boss.radius:
                    atk["hit"].add(id(self.boss))
                    self.boss.take_damage(atk["dmg"], atk["x"], atk["y"], source=self.player)
                    self.audio.play("hit")
        self.melee_attacks = [a for a in self.melee_attacks if a["t"] > 0]

    def _apply_melee_effect(self, atk, e):
        if atk["effect"] == "bleed":
            e.status.apply("bleed", 3, 2)
        elif atk["effect"] in ("burning_edge", "burn"):
            e.status.apply("burn", 3, 4)
        elif atk["effect"] == "stun_small" and random.random() < 0.3:
            e.status.apply("stun", 0.4, 1)
        elif atk["effect"] == "vampiric":
            self.player.heal(atk["dmg"] * 0.08)

    # ---------- rendering ----------
    def draw(self, surf):
        room = self.current_room
        if not room:
            return
        am = AssetManager.get()
        tiles = am.tileset(S.REGIONS[self.region_id]["biome"])
        room.render(surf, tiles, self.cam, self.room_ox, self.room_oy)
        # chests
        for c in self.chests:
            c.draw(surf, self.cam)
        # merchant stall
        if self.merchant:
            mx = self.room_ox + room.w // 2 - self.cam.offset[0]
            my = self.room_oy + room.h // 2 - self.cam.offset[1]
            pygame.draw.rect(surf, (120, 90, 60), (mx - 12, my - 6, 24, 12))
            pygame.draw.rect(surf, (180, 60, 60), (mx - 14, my - 10, 28, 5))
            f = am.font(8)
            surf.blit(f.render("SHOP", False, (240, 220, 160)), (mx - 10, my - 18))
        # door highlights
        for d, exists in room.doors.items():
            if exists and self.room_cleared():
                dx, dy = room.door_world_pos(d)
                sx = self.room_ox + dx - self.cam.offset[0]
                sy = self.room_oy + dy - self.cam.offset[1]
                pygame.draw.circle(surf, (240, 220, 160), (sx, sy), 3, 1)
        # pickups
        for pk in self.pickups:
            pk.draw(surf, self.cam)
        # depth-sorted entities: enemies, boss, player, turret
        drawables = []
        for e in self.enemies:
            if not e.dead:
                drawables.append((e.y, e))
        if self.boss and not self.boss.dead:
            drawables.append((self.boss.y, self.boss))
        if self.player.turret:
            drawables.append((self.player.turret.y, self.player.turret))
        if not self.player.dead or self.player.anim == "death":
            drawables.append((self.player.y, self.player))
        drawables.sort(key=lambda t: t[0])
        for _, obj in drawables:
            obj.draw(surf, self.cam)
        # projectiles
        for pr in self.projectiles:
            pr.draw(surf, self.cam)
        # melee arcs
        for atk in self.melee_attacks:
            sx = atk["x"] - self.cam.offset[0]
            sy = atk["y"] - self.cam.offset[1]
            alpha = int(255 * atk["t"] / 0.12)
            arc = pygame.Surface((atk["range"] * 2, atk["range"] * 2), pygame.SRCALPHA)
            pygame.draw.arc(arc, (255, 255, 255, alpha), arc.get_rect(),
                             0, math.pi, 2)
            rot = pygame.transform.rotate(arc, -math.degrees(atk["angle"]) - 90)
            surf.blit(rot, (sx - rot.get_width() // 2, sy - rot.get_height() // 2),
                      special_flags=pygame.BLEND_RGBA_ADD if hasattr(pygame, "BLEND_RGBA_ADD") else 0)
        # particles + damage numbers
        self.particles.draw(surf, self.cam, am.font(9), am.font(11, bold=True))
        # lighting (skip in bright shop/heal rooms)
        if room.kind not in ("shop", "heal", "start"):
            self.lighting.add(self.player.x, self.player.y, 70, 1.0)
            for e in self.enemies:
                if not e.dead:
                    self.lighting.add(e.x, e.y, 26, 0.6)
            if self.boss and not self.boss.dead:
                self.lighting.add(self.boss.x, self.boss.y, 60, 0.9)
            for pr in self.projectiles:
                self.lighting.add(pr.x, pr.y, 14, 0.8)
            self.lighting.render(surf, self.cam, ambient=140)
        # UI layer
        self.hud.draw(surf)
        if self.map_open:
            self.minimap.draw_full(surf, self.current_room)
        self.notifs.draw(surf)
        # death/victory overlays
        if self.defeat or self.victory:
            shade = pygame.Surface((S.INTERNAL_W, S.INTERNAL_H), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 160))
            surf.blit(shade, (0, 0))
            f = am.font(20, bold=True)
            txt = "DEFEATED" if self.defeat else "VICTORY!"
            col = (220, 80, 80) if self.defeat else (240, 220, 120)
            img = f.render(txt, False, col)
            surf.blit(img, (S.INTERNAL_W // 2 - img.get_width() // 2, 140))
            hint = am.font(10).render("Press ENTER to continue", False, S.COL_WHITE)
            surf.blit(hint, (S.INTERNAL_W // 2 - hint.get_width() // 2, 170))






