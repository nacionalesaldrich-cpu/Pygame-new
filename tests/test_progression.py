"""Progression tests: talents, achievements, unlocks, mastery aggregation."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from harness import init, fresh_save, fresh_talents


def test_talent_prerequisites():
    save = fresh_save(tempfile.mkdtemp())
    tt = fresh_talents(save)
    # no points: cannot buy
    ok, reason = tt.can_purchase("combat_1")
    assert not ok
    save.set("talent_points", 10)
    # buy first rank
    assert tt.purchase("combat_1")
    assert tt.rank("combat_1") == 1
    # combat_2 requires combat_1 rank 1
    assert tt.can_purchase("combat_2")[0]
    assert tt.purchase("combat_2")
    # combat_3 requires combat_2
    ok, _ = tt.can_purchase("combat_3")
    assert ok
    print("test_talent_prerequisites OK")


def test_talent_max_rank():
    save = fresh_save(tempfile.mkdtemp())
    tt = fresh_talents(save)
    save.set("talent_points", 50)
    bought = 0
    while tt.purchase("combat_1"):
        bought += 1
    assert bought == 5, "expected 5 ranks, got %d" % bought
    ok, reason = tt.can_purchase("combat_1")
    assert not ok
    print("test_talent_max_rank OK")


def test_talent_bonus_aggregation():
    save = fresh_save(tempfile.mkdtemp())
    tt = fresh_talents(save)
    save.set("talent_points", 10)
    for _ in range(3):
        assert tt.purchase("combat_1")
    # 3 ranks * 6% = 18%
    assert abs(tt.bonus_for("dmg_mult") - 0.18) < 1e-9
    print("test_talent_bonus_aggregation OK")


def test_achievements():
    save = fresh_save(tempfile.mkdtemp())
    from progression.achievements import AchievementSystem
    ach = AchievementSystem(save)
    # simulate boss discovered
    save.data["bosses_discovered"].append("abyssal_monarch")
    new = ach.check_all()
    assert "dungeon_master" in new, "dungeon_master should unlock"
    assert "dungeon_master" in save.data["achievements"]
    # points granted
    assert save.data["talent_points"] >= 5
    # not re-granted
    new2 = ach.check_all()
    assert "dungeon_master" not in new2
    print("test_achievements OK")


def test_unlocks():
    save = fresh_save(tempfile.mkdtemp())
    from progression.unlocks import is_unlocked, check_unlocks
    # engineer unlocks when rootbound_king defeated
    assert not is_unlocked("engineer", save.data)
    save.data["bosses_discovered"].append("rootbound_king")
    new = check_unlocks(save)
    assert "engineer" in new
    assert is_unlocked("engineer", save.data)
    # shadow at 150 kills
    save2 = fresh_save(tempfile.mkdtemp())
    assert not is_unlocked("shadow", save2.data)
    save2.data["enemies_defeated"] = 150
    assert is_unlocked("shadow", save2.data)
    print("test_unlocks OK")


def main():
    init()
    test_talent_prerequisites()
    test_talent_max_rank()
    test_talent_bonus_aggregation()
    test_achievements()
    test_unlocks()
    print("ALL PROGRESSION TESTS PASSED")


if __name__ == "__main__":
    main()
