"""In-game HUD: health, armor, weapon, ammo, skill, coins, minimap, region progress."""
import math

import pygame

import settings as S
from engine.asset_manager import AssetManager
from ui.widgets import Bar


class HUD:
    def __init__(self, scene):
        self.scene = scene
        self.font = AssetManager.get().font(9)
        self.font_big = AssetManager.get().font(11, bold=True)
        self.boss_bar_flash = 0.0

    def draw(self, surf):
        p = self.scene.player
        am = AssetManager.get()
        # --- top-left: health/armor/shield ---
        x, y = 6, 6
        Bar(x, y, 100, 8, S.COL_HP, S.COL_HP_BACK).draw(
            surf, p.hp / p.max_hp,
            "%d/%d" % (max(0, int(p.hp)), p.max_hp))
        if p.shield > 0:
            Bar(x, y + 10, 100, 5, (150, 200, 255), (30, 40, 60)).draw(surf, p.shield / max(1, p.stats.get("shield")))
        # armor pips
        ax = x
        for i in range(int(p.armor)):
            pygame.draw.rect(surf, S.COL_ARMOR, (ax + 4 + i * 6, y + 18, 4, 4), border_radius=1)
        # coins
        coin_img = self.font.render("C: %d" % p.coins, False, S.COL_GOLD)
        surf.blit(coin_img, (x + 4, y + 24))
        # --- top-right: minimap ---
        mm_x = S.INTERNAL_W - 80
        self.scene.minimap.draw(surf, mm_x, 6, self.scene.current_room)
        lbl = self.font.render(S.REGIONS[self.scene.region_id]["name"][:18], False, S.COL_GREY)
        surf.blit(lbl, (mm_x, 24))
        # --- bottom-left: weapon + ammo ---
        w = p.weapon
        if w:
            icon = am.weapon_icon(w.wid, w.cat, w.rarity)
            surf.blit(icon, (8, S.INTERNAL_H - 40))
            col = S.RARITY_COLORS[w.rarity]
            name = self.font.render(w.name[:16], False, col)
            surf.blit(name, (26, S.INTERNAL_H - 40))
            if w.mag_size:
                # ammo bar
                frac = w.ammo / max(1, p.mag_for(w))
                Bar(26, S.INTERNAL_H - 28, 60, 5, (220, 200, 120), (50, 46, 30)).draw(
                    surf, frac, "%d" % w.ammo)
                if w.reloading:
                    Bar(26, S.INTERNAL_H - 20, 60, 3, (230, 150, 60), (50, 40, 24)).draw(
                        surf, 1 - w.reload_timer / max(0.01, w.reload_time))
            else:
                surf.blit(self.font.render("MELEE", False, S.COL_GREY), (26, S.INTERNAL_H - 26))
            # secondary weapon indicator
            if len(p.weapons) > 1:
                other = p.weapons[1 - p.weapon_i]
                surf.blit(self.font.render("2:" + other.name[:12], False, (110, 110, 120)),
                          (26, S.INTERNAL_H - 14))
        # --- bottom-left under weapon: skill cooldown ---
        sc = p.skill_cd / max(0.01, p.skill_cd_max)
        sx = 8
        sy = S.INTERNAL_H - 14
        pygame.draw.rect(surf, (40, 40, 60), (sx, sy, 14, 8))
        if sc <= 0:
            pygame.draw.rect(surf, (120, 220, 140), (sx, sy, 14, 8))
        else:
            pygame.draw.rect(surf, (200, 120, 120), (sx, sy, int(14 * (1 - sc)), 8))
        surf.blit(self.font.render("Q", False, S.COL_WHITE), (sx + 5, sy))
        # relics row (bottom-right)
        rx = S.INTERNAL_W - 8
        for relic in reversed(self.scene.relic_objects):
            icon = relic.icon(10)
            rx -= 12
            surf.blit(icon, (rx, S.INTERNAL_H - 16))
        # room kind label
        if self.scene.current_room:
            kinds = {"combat": "COMBAT ROOM", "elite": "ELITE ROOM", "treasure": "TREASURE",
                     "shop": "MERCHANT", "heal": "SHRINE", "secret": "SECRET ROOM",
                     "miniboss": "MINIBOSS", "boss": "BOSS LAIR", "start": "ENTRANCE"}
            lbl = self.font.render(kinds.get(self.scene.current_room.kind, ""), False, (150, 150, 160))
            surf.blit(lbl, (S.INTERNAL_W // 2 - lbl.get_width() // 2, 6))
        # boss bar
        boss = self.scene.boss
        if boss and not boss.dead and boss.state != "intro":
            bw = 240
            bx = S.INTERNAL_W // 2 - bw // 2
            Bar(bx, 20, bw, 7, (200, 40, 50), (40, 10, 14)).draw(
                surf, boss.hp / boss.max_hp)
            name = self.font_big.render(boss.name, False, S.COL_WHITE)
            surf.blit(name, (S.INTERNAL_W // 2 - name.get_width() // 2, 30))
        # interaction prompt
        prompt = self.scene.interact_prompt
        if prompt:
            txt = self.font_big.render("[E] " + prompt, False, S.COL_GOLD)
            surf.blit(txt, (S.INTERNAL_W // 2 - txt.get_width() // 2, S.INTERNAL_H - 60))
        # dodge cooldown pip
        if p.dodge_cd > 0:
            frac = 1 - p.dodge_cd / max(0.01, S.DODGE_COOLDOWN * (1 + p.stats.get("dodge_cd_mult")))
            pygame.draw.rect(surf, (90, 90, 110), (S.INTERNAL_W // 2 - 16, S.INTERNAL_H - 26, 32, 4))
            pygame.draw.rect(surf, (150, 150, 200), (S.INTERNAL_W // 2 - 16, S.INTERNAL_H - 26, int(32 * frac), 4))
