"""Talent tree scene: four branches, interactive purchases, point display."""
import math

import pygame

import settings as S
from engine.scene_manager import Scene
from engine.asset_manager import AssetManager
from ui.widgets import Button, draw_text_wrapped

BRANCH_COLORS = {
    "Combat": (220, 110, 90), "Defense": (110, 160, 220),
    "Mobility": (140, 220, 150), "Exploration": (220, 200, 100),
}


class TalentScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        am = AssetManager.get()
        self.font = am.font(9)
        self.font_big = am.font(12, bold=True)
        self.tt = game.talents
        self.talents = self.tt.talents
        self.branches = self.tt.branches
        self.back = Button(S.INTERNAL_W - 60, S.INTERNAL_H - 24, 50, 16, "Back", 10)
        self.hover_id = None
        self.msg = ""
        self.msg_t = 0.0

    def handle_event(self, event):
        mpos = pygame.mouse.get_pos()
        mx, my = int(mpos[0] / S.SCALE), int(mpos[1] / S.SCALE)
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.game.save.save()
            self.game.scenes.pop()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.back.update_hover((mx, my)):
                self.game.save.save()
                self.game.audio.play("ui_click")
                self.game.scenes.pop()
                return
            node = self.node_at(mx, my)
            if node:
                if self.tt.purchase(node):
                    self.game.audio.play("levelup")
                    self.msg = "Purchased!"
                else:
                    ok, reason = self.tt.can_purchase(node)
                    self.game.audio.play("error")
                    self.msg = reason or "Cannot purchase"
                self.msg_t = 2.0

    def node_pos(self, branch_i, depth, col_i):
        x = 20 + branch_i * 158
        y = 56 + depth * 44 + col_i * 44
        return x, y

    def node_at(self, mx, my):
        for tid, t in self.talents.items():
            b = self.branches.index(t["branch"]) if t["branch"] in self.branches else 0
            depth = self._depth(tid)
            pos = self.node_pos(b, depth, 0)
            r = pygame.Rect(pos[0] - 2, pos[1] - 12, 28, 24)
            if r.collidepoint((mx, my)):
                return tid
        return None

    def _depth(self, tid):
        t = self.talents[tid]
        d = 0
        cur = tid
        seen = set()
        while t.get("req") and cur not in seen:
            seen.add(cur)
            cur = t["req"][0]
            nt = self.talents.get(cur)
            if not nt:
                break
            t = nt
            d += 1
        return d

    def update(self, dt):
        self.msg_t = max(0, self.msg_t - dt)
        mpos = pygame.mouse.get_pos()
        mx, my = int(mpos[0] / S.SCALE), int(mpos[1] / S.SCALE)
        self.hover_id = self.node_at(mx, my)

    def draw(self, surf):
        surf.fill((12, 10, 18))
        title = self.font_big.render("Talent Tree", False, S.COL_WHITE)
        surf.blit(title, (10, 6))
        pts = self.font_big.render("Points: %d" % self.tt.points(), False, (240, 220, 160))
        surf.blit(pts, (S.INTERNAL_W - pts.get_width() - 10, 6))
        for bi, br in enumerate(self.branches):
            x = 20 + bi * 158
            h = self.font_big.render(br, False, BRANCH_COLORS.get(br, S.COL_WHITE))
            surf.blit(h, (x + 16, 24))
        for tid, t in self.talents.items():
            bi = self.branches.index(t["branch"])
            depth = self._depth(tid)
            siblings = [x for x, tt in self.talents.items()
                        if tt["branch"] == t["branch"] and self._depth(x) == depth]
            col_i = siblings.index(tid)
            x, y = self.node_pos(bi, depth, col_i)
            if y > S.INTERNAL_H - 44:
                continue
            rank = self.tt.rank(tid)
            col = BRANCH_COLORS.get(t["branch"], S.COL_WHITE)
            avail, _ = self.tt.can_purchase(tid)
            for req in t["req"]:
                if req in self.talents:
                    rd = self._depth(req)
                    sib = [x2 for x2, tt in self.talents.items()
                           if tt["branch"] == t["branch"] and self._depth(x2) == rd]
                    rx, ry = self.node_pos(bi, rd, sib.index(req) if req in sib else 0)
                    lit = self.tt.rank(req) >= 1
                    pygame.draw.line(surf, (100, 100, 120) if lit else (50, 50, 62), (rx + 12, ry), (x + 12, y), 1)
            filled = rank / t["max"]
            pygame.draw.circle(surf, (30, 32, 42), (x + 12, y), 10)
            if filled > 0:
                for i in range(20):
                    if i >= int(20 * filled):
                        break
                    a0 = i / 20 * math.tau - math.pi / 2
                    a1 = (i + 1) / 20 * math.tau - math.pi / 2
                    cx, cy = x + 12, y
                    pygame.draw.polygon(surf, col, [
                        (cx, cy),
                        (cx + math.cos(a0) * 10, cy + math.sin(a0) * 10),
                        (cx + math.cos((a0 + a1) / 2) * 10, cy + math.sin((a0 + a1) / 2) * 10),
                        (cx + math.cos(a1) * 10, cy + math.sin(a1) * 10)])
            border = (255, 255, 255) if self.hover_id == tid else ((120, 220, 140) if avail else (70, 70, 80))
            pygame.draw.circle(surf, border, (x + 12, y), 10, 1)
            rank_txt = self.font.render("%d" % rank, False, S.COL_WHITE)
            surf.blit(rank_txt, (x + 9, y - 4))
        if self.hover_id and self.hover_id in self.talents:
            t = self.talents[self.hover_id]
            box_w = 190
            tx = min(S.INTERNAL_W - box_w - 4, 8)
            ty = S.INTERNAL_H - 70
            pygame.draw.rect(surf, (16, 18, 26), (tx, ty, box_w, 58))
            pygame.draw.rect(surf, S.COL_UI_LIGHT, (tx, ty, box_w, 58), 1)
            draw_text_wrapped(surf, t["name"], (tx + 6, ty + 4), box_w - 10, 10, (240, 220, 160))
            draw_text_wrapped(surf, t["desc"], (tx + 6, ty + 18), box_w - 10, 8, S.COL_WHITE)
            for req in t["req"]:
                if req in self.talents and self.tt.rank(req) < 1:
                    draw_text_wrapped(surf, "Requires: " + self.talents[req]["name"],
                                      (tx + 6, ty + 40), box_w - 10, 8, (220, 120, 110))
        if self.msg_t > 0 and self.msg:
            m = self.font.render(self.msg, False, (240, 200, 120))
            surf.blit(m, (S.INTERNAL_W // 2 - m.get_width() // 2, S.INTERNAL_H - 46))
        self.back.draw(surf)
        hint = self.font.render("Click a node to spend a point. ESC to save & exit.", False, (100, 100, 110))
        surf.blit(hint, (10, S.INTERNAL_H - 12))

