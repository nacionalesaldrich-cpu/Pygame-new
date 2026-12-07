"""Pause scene: overlay menu while gameplay is frozen."""
import pygame

import settings as S
from engine.scene_manager import Scene
from engine.asset_manager import AssetManager
from ui.widgets import Button


class PauseScene(Scene):
    def __init__(self, game, dungeon):
        super().__init__(game)
        self.dungeon = dungeon
        am = AssetManager.get()
        self.font_big = am.font(16, bold=True)
        cx = S.INTERNAL_W // 2
        self.buttons = []
        defs = [
            ("Resume", self.resume),
            ("Restart Run", self.restart),
            ("Abandon to Menu", self.to_menu),
        ]
        y = 130
        for text, cb in defs:
            b = Button(cx - 70, y, 140, 20, text, 12)
            b.callback = cb
            self.buttons.append(b)
            y += 26

    def resume(self):
        self.game.scenes.pop()

    def restart(self):
        self.game.scenes.pop()
        self.game.start_run(self.dungeon.char_id, seed=None)

    def to_menu(self):
        from scenes.main_menu import MainMenu
        self.game.scenes.replace(MainMenu(self.game))

    def handle_event(self, event):
        mpos = pygame.mouse.get_pos()
        mx, my = int(mpos[0] / S.SCALE), int(mpos[1] / S.SCALE)
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.resume()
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
        title = self.font_big.render("PAUSED", False, S.COL_WHITE)
        surf.blit(title, (S.INTERNAL_W // 2 - title.get_width() // 2, 90))
        for b in self.buttons:
            b.draw(surf)
