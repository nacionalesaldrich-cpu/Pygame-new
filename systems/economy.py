"""Economy: merchant inventory generation and purchase logic."""
import random

import settings as S
from engine.asset_manager import AssetManager
from items.loot_generator import LootGenerator, weapon_price, relic_price, heal_price


class Merchant:
    def __init__(self, region_id, shop_discount=0.0):
        self.region = region_id
        self.discount = shop_discount
        gen = LootGenerator(region_id)
        self.items = []  # (kind, payload, price, sold)
        # 2 weapons, 1 relic, 1 heal, 1 utility
        for _ in range(2):
            wid = gen.drop_weapon()
            wd = AssetManager.get().data["weapons"][wid]
            self.items.append(["weapon", wid, weapon_price(wd["rarity"], wd["dmg"]), False])
        rid = gen.drop_relic()
        self.items.append(["relic", rid, relic_price(AssetManager.get().data["relics"][rid]["rarity"]), False])
        self.items.append(["heal", None, heal_price(), False])
        # utility: full ammo or shield charge
        self.items.append(["utility", random.choice(("ammo", "shield")), 20, False])

    def price(self, i, gold_mult=0.0):
        kind, payload, base, sold = self.items[i]
        return max(5, int(base * (1 - self.discount) * (1 + 0.0)))

    def buy(self, i, player, scene):
        if i >= len(self.items) or self.items[i][3]:
            return False, "Sold out"
        price = self.price(i)
        if player.coins < price:
            return False, "Not enough coins"
        kind, payload, _, _ = self.items[i]
        player.coins -= price
        scene.run_stats["coins_spent"] += price
        self.items[i][3] = True
        if kind == "weapon":
            w = player.add_weapon(payload)
            scene.notify("Bought %s" % w.name, S.RARITY_COLORS[w.rarity])
            scene.run_stats["weapons_found"].append(payload)
        elif kind == "relic":
            scene.gain_relic(payload)
            scene.run_stats["relics_found"].append(payload)
        elif kind == "heal":
            player.heal(player.max_hp)
        elif kind == "utility":
            if payload == "ammo":
                for w in player.weapons:
                    w.ammo = player.mag_for(w) if w.mag_size else 0
            else:
                player.shield = max(player.shield, 20)
                player.shield_timer = 0
        scene.audio.play("purchase")
        return True, "Purchased"
