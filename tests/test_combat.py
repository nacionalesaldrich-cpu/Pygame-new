"""Combat tests: damage math, statuses, projectile behavior, melee, weapons."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from harness import init, fresh_save, fresh_talents


def test_statuses():
    from combat.status_effects import StatusContainer
    sc = StatusContainer()
    sc.apply("burn", 2.0, 5)
    sc.apply("slow", 2.0, 0.4)
    assert sc.has("burn") and sc.has("slow")
    assert sc.speed_mult() == 0.6
    dots = sc.update(0.5)
    burn = [d for k, d in dots if k == "burn"]
    assert abs(burn[0] - 2.5) < 0.01, "burn tick damage wrong"
    for _ in range(10):
        sc.update(0.3)
    assert not sc.has("burn"), "burn should expire"
    sc.apply("stun", 1.0, 1)
    assert sc.has("stun")
    print("test_statuses OK")


def test_weapons():
    from combat.weapons import Weapon
    w = Weapon("dusty_revolver")
    assert w.mag_size == 6
    assert w.reloading is False
    assert w.cooldown <= 0
    # upgrade increases damage
    base = w.dmg
    assert w.apply_upgrade("dmg")
    assert w.dmg > base
    assert w.level == 1
    assert not w.apply_upgrade("dmg"), "duplicate upgrade should fail"
    # melee weapon has no magazine and never reloads
    m = Weapon("rust_blade")
    assert m.mag_size == 0
    assert m.reload_time == 0
    assert not m.reloading
    print("test_weapons OK")


def test_all_weapons_valid():
    from engine.asset_manager import AssetManager
    from combat.weapons import Weapon
    am = AssetManager.get()
    assert len(am.data["weapons"]) >= 20
    for wid in am.data["weapons"]:
        w = Weapon(wid)
        assert w.dmg > 0
        assert w.rate > 0
        if w.mag_size:
            assert w.reload_time >= 0
    print("test_all_weapons_valid OK (%d weapons)" % len(am.data["weapons"]))


def test_player_damage():
    from dungeon_test_support import make_scene
    scene = make_scene()
    p = scene.player
    p.iframes = 0
    p.dodge_t = 0
    hp = p.hp
    p.take_damage(10, p.x, p.y)
    assert p.hp < hp, "player should take damage"
    # iframes block further damage
    hp2 = p.hp
    p.take_damage(10, p.x, p.y)
    assert p.hp == hp2, "iframes should block damage"
    print("test_player_damage OK")


def test_enemy_death_loot():
    from dungeon_test_support import make_scene
    from enemies.enemy_factory import EnemyFactory
    scene = make_scene()
    e = EnemyFactory.create("goblin_warrior", 100, 100, scene)
    e.hp = 1
    scene.enemies.append(e)
    e.take_damage(5, 100, 100, source=scene.player)
    assert e.dead
    assert scene.run_stats["kills"] == 1
    assert len(scene.pickups) > 0, "enemy should drop loot"
    print("test_enemy_death_loot OK")


def main():
    init()
    test_statuses()
    test_weapons()
    test_all_weapons_valid()
    test_player_damage()
    test_enemy_death_loot()
    print("ALL COMBAT TESTS PASSED")


if __name__ == "__main__":
    main()
