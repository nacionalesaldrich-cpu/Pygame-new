"""Test support: minimal fake dungeon scene so entities can be tested headless."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import tempfile

import settings as S
from engine.camera import Camera
from effects.particles import ParticleSystem
from dungeon.room import Room
from ui.notifications import Notifications


class FakeAudio:
    def play(self, *a, **k):
        pass

    def stop_music(self):
        pass

    def set_music(self, *a, **k):
        pass


class FakeScene:
    """Provides exactly what Player/Enemy/Boss expect from DungeonScene."""

    def __init__(self, char_id="vanguard"):
        from systems.save_manager import SaveManager
        from progression.talent_tree import TalentTree
        from entities.player import Player
        self.save = SaveManager()
        self.talents = TalentTree(self.save)
        self.audio = FakeAudio()
        self.particles = ParticleSystem()
        self.notifs = Notifications()
        self.cam = Camera(S.INTERNAL_W, S.INTERNAL_H)
        self.relic_stats = []
        self.relic_objects = []
        self.enemies = []
        self.projectiles = []
        self.pickups = []
        self.melee_attacks = []
        self.mouse_world = (0, 0)
        # a real room for collision
        self.room = Room(0, "combat", 15, 12)
        self.room.build_walls()
        self.current_room = self.room
        self.room_ox = 40
        self.room_oy = 40
        self.player = Player(char_id, self.save, self.talents, self)
        self.player.x = self.room_ox + self.room.w // 2
        self.player.y = self.room_oy + self.room.h // 2
        self.player.iframes = 0
        self.run_stats = {"kills": 0, "gold": 0, "weapons_found": [],
                          "relics_found": [], "coins_spent": 0}

    def spawn_projectile(self, x, y, angle, speed, damage, crit, friendly=True,
                         kind="bullet", color=(255, 230, 160), pierce=0,
                         effect="none", homing=False):
        from entities.projectile import Projectile
        p = Projectile(x, y, angle, speed, damage, crit, friendly, kind,
                       color, pierce, effect, homing)
        self.projectiles.append(p)
        return p

    def notify(self, text, color=S.COL_WHITE):
        self.notifs.add(text, color)

    def check_solid(self, x, y):
        return self.room.is_solid(x, y, self.room_ox, self.room_oy)

    def gain_relic(self, rid):
        from items.relics import Relic
        r = Relic(rid)
        self.relic_objects.append(r)
        self.relic_stats.append(r.stats)

    def on_player_death(self):
        pass

    def on_enemy_death(self, enemy, player):
        self.run_stats["kills"] += 1

    def on_boss_defeated(self, boss):
        pass


def make_scene(char_id="vanguard"):
    return FakeScene(char_id)
