"""Room: grid-based tile map with procedural stonework, hazards and biome dressing."""
import random

import pygame
import settings as S


class Room:
    KINDS = ("start", "combat", "elite", "treasure", "shop", "heal", "secret", "miniboss", "boss")

    def __init__(self, rid, kind, tile_w, tile_h):
        self.rid = rid
        self.kind = kind
        self.tw = tile_w
        self.th = tile_h
        # 0 floor, 1 wall, 2 upper wall, 3 lava, 4 poison, 5 water,
        # 6 spikes, 7 breakable rubble.
        self.tiles = [[0] * tile_w for _ in range(tile_h)]
        self.doors = {}
        self.visited = False
        self.cleared = kind in ("start", "treasure", "shop", "heal")
        self.spawn_points = []
        self.decor = []
        self.rng = random.Random(rid * 7919 + 17)

    @property
    def w(self):
        return self.tw * S.TILE

    @property
    def h(self):
        return self.th * S.TILE

    def build_walls(self):
        for x in range(self.tw):
            self.tiles[0][x] = 1
            self.tiles[self.th - 1][x] = 1
        for y in range(self.th):
            self.tiles[y][0] = 1
            self.tiles[y][self.tw - 1] = 1
        for x in range(self.tw):
            self.tiles[1][x] = 2 if self.th > 3 else 1

    def carve_door(self, dir_char):
        if dir_char in ("N", "S"):
            y = 0 if dir_char == "N" else self.th - 1
            x = self.tw // 2
            self.tiles[y][x] = self.tiles[y][x + 1] = 0
            if dir_char == "N" and self.th > 3:
                self.tiles[1][x] = self.tiles[1][x + 1] = 0
        else:
            x = 0 if dir_char == "W" else self.tw - 1
            y = self.th // 2
            self.tiles[y][x] = self.tiles[y + 1][x] = 0

    def door_world_pos(self, dir_char):
        if dir_char == "N":
            return self.w // 2, S.TILE // 2
        if dir_char == "S":
            return self.w // 2, self.h - S.TILE // 2
        if dir_char == "W":
            return S.TILE // 2, self.h // 2
        return self.w - S.TILE // 2, self.h // 2

    def add_obstacles(self, biome, difficulty):
        r = self.rng
        count = r.randint(1, 4) if self.kind in ("combat", "elite") else r.randint(0, 2)
        for _ in range(count):
            ox, oy = r.randint(3, self.tw - 6), r.randint(3, self.th - 6)
            width, height = r.randint(2, 3), r.randint(1, 3)
            for yy in range(oy, oy + height):
                for xx in range(ox, ox + width):
                    if 0 < yy < self.th - 1 and 0 < xx < self.tw - 1:
                        self.tiles[yy][xx] = 7 if r.random() < 0.3 else 1

    def add_hazards(self, biome):
        r = self.rng
        hazard = {"caverns": 3, "forest": 4, "catacombs": 6, "citadel": 5,
                  "abyss": 3, "fortress": 3, "entrance": 6}.get(biome, 6)
        for _ in range(r.randint(2, 6)):
            x, y = r.randint(3, self.tw - 5), r.randint(3, self.th - 4)
            if self.tiles[y][x] == 0:
                self.tiles[y][x] = hazard
                if r.random() < 0.4 and x + 1 < self.tw - 3 and self.tiles[y][x + 1] == 0:
                    self.tiles[y][x + 1] = hazard

    def add_spawns(self, count):
        r = self.rng
        for _ in range(count):
            x = r.randint(3, self.tw - 4) * S.TILE + S.TILE // 2
            y = r.randint(3, self.th - 4) * S.TILE + S.TILE // 2
            if self.tiles[y // S.TILE][x // S.TILE] == 0:
                self.spawn_points.append((x, y))

    def add_decor(self, biome):
        """Seeded room dressing: props are visual only and never alter collision."""
        r = self.rng
        choices = {
            "forest": ("crack", "bones", "mushroom", "mushroom", "rubble", "web"),
            "catacombs": ("crack", "bones", "bones", "rubble", "crystal", "web", "rune"),
            "caverns": ("crack", "crystal", "crystal", "rubble", "bones", "rune"),
            "citadel": ("crack", "crystal", "rubble", "bones", "rune", "chains"),
            "fortress": ("crack", "bones", "rubble", "rubble", "chains", "web"),
            "abyss": ("crack", "crystal", "crystal", "bones", "rune", "web"),
        }.get(biome, ("crack", "bones", "mushroom", "rubble", "web"))

        for _ in range(r.randint(9, 16)):
            x, y = r.randint(2, self.tw - 3), r.randint(2, self.th - 3)
            if self.tiles[y][x] == 0:
                self.decor.append((x * S.TILE + 8, y * S.TILE + 8, r.choice(choices)))

        # Wall torches give the room a readable perimeter and a warm focal glow.
        for y in range(3, self.th - 2, 4):
            for x in (0, self.tw - 1):
                if self.tiles[y][x] in (1, 2):
                    self.decor.append((x * S.TILE + 8, y * S.TILE + 8, "torch"))

        # Important rooms receive a distinct central floor emblem.
        if self.kind in ("start", "treasure", "elite", "miniboss", "boss", "heal"):
            mx, my = self.tw // 2, self.th // 2
            if self.tiles[my][mx] == 0:
                self.decor.append((mx * S.TILE + 8, my * S.TILE + 8, "landmark"))

    def tile_at(self, wx, wy, ox, oy):
        tx, ty = int((wx - ox) // S.TILE), int((wy - oy) // S.TILE)
        if 0 <= tx < self.tw and 0 <= ty < self.th:
            return self.tiles[ty][tx]
        return 1

    def is_solid(self, wx, wy, ox, oy):
        return self.tile_at(wx, wy, ox, oy) in (1, 2, 7)

    def hazard_at(self, wx, wy, ox, oy):
        return {3: "lava", 4: "poison", 6: "spikes"}.get(self.tile_at(wx, wy, ox, oy))

    def break_rubble(self, wx, wy, ox, oy):
        tx, ty = int((wx - ox) // S.TILE), int((wy - oy) // S.TILE)
        if 0 <= tx < self.tw and 0 <= ty < self.th and self.tiles[ty][tx] == 7:
            self.tiles[ty][tx] = 0
            return True
        return False

    def _draw_floor_detail(self, surf, px, py, tx, ty, biome):
        """Deterministic per-cell details: no flicker and no runtime asset dependency."""
        value = (tx * 73856093 ^ ty * 19349663 ^ self.rid * 83492791) & 0xffffffff
        if value % 5 == 0:
            pygame.draw.line(surf, (35, 33, 40), (px + 3, py + 5), (px + 7, py + 6))
            pygame.draw.line(surf, (35, 33, 40), (px + 7, py + 6), (px + 9, py + 10))
        elif value % 5 == 1:
            pygame.draw.rect(surf, (24, 24, 30), (px + (value >> 4) % 11 + 2,
                                                    py + (value >> 9) % 11 + 2, 2, 2))
        if value % 11 == 0:
            accent = {
                "forest": (92, 119, 66), "catacombs": (112, 112, 124),
                "caverns": (130, 67, 58), "citadel": (104, 140, 160),
                "fortress": (126, 91, 67), "abyss": (94, 70, 130),
            }.get(biome, (112, 104, 122))
            pygame.draw.line(surf, accent, (px + 2, py + 13), (px + 5, py + 13))

    def _draw_hazard(self, surf, px, py, tile, tick):
        T = S.TILE
        if tile == 6:
            pygame.draw.rect(surf, (88, 88, 98), (px, py, T, T))
            for sx in (3, 9):
                pygame.draw.polygon(surf, (205, 207, 216),
                                    ((px + sx, py + 13), (px + sx + 2, py + 3), (px + sx + 4, py + 13)))
                pygame.draw.line(surf, (245, 245, 250), (px + sx + 2, py + 4), (px + sx + 2, py + 11))
        elif tile == 3:
            pygame.draw.rect(surf, (104, 38, 25), (px, py, T, T))
            pygame.draw.rect(surf, (190, 69, 27), (px + 1, py + 4, T - 2, 8))
            shift = (tick // 180 + px // T + py // T) % 4
            pygame.draw.line(surf, (255, 177, 66), (px + 2 + shift, py + 9), (px + 8 + shift, py + 6), 2)
            pygame.draw.line(surf, (255, 220, 112), (px + 8 - shift, py + 12), (px + 13 - shift, py + 10))
        elif tile == 4:
            pygame.draw.rect(surf, (34, 72, 38), (px, py, T, T))
            pygame.draw.ellipse(surf, (67, 139, 57), (px + 2, py + 5, 12, 8))
            bubble = (tick // 240 + px // T * 3 + py // T) % 5
            pygame.draw.circle(surf, (145, 211, 94), (px + 4 + bubble * 2, py + 5 - bubble % 2), 1)
        elif tile == 5:
            pygame.draw.rect(surf, (32, 58, 105), (px, py, T, T))
            wave = (tick // 220 + px // T) % 4
            pygame.draw.line(surf, (95, 155, 205), (px + 2 + wave, py + 5), (px + 9 + wave, py + 5), 1)
            pygame.draw.line(surf, (64, 118, 177), (px + 4, py + 11), (px + 12, py + 11), 1)

    def render(self, surf, tiles, cam, ox, oy):
        cx, cy = cam.offset
        T = S.TILE
        # Camera coordinates are world coordinates. Convert them relative to
        # the room origin; this keeps the rendered tiles aligned with collision.
        rel_x, rel_y = cx - ox, cy - oy
        x0 = max(0, rel_x // T - 1)
        x1 = min(self.tw, (rel_x + S.INTERNAL_W) // T + 2)
        y0 = max(0, rel_y // T - 1)
        y1 = min(self.th, (rel_y + S.INTERNAL_H) // T + 2)
        room_left, room_top = ox - cx, oy - cy

        # Dark abyss around the room, framed by a layered stone foundation.
        outer = pygame.Rect(room_left - T, room_top - T, self.w + T * 2, self.h + T * 2)
        pygame.draw.rect(surf, (7, 7, 12), outer)
        pygame.draw.rect(surf, (24, 22, 30), outer, border_radius=2)
        pygame.draw.rect(surf, (66, 60, 72), outer.inflate(-5, -5), 2)
        pygame.draw.rect(surf, (105, 96, 112), outer.inflate(-9, -9), 1)

        biome = getattr(self, "biome", "entrance")
        tick = pygame.time.get_ticks()
        lookup = {0: "floor", 1: "wall", 2: "wall_top", 3: "lava",
                  4: "poison", 5: "water", 7: "wall"}
        for ty in range(y0, y1):
            for tx in range(x0, x1):
                tile = self.tiles[ty][tx]
                px, py = ox + tx * T - cx, oy + ty * T - cy
                if tile in (3, 4, 5, 6):
                    surf.blit(tiles["floor"], (px, py))
                    self._draw_hazard(surf, px, py, tile, tick)
                else:
                    surf.blit(tiles[lookup.get(tile, "floor")], (px, py))
                    if tile == 0:
                        self._draw_floor_detail(surf, px, py, tx, ty, biome)
                    elif tile in (1, 2, 7):
                        # Chunked masonry with bevels, mortar and chipped edges.
                        pygame.draw.line(surf, (20, 18, 25), (px, py + T - 1), (px + T - 1, py + T - 1))
                        pygame.draw.line(surf, (20, 18, 25), (px + T - 1, py), (px + T - 1, py + T - 1))
                        highlight = (174, 166, 180) if tile == 2 else (145, 137, 150)
                        pygame.draw.line(surf, highlight, (px + 2, py + 2), (px + T - 3, py + 2))
                        pygame.draw.rect(surf, (38, 34, 43), (px + 2, py + 5, T - 4, T - 8), 1)
                        if (tx + ty) % 3 == 0:
                            pygame.draw.line(surf, (52, 47, 57), (px + 4, py + 8), (px + 7, py + 10))

        # Room-specific dressing. Decorations are placed only on walkable floor.
        for dx, dy, kind in self.decor:
            sx, sy = dx + ox - cx - 8, dy + oy - cy - 8
            if -10 < sx < S.INTERNAL_W and -10 < sy < S.INTERNAL_H:
                if kind == "crack":
                    pygame.draw.line(surf, (30, 29, 36), (sx, sy + 2), (sx + 5, sy + 4), 1)
                    pygame.draw.line(surf, (30, 29, 36), (sx + 5, sy + 4), (sx + 3, sy + 7), 1)
                elif kind == "bones":
                    pygame.draw.line(surf, (194, 188, 171), (sx - 3, sy), (sx + 3, sy + 2), 2)
                    pygame.draw.circle(surf, (220, 213, 194), (sx - 3, sy), 2)
                    pygame.draw.circle(surf, (220, 213, 194), (sx + 3, sy + 2), 2)
                elif kind == "mushroom":
                    pygame.draw.rect(surf, (202, 190, 158), (sx + 1, sy + 2, 3, 5))
                    pygame.draw.ellipse(surf, (153, 58, 68), (sx - 1, sy - 1, 7, 5))
                    surf.set_at((sx + 1, sy), (244, 207, 176))
                elif kind == "crystal":
                    pygame.draw.polygon(surf, (80, 151, 180), ((sx, sy + 5), (sx + 2, sy - 3), (sx + 5, sy + 5)))
                    pygame.draw.line(surf, (183, 235, 245), (sx + 2, sy - 2), (sx + 2, sy + 3))
                elif kind == "rubble":
                    pygame.draw.polygon(surf, (91, 88, 96), ((sx - 3, sy + 2), (sx, sy - 2), (sx + 3, sy + 2)))
                    pygame.draw.polygon(surf, (65, 62, 71), ((sx + 1, sy + 3), (sx + 4, sy), (sx + 6, sy + 3)))
                elif kind == "web":
                    pygame.draw.line(surf, (105, 108, 119), (sx - 5, sy - 4), (sx + 5, sy + 4), 1)
                    pygame.draw.line(surf, (105, 108, 119), (sx + 5, sy - 4), (sx - 5, sy + 4), 1)
                    pygame.draw.line(surf, (105, 108, 119), (sx - 4, sy), (sx + 4, sy), 1)
                elif kind == "rune":
                    pygame.draw.circle(surf, (68, 58, 83), (sx, sy), 5, 1)
                    pygame.draw.line(surf, (120, 103, 166), (sx, sy - 4), (sx + 3, sy + 3), 1)
                    pygame.draw.line(surf, (120, 103, 166), (sx + 3, sy + 3), (sx - 3, sy + 2), 1)
                    surf.set_at((sx, sy), (184, 157, 224))
                elif kind == "chains":
                    for link in range(3):
                        pygame.draw.ellipse(surf, (77, 79, 88), (sx + link - 2, sy - 4 + link * 3, 4, 5), 1)
                elif kind == "torch":
                    flicker = (pygame.time.get_ticks() // 95 + self.rid * 7 + sx) % 3
                    pygame.draw.rect(surf, (91, 57, 36), (sx - 1, sy - 1, 3, 6))
                    pygame.draw.polygon(surf, (255, 119 + flicker * 12, 42),
                                        ((sx - 3, sy - 2), (sx, sy - 9 - flicker), (sx + 3, sy - 2)))
                    pygame.draw.line(surf, (255, 220, 132), (sx, sy - 6), (sx, sy - 3), 1)
                elif kind == "landmark":
                    pygame.draw.circle(surf, (65, 54, 75), (sx, sy), 12, 1)
                    pygame.draw.circle(surf, (105, 83, 126), (sx, sy), 8, 1)
                    pygame.draw.polygon(surf, (139, 111, 174),
                                        ((sx, sy - 6), (sx + 5, sy), (sx, sy + 6), (sx - 5, sy)))
                    pygame.draw.circle(surf, (218, 192, 245), (sx, sy), 2)

        # Door thresholds are visually distinct and remain open for transitions.
        for direction in self.doors:
            if direction in ("N", "S"):
                dx = self.w // 2 - cx + ox
                dy = (0 if direction == "N" else self.h - T) + oy - cy
                pygame.draw.rect(surf, (32, 26, 27), (dx, dy, T * 2, T))
                pygame.draw.line(surf, (174, 137, 83), (dx + 1, dy + 1), (dx + T * 2 - 2, dy + 1), 1)
            else:
                dx = (0 if direction == "W" else self.w - T) + ox - cx
                dy = self.h // 2 - cy + oy
                pygame.draw.rect(surf, (32, 26, 27), (dx, dy, T, T * 2))
                pygame.draw.line(surf, (174, 137, 83), (dx + 1, dy + 1), (dx + 1, dy + T * 2 - 2), 1)
