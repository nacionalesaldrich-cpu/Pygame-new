"""Core game: window, loop, scaling, global managers."""
import sys

import pygame

import settings as S
from engine.scene_manager import SceneManager
from engine.input_manager import InputManager
from systems.audio_manager import AudioManager
from systems.save_manager import SaveManager
from progression.talent_tree import TalentTree
from progression.achievements import AchievementSystem
from progression import unlocks


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((S.WINDOW_W, S.WINDOW_H),
                                              pygame.SCALED if hasattr(pygame, "SCALED") else 0)
        pygame.display.set_caption("DUNGEON BREAKERS")
        self.internal = pygame.Surface((S.INTERNAL_W, S.INTERNAL_H))
        self.clock = pygame.time.Clock()
        self.running = True
        self.input = InputManager()
        self.audio = AudioManager.get()
        self.save = SaveManager()
        self.talents = TalentTree(self.save)
        self.achievements = AchievementSystem(self.save)
        self.scenes = SceneManager(self)
        self.selected_character = "vanguard"
        self.run_seed = None
        from scenes.main_menu import MainMenu
        self.scenes.push(MainMenu(self))

    def start_run(self, char_id, seed=None):
        # pyrefly: ignore[missing-import]
        from scenes.dungeon_scene import DungeonScene
        self.scenes.replace(DungeonScene(self, char_id, 0, seed))

    def quit(self):
        self.running = False

    def run(self):
        while self.running:
            dt = min(0.05, self.clock.tick(S.FPS) / 1000.0)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_F4:
                    self.running = False
                self.input.process(event)
                self.scenes.handle_event(event)
            self.input.new_frame()
            self.scenes.update(dt)
            self.internal.fill(S.COL_BG)
            self.scenes.draw(self.internal)
            # nearest-neighbor scale to window
            pygame.transform.scale(self.internal, (S.WINDOW_W, S.WINDOW_H), self.screen)
            pygame.display.flip()
            self.input.end_frame()
        self.save.save()
        pygame.quit()
