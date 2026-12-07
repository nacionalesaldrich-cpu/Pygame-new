"""Interactive exploration-aware dungeon atlas with clickable waypoints."""
from collections import deque
import pygame
import settings as S

KIND_COLORS = {
    "start": (140,205,150), "combat": (118,126,145), "elite": (220,145,90),
    "treasure": (245,205,85), "shop": (95,185,235), "heal": (145,230,165),
    "secret": (185,135,235), "miniboss": (235,100,125), "boss": (245,75,75),
}
KIND_ICONS = {"start":"S","combat":"C","elite":"E","treasure":"$","shop":"M",
              "heal":"+","secret":"?","miniboss":"m","boss":"B"}
KIND_NAMES = {"start":"ENTRANCE","combat":"COMBAT","elite":"ELITE","treasure":"TREASURE",
              "shop":"MERCHANT","heal":"SHRINE","secret":"SECRET","miniboss":"MINI-BOSS","boss":"BOSS"}

class Minimap:
    CELL = 7
    GAP = 2

    def __init__(self, dmap):
        self.dmap = dmap
        self.open = False
        self.waypoint = None
        self.hovered = None
        self.selected_room = None
        self.zoom = 1.0
        self._layout = {}
        self._layout_rect = pygame.Rect(36, 56, S.INTERNAL_W - 72, S.INTERNAL_H - 126)

    @staticmethod
    def normalize_pos(pos):
        x, y = pos
        if x > S.INTERNAL_W or y > S.INTERNAL_H:
            x //= S.SCALE
            y //= S.SCALE
        return int(x), int(y)

    def prepare_layout(self):
        self._build_layout(self._layout_rect)

    def handle_event(self, event):
        if not self.open:
            return False
        if event.type == pygame.MOUSEMOTION:
            self.handle_mouse(self.normalize_pos(event.pos))
            return True
        if event.type == pygame.MOUSEWHEEL:
            self.zoom = max(0.75, min(1.6, self.zoom + event.y * 0.1))
            self.prepare_layout()
            return True
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 4:
                self.zoom = min(1.6, self.zoom + 0.1)
                self.prepare_layout()
                return True
            if event.button == 5:
                self.zoom = max(0.75, self.zoom - 0.1)
                self.prepare_layout()
                return True
            if event.button == 1:
                self.handle_click(self.normalize_pos(event.pos))
                return True
        return False

    def visible_rooms(self):
        visible = set()
        for room in self.dmap.room_list:
            if room.visited:
                visible.add((room.gx, room.gy))
                visible.update((n.gx, n.gy) for _, n in self.dmap.neighbors_of(room))
        return visible

    def _route(self, start, goal):
        if goal is None:
            return []
        visible = self.visible_rooms()
        if start not in visible or goal not in visible:
            return []
        queue = deque([start])
        previous = {start: None}
        while queue:
            here = queue.popleft()
            if here == goal:
                break
            room = self.dmap.rooms.get(here)
            if room:
                for _, nxt in self.dmap.neighbors_of(room):
                    key = (nxt.gx, nxt.gy)
                    if key in visible and key not in previous:
                        previous[key] = here
                        queue.append(key)
        if goal not in previous:
            return []
        path, node = [], goal
        while node is not None:
            path.append(node)
            node = previous[node]
        return list(reversed(path))

    def draw(self, surf, x, y, current_room):
        visible = self.visible_rooms()
        minx = min(k[0] for k in self.dmap.rooms)
        miny = min(k[1] for k in self.dmap.rooms)
        for gx, gy in sorted(visible):
            room = self.dmap.rooms[(gx, gy)]
            sx = x + (gx-minx) * (self.CELL+self.GAP)
            sy = y + (gy-miny) * (self.CELL+self.GAP)
            col = KIND_COLORS.get(room.kind, (100,100,110))
            pygame.draw.rect(surf, (22,23,31), (sx-1,sy-1,self.CELL+2,self.CELL+2))
            if room is current_room:
                pygame.draw.rect(surf, (255,255,255), (sx-2,sy-2,self.CELL+4,self.CELL+4),1)
            pygame.draw.rect(surf, col if room.visited else (68,72,86),
                             (sx,sy,self.CELL,self.CELL))

    def _build_layout(self, rect):
        keys = list(self.dmap.rooms)
        minx,maxx = min(k[0] for k in keys),max(k[0] for k in keys)
        miny,maxy = min(k[1] for k in keys),max(k[1] for k in keys)
        cols,rows = maxx-minx+1,maxy-miny+1
        cell = min(34,(rect.width-56)//max(1,cols),(rect.height-76)//max(1,rows))
        cell = max(18,int(cell*self.zoom))
        gap = max(5,cell//4)
        total_w,total_h = cols*cell+(cols-1)*gap,rows*cell+(rows-1)*gap
        ox,oy = rect.centerx-total_w//2,rect.centery-total_h//2+8
        self._layout = {}
        for (gx,gy) in self.dmap.rooms:
            self._layout[(gx,gy)] = pygame.Rect(ox+(gx-minx)*(cell+gap),
                                                oy+(gy-miny)*(cell+gap),cell,cell)

    def handle_click(self, pos):
        if not self.open:
            return False
        if not self._layout:
            self.prepare_layout()
        visible = self.visible_rooms()
        for key, rect in self._layout.items():
            if rect.collidepoint(pos) and key in visible:
                self.selected_room = key
                self.waypoint = None if self.waypoint == key else key
                return True
        self.selected_room = None
        return False

    def handle_mouse(self, pos):
        self.hovered = None
        if self.open:
            for key,rect in self._layout.items():
                if rect.collidepoint(pos) and key in self.visible_rooms():
                    self.hovered = key
                    break

    def draw_full(self, surf, current_room):
        shade = pygame.Surface((S.INTERNAL_W,S.INTERNAL_H),pygame.SRCALPHA)
        shade.fill((5,6,12,225))
        surf.blit(shade,(0,0))
        panel = pygame.Rect(24,22,S.INTERNAL_W-48,S.INTERNAL_H-44)
        pygame.draw.rect(surf,(18,20,29),panel,border_radius=5)
        pygame.draw.rect(surf,(105,112,137),panel,2,border_radius=5)
        font = pygame.font.SysFont("consolas",11,bold=True)
        small = pygame.font.SysFont("consolas",8)
        surf.blit(font.render("DUNGEON ATLAS",False,(230,220,190)),(panel.x+14,panel.y+10))
        seed = small.render("SEED %s | FLOOR %d" % (self.dmap.seed,self.dmap.region_id+1),False,(130,145,170))
        surf.blit(seed,(panel.right-seed.get_width()-14,panel.y+13))
        area = pygame.Rect(panel.x+12,panel.y+34,panel.width-24,panel.height-70)
        self._layout_rect = area
        self._build_layout(area)
        visible = self.visible_rooms()
        route = self._route((current_room.gx,current_room.gy),self.waypoint) if self.waypoint in visible else []
        for key,room in self.dmap.rooms.items():
            if key not in visible: continue
            a = self._layout[key]
            for _,neighbor in self.dmap.neighbors_of(room):
                nk = (neighbor.gx,neighbor.gy)
                if nk in visible and key < nk:
                    b = self._layout[nk]
                    col = (180,170,130) if key in route and nk in route else (68,76,91)
                    pygame.draw.line(surf,col,a.center,b.center,3)
        for key in route:
            pygame.draw.rect(surf,(225,190,105),self._layout[key].inflate(8,8),1,border_radius=4)
        for key,room in self.dmap.rooms.items():
            if key not in visible: continue
            rect = self._layout[key]
            col = KIND_COLORS.get(room.kind,(100,100,110))
            pygame.draw.rect(surf,(8,9,14),rect.inflate(4,4),border_radius=3)
            pygame.draw.rect(surf,col if room.visited else (67,73,88),rect,border_radius=3)
            icon = small.render(KIND_ICONS.get(room.kind,"?"),False,(17,20,27))
            surf.blit(icon,icon.get_rect(center=rect.center))
            if room is current_room:
                pygame.draw.rect(surf,(255,255,255),rect.inflate(6,6),2,border_radius=4)
                pygame.draw.circle(surf,(255,255,255),(rect.centerx,rect.top-5),3)
            if key == self.waypoint:
                pygame.draw.circle(surf,(255,220,110),(rect.right+2,rect.top-2),4,1)
        self.handle_mouse(self.normalize_pos(pygame.mouse.get_pos()))
        info_key = self.hovered or self.selected_room
        if info_key:
            room = self.dmap.rooms[info_key]
            state = "CLEARED" if room.cleared else "UNCLEARED"
            info = "%s ROOM | %s | %s" % (KIND_NAMES.get(room.kind,"UNKNOWN"), state,
                                           "VISITED" if room.visited else "UNEXPLORED")
            tip = small.render(info,False,(245,230,190))
        else:
            tip = small.render("CLICK A REVEALED ROOM TO SELECT / SET WAYPOINT",False,(145,155,175))
        surf.blit(tip,(panel.x+14,panel.bottom-29))
        legend = "S START  C COMBAT  E ELITE  $ TREASURE  M SHOP  + SHRINE  ? SECRET  B BOSS"
        surf.blit(small.render(legend,False,(155,165,185)),(panel.x+14,panel.bottom-16))
        close = small.render("[M / TAB / ESC] CLOSE   [WHEEL] ZOOM   [CLICK] WAYPOINT",False,(210,195,155))
        surf.blit(close,(panel.right-close.get_width()-14,panel.bottom-16))
