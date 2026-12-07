"""Collection scene: discovered weapons, relics, bosses, achievements."""
import pygame

import settings as S
from engine.scene_manager import Scene
from engine.asset_manager import AssetManager
from progression.achievements import ACHIEVEMENTS
from ui.widgets import Button


class CollectionScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        am = AssetManager.get()
        self.font = am.font(9)
        self.font_big = am.font(12, bold=True)
        self.am = am
        self.tab = "weapons"
        self.back = Button(S.INTERNAL_W - 60, S.INTERNAL_H - 24, 50, 16, "Back", 10)
        self.scroll = 0

    def handle_event(self, event):
        mpos = pygame.mouse.get_pos()
        mx, my = int(mpos[0] / S.SCALE), int(mpos[1] / S.SCALE)
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.game.scenes.pop()
            elif event.key == pygame.K_TAB or event.key == pygame.K_RIGHT:
                order = ["weapons", "relics", "bosses", "achievements"]
                self.tab = order[(order.index(self.tab) + 1) % 4]
            elif event.key == pygame.K_w:
                self.scroll = max(0, self.scroll - 4)
            elif event.key == pygame.K_s:
                self.scroll += 4
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.back.update_hover((mx, my)):
                self.game.scenes.pop()
            elif event.button == 4:
                self.scroll = max(0, self.scroll - 2)
            elif event.button == 5:
                self.scroll += 2
            if event.button == 1:
                for i, tab in enumerate(["weapons", "relics", "bosses", "achievements"]):
                    r = pygame.Rect(10 + i * 72, 28, 68, 14)
                    if r.collidepoint((mx, my)):
                        self.tab = tab
                        self.scroll = 0

    def update(self, dt):
        pass

    def draw(self, surf):
        surf.fill((12, 10, 18))
        d = self.game.save.data
        title = self.font_big.render("Collection", False, S.COL_WHITE)
        surf.blit(title, (10, 6))
        for i, tab in enumerate(["weapons", "relics", "bosses", "achievements"]):
            r = pygame.Rect(10 + i * 72, 28, 68, 14)
            on = self.tab == tab
            pygame.draw.rect(surf, (52, 56, 70) if on else (24, 26, 34), r)
            pygame.draw.rect(surf, (240, 220, 160) if on else (60, 62, 74), r, 1)
            txt = self.font.render(tab.capitalize()[:10], False, S.COL_WHITE)
            surf.blit(txt, (r.x + (r.w - txt.get_width()) // 2, r.y + 3))
        y = 50 - self.scroll * 10
        if self.tab == "weapons":
            for wid, wd in sorted(self.am.data["weapons"].items(),
                                  key=lambda kv: (kv[1]["cat"], kv[1]["rarity"])):
                if 44 <= y <= S.INTERNAL_H - 30:
                    if wid in d["weapons_discovered"]:
                        surf.blit(self.am.weapon_icon(wid, wd["cat"], wd["rarity"]), (14, y))
                        name = self.font.render(wd["name"], False, S.RARITY_COLORS[wd["rarity"]])
                        surf.blit(name, (32, y))
                        info = self.font.render("DMG %d  RATE %.1f  %s" % (wd["dmg"], wd["rate"], S.RARITY_NAMES[wd["rarity"]]),
                                                False, (120, 120, 130))
                        surf.blit(info, (160, y))
                    else:
                        surf.blit(self.font.render("???", False, (60, 60, 70)), (32, y))
                y += 14
        elif self.tab == "relics":
            for rid, rd in sorted(self.am.data["relics"].items(), key=lambda kv: kv[1]["rarity"]):
                if 44 <= y <= S.INTERNAL_H - 30:
                    if rid in d["relics_discovered"]:
                        from items.relics import Relic
                        surf.blit(Relic(rid).icon(10), (14, y))
                        name = self.font.render(rd["name"], False, S.RARITY_COLORS[rd["rarity"]])
                        surf.blit(name, (30, y))
                        desc = self.font.render(rd["desc"][:44], False, (110, 110, 120))
                        surf.blit(desc, (140, y))
                    else:
                        surf.blit(self.font.render("???", False, (60, 60, 70)), (30, y))
                y += 14
        elif self.tab == "bosses":
            for bid, bd in self.am.data["bosses"].items():
                if 44 <= y <= S.INTERNAL_H - 30:
                    if bid in d["bosses_discovered"]:
                        name = self.font_big.render(bd["name"], False, tuple(bd["color"]))
                        surf.blit(name, (14, y))
                        lore = self.font.render(bd["lore"][:52], False, (110, 110, 120))
                        surf.blit(lore, (14, y + 13))
                    else:
                        surf.blit(self.font.render("???", False, (60, 60, 70)), (14, y))
                y += 20
        else:
            for aid, ad in ACHIEVEMENTS.items():
                got = aid in d["achievements"]
                if 44 <= y <= S.INTERNAL_H - 30:
                    col = (140, 220, 140) if got else (70, 70, 80)
                    surf.blit(self.font.render("V" if got else "X", False, col), (14, y))
                    name = self.font.render(ad["name"] + " (+" + str(ad["reward"]) + " pts)", False,
                                            S.COL_WHITE if got else (90, 90, 100))
                    surf.blit(name, (28, y))
                    desc = self.font.render(ad["desc"][:48], False, (110, 110, 120))
                    surf.blit(desc, (28, y + 9))
                y += 16
        self.back.draw(surf)
        hint = self.font.render("TAB switch tabs, WHEEL/W/S scroll, ESC back", False, (100, 100, 110))
        surf.blit(hint, (10, S.INTERNAL_H - 12))

