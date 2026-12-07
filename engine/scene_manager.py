"""Scene manager: stack-based scene switching with transitions."""
import pygame

import settings as S


class Scene:
    def __init__(self, game):
        self.game = game

    def enter(self):
        pass

    def exit(self):
        pass

    def handle_event(self, event):
        pass

    def update(self, dt):
        pass

    def draw(self, surf):
        pass


class SceneManager:
    def __init__(self, game):
        self.game = game
        self.stack = []
        self.transition = 0.0       # 0..1 fade amount
        self.transition_dir = 0     # -1 fade out, +1 fade in
        self.pending_scene = None
        self.pending_replace = True

    @property
    def current(self):
        return self.stack[-1] if self.stack else None

    def push(self, scene):
        if self.current:
            self.current.exit()
        self.stack.append(scene)
        scene.enter()

    def replace(self, scene):
        self.pending_scene = scene
        self.pending_replace = True
        self.transition_dir = -1
        self.transition = 0.0

    def pop(self):
        if self.stack:
            self.current.exit()
            self.stack.pop()
            if self.current:
                self.current.enter()

    def handle_event(self, event):
        if self.current:
            self.current.handle_event(event)

    def update(self, dt):
        # transition handling
        if self.transition_dir == -1:
            self.transition += dt * 3
            if self.transition >= 1.0:
                self.transition = 1.0
                if self.pending_scene is not None:
                    if self.stack:
                        self.stack[-1].exit()
                        self.stack.pop()
                    self.stack.append(self.pending_scene)
                    self.pending_scene.enter()
                    self.pending_scene = None
                self.transition_dir = 1
        elif self.transition_dir == 1:
            self.transition -= dt * 3
            if self.transition <= 0.0:
                self.transition = 0.0
                self.transition_dir = 0
        if self.current:
            self.current.update(dt)

    def draw(self, surf):
        if self.current:
            self.current.draw(surf)
        if self.transition > 0:
            fade = pygame.Surface((S.INTERNAL_W, S.INTERNAL_H))
            fade.set_alpha(int(255 * min(1.0, self.transition)))
            fade.fill((0, 0, 0))
            surf.blit(fade, (0, 0))
