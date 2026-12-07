"""Weapon system tests: stats, upgrades, firing, rarity, loot generation."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from harness import init, fresh_save


def test_upgrade_paths():
    from combat.weapons import Weapon
    w = Weapon("scrap_rifle")
    d0, r0, m0, rel0 = w.dmg, w.rate, w.mag_size, w.reload_time
    w.apply_upgrade("dmg")
    w.apply_upgrade("rate")
    w.apply_upgrade("mag")
    w.apply_upgrade("reload")
    assert w.dmg > d0
    assert w.rate > r0
    assert w.mag_size > m0
    assert w.reload_time < rel0
    assert w.level == 4
    assert w.available_upgrades() == ["proj"]
    assert w.apply_upgrade("proj")
    assert w.level == 5
    assert not w.apply_upgrade("proj"), "should cap at MAX upgrades"
    print("test_upgrade_paths OK")


def test_firing_cooldown():
    from combat.weapons import Weapon
    w = Weapon("boar_shotgun")
    assert w.try_fire(0.0)
    w.consume(1.0)
    assert not (w.cooldown <= 0), "cooldown should be set after firing"
    # cooldown expires
    w.cooldown = 0.01
    assert w.try_fire(0.02)
    print("test_firing_cooldown OK")


def test_reload_cycle():
    from combat.weapons import Weapon
    w = Weapon("dusty_revolver")
    # full mag: cannot reload
    assert not w.start_reload()
    # spend all ammo
    w.ammo = 0
    assert w.start_reload()
    assert w.reloading
    # simulate reload completion via the scene-style update path
    w.reload_timer = 0.01
    w.cooldown = 0
    w.try_fire(0.02)  # try_fire advances the reload timer
    assert not w.reloading
    assert w.ammo == w.mag_size
    print("test_reload_cycle OK")


def test_rarity_roll():
    from items.loot_generator import roll_rarity, LootGenerator
    counts = [0] * 5
    for _ in range(2000):
        counts[roll_rarity()] += 1
    assert counts[0] > counts[1] > counts[3], "rarity should decrease with tier"
    assert counts[4] < counts[0]
    # loot bonus shifts upward
    hi = [0] * 5
    for _ in range(2000):
        hi[roll_rarity(2.0)] += 1
    assert hi[2] + hi[3] + hi[4] > counts[2] + counts[3] + counts[4]
    print("test_rarity_roll OK")


def test_loot_drops_valid_ids():
    from items.loot_generator import LootGenerator
    from engine.asset_manager import AssetManager
    am = AssetManager.get()
    gen = LootGenerator(3)
    for _ in range(50):
        wid = gen.drop_weapon()
        assert wid in am.data["weapons"], "bad weapon id %s" % wid
        rid = gen.drop_relic()
        assert rid in am.data["relics"], "bad relic id %s" % rid
    print("test_loot_drops_valid_ids OK")


def test_merchant_inventory():
    from systems.economy import Merchant
    m = Merchant(2)
    assert len(m.items) == 5
    kinds = [i[0] for i in m.items]
    assert "weapon" in kinds and "relic" in kinds and "heal" in kinds
    print("test_merchant_inventory OK")


def main():
    init()
    test_upgrade_paths()
    test_firing_cooldown()
    test_reload_cycle()
    test_rarity_roll()
    test_loot_drops_valid_ids()
    test_merchant_inventory()
    print("ALL WEAPON TESTS PASSED")


if __name__ == "__main__":
    main()
