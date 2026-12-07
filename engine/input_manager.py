"""Input manager: keyboard and mouse state tracking with edge detection."""
import pygame


class InputManager:
    def __init__(self):
        self.keys = set()
        self.keys_pressed = set()   # edge: down this frame
        self.keys_released = set()
        self.mouse_buttons = set()
        self.mouse_pressed = set()
        self.mouse_released = set()
        self.mouse_pos = (0, 0)
        self.mouse_wheel = 0

    def process(self, event):
        if event.type == pygame.KEYDOWN:
            self.keys_pressed.add(event.key)
            if event.key == pygame.K_w or event.key == pygame.K_s or event.key == pygame.K_ESCAPE:
                pass  # reserved handling in scenes
        elif event.type == pygame.KEYUP:
            self.keys_released.add(event.key)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            self.mouse_pressed.add(event.button)
            if event.button == 4:
                self.mouse_wheel = 1
            elif event.button == 5:
                self.mouse_wheel = -1
        elif event.type == pygame.MOUSEBUTTONUP:
            self.mouse_released.add(event.button)

    def new_frame(self):
        self.keys.update(self.keys_pressed)
        self.keys -= self.keys_released
        self.mouse_buttons = set(self.mouse_pressed) | (self.mouse_buttons - set(self.mouse_released))
        self.mouse_pos = pygame.mouse.get_pos()

    def end_frame(self):
        self.keys_pressed.clear()
        self.keys_released.clear()
        self.mouse_pressed.clear()
        self.mouse_released.clear()
        self.mouse_wheel = 0

    def down(self, key):
        return key in self.keys

    def pressed(self, key):
        return key in self.keys_pressed

    def released(self, key):
        return key in self.keys_released

    def mouse_down(self, btn=0):
        return btn in self.mouse_buttons

    def mouse_pressed(self, btn=0):
        return btn in self.mouse_pressed

    @property
    def move_vec(self):
        dx = (1 if self.down(pygame.K_d) else 0) - (1 if self.down(pygame.K_a) else 0)
        dy = (1 if self.down(pygame.K_s) else 0) - (1 if self.down(pygame.K_w) else 0)
        return dx, dy
