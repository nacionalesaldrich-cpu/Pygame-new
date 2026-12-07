"""Asset manager: loading, caching, and procedural pixel-art generation."""
import os
import math
import random
import json
import logging

import pygame

import settings as S


def _shade(color, f):
    return tuple(max(0, min(255, int(c * f))) for c in color)


class AssetManager:
    _instance = None

    def __init__(self):
        self.images = {}
        self.fonts = {}
        self.data = {}
        self._load_data()

    @classmethod
    def get(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _load_json(self, name):
        path = os.path.join(S.DATA_DIR, name + ".json")
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("expected a JSON object at the top level")
            return data
        except (OSError, ValueError) as exc:
            # These data files define the playable content. Failing loudly here
            # is more useful than allowing a later, unrelated KeyError in-game.
            raise RuntimeError(
                f"Unable to load required game data '{path}': {exc}"
            ) from exc

    def _load_data(self):
        for key in ("characters", "weapons", "enemies", "bosses", "relics", "talents"):
            self.data[key] = self._load_json(key)

    def font(self, size, bold=False):
        key = (size, bold)
        if key not in self.fonts:
            try:
                self.fonts[key] = pygame.font.SysFont(S.FONT_NAME, size, bold=bold)
            except Exception:
                self.fonts[key] = pygame.font.Font(None, size + 4)
        return self.fonts[key]

    def character_frames(self, char_id, color):
        key = ("char", char_id)
        if key in self.images:
            return self.images[key]
        dark = _shade(color, 0.45)
        light = _shade(color, 1.35)
        skin = (232, 190, 150)

        def make(fn):
            surf = pygame.Surface((16, 16), pygame.SRCALPHA)
            fn(surf)
            return surf

        def body(surf, leg_phase=0, arm=0, lean=0):
            pygame.draw.ellipse(surf, (0, 0, 0, 60), (4, 13, 8, 3))
            pygame.draw.rect(surf, dark, (6 + leg_phase, 11, 2, 4))
            pygame.draw.rect(surf, dark, (9 - leg_phase, 11, 2, 4))
            pygame.draw.rect(surf, color, (5 + lean, 6, 6, 6))
            pygame.draw.rect(surf, dark, (5 + lean, 10, 6, 2))
            pygame.draw.rect(surf, skin, (5 + lean, 2, 6, 5))
            pygame.draw.rect(surf, dark, (5 + lean, 2, 6, 2))
            surf.set_at((7 + lean, 5), (20, 20, 30))
            surf.set_at((9 + lean, 5), (20, 20, 30))
            pygame.draw.rect(surf, light, (10 + lean + arm, 7, 2, 3))
            return surf

        frames = {
            "idle": [make(lambda s: body(s)), make(lambda s: body(s, 0, 0, 1))],
            "walk": [
                make(lambda s: body(s, 0, 0)),
                make(lambda s: body(s, 1, 1)),
                make(lambda s: body(s, 0, 0)),
                make(lambda s: body(s, -1, -1)),
            ],
            "attack": [make(lambda s: body(s, 0, 3)), make(lambda s: body(s, 0, 4))],
            "hurt": [make(lambda s: body(s, 0, -1))],
        }
        d = make(lambda s: body(s, 2, 2, 3))
        d.set_alpha(140)
        frames["dodge"] = [d]
        frames["death"] = []
        for i in range(4):
            def dn(s, i=i):
                s.fill((0, 0, 0, 0))
                pygame.draw.ellipse(s, (0, 0, 0, 60), (4, 14, 8, 2))
                pygame.draw.ellipse(s, color, (4, 14 - i, 8, max(1, 12 - i * 3)))
                if i >= 2:
                    pygame.draw.ellipse(s, dark, (3, 13, 10, 3))
            frames["death"].append(make(dn))
        self.images[key] = frames
        return frames

    def character_portrait(self, char_id, color, size=48):
        key = ("portrait", char_id)
        if key in self.images:
            return self.images[key]
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        dark = _shade(color, 0.45)
        skin = (232, 190, 150)
        sc = size / 16
        pygame.draw.rect(surf, (26, 28, 36), (0, 0, size, size))
        pygame.draw.rect(surf, dark, (0, 0, size, int(3 * sc)))
        pygame.draw.rect(surf, skin, (int(3 * sc), int(3 * sc), int(10 * sc), int(8 * sc)))
        pygame.draw.rect(surf, dark, (int(3 * sc), int(3 * sc), int(10 * sc), int(3 * sc)))
        pygame.draw.rect(surf, (20, 20, 30), (int(5 * sc), int(7 * sc), 2, 2))
        pygame.draw.rect(surf, (20, 20, 30), (int(9 * sc), int(7 * sc), 2, 2))
        pygame.draw.rect(surf, color, (int(2 * sc), int(12 * sc), int(12 * sc), int(4 * sc)))
        self.images[key] = surf
        return surf

    def enemy_frames(self, enemy_id, color, size):
        key = ("enemy", enemy_id)
        if key in self.images:
            return self.images[key]
        dark = _shade(color, 0.5)
        light = _shade(color, 1.3)
        s = max(12, size * 2)

        def make(fn):
            surf = pygame.Surface((s, s), pygame.SRCALPHA)
            fn(surf)
            return surf

        def blob(surf, bob=0, eyes=True):
            cx = s // 2
            r = size
            cy = s // 2 + bob
            pygame.draw.ellipse(surf, (0, 0, 0, 60), (cx - r, cy + r - 3, r * 2, 4))
            pygame.draw.circle(surf, color, (cx, cy), r)
            pygame.draw.circle(surf, dark, (cx - r // 2, cy + r // 3), max(1, r // 3))
            pygame.draw.circle(surf, light, (cx - r // 3, cy - r // 3), max(1, r // 4))
            if eyes:
                er = max(1, r // 5)
                pr = max(1, r // 8)
                for ex in (-r // 3, r // 3):
                    pygame.draw.circle(surf, (250, 240, 220), (cx + ex, cy - 2), er)
                    pygame.draw.circle(surf, (30, 20, 20), (cx + ex, cy - 2), pr)

        frames = {
            "idle": [make(lambda s: blob(s, 0)), make(lambda s: blob(s, -1))],
            "walk": [make(lambda s: blob(s, 0)), make(lambda s: blob(s, -1)),
                     make(lambda s: blob(s, 0)), make(lambda s: blob(s, 1))],
            "attack": [make(lambda s: blob(s, -1)), make(lambda s: blob(s, 1))],
        }
        self.images[key] = frames
        return frames

    def boss_sprite(self, boss_id, color, size):
        key = ("boss", boss_id)
        if key in self.images:
            return self.images[key]
        s = size * 2 + 16
        surf = pygame.Surface((s, s), pygame.SRCALPHA)
        dark = _shade(color, 0.5)
        light = _shade(color, 1.35)
        cx, cy = s // 2, s // 2
        pygame.draw.ellipse(surf, (0, 0, 0, 70), (cx - size, cy + size - 6, size * 2, 8))
        pygame.draw.circle(surf, color, (cx, cy), size)
        pygame.draw.circle(surf, dark, (cx, cy), size, 2)
        for ang in (-0.7, 0.7):
            hx = cx + int(math.cos(ang) * size * 1.1)
            hy = cy - int(math.sin(ang) * size * 0.9)
            pygame.draw.polygon(surf, light, [(hx, hy), (hx + 4, hy - 8), (hx + 8, hy)])
        for ex in (-size // 3, size // 3):
            pygame.draw.circle(surf, (255, 230, 120), (cx + ex, cy - size // 4), size // 6)
            pygame.draw.circle(surf, (120, 40, 10), (cx + ex, cy - size // 4), size // 10)
        pygame.draw.rect(surf, dark, (cx - size // 2, cy + size // 5, size, size // 4), border_radius=2)
        for i in range(5):
            pygame.draw.rect(surf, (240, 235, 220), (cx - size // 2 + 2 + i * (size // 5), cy + size // 5, 3, size // 5))
        self.images[key] = surf
        return surf

    def weapon_icon(self, wid, cat, rarity):
        key = ("wicon", wid)
        if key in self.images:
            return self.images[key]
        surf = pygame.Surface((14, 14), pygame.SRCALPHA)
        col = S.RARITY_COLORS[rarity]
        steel = (170, 175, 185)
        if cat == "melee":
            pygame.draw.line(surf, steel, (3, 11), (11, 3), 2)
            pygame.draw.line(surf, _shade(steel, 1.3), (3, 11), (11, 3), 1)
            pygame.draw.line(surf, (120, 80, 40), (2, 10), (4, 12), 3)
            pygame.draw.line(surf, col, (1, 12), (5, 8), 2)
        else:
            pygame.draw.rect(surf, (70, 72, 80), (2, 6, 10, 4))
            pygame.draw.rect(surf, (50, 52, 60), (2, 9, 3, 4))
            if cat == "sniper":
                pygame.draw.rect(surf, (90, 92, 100), (1, 7, 12, 2))
            if cat == "shotgun":
                pygame.draw.rect(surf, (90, 92, 100), (11, 6, 3, 4))
            if cat == "magic":
                pygame.draw.circle(surf, col, (11, 8), 3)
                pygame.draw.circle(surf, (255, 255, 255), (10, 7), 1)
            else:
                pygame.draw.rect(surf, col, (5, 5, 2, 2))
        self.images[key] = surf
        return surf

    def projectile(self, kind, color):
        key = ("proj", kind, color)
        if key in self.images:
            return self.images[key]
        if kind == "magic":
            r = 3
            surf = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
            c = surf.get_rect().center
            pygame.draw.circle(surf, color, c, r)
            pygame.draw.circle(surf, _shade(color, 1.6), c, r - 1)
            pygame.draw.circle(surf, (255, 255, 255), c, 1)
        else:
            surf = pygame.Surface((6, 3), pygame.SRCALPHA)
            pygame.draw.rect(surf, (255, 235, 180), (0, 0, 5, 2), border_radius=1)
            pygame.draw.rect(surf, color, (0, 0, 2, 2), border_radius=1)
        self.images[key] = surf
        return surf

    def tileset(self, biome_id):
        key = ("tiles", biome_id)
        if key in self.images:
            return self.images[key]
        palettes = {
            "entrance": {"floor": (72, 66, 78), "floor2": (64, 58, 70), "wall": (98, 92, 110), "wall_top": (120, 114, 132), "accent": (140, 130, 150)},
            "forest": {"floor": (58, 74, 48), "floor2": (50, 66, 42), "wall": (66, 48, 36), "wall_top": (90, 66, 48), "accent": (110, 160, 80)},
            "catacombs": {"floor": (58, 58, 64), "floor2": (50, 50, 56), "wall": (84, 80, 90), "wall_top": (108, 104, 114), "accent": (150, 150, 160)},
            "caverns": {"floor": (74, 46, 46), "floor2": (66, 40, 40), "wall": (96, 44, 44), "wall_top": (126, 60, 56), "accent": (240, 120, 80)},
            "citadel": {"floor": (62, 74, 86), "floor2": (54, 66, 78), "wall": (78, 92, 108), "wall_top": (104, 122, 140), "accent": (150, 210, 240)},
            "fortress": {"floor": (66, 60, 58), "floor2": (58, 52, 50), "wall": (88, 78, 72), "wall_top": (112, 100, 92), "accent": (240, 130, 60)},
            "abyss": {"floor": (40, 36, 56), "floor2": (34, 30, 50), "wall": (58, 48, 84), "wall_top": (80, 66, 112), "accent": (150, 100, 220)},
        }
        pal = palettes.get(biome_id, palettes["entrance"])
        T = S.TILE
        tiles = {}
        floor = pygame.Surface((T, T))
        floor.fill(pal["floor"])
        rng = random.Random(biome_id if isinstance(biome_id, str) else str(biome_id))
        for _ in range(6):
            x, y = rng.randrange(T), rng.randrange(T)
            pygame.draw.rect(floor, pal["floor2"], (x, y, 2, 2))
        tiles["floor"] = floor
        wall = pygame.Surface((T, T))
        wall.fill(pal["wall"])
        for y in (0, T - 2):
            pygame.draw.line(wall, pal["accent"], (0, y), (T, y))
        for x in range(0, T, 8):
            pygame.draw.line(wall, _shade(pal["wall"], 0.8), (x, 0), (x, T))
        tiles["wall"] = wall
        wt = pygame.Surface((T, T))
        wt.fill(pal["wall_top"])
        pygame.draw.line(wt, _shade(pal["wall_top"], 1.25), (0, 0), (T, 0))
        pygame.draw.line(wt, _shade(pal["wall"], 0.7), (0, T - 1), (T, T - 1))
        tiles["wall_top"] = wt
        lava = pygame.Surface((T, T))
        lava.fill((200, 90, 30))
        for _ in range(8):
            x, y = rng.randrange(T - 4), rng.randrange(T - 4)
            pygame.draw.rect(lava, (250, 180, 60), (x, y, 3, 2))
        tiles["lava"] = lava
        poison = pygame.Surface((T, T))
        poison.fill((60, 110, 50))
        for _ in range(6):
            x, y = rng.randrange(T - 4), rng.randrange(T - 4)
            pygame.draw.rect(poison, (110, 200, 90), (x, y, 3, 2))
        tiles["poison"] = poison
        water = pygame.Surface((T, T))
        water.fill((50, 80, 140))
        pygame.draw.line(water, (90, 130, 190), (0, 4), (T, 4))
        tiles["water"] = water
        self.images[key] = tiles
        return tiles


