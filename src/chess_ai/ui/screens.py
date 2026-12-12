"""Main menu and game-setup screens."""
import math
import random
import time

import pygame

from chess_ai.engine import search
from chess_ai.ui import sprites as S
from chess_ai.ui.widgets import Button, Dropdown, draw_bg, ease_out, rounded_panel, text

DICE = ["..ooooooo..", ".o#######o.", "o#########o", "o#p#####p#o", "o#########o", "o####p####o",
        "o#########o", "o#p#####p#o", "o#########o", ".o#######o.", "..ooooooo.."]      # pixel dice = the reroll icon
DICE_COLORS = {"o": (60, 36, 40), "#": (255, 248, 230), "p": (60, 36, 40)}


def build_dice():
    surf = pygame.Surface((11, 11), pygame.SRCALPHA)
    for y, row in enumerate(DICE):
        for x, ch in enumerate(row):
            if ch in DICE_COLORS: surf.set_at((x, y), DICE_COLORS[ch])
    return surf


class MenuScreen:
    def __init__(self, app):
        self.app = app
        self.start = Button("START", S.BTN["green"], app.goto_setup)
        self.exit = Button("EXIT", S.BTN["coral"], app.quit)

    def handle(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE: self.app.quit()
            elif e.key == pygame.K_RETURN: self.app.goto_setup()
            return
        for b in (self.start, self.exit):
            if b.handle(e): return

    def update(self, now):
        self.start.update(now); self.exit.update(now)

    def draw(self, now):
        app = self.app
        scr = app.screen
        w, h = scr.get_size()
        draw_bg(scr, now)
        for letter, fx, ph in (("N", .22, 0.0), ("q", .78, 1.6)):          # bobbing pieces
            img = app.big(letter, 5)
            scr.blit(img, img.get_rect(center=(int(w * fx), int(h * .34) + int(9 * math.sin(now * 2 + ph)))))
        text(app, scr, "PIXEL", (w // 2, int(h * .17)), S.GOLD, "xl", center=True, shadow=True)
        text(app, scr, "CHESS", (w // 2, int(h * .17) + 62), S.TEXT, "xl", center=True, shadow=True)
        self.start.place(w // 2, int(h * .6), 300, 72)
        self.exit.place(w // 2, int(h * .6) + 100, 300, 72)
        self.start.draw(app, now); self.exit.draw(app, now)
        text(app, scr, "CS220 AI Project  -  Minimax + Alpha-Beta", (w // 2, h - 28), S.DIM, "sm", center=True)


class SetupScreen:
    MODES = ("random", "lw", "lb")        # colour modes: random | Player 1 white | Player 1 black

    def __init__(self, app):
        self.app = app
        self.mode_idx, self.t0 = -1, -10.0                   # -1 = start state "P1 white"; first click -> random, then P1 W, P1 B, random...
        algos = search.available()
        default = algos.index("alphabeta") if "alphabeta" in algos else 0
        self.dd = [{"kind": Dropdown("PLAYER", ["Human", "AI"], i), "algo": Dropdown("ALGORITHM", algos, default),
                    "depth": Dropdown("DEPTH", ["1", "2", "3", "4", "5"], 2)} for i in (0, 1)]    # P1 human, P2 AI by default
        self.reroll = Button("", S.BTN["amber"], self.cycle, icon=self.dice_icon, delay=0.0)
        self.play = Button("PLAY", S.BTN["green"], self.start)
        self.back = Button("< BACK", S.BTN["violet"], app.goto_menu, size="md", fg=S.TEXT)
        self.dice = build_dice()

    # ---- state ----
    def cycle(self):
        self.mode_idx = (self.mode_idx + 1) % 3
        self.t0 = time.time()

    def colors(self):
        m = "lw" if self.mode_idx < 0 else self.MODES[self.mode_idx]
        return ("?", "?") if m == "random" else (("w", "b") if m == "lw" else ("b", "w"))

    def visible(self, i):
        d = self.dd[i]
        if d["kind"].value == "Human": return [d["kind"]]
        return [d["kind"], d["algo"]] + ([d["depth"]] if d["algo"].value != "random" else [])

    def cfg(self, i):
        d = self.dd[i]
        return {"kind": "human"} if d["kind"].value == "Human" else {"kind": d["algo"].value, "depth": int(d["depth"].value)}

    def start(self):
        c = self.colors()
        p1 = random.choice("wb") if c[0] == "?" else c[0]
        cfgs = (self.cfg(0), self.cfg(1))
        self.app.start_game(cfgs[0] if p1 == "w" else cfgs[1], cfgs[1] if p1 == "w" else cfgs[0])

    # ---- events ----
    def handle(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE: self.app.goto_menu()
            elif e.key == pygame.K_RETURN: self.start()
            return
        dds = [d for i in (0, 1) for d in self.visible(i)]
        for d in dds:
            if d.open and d.handle(e): return                # an open list gets the click first
        for d in dds:
            if not d.open and d.handle(e): return
        for b in (self.reroll, self.play, self.back):
            if b.handle(e): return

    def update(self, now):
        for b in (self.reroll, self.play, self.back): b.update(now)

    # ---- drawing ----
    def dice_icon(self, app, center, s, now):
        t = (now - self.t0) / 0.6
        ang = 360 * ease_out(t) if 0 <= t < 1 else 0          # one smooth spin per click
        img = pygame.transform.rotate(self.dice, -ang)        # rotate the TINY sprite, then scale: stays pixelated
        k = 5 * s
        img = pygame.transform.scale(img, (int(img.get_width() * k), int(img.get_height() * k)))
        app.screen.blit(img, img.get_rect(center=center))

    def draw(self, now):
        app = self.app
        scr = app.screen
        w, h = scr.get_size()
        draw_bg(scr, now)
        text(app, scr, "GAME SETUP", (w // 2, int(h * .075)), S.GOLD, "lg", center=True, shadow=True)
        pw, top = int(w * .38), int(h * .16)
        ph = max(int(h * .62), 356)
        pulse = 1 + 0.3 * math.sin(math.pi * min(1.0, max(0.0, (now - self.t0) / 0.35)))     # chips pop on every reroll
        cols = self.colors()
        for i in (0, 1):
            cx = int(w * (.25 if i == 0 else .75))
            rect = pygame.Rect(0, 0, pw, ph)
            rect.center = (cx, top + ph // 2)
            rounded_panel(scr, rect, (58, 50, 92), 26)
            text(app, scr, f"PLAYER {i + 1}", (cx, top + 26), S.TEXT, "md", center=True)
            if cols[i] == "?":
                text(app, scr, "?", (cx - 56, top + 82), S.GOLD, "xl", center=True)
                text(app, scr, "RANDOM", (cx - 18, top + 70), S.GOLD, "md")
            else:
                letter = "K" if cols[i] == "w" else "k"
                sz = int(S.SPRITE * 2 * pulse)
                img = pygame.transform.scale(app.sprites[letter], (sz, sz))
                scr.blit(img, img.get_rect(center=(cx - 56, top + 82)))
                text(app, scr, "WHITE" if cols[i] == "w" else "BLACK", (cx - 18, top + 70), S.TEXT, "md")
            dw, x = int(pw * .78), cx - int(pw * .78) // 2
            vis = self.visible(i)
            for n, d in enumerate(vis): d.place(x, top + 150 + n * 78, dw)
            for d in vis:
                if not d.open: d.draw(app)
        mid = pygame.Rect(0, 0, 100, 100)
        mid.center = (w // 2, top + ph // 2)
        self.reroll.place(*mid.center, 100, 100)
        self.reroll.draw(app, now)
        names = {"random": "COLORS: RANDOM", "lw": "P1 = WHITE", "lb": "P1 = BLACK"}
        text(app, scr, names["lw" if self.mode_idx < 0 else self.MODES[self.mode_idx]], (w // 2, mid.bottom + 30), S.DIM, "sm", center=True)
        self.play.place(w // 2, int(h * .9), 300, 68)
        self.play.draw(app, now)
        self.back.place(100, 40, 150, 48)
        self.back.draw(app, now)
        for i in (0, 1):                                      # open lists last, so they sit on top of everything
            for d in self.visible(i): d.draw_list(app)
