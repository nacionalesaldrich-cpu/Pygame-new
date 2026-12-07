"""Pickups: coins, hearts, chests, weapons, and relic drops in the world."""
import math

import pygame

import settings as S


class Pickup:
    """kind: coin, heart, weapon, relic, key"""
    def __init__(self, kind, x, y, payload=None):
        self.kind = kind
        self.x = x
        self.y = y
        self.payload = payload  # weapon id or relic id
        self.t = 0.0
        self.dead = False
        self.vy = -40
        self.landed = False

    def update(self, dt, player, scene):
        self.t += dt
        if not self.landed:
            self.y += self.vy * dt
            self.vy += 300 * dt
            if self.vy > 0:
                self.landed = True
                self.y = int(self.y)
        # magnet coins
        d = math.hypot(player.x - self.x, player.y - self.y)
        if d < 40 and self.kind == "coin":
            self.x += (player.x - self.x) * 6 * dt
            self.y += (player.y - self.y) * 6 * dt
        if d < player.radius + 6:
            self.collect(player, scene)
            self.dead = True

    def collect(self, player, scene):
        if self.kind == "coin":
            val = self.payload or 1
            player.coins += val
            scene.audio.play("coin")
            scene.particles.emit(self.x, self.y, 4, (240, 190, 70), 40, 0.3)
        elif self.kind == "heart":
            player.heal(25)
            scene.audio.play("pickup")
        elif self.kind == "weapon":
            w = player.add_weapon(self.payload)
            scene.audio.play("pickup")
            scene.notify("Picked up %s" % w.name)
            scene.run_stats["weapons_found"].append(self.payload)
        elif self.kind == "relic":
            scene.gain_relic(self.payload)
            scene.audio.play("levelup")
            scene.run_stats["relics_found"].append(self.payload)

    def draw(self, surf, cam):
        bob = int(math.sin(self.t * 3) * 2)
        sx, sy = cam.world_to_screen(self.x, self.y + (bob if self.landed else 0))
        if self.kind == "coin":
            pygame.draw.circle(surf, (240, 190, 70), (sx, sy - 4), 3)
            pygame.draw.circle(surf, (255, 230, 140), (sx, sy - 5), 1)
        elif self.kind == "heart":
            r = 3
            for dx in (-2, 2):
                pygame.draw.circle(surf, (230, 70, 80), (sx + dx, sy - 5), r)
            pygame.draw.polygon(surf, (230, 70, 80), [(sx - 5, sy - 4), (sx + 5, sy - 4), (sx, sy + 2)])
        elif self.kind == "weapon":
            am = __import__("engine.asset_manager", fromlist=["AssetManager"]).AssetManager.get()
            from engine.asset_manager import AssetManager as AM
            wd = AM.get().data["weapons"][self.payload]
            icon = AM.get().weapon_icon(self.payload, wd["cat"], wd["rarity"])
            surf.blit(icon, (sx - 7, sy - 10))
            pygame.draw.rect(surf, S.RARITY_COLORS[wd["rarity"]], (sx - 8, sy - 12, 16, 1))
        elif self.kind == "relic":
            from items.relics import Relic
            r = Relic(self.payload)
            icon = r.icon(12)
            surf.blit(icon, (sx - 6, sy - 10))


class Chest:
    """Interactive container; E to open, drops loot."""
    def __init__(self, x, y, tier=0):
        self.x = x
        self.y = y
        self.opened = False
        self.tier = tier

    def draw(self, surf, cam):
        sx, sy = cam.world_to_screen(self.x, self.y)
        col = (150, 100, 60) if self.tier == 0 else S.RARITY_COLORS[min(2, self.tier)]
        pygame.draw.rect(surf, col, (sx - 7, sy - 6, 14, 10))
        pygame.draw.rect(surf, (90, 60, 40), (sx - 7, sy - 2, 14, 2))
        if self.opened:
            pygame.draw.rect(surf, (60, 40, 28), (sx - 7, sy - 12, 14, 5))
        else:
            pygame.draw.rect(surf, (220, 180, 90), (sx - 2, sy - 7, 4, 4))
