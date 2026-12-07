"""Seeded procedural dungeon generator with guaranteed room placement and connectivity."""
import random

import settings as S
from dungeon.room import Room


class DungeonMap:
    """Collection of procedurally placed rooms with an adjacency graph."""

    def __init__(self, biome, region_id, seed):
        self.biome = biome
        self.region_id = region_id
        self.seed = seed
        self.rooms = {}
        self.room_list = []
        self.start = None
        self.boss = None
        self.current = None

    def add_room(self, gx, gy, kind):
        rng = random.Random(self.seed * 31 + gx * 131 + gy * 977 + len(self.room_list))
        tw, th = rng.randint(13, 21), rng.randint(10, 15)
        if kind in ("boss", "miniboss"):
            tw, th = 23, 16
        room = Room(len(self.room_list), kind, tw, th)
        room.gx, room.gy = gx, gy
        room.biome = self.biome
        room.rng = random.Random(self.seed * 7919 + gx * 104729 + gy * 13007 + room.rid)
        self.rooms[(gx, gy)] = room
        self.room_list.append(room)
        if kind == "start":
            self.start = room
        elif kind == "boss":
            self.boss = room
        return room

    def neighbors_of(self, room):
        out = []
        for dx, dy, direction in ((0, -1, "N"), (0, 1, "S"), (-1, 0, "W"), (1, 0, "E")):
            neighbor = self.rooms.get((room.gx + dx, room.gy + dy))
            if neighbor:
                out.append((direction, neighbor))
        return out

    def reachability(self):
        if not self.start:
            return set()
        seen = {(self.start.gx, self.start.gy)}
        stack = [self.start]
        while stack:
            room = stack.pop()
            for _, neighbor in self.neighbors_of(room):
                key = (neighbor.gx, neighbor.gy)
                if key not in seen:
                    seen.add(key)
                    stack.append(neighbor)
        return seen

    def is_valid(self):
        return bool(self.start and self.boss and
                    (self.boss.gx, self.boss.gy) in self.reachability())


class DungeonGenerator:
    ROOM_KIND_WEIGHTS = [
        ("combat", 55), ("elite", 10), ("treasure", 8),
        ("shop", 5), ("heal", 5), ("secret", 4), ("miniboss", 3),
    ]

    DIRECTIONS = ((0, -1, "N"), (0, 1, "S"), (-1, 0, "W"), (1, 0, "E"))

    def __init__(self, region_id, seed=None, extra_treasure_chance=0.0):
        self.region_id = region_id
        self.seed = seed if seed is not None else random.randrange(1 << 30)
        self.rng = random.Random(self.seed)
        self.extra_treasure_chance = extra_treasure_chance

    def _available_expansions(self, occupied):
        options = []
        for gx, gy in occupied:
            for dx, dy, _ in self.DIRECTIONS:
                candidate = (gx + dx, gy + dy)
                if candidate not in occupied:
                    options.append(candidate)
        # A set removes duplicate candidates where two frontier rooms touch it.
        return list(set(options))

    def generate(self, room_count=None):
        """Generate a new seeded floor; every generated room connects to the floor."""
        region = S.REGIONS[self.region_id]
        target = room_count if room_count is not None else 6 + self.region_id + self.rng.randint(0, 2)
        target = max(2, int(target))
        dmap = DungeonMap(region["biome"], self.region_id, self.seed)
        dmap.add_room(0, 0, "start")
        occupied = {(0, 0)}

        # Grow a branching layout. Selecting from all open neighboring cells
        # avoids the old frontier failure that could silently stop early.
        for kind in self._kind_pool(target):
            options = self._available_expansions(occupied)
            if not options:
                break
            # Favor expansion from the outer edge while retaining seeded variety.
            self.rng.shuffle(options)
            options.sort(key=lambda p: abs(p[0]) + abs(p[1]), reverse=True)
            if len(options) > 4:
                candidate = self.rng.choice(options[:max(4, len(options) // 2)])
            else:
                candidate = options[0]
            dmap.add_room(candidate[0], candidate[1], kind)
            occupied.add(candidate)

        # Place the boss beyond the most distant existing room.
        farthest = max(occupied, key=lambda p: (abs(p[0]) + abs(p[1]), p[0], p[1]))
        boss_options = [(farthest[0] + dx, farthest[1] + dy)
                        for dx, dy, _ in self.DIRECTIONS
                        if (farthest[0] + dx, farthest[1] + dy) not in occupied]
        if not boss_options:
            boss_options = self._available_expansions(occupied)
        if boss_options:
            boss_pos = max(boss_options, key=lambda p: abs(p[0]) + abs(p[1]))
            dmap.add_room(boss_pos[0], boss_pos[1], "boss")
            occupied.add(boss_pos)

        # Build each room's tiles and procedural content from its own seeded RNG.
        for room in dmap.room_list:
            room.build_walls()
            room.add_decor(dmap.biome)
            if room.kind in ("combat", "elite", "miniboss"):
                counts = {
                    "combat": (3 + self.region_id // 2, 6 + self.region_id),
                    "elite": (2, 3), "miniboss": (2, 3),
                }
                room.add_spawns(self.rng.randint(*counts[room.kind]))
                room.add_obstacles(dmap.biome, self.region_id)
                room.add_hazards(dmap.biome)

        # Every neighboring pair receives matching open doorways.
        for position, room in dmap.rooms.items():
            for dx, dy, direction in self.DIRECTIONS:
                if (position[0] + dx, position[1] + dy) in dmap.rooms:
                    room.doors[direction] = True
        for room in dmap.room_list:
            for direction in room.doors:
                room.carve_door(direction)

        return dmap

    def _kind_pool(self, target):
        pool = []
        for kind, weight in self.ROOM_KIND_WEIGHTS:
            if kind == "secret" and self.rng.random() < 0.3:
                continue
            if kind == "shop" and self.rng.random() < 0.2:
                continue
            if kind == "treasure" and self.rng.random() < self.extra_treasure_chance:
                weight += 10
            pool.extend([kind] * weight)
        kinds = []
        special_count = 0
        for _ in range(target - 1):
            kind = self.rng.choice(pool)
            if kind in ("shop", "treasure", "heal"):
                special_count += 1
                if special_count > 3:
                    kind = "combat"
            kinds.append(kind)
        return kinds
