"""Character active skills: unique per-character effects."""
import math
import random

import pygame

import settings as S


def apply_skill(char_id, player):
    scene = player.scene
    px, py = player.x, player.y

    if char_id == "vanguard":
        # Blade Whirl: AoE around player
        for e in list(scene.enemies):
            if e.dead:
                continue
            d = math.hypot(e.x - px, e.y - py)
            if d < 42:
                dmg = int(player.weapon.dmg * 2.5) if player.weapon else 30
                e.take_damage(dmg, px, py, source=player)
                e.apply_knockback(e.x - px, e.y - py, 140)
        for i in range(20):
            a = i / 20 * math.tau
            scene.particles.emit(px + math.cos(a) * 30, py + math.sin(a) * 30, 2, (240, 220, 150), 30, 0.4)
        scene.cam.shake(4, 0.25)

    elif char_id == "gunslinger":
        # Bullet Storm: handled via skill_active doubling fire rate; brief speed tint
        for _ in range(12):
            scene.particles.emit(px, py, 1, (255, 230, 150), 60, 0.3)

    elif char_id == "arcanist":
        # Elemental Nova: AoE burn
        for e in list(scene.enemies):
            if e.dead:
                continue
            d = math.hypot(e.x - px, e.y - py)
            if d < 70:
                dmg = 40 + int(player.max_hp * 0.1)
                e.take_damage(dmg, px, py, source=player, elemental=True)
                e.status.apply("burn", 3.0, 5)
                e.apply_knockback(e.x - px, e.y - py, 100)
        for i in range(30):
            a = random.uniform(0, math.tau)
            r = random.uniform(10, 60)
            scene.particles.emit(px + math.cos(a) * r, py + math.sin(a) * r, 2, (170, 120, 255), 40, 0.5)
        scene.cam.shake(5, 0.3)

    elif char_id == "shadow":
        # Blink: teleport toward cursor + invisibility
        mwx, mwy = scene.mouse_world
        dx, dy = mwx - px, mwy - py
        d = math.hypot(dx, dy)
        step = min(d, 120)
        if d > 0.01:
            nx, ny = px + dx / d * step, py + dy / d * step
            if not scene.current_room.is_solid(nx, ny, scene.room_ox, scene.room_oy):
                player.x, player.y = nx, ny
        player.invisible = 2.0
        scene.particles.emit(px, py, 10, (160, 150, 200), 50, 0.4)
        scene.particles.emit(player.x, player.y, 10, (160, 150, 200), 50, 0.4)

    elif char_id == "engineer":
        # Deploy Turret
        from entities.companion import Turret
        if not scene.check_solid(player.x + 14, player.y):
            player.turret = Turret(player.x + 14, player.y, scene)
            player.turret_time = 8.0 + 2.0 * _mastery_level(player, "Overclock")
            scene.particles.emit(player.x + 14, player.y, 10, (120, 200, 180), 40, 0.4)

    elif char_id == "warden":
        # Sanctuary: barrier
        player.barrier_time = 3.0
        scene.particles.emit(px, py, 16, (255, 240, 180), 30, 0.6)


def _mastery_level(player, name):
    ranks = player.scene.save.get("mastery", {}).get(player.char_id, {})
    return ranks.get(name, 0)
