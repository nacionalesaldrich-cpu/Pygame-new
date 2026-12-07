"""Main menu scene."""
import pygame

import settings as S
from engine.scene_manager import Scene
from engine.asset_manager import AssetManager
from ui.widgets import Button, draw_text_wrapped


class MainMenu(Scene):
    def __init__(self, game):
        super().__init__(game)
        am = AssetManager.get()
        self.title_font = am.font(26, bold=True)
        self.font = am.font(11)
        cx = S.INTERNAL_W // 2
        entries = [
            ("New Game", self.new_game),
            ("Talent Tree", self.talent_tree),
            ("Collection", self.collection),
            ("Settings", self.settings),
            ("Exit", self.game.quit),
        ]
        self.buttons = []
        y = 130
        for text, cb in entries:
            b = Button(cx - 60, y, 120, 18, text, 12)
            b.callback = cb
            self.buttons.append(b)
            y += 24
        self.menu_music_started = False

    def enter(self):
        if not self.menu_music_started:
            self.game.audio.set_music("menu")
            self.menu_music_started = True

    def new_game(self):
        from scenes.character_select import CharacterSelect
        self.game.scenes.push(CharacterSelect(self.game))

    def talent_tree(self):
        from scenes.talent_scene import TalentScene
        self.game.scenes.push(TalentScene(self.game))

    def collection(self):
        from scenes.collection_scene import CollectionScene
        self.game.scenes.push(CollectionScene(self.game))

    def settings(self):
        from scenes.settings_scene import SettingsScene
        self.game.scenes.push(SettingsScene(self.game))

    def handle_event(self, event):
        mpos = pygame.mouse.get_pos()
        scaled = (int(mpos[0] / S.SCALE), int(mpos[1] / S.SCALE))
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for b in self.buttons:
                if b.update_hover(scaled) and b.enabled:
                    self.game.audio.play("ui_click")
                    b.callback()
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.game.quit()

    def update(self, dt):
        mpos = pygame.mouse.get_pos()
        scaled = (int(mpos[0] / S.SCALE), int(mpos[1] / S.SCALE))
        for b in self.buttons:
            # Keep each button's hover state current for drawing and clicking.
            b.update_hover(scaled)

    def draw(self, surf):
        surf.fill((12, 10, 18))
        # animated background: subtle dungeon silhouettes
        import math
        t = pygame.time.get_ticks() / 1000.0
        for i in range(6):
            x = (i * 110 + int(t * 6)) % (S.INTERNAL_W + 60) - 30
            h = 40 + (i * 17) % 50
            pygame.draw.rect(surf, (18, 16, 26), (x, S.INTERNAL_H - h, 50, h))
        title = self.title_font.render("DUNGEON BREAKERS", False, (240, 220, 160))
        surf.blit(title, (S.INTERNAL_W // 2 - title.get_width() // 2, 50))
        sub = self.font.render("A roguelike dungeon shooter", False, S.COL_GREY)
        surf.blit(sub, (S.INTERNAL_W // 2 - sub.get_width() // 2, 80))
        for b in self.buttons:
            b.draw(surf)
        # footer: run stats
        d = self.game.save.data
        foot = self.font.render(
            "Runs: %d  Victories: %d  Talent pts: %d" % (d["total_runs"], d["victories"], d["talent_points"]),
            False, (110, 110, 120))
        surf.blit(foot, (S.INTERNAL_W // 2 - foot.get_width() // 2, S.INTERNAL_H - 14))
