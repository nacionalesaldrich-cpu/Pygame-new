"""Rarity helpers and loot generation."""
import random

import settings as S
from engine.asset_manager import AssetManager

# loot weight per rarity (index = rarity 0..4)
RARITY_WEIGHTS = [50, 30, 14, 5, 1]


def roll_rarity(bonus=0.0, rng=None):
    rng = rng or random
    w = list(RARITY_WEIGHTS)
    # bonus shifts weight toward higher rarities
    for i in range(1, 5):
        w[i] = max(1, int(w[i] * (1 + bonus * i)))
    total = sum(w)
    r = rng.uniform(0, total)
    acc = 0
    for i, wi in enumerate(w):
        acc += wi
        if r <= acc:
            return i
    return 0


class LootGenerator:
    def __init__(self, region_id, loot_bonus=0.0):
        self.region = region_id
        self.bonus = loot_bonus

    def weapon_pool(self, rarity):
        am = AssetManager.get()
        return [wid for wid, d in am.data["weapons"].items()
                if d["rarity"] == rarity and d.get("cat") in ("pistol", "rifle", "shotgun", "sniper", "magic", "melee")]

    def drop_weapon(self, rng=None):
        rng = rng or random
        # region gates max rarity a bit
        max_r = min(4, 1 + self.region // 2 + 2)
        for _ in range(12):
            r = min(roll_rarity(self.bonus, rng), max_r)
            pool = self.weapon_pool(r)
            if pool:
                return rng.choice(pool)
        return "rust_blade"

    def drop_relic(self, rng=None):
        rng = rng or random
        am = AssetManager.get()
        # relics have their own rarity
        relics = am.data["relics"]
        items = list(relics.items())
        w = []
        for rid, d in items:
            base = {0: 50, 1: 30, 2: 20, 3: 8, 4: 3}[d["rarity"]]
            w.append(max(1, int(base * (1 + self.bonus * (d["rarity"] + 1)))))
        total = sum(w)
        r = rng.uniform(0, total)
        acc = 0
        for (rid, d), wi in zip(items, w):
            acc += wi
            if r <= acc:
                return rid
        return items[0][0]

    def drop_coin_value(self, base_gold, gold_mult=0.0):
        return max(1, int(base_gold * (1 + gold_mult)))


def weapon_price(rarity, dmg):
    return int((30 + rarity * 45 + dmg) * (0.9 + random.uniform(0, 0.25)))


def relic_price(rarity):
    return int(60 + rarity * 55)


def heal_price():
    return 25
