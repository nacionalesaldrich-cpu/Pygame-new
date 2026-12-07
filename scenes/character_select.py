"""Character selection scene with portraits, stats, and ability previews."""
import pygame

import settings as S
from engine.scene_manager import Scene
from engine.asset_manager import AssetManager
from progression.unlocks import is_unlocked, unlock_text
from ui.widgets import draw_text_wrapped


class CharacterSelect(Scene):
    def __init__(self, game):
        super().__init__(game)
        am = AssetManager.get()
        self.chars = am.data["characters"]
        self.order = ["vanguard", "gunslinger", "arcanist", "shadow", "engineer", "warden"]
        self.sel = 0
        self.font = am.font(10)
        self.font_big = am.font(13, bold=True)
        self.font_small = am.font(8)
        self.portraits = {}
        for cid in self.order:
            d = self.chars[cid]
            self.portraits[cid] = am.character_portrait(cid, tuple(d["color"]), 56)

    def _unlocked(self, cid):
        return is_unlocked(cid, self.game.save.data)

    def handle_event(self, event):
        mpos = pygame.mouse.get_pos()
        mx, my = int(mpos[0] / S.SCALE), int(mpos[1] / S.SCALE)
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_a or event.key == pygame.K_LEFT:
                self.sel = (self.sel - 1) % len(self.order)
                self.game.audio.play("ui_hover")
            elif event.key == pygame.K_d or event.key == pygame.K_RIGHT:
                self.sel = (self.sel + 1) % len(self.order)
                self.game.audio.play("ui_hover")
            elif event.key == pygame.K_RETURN:
                cid = self.order[self.sel]
                if self._unlocked(cid):
                    self.game.selected_character = cid
                    self.game.audio.play("ui_click")
                    self.game.start_run(cid, seed=None)
            elif event.key == pygame.K_ESCAPE:
                self.game.scenes.pop()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # portrait grid clicks
            for i, cid in enumerate(self.order):
                r = self._portrait_rect(i)
                if r.collidepoint((mx, my)):
                    if self.sel == i and self._unlocked(cid):
                        self.game.selected_character = cid
                        self.game.audio.play("ui_click")
                        self.game.start_run(cid, seed=None)
                    else:
                        self.sel = i
                        self.game.audio.play("ui_hover")

    def _portrait_rect(self, i):
        x = 20 + (i % 3) * 92
        y = 30 + (i // 3) * 84
        return pygame.Rect(x - 4, y - 4, 64, 64)

    def update(self, dt):
        pass

    def draw(self, surf):
        surf.fill((12, 10, 18))
        am = AssetManager.get()
        # grid of portraits
        for i, cid in enumerate(self.order):
            d = self.chars[cid]
            x = 20 + (i % 3) * 92
            y = 30 + (i // 3) * 84
            unlocked = self._unlocked(cid)
            surf.blit(self.portraits[cid], (x, y))
            if i == self.sel:
                pygame.draw.rect(surf, (240, 220, 160), (x - 4, y - 4, 64, 64), 1)
            name = self.font_small.render(d["role"], False, S.COL_GREY)
            surf.blit(name, (x, y + 58))
            if not unlocked:
                sh = pygame.Surface((56, 56), pygame.SRCALPHA)
                sh.fill((0, 0, 0, 160))
                surf.blit(sh, (x, y))
                lock = self.font.render("LOCKED", False, (200, 90, 90))
                surf.blit(lock, (x + 10, y + 20))
        # detail panel
        cid = self.order[self.sel]
        d = self.chars[cid]
        unlocked = self._unlocked(cid)
        px = 300
        surf.blit(self.portraits[cid], (px, 30))
        title = self.font_big.render(d["name"], False, tuple(d["color"]))
        surf.blit(title, (px, 92))
        y = 110
        y = draw_text_wrapped(surf, d["desc"], (px, y), 190, 8, S.COL_GREY) + 6
        if unlocked:
            st = d["stats"]
            stat_lines = [
                "HP: %d  Armor: %d" % (st["max_hp"], st["armor"]),
                "Speed: %d  Crit: %d%%" % (st["speed"], int(st["crit_chance"] * 100)),
            ]
            for line in stat_lines:
                surf.blit(self.font.render(line, False, S.COL_WHITE), (px, y))
                y += 12
            y += 4
            surf.blit(self.font.render("Skill: " + d["skill"]["name"], False, (140, 220, 160)), (px, y))
            y += 12
            y = draw_text_wrapped(surf, d["skill"]["desc"], (px, y), 190, 8, S.COL_GREY) + 2
            surf.blit(self.font.render("Passive: " + d["passive"]["name"], False, (160, 190, 255)), (px, y))
            y += 12
            y = draw_text_wrapped(surf, d["passive"]["desc"], (px, y), 190, 8, S.COL_GREY) + 6
            # weapon upgrade preview
            wdata = am.data["weapons"][d["start_weapon"]]
            surf.blit(am.weapon_icon(d["start_weapon"], wdata["cat"], wdata["rarity"]), (px, y))
            surf.blit(self.font.render("Start: " + wdata["name"], False, S.RARITY_COLORS[wdata["rarity"]]), (px + 18, y + 1))
            go = self.font_big.render("[ENTER] Begin Run", False, (240, 220, 160))
            surf.blit(go, (S.INTERNAL_W // 2 - go.get_width() // 2, S.INTERNAL_H - 20))
        else:
            y = draw_text_wrapped(surf, "Unlock: " + unlock_text(cid), (px, y), 190, 9, (220, 130, 90)) + 8
        hint = self.font.render("A/D select, ENTER start, ESC back", False, (110, 110, 120))
        surf.blit(hint, (px, S.INTERNAL_H - 42))
