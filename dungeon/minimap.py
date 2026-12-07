"""Minimap: small dungeon overview in HUD showing visited/adjacent rooms by kind."""
import pygame

import settings as S

KIND_COLORS = {
    "start": (140, 200, 140), "combat": (110, 110, 120), "elite": (200, 140, 90),
    "treasure": (240, 200, 80), "shop": (90, 180, 230), "heal": (150, 240, 150),
    "secret": (170, 120, 220), "miniboss": (230, 90, 120), "boss": (230, 60, 60),
}
KIND_ICONS = {
    "treasure": "$", "shop": "S", "heal": "+", "boss": "!", "start": "o",
    "secret": "?", "miniboss": "E", "elite": "e", "combat": "",
}


class Minimap:
    CELL = 7
    GAP = 2

    def __init__(self, dmap):
        self.dmap = dmap

    def draw(self, surf, x, y, current_room):
        keys = self.dmap.rooms.keys()
        minx = min(k[0] for k in keys)
        miny = min(k[1] for k in keys)
        seen = set()
        # show current room and adjacent + visited
        for room in self.dmap.room_list:
            if room.visited:
                seen.add((room.gx, room.gy))
                for _, n in self.dmap.neighbors_of(room):
                    seen.add((n.gx, n.gy))
        for (gx, gy) in sorted(seen):
            room = self.dmap.rooms.get((gx, gy))
            if not room:
                continue
            sx = x + (gx - minx) * (self.CELL + self.GAP)
            sy = y + (gy - miny) * (self.CELL + self.GAP)
            col = KIND_COLORS.get(room.kind, (100, 100, 100))
            rect = (sx, sy, self.CELL, self.CELL)
            pygame.draw.rect(surf, (20, 20, 26), (sx - 1, sy - 1, self.CELL + 2, self.CELL + 2))
            if room is current_room:
                pygame.draw.rect(surf, (255, 255, 255), (sx - 2, sy - 2, self.CELL + 4, self.CELL + 4), 1)
            pygame.draw.rect(surf, col if room.visited or room is current_room else (70, 70, 80), rect)
            if not room.visited and room is not current_room:
                # unexplored: dim
                s = pygame.Surface((self.CELL, self.CELL), pygame.SRCALPHA)
                s.fill((0, 0, 0, 110))
                surf.blit(s, (sx, sy))
