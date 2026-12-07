"""Room: grid-based tile map with obstacles, hazards, decorations, spawn points, doors."""
import random

import settings as S


class Room:
    KINDS = ("start", "combat", "elite", "treasure", "shop", "heal", "secret", "miniboss", "boss")

    def __init__(self, rid, kind, tile_w, tile_h):
        self.rid = rid
        self.kind = kind
        self.tw = tile_w
        self.th = tile_h
        # tile values: 0 floor, 1 wall, 2 wall_top(decor), 3 lava, 4 poison, 5 water, 6 spikes, 7 rubble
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
            self.tiles[y][x] = 0
            self.tiles[y][x + 1] = 0
            if dir_char == "N" and self.th > 3:
                self.tiles[1][x] = 0
                self.tiles[1][x + 1] = 0
        else:
            x = 0 if dir_char == "W" else self.tw - 1
            y = self.th // 2
            self.tiles[y][x] = 0
            self.tiles[y + 1][x] = 0

    def door_world_pos(self, dir_char):
        if dir_char == "N":
            return (self.w // 2, S.TILE // 2)
        if dir_char == "S":
            return (self.w // 2, self.h - S.TILE // 2)
        if dir_char == "W":
            return (S.TILE // 2, self.h // 2)
        return (self.w - S.TILE // 2, self.h // 2)

    def add_obstacles(self, biome, difficulty):
        r = self.rng
        n_obstacles = r.randint(1, 4) if self.kind in ("combat", "elite") else r.randint(0, 2)
        for _ in range(n_obstacles):
            ox = r.randint(3, self.tw - 6)
            oy = r.randint(3, self.th - 6)
            w = r.randint(2, 3)
            h = r.randint(1, 3)
            for yy in range(oy, oy + h):
                for xx in range(ox, ox + w):
                    if 0 < yy < self.th - 1 and 0 < xx < self.tw - 1:
                        self.tiles[yy][xx] = 7 if r.random() < 0.3 else 1

    def add_hazards(self, biome):
        r = self.rng
        hazard_tile = {"caverns": 3, "forest": 4, "catacombs": 6, "citadel": 5,
                       "abyss": 3, "fortress": 3, "entrance": 6}.get(biome, 6)
        for _ in range(r.randint(2, 6)):
            x = r.randint(3, self.tw - 5)
            y = r.randint(3, self.th - 4)
            self.tiles[y][x] = hazard_tile
            if r.random() < 0.4 and x + 1 < self.tw - 3:
                self.tiles[y][x + 1] = hazard_tile

    def add_spawns(self, count):
        r = self.rng
        for _ in range(count):
            x = r.randint(3, self.tw - 4) * S.TILE + S.TILE // 2
            y = r.randint(3, self.th - 4) * S.TILE + S.TILE // 2
            if self.tiles[y // S.TILE][x // S.TILE] == 0:
                self.spawn_points.append((x, y))

    def add_decor(self, biome):
        r = self.rng
        for _ in range(r.randint(3, 8)):
            x = r.randint(2, self.tw - 3)
            y = r.randint(2, self.th - 3)
            if self.tiles[y][x] == 0:
                self.decor.append((x * S.TILE + 8, y * S.TILE + 8,
                                   r.choice(("crack", "bones", "mushroom", "crystal", "rubble"))))

    def tile_at(self, wx, wy, ox, oy):
        tx = int((wx - ox) // S.TILE)
        ty = int((wy - oy) // S.TILE)
        if 0 <= tx < self.tw and 0 <= ty < self.th:
            return self.tiles[ty][tx]
        return 1

    def is_solid(self, wx, wy, ox, oy):
        t = self.tile_at(wx, wy, ox, oy)
        return t in (1, 2, 7)

    def hazard_at(self, wx, wy, ox, oy):
        t = self.tile_at(wx, wy, ox, oy)
        return {3: "lava", 4: "poison", 6: "spikes"}.get(t)

    def break_rubble(self, wx, wy, ox, oy):
        tx = int((wx - ox) // S.TILE)
        ty = int((wy - oy) // S.TILE)
        if 0 <= tx < self.tw and 0 <= ty < self.th and self.tiles[ty][tx] == 7:
            self.tiles[ty][tx] = 0
            return True
        return False

    def render(self, surf, tiles, cam, ox, oy):
        cx, cy = cam.offset
        x0 = max(0, cx // S.TILE - 1)
        x1 = min(self.tw, (cx + S.INTERNAL_W) // S.TILE + 2)
        y0 = max(0, cy // S.TILE - 1)
        y1 = min(self.th, (cy + S.INTERNAL_H) // S.TILE + 2)
        T = S.TILE
        # Paint a dark void and a continuous stone foundation outside the playable
        # room. This makes the room read as a real enclosed space instead of
        # floating tiles against the screen background.
        room_left, room_top = ox - cx, oy - cy
        outer = pygame.Rect(room_left - T, room_top - T,
                            self.w + T * 2, self.h + T * 2)
        pygame.draw.rect(surf, (8, 8, 13), outer)
        pygame.draw.rect(surf, (35, 32, 40), outer, 3)
        pygame.draw.rect(surf, (82, 76, 88),
                         (outer.x + 3, outer.y + 3, outer.w - 6, outer.h - 6), 1)
        lookup = {0: "floor", 1: "wall", 2: "wall_top", 3: "lava", 4: "poison", 5: "water", 7: "wall"}
        for ty in range(y0, y1):
            row = self.tiles[ty]
            for tx in range(x0, x1):
                t = row[tx]
                px, py = tx * T - cx, ty * T - cy
                if t == 6:
                    surf.blit(tiles["floor"], (px, py))
                    surf.fill((180, 180, 190), (px + 2, py + 6, 12, 8))
                    surf.fill((230, 230, 240), (px + 4, py + 2, 2, 6))
                    surf.fill((230, 230, 240), (px + 8, py + 2, 2, 6))
                else:
                    surf.blit(tiles[lookup.get(t, "floor")], (px, py))
                    if t in (1, 2, 7):
                        # Beveled masonry seams and highlights give walls depth.
                        pygame.draw.line(surf, (22, 20, 27), (px, py + T - 1),
                                         (px + T - 1, py + T - 1))
                        pygame.draw.line(surf, (22, 20, 27), (px + T - 1, py),
                                         (px + T - 1, py + T - 1))
                        if t == 2:
                            pygame.draw.line(surf, (174, 166, 180),
                                             (px + 1, py + 1), (px + T - 2, py + 1))
                            pygame.draw.line(surf, (48, 43, 54),
                                             (px + 1, py + T - 3), (px + T - 2, py + T - 3))
                        else:
                            pygame.draw.line(surf, (145, 137, 150),
                                             (px + 2, py + 2), (px + T - 3, py + 2))
                            pygame.draw.rect(surf, (38, 34, 43),
                                             (px + 2, py + 5, T - 4, T - 8), 1)
        for (dx, dy, kind) in self.decor:
            sx, sy = dx - ox - cx, dy - oy - cy
            if -8 < sx < S.INTERNAL_W and -8 < sy < S.INTERNAL_H:
                if kind == "crack":
                    surf.fill((30, 30, 34), (sx, sy, 6, 2))
                    surf.fill((30, 30, 34), (sx + 4, sy + 2, 2, 4))
                elif kind == "bones":
                    surf.fill((210, 205, 190), (sx - 3, sy, 6, 2))
                    surf.fill((210, 205, 190), (sx - 1, sy - 2, 2, 6))
                elif kind == "mushroom":
                    surf.fill((150, 60, 60), (sx, sy, 4, 3))
                    surf.fill((200, 200, 190), (sx + 1, sy + 3, 2, 3))
                elif kind == "crystal":
                    surf.fill((120, 200, 220), (sx, sy - 2, 3, 6))
                    surf.fill((180, 240, 255), (sx, sy - 2, 1, 3))
                elif kind == "rubble":
                    surf.fill((90, 90, 96), (sx - 2, sy, 5, 3))

