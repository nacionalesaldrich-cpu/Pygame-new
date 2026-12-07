"""Relics: passive pickups that modify player stats for the run."""
import pygame

import settings as S
from engine.asset_manager import AssetManager


class Relic:
    def __init__(self, rid):
        am = AssetManager.get()
        d = am.data["relics"].get(rid)
        if not d:
            raise ValueError("unknown relic %s" % rid)
        self.rid = rid
        self.name = d["name"]
        self.rarity = d["rarity"]
        self.desc = d["desc"]
        self.stats = d["stats"]

    def icon(self, size=14):
        am = AssetManager.get()
        key = ("relic_icon", self.rid)
        if key in am.images:
            return am.images[key]
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        col = S.RARITY_COLORS[self.rarity]
        pygame.draw.circle(surf, col, (size // 2, size // 2), size // 2 - 1)
        pygame.draw.circle(surf, tuple(c * 2 for c in col[:3]) and
                           tuple(min(255, c * 1.4) for c in col), (size // 2, size // 2), size // 2 - 3)
        pygame.draw.circle(surf, (255, 255, 255), (size // 2 - 1, size // 2 - 2), 1)
        am.images[key] = surf
        return surf
