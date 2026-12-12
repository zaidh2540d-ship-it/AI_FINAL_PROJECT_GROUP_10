"""Cute rounded widgets drawn at REAL resolution (crisp text). Shared by menu, setup and game screens."""
import math
import os
import time

import pygame

from chess_ai.ui import sprites as S

FONT_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "..", "assets", "fonts", "pixel.ttf")


def make_fonts():
    """-> ({'sm','md','lg','xl': Font}, antialias). Uses assets/fonts/pixel.ttf if present (crisp, no smoothing)."""
    if os.path.exists(FONT_PATH):
        sizes, aa = dict(sm=16, md=16, lg=24, xl=40), False
        make = lambda n: pygame.font.Font(FONT_PATH, n)
    else:
        names, sizes, aa = "consolas,couriernew,menlo,dejavusansmono,monospace", dict(sm=15, md=19, lg=28, xl=52), True
        make = lambda n: pygame.font.SysFont(names, n, bold=True)
    return {k: make(v) for k, v in sizes.items()}, aa


def lighten(c, k=26): return tuple(min(255, v + k) for v in c)
def darken(c, k=40): return tuple(max(0, v - k) for v in c)
def ease_out(t): return 1 - (1 - t) ** 3


def text(app, surf, s, pos, color=S.TEXT, size="md", center=False, wrap=None, shadow=False):
    """Draw text; returns the y below it. center=True -> pos is the centre of a single line; wrap = max width in px."""
    f, lines = app.fonts[size], [s]
    if wrap:
        lines, line = [], ""
        for word in s.split():
            t = (line + " " + word).strip()
            if f.size(t)[0] > wrap and line: lines.append(line); line = word
            else: line = t
        lines.append(line)
    x, y = pos
    for line in lines:
        if not line: continue
        img = f.render(line, app.aa, color)
        r = img.get_rect(center=(x, y)) if center else img.get_rect(topleft=(x, y))
        if shadow: surf.blit(f.render(line, app.aa, darken(color, 130)), r.move(3, 3))
        surf.blit(img, r)
        y += f.get_linesize()
    return y + 4


def rounded_panel(surf, rect, color, radius=22, depth=6):
    pygame.draw.rect(surf, darken(color, 28), pygame.Rect(rect).move(0, depth), border_radius=radius)
    pygame.draw.rect(surf, color, rect, border_radius=radius)


def cute_rect(surf, rect, face, shadow, radius=14, depth=6, pressed=False):
    """Rounded button body with a drop shadow and a glossy highlight; returns the face rect."""
    r = pygame.Rect(rect)
    if not pressed: pygame.draw.rect(surf, shadow, r.move(0, depth), border_radius=radius)
    top = r.move(0, depth if pressed else 0)
    pygame.draw.rect(surf, face, top, border_radius=radius)
    pygame.draw.rect(surf, lighten(face, 40), (top.x + radius, top.y + 4, max(1, top.w - 2 * radius), 3), border_radius=2)
    return top


_bg = {}


