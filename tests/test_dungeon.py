"""Dungeon generation tests: connectivity, reachability, room variety."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from harness import init, fresh_save, fresh_talents


def test_generation():
    from dungeon.generator import DungeonGenerator
    for region in range(7):
        gen = DungeonGenerator(region, seed=12345 + region)
        dmap = gen.generate()
        assert dmap.start is not None, "missing start room"
        assert dmap.boss is not None, "missing boss room (region %d)" % region
        reach = dmap.reachability()
        assert (dmap.boss.gx, dmap.boss.gy) in reach, "boss unreachable in region %d" % region
        assert all((r.gx, r.gy) in reach for r in dmap.room_list), "orphan room in region %d" % region
        # every room has at least one door
        for room in dmap.room_list:
            assert room.doors, "room %d has no doors" % room.rid
        # walls present
        for room in dmap.room_list:
            assert room.tiles[0][2] == 1 and room.tiles[-1][2] == 1
            assert room.tiles[2][0] == 1
    print("test_generation OK")


def test_seeded_reproducibility():
    from dungeon.generator import DungeonGenerator
    a = DungeonGenerator(2, seed=999).generate()
    b = DungeonGenerator(2, seed=999).generate()
    ka = sorted((r.gx, r.gy, r.kind) for r in a.room_list)
    kb = sorted((r.gx, r.gy, r.kind) for r in b.room_list)
    assert ka == kb, "same seed produced different layouts"
    print("test_seeded_reproducibility OK")


def test_kinds_variety():
    from dungeon.generator import DungeonGenerator
    kinds_seen = set()
    for seed in range(30):
        dmap = DungeonGenerator(3, seed=seed).generate()
        kinds_seen.update(r.kind for r in dmap.room_list)
    assert "combat" in kinds_seen
    assert "boss" in kinds_seen
    assert "start" in kinds_seen
    print("test_kinds_variety OK (kinds: %s)" % sorted(kinds_seen))


def test_room_collision():
    from dungeon.generator import DungeonGenerator
    dmap = DungeonGenerator(1, seed=42).generate()
    room = dmap.start
    ox, oy = 40, 40
    # wall at top-left corner tile
    assert room.is_solid(ox + 8, oy + 8, ox, oy), "corner should be solid"
    # interior floor should not be solid
    cx = ox + room.w // 2
    cy = oy + room.h // 2
    assert not room.is_solid(cx, cy, ox, oy), "center should be walkable"
    print("test_room_collision OK")


def main():
    init()
    test_generation()
    test_seeded_reproducibility()
    test_kinds_variety()
    test_room_collision()
    print("ALL DUNGEON TESTS PASSED")


if __name__ == "__main__":
    main()
