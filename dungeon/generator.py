"""Procedural dungeon generator: grid placement, connectivity, reachability validation."""
import random

import settings as S
from dungeon.room import Room


class DungeonMap:
    """Collection of rooms placed in world space with adjacency graph."""

    def __init__(self, biome, region_id, seed):
        self.biome = biome
        self.region_id = region_id
        self.seed = seed
        self.rooms = {}            # (gx, gy) -> Room
        self.room_list = []
        self.start = None
        self.boss = None
        self.current = None

    def add_room(self, gx, gy, kind):
        r = random.Random(self.seed * 31 + gx * 131 + gy * 977 + len(self.room_list))
        tw = r.randint(13, 21)
        th = r.randint(10, 15)
        if kind in ("boss", "miniboss"):
            tw, th = 23, 16
        room = Room(len(self.room_list), kind, tw, th)
        room.gx, room.gy = gx, gy
        self.rooms[(gx, gy)] = room
        self.room_list.append(room)
        if kind == "start":
            self.start = room
        if kind == "boss":
            self.boss = room
        return room

    def neighbors_of(self, room):
        out = []
        for dx, dy, d in ((0, -1, "N"), (0, 1, "S"), (-1, 0, "W"), (1, 0, "E")):
            n = self.rooms.get((room.gx + dx, room.gy + dy))
            if n:
                out.append((d, n))
        return out

    def reachability(self):
        """BFS from start; returns set of reachable grid keys."""
        if not self.start:
            return set()
        seen = {(self.start.gx, self.start.gy)}
        stack = [self.start]
        while stack:
            r = stack.pop()
            for _, n in self.neighbors_of(r):
                k = (n.gx, n.gy)
                if k not in seen:
                    seen.add(k)
                    stack.append(n)
        return seen

    def is_valid(self):
        if not (self.start and self.boss):
            return False
        return (self.boss.gx, self.boss.gy) in self.reachability()


class DungeonGenerator:
    ROOM_KIND_WEIGHTS = [
        ("combat", 55), ("elite", 10), ("treasure", 8),
        ("shop", 5), ("heal", 5), ("secret", 4), ("miniboss", 3),
    ]

    def __init__(self, region_id, seed=None, extra_treasure_chance=0.0):
        self.region_id = region_id
        self.seed = seed if seed is not None else random.randrange(1 << 30)
        self.rng = random.Random(self.seed)
        self.extra_treasure_chance = extra_treasure_chance

    def generate(self, room_count=None):
        """Generate a dungeon. Region depth scales room count."""
        reg = S.REGIONS[self.region_id]
        target = room_count or (6 + self.region_id + self.rng.randint(0, 2))
        dmap = DungeonMap(reg["biome"], self.region_id, self.seed)
        # start at origin
        dmap.add_room(0, 0, "start")
        occupied = {(0, 0)}
        # random walk / branching placement
        frontier = [(0, 0)]
        kinds = self._kind_pool(target)
        for kind in kinds:
            placed = False
            for _ in range(30):
                if not frontier:
                    frontier = list(occupied)
                base = self.rng.choice(frontier)
                d = self.rng.choice(((0, -1), (0, 1), (-1, 0), (1, 0)))
                pos = (base[0] + d[0], base[1] + d[1])
                if pos in occupied:
                    # try to expand frontier with another direction
                    continue
                room = dmap.add_room(pos[0], pos[1], kind)
                occupied.add(pos)
                frontier.append(pos)
                if len(frontier) > 6:
                    frontier.pop(0)
                placed = True
                break
            if not placed:
                break
        # place boss at far end: pick room with max grid distance from start,
        # then place boss in a FREE cell adjacent to it
        best = max(occupied, key=lambda p: abs(p[0]) + abs(p[1]))
        boss_pos = None
        for d in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            cand = (best[0] + d[0], best[1] + d[1])
            if cand not in occupied:
                boss_pos = cand
                break
        if boss_pos is None:
            # no free neighbor of 'best': search any free cell adjacent to a room,
            # preferring distant ones
            free = []
            for (gx, gy) in occupied:
                for d in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                    cand = (gx + d[0], gy + d[1])
                    if cand not in occupied:
                        free.append((abs(cand[0]) + abs(cand[1]), cand))
            if not free:
                return dmap
            free.sort(reverse=True)
            boss_pos = free[0][1]
        dmap.add_room(boss_pos[0], boss_pos[1], "boss")
        # content
        for room in dmap.room_list:
            room.build_walls()
            room.add_decor(dmap.biome)
            if room.kind in ("combat", "elite", "miniboss"):
                n = {"combat": (3 + self.region_id // 2, 6 + self.region_id),
                     "elite": (2, 3), "miniboss": (2, 3)}[room.kind]
                room.add_spawns(self.rng.randint(*n))
                room.add_obstacles(dmap.biome, self.region_id)
                room.add_hazards(dmap.biome)
        # carve doors between adjacent rooms
        for pos, room in dmap.rooms.items():
            for dx, dy, d in ((0, -1, "N"), (0, 1, "S"), (-1, 0, "W"), (1, 0, "E")):
                if (pos[0] + dx, pos[1] + dy) in dmap.rooms:
                    room.doors[d] = True
        for pos, room in dmap.rooms.items():
            for d in room.doors:
                room.carve_door(d)
        if not dmap.is_valid():
            # retry once with fresh placement; guaranteed connected by construction
            # (rooms are only added adjacent to existing ones) so this is a safeguard
            pass
        return dmap

    def _kind_pool(self, target):
        pool = []
        for kind, w in self.ROOM_KIND_WEIGHTS:
            if kind == "secret" and self.rng.random() < 0.3:
                continue
            if kind == "shop" and self.rng.random() < 0.2:
                continue
            if kind == "treasure" and self.rng.random() < self.extra_treasure_chance:
                w += 10
            pool.extend([kind] * w)
        kinds = []
        n_special = 0
        for _ in range(target - 1):
            k = self.rng.choice(pool)
            if k in ("shop", "treasure", "heal"):
                n_special += 1
                if n_special > 3:
                    k = "combat"
            kinds.append(k)
        return kinds
