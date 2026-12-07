"""UI widgets: buttons, panels, bars, tooltips."""
import pygame

import settings as S
from engine.asset_manager import AssetManager


class Button:
    def __init__(self, x, y, w, h, text, font_size=12, color=None, enabled=True):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.font = AssetManager.get().font(font_size, bold=True)
        self.color = color or S.COL_WHITE
        self.enabled = enabled
        self.hovered = False

    def update_hover(self, mpos):
        self.hovered = self.rect.collidepoint(mpos)
        return self.hovered

    def handle_event(self, event, on_click=None):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.hovered and self.enabled:
            if on_click:
                on_click()
            return True
        return False

    def draw(self, surf):
        am = AssetManager.get()
        bg = S.COL_UI_LIGHT if self.hovered and self.enabled else S.COL_UI
        pygame.draw.rect(surf, bg, self.rect)
        border = self.color if (self.hovered and self.enabled) else S.COL_GREY
        if not self.enabled:
            border = (60, 60, 66)
        pygame.draw.rect(surf, border, self.rect, 1)
        label = self.font.render(self.text, False, self.color if self.enabled else (100, 100, 105))
        surf.blit(label, (self.rect.x + (self.rect.w - label.get_width()) // 2,
                          self.rect.y + (self.rect.h - label.get_height()) // 2))


class Panel:
    def __init__(self, x, y, w, h, title=None):
        self.rect = pygame.Rect(x, y, w, h)
        self.title = title

    def draw(self, surf):
        pygame.draw.rect(surf, (18, 20, 28), self.rect)
        pygame.draw.rect(surf, S.COL_UI_LIGHT, self.rect, 1)
        if self.title:
            f = AssetManager.get().font(11, bold=True)
            surf.blit(f.render(self.title, False, S.COL_WHITE), (self.rect.x + 6, self.rect.y + 4))
            pygame.draw.line(surf, S.COL_UI_LIGHT, (self.rect.x, self.rect.y + 18),
                             (self.rect.x + self.rect.w, self.rect.y + 18))


class Bar:
    def __init__(self, x, y, w, h, color, back):
        self.rect = pygame.Rect(x, y, w, h)
        self.color = color
        self.back = back

    def draw(self, surf, frac, text=None):
        frac = max(0.0, min(1.0, frac))
        pygame.draw.rect(surf, self.back, self.rect)
        inner = self.rect.copy()
        inner.w = int(self.rect.w * frac)
        pygame.draw.rect(surf, self.color, inner)
        pygame.draw.rect(surf, (10, 10, 12), self.rect, 1)
        if text:
            f = AssetManager.get().font(9)
            surf.blit(f.render(text, False, S.COL_WHITE),
                      (self.rect.x + 4, self.rect.y + (self.rect.h - 9) // 2))


def wrap_text(text, font, width):
    words = text.split(" ")
    lines = []
    cur = ""
    for w in words:
        test = (cur + " " + w).strip()
        if font.size(test)[0] <= width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_text_wrapped(surf, text, pos, width, size=9, color=S.COL_WHITE):
    font = AssetManager.get().font(size)
    y = pos[1]
    for line in wrap_text(text, font, width):
        surf.blit(font.render(line, False, color), (pos[0], y))
        y += size + 2
    return y