def draw_bg(surf, now):
    """Slowly scrolling checkerboard background (pre-rendered once per window size)."""
    w, h = surf.get_size()
    cell = 64
    if (w, h) not in _bg:
        big = pygame.Surface((w + 2 * cell, h + 2 * cell))
        big.fill(S.BG1)
        for y in range(h // cell + 3):
            for x in range(w // cell + 3):
                if (x + y) % 2 == 0: big.fill(S.BG2, (x * cell, y * cell, cell, cell))
        _bg[(w, h)] = big
    o = int(now * 14) % (2 * cell)
    surf.blit(_bg[(w, h)], (-o, -o))


class Button:
    """Rounded button. Squishes while held, 'pops' on release, then runs `action` after `delay` seconds."""

    def __init__(self, label, colors, action, icon=None, size="lg", delay=0.14, fg=(52, 32, 28)):
        self.label, self.colors, self.action, self.icon, self.size, self.delay, self.fg = label, colors, action, icon, size, delay, fg
        self.rect, self.down, self.enabled = pygame.Rect(0, 0, 10, 10), False, True
        self.t0 = self.fire_at = None

    def place(self, cx, cy, w, h):
        self.rect = pygame.Rect(0, 0, int(w), int(h))
        self.rect.center = (int(cx), int(cy))

    def handle(self, e):
        if not self.enabled: return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.rect.collidepoint(e.pos):
            self.down = True
            return True
        if e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.down:
            self.down = False
            if self.rect.collidepoint(e.pos):
                self.t0 = time.time(); self.fire_at = self.t0 + self.delay
                self._play_click = True
            return True
        return False

    def update(self, now):
        if self.fire_at is not None and now >= self.fire_at:
            self.fire_at = None
            self.action()

    def draw(self, app, now):
        if getattr(self, "_play_click", False):
            self._play_click = False
            app.sounds.play("click")
        s = 1.0
        if self.t0 is not None:                                       # pop: overshoot then settle
            t = (now - self.t0) / 0.32
            if t < 1: s = 1 + 0.16 * math.sin(math.pi * t) * (1 - 0.5 * t)
            else: self.t0 = None
        if self.down: s = 0.94                                        # squish while held
        r = self.rect.inflate(int(self.rect.w * (s - 1)), int(self.rect.h * (s - 1)))
        face, shadow = self.colors if self.enabled else S.BTN["grey"]
        if self.enabled and not self.down and self.rect.collidepoint(pygame.mouse.get_pos()): face = lighten(face)
        top = cute_rect(app.screen, r, face, shadow, radius=int(r.h * 0.32), depth=max(4, r.h // 10), pressed=self.down)
        if self.icon: self.icon(app, top.center, s, now)
        if self.label: text(app, app.screen, self.label, top.center, self.fg if self.enabled else (200, 196, 212), self.size, center=True)


class Dropdown:
    """Closed: a rounded box showing the value. Open: a list of options drawn on top of everything (draw_list)."""

    def __init__(self, label, options, index=0):
        self.label, self.options, self.index, self.open = label, list(options), index, False
        self.rect, self.row_h = pygame.Rect(0, 0, 10, 10), 40

    @property
    def value(self): return self.options[self.index]

    def place(self, x, y, w, h=44): self.rect = pygame.Rect(int(x), int(y), int(w), int(h))

    def list_rects(self):
        return [pygame.Rect(self.rect.x, self.rect.bottom + 8 + i * self.row_h, self.rect.w, self.row_h) for i in range(len(self.options))]

    def handle(self, e):
        if e.type != pygame.MOUSEBUTTONDOWN or e.button != 1: return False
        if self.open:
            for i, r in enumerate(self.list_rects()):
                if r.collidepoint(e.pos): self.index, self.open = i, False; return True
            self.open = False                                         # click elsewhere closes the list
            return self.rect.collidepoint(e.pos)
        if self.rect.collidepoint(e.pos): self.open = True; return True
        return False

    def draw(self, app):
        scr, r = app.screen, self.rect
        text(app, scr, self.label, (r.x + 6, r.y - 22), S.DIM, "sm")
        cute_rect(scr, r, (96, 86, 142), (56, 48, 92), radius=14, depth=5)
        scr.blit(app.fonts["md"].render(str(self.value), app.aa, S.TEXT), (r.x + 16, r.centery - 10))
        cx, cy = r.right - 24, r.centery                              # caret
        pts = [(cx - 7, cy - 3), (cx + 7, cy - 3), (cx, cy + 5)] if not self.open else [(cx - 7, cy + 4), (cx + 7, cy + 4), (cx, cy - 4)]
        pygame.draw.polygon(scr, S.GOLD, pts)

    def draw_list(self, app):
        if not self.open: return
        scr, mouse = app.screen, pygame.mouse.get_pos()
        rects = self.list_rects()
        back = pygame.Rect(rects[0].x - 6, rects[0].y - 6, self.rect.w + 12, self.row_h * len(rects) + 12)
        rounded_panel(scr, back, (66, 58, 108), 16, depth=5)
        for i, r in enumerate(rects):
            hov = r.collidepoint(mouse)
            if hov or i == self.index: pygame.draw.rect(scr, S.GOLD if hov else (110, 98, 160), r.inflate(-8, -6), border_radius=10)
            scr.blit(app.fonts["md"].render(str(self.options[i]), app.aa, (52, 32, 28) if hov else S.TEXT), (r.x + 16, r.centery - 10))
