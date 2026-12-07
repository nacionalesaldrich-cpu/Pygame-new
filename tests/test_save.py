"""Save system tests: round-trip persistence, corruption tolerance, run recording."""
import os
import sys
import tempfile
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from harness import init, fresh_save


def test_roundtrip():
    tmp = tempfile.mkdtemp()
    save = fresh_save(tmp)
    save.data["talent_points"] = 7
    save.data["weapons_discovered"].append("void_cannon")
    assert save.save()
    # new instance loads from same file
    save2 = fresh_save(tmp)
    assert save2.data["talent_points"] == 7
    assert "void_cannon" in save2.data["weapons_discovered"]
    print("test_roundtrip OK")


def test_corruption_falls_back():
    tmp = tempfile.mkdtemp()
    save = fresh_save(tmp)
    # write garbage
    with open(os.path.join(tmp, "player_save.json"), "w") as f:
        f.write("NOT JSON {{{")
    save2 = fresh_save(tmp)
    assert save2.data["version"] == 3
    assert save2.data["talent_points"] == 0
    print("test_corruption_falls_back OK")


def test_missing_file_defaults():
    tmp = tempfile.mkdtemp()
    save = fresh_save(tmp)
    assert save.data["total_runs"] == 0
    assert "vanguard" in save.data["unlocked_characters"]
    assert "gunslinger" in save.data["unlocked_characters"]
    print("test_missing_file_defaults OK")


def test_record_run():
    tmp = tempfile.mkdtemp()
    save = fresh_save(tmp)
    result = {"victory": True, "time": 300.0, "gold": 250, "kills": 40,
              "boss": "abyssal_monarch", "character": "vanguard",
              "weapons": ["rust_blade", "judgment_deagle"],
              "relics": ["ember_core"]}
    save.record_run(result)
    assert save.data["total_runs"] == 1
    assert save.data["victories"] == 1
    assert save.data["best_time"] == 300.0
    assert save.data["enemies_defeated"] == 40
    assert save.data["total_gold_earned"] == 250
    assert "vanguard" in save.data["completed_with"]
    assert "judgment_deagle" in save.data["weapons_discovered"]
    assert "ember_core" in save.data["relics_discovered"]
    assert "abyssal_monarch" in save.data["bosses_discovered"]
    # faster run updates best time
    result2 = dict(result, time=200.0)
    save.record_run(result2)
    assert save.data["best_time"] == 200.0
    print("test_record_run OK")


def test_versioned_merge():
    tmp = tempfile.mkdtemp()
    save = fresh_save(tmp)
    # simulate older save missing new fields
    save.data.pop("stats", None)
    save.save()
    save2 = fresh_save(tmp)
    assert "stats" in save2.data and "deaths" in save2.data["stats"]
    print("test_versioned_merge OK")


def main():
    init()
    test_roundtrip()
    test_corruption_falls_back()
    test_missing_file_defaults()
    test_record_run()
    test_versioned_merge()
    print("ALL SAVE TESTS PASSED")


if __name__ == "__main__":
    main()
