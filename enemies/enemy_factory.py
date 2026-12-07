"""Enemy factory: creates enemies from data with region-based selection."""
import random

import settings as S
from engine.asset_manager import AssetManager
from enemies.enemy import Enemy


class EnemyFactory:
    _data = None

    @classmethod
    def data(cls):
        if cls._data is None:
            cls._data = AssetManager.get().data["enemies"]
        return cls._data

    @classmethod
    def create(cls, eid, x, y, scene, tier_scale=1.0):
        d = cls.data().get(eid)
        if not d:
            return None
        return Enemy(eid, d, x, y, scene, tier_scale)

    @classmethod
    def pool_for_region(cls, region_id):
        """Return enemy ids whose tier is appropriate for the region."""
        tier = S.REGIONS[region_id]["enemy_tier"]
        pool = [eid for eid, d in cls.data().items() if d["tier"] <= tier]
        # prefer enemies near region tier
        near = [eid for eid in pool if cls.data()[eid]["tier"] >= max(0, tier - 2)]
        return near or pool

    @classmethod
    def spawn_for_room(cls, scene, room, region_id, ox, oy):
        """Populate a room with enemies based on its kind. Returns list of enemies."""
        enemies = []
        tier_scale = 1.0 + region_id * 0.35
        if not room.spawn_points:
            return enemies
        pool = cls.pool_for_region(region_id)
        rng = random.Random(room.rid * 31 + 7)
        n = min(len(room.spawn_points), rng.randint(2, 5) + region_id // 2)
        pts = list(room.spawn_points)
        rng.shuffle(pts)
        for (px, py) in pts[:n]:
            eid = rng.choice(pool)
            e = cls.create(eid, ox + px, oy + py, scene, tier_scale)
            if e:
                enemies.append(e)
        # elite room: upgrade one enemy
        if room.kind == "elite" and enemies:
            rng.choice(enemies).make_elite()
        # miniboss room: several elites
        if room.kind == "miniboss":
            for e in enemies[:2]:
                e.make_elite()
        return enemies
