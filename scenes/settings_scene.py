"""Settings scene: volumes and screen shake toggle."""
import pygame

import settings as S
from engine.scene_manager import Scene
from engine.asset_manager import AssetManager
from ui.widgets import Button


class SettingsScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        am = AssetManager.get()
        self.font = am.font(10)
        self.font_big = am.font(12, bold=True)
        st = game.save.data["settings"]
        self.sfx = st.get("sfx_volume", 0.5)
        self.music = st.get("music_volume", 0.4)
        self.shake = st.get("screen_shake", True)
        self.back = Button(S.INTERNAL_W // 2 - 40, 300, 80, 18, "Back", 12)

    def save_settings(self):
        st = self.game.save.data["settings"]
        st["sfx_volume"] = self.sfx
        st["music_volume"] = self.music
        st["screen_shake"] = self.shake
        self.game.audio.set_volumes(self.sfx, self.music)
        self.game.save.save()

    def handle_event(self, event):
        mpos = pygame.mouse.get_pos()
        mx, my = int(mpos[0] / S.SCALE), int(mpos[1] / S.SCALE)
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.save_settings()
                self.game.scenes.pop()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.back.update_hover((mx, my)):
                self.save_settings()
                self.game.audio.play("ui_click")
                self.game.scenes.pop()
            # slider hit zones
            if 100 <= my < 112:
                self.sfx = max(0.0, min(1.0, (mx - 120) / 160))
                self.game.audio.play("ui_hover")
            elif 130 <= my < 142:
                self.music = max(0.0, min(1.0, (mx - 120) / 160))
            elif 170 <= my < 186 and 120 <= mx <= 280:
                self.shake = not self.shake
                self.game.audio.play("ui_click")

    def draw(self, surf):
        surf.fill((12, 10, 18))
        am = AssetManager.get()
        title = self.font_big.render("Settings", False, S.COL_WHITE)
        surf.blit(title, (S.INTERNAL_W // 2 - title.get_width() // 2, 40))
        y = 100
        surf.blit(self.font.render("SFX Volume", False, S.COL_GREY), (40, y))
        pygame.draw.rect(surf, (40, 42, 52), (120, y, 160, 8))
        pygame.draw.rect(surf, (160, 200, 120), (120, y, int(160 * self.sfx), 8))
        y = 130
        surf.blit(self.font.render("Music Volume", False, S.COL_GREY), (40, y))
        pygame.draw.rect(surf, (40, 42, 52), (120, y, 160, 8))
        pygame.draw.rect(surf, (120, 160, 220), (120, y, int(160 * self.music), 8))
        y = 170
        surf.blit(self.font.render("Screen Shake", False, S.COL_GREY), (40, y))
        state = "ON" if self.shake else "OFF"
        pygame.draw.rect(surf, (40, 42, 52), (120, y, 160, 16))
        pygame.draw.rect(surf, (240, 220, 160) if self.shake else (110, 110, 120), (120, y, 160, 16), 1)
        txt = self.font.render(state, False, S.COL_WHITE)
        surf.blit(txt, (200 - txt.get_width() // 2, y + 3))
        self.back.draw(surf)
