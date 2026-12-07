"""Results scene: run statistics after victory or death."""
import pygame

import settings as S
from engine.scene_manager import Scene
from engine.asset_manager import AssetManager
from ui.widgets import Button, draw_text_wrapped


class ResultsScene(Scene):
    def __init__(self, game, victory, run_stats, run_time, coins, char_id):
        super().__init__(game)
        self.victory = victory
        self.stats = run_stats
        self.time = run_time
        self.coins = coins
        self.char_id = char_id
        am = AssetManager.get()
        self.font = am.font(10)
        self.font_big = am.font(18, bold=True)
        self.font_mid = am.font(12, bold=True)
        self.buttons = [
            self._btn(S.INTERNAL_W // 2 - 110, 300, 100, 20, "Retry", self.retry),
            self._btn(S.INTERNAL_W // 2 + 10, 300, 100, 20, "Main Menu", self.menu),
        ]

    def _btn(self, x, y, w, h, text, cb):
        from ui.widgets import Button
        b = Button(x, y, w, h, text, 12)
        b.callback = cb
        return b

    def retry(self):
        self.game.start_run(self.char_id, seed=None)

    def menu(self):
        from scenes.main_menu import MainMenu
        self.game.scenes.replace(MainMenu(self.game))

    def handle_event(self, event):
        mpos = pygame.mouse.get_pos()
        mx, my = int(mpos[0] / S.SCALE), int(mpos[1] / S.SCALE)
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                self.retry()
            elif event.key == pygame.K_ESCAPE:
                self.menu()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for b in self.buttons:
                if b.update_hover((mx, my)):
                    self.game.audio.play("ui_click")
                    b.callback()
                    return

    def update(self, dt):
        mpos = pygame.mouse.get_pos()
        mx, my = int(mpos[0] / S.SCALE), int(mpos[1] / S.SCALE)
        for b in self.buttons:
            b.update_hover((mx, my))

    def draw(self, surf):
        surf.fill((10, 10, 16))
        title = self.font_big.render("VICTORY" if self.victory else "RUN OVER",
                                     False, (240, 220, 120) if self.victory else (220, 90, 90))
        surf.blit(title, (S.INTERNAL_W // 2 - title.get_width() // 2, 30))
        lines = [
            ("Time", "%.1f s" % self.time),
            ("Enemies defeated", str(self.stats.get("kills", 0))),
            ("Coins collected", str(self.coins)),
            ("Coins spent", str(self.stats.get("coins_spent", 0))),
            ("Weapons found", str(len(set(self.stats.get("weapons_found", [])))),
             ),
            ("Relics found", str(len(set(self.stats.get("relics_found", []))))),
        ]
        y = 80
        for entry in lines:
            label, val = entry[0], entry[1]
            surf.blit(self.font_mid.render(label, False, S.COL_GREY), (S.INTERNAL_W // 2 - 120, y))
            surf.blit(self.font_mid.render(str(val), False, S.COL_WHITE), (S.INTERNAL_W // 2 + 60, y))
            y += 22
        # permanent rewards note
        d = self.game.save.data
        y += 6
        draw_text_wrapped(surf, "Talent points earned are kept. Total: %d  |  Achievements: %d"
                          % (d["talent_points"], len(d["achievements"])),
                          (S.INTERNAL_W // 2 - 140, y), 280, 9, (200, 190, 140))
        for b in self.buttons:
            b.draw(surf)
