"""Window + screen manager: Menu -> Setup -> Game. main.py creates App and calls run()."""
import sys
import time

import pygame

from chess_ai.ui import sprites as S
from chess_ai.ui.sounds import SoundBank
from chess_ai.ui.widgets import make_fonts


class App:
    def __init__(self, scale=None, fullscreen=True):
        pygame.init()
        self._user_scale = scale
        self.fullscreen = fullscreen
        self._set_display()
        pygame.display.set_caption("Pixel Chess")
        self.fonts, self.aa = make_fonts()
        self.sprites = S.build_sprites()
        self.sounds = SoundBank()
        self._big = {}
        from chess_ai.ui.screens import MenuScreen, SetupScreen
        self.menu, self.setup = MenuScreen(self), SetupScreen(self)
        self.current = self.menu

    def _set_display(self):
        info = pygame.display.Info()
        dw, dh = info.current_w, info.current_h
        if self.fullscreen:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            sw, sh = self.screen.get_size()
            if self._user_scale is not None:
                self.scale = self._user_scale
            else:
                self.scale = max(2, min((sw - S.PANEL_PX) // S.BOARD, sh // S.BOARD)) if sw > S.PANEL_PX and sh > 0 else 3
        else:
            if self._user_scale is not None:
                self.scale = self._user_scale
            else:
                self.scale = max(2, min(5, (dh - 140) // S.BOARD)) if dh > 0 else 3
            bw = S.BOARD * self.scale
            self.screen = pygame.display.set_mode((bw + S.PANEL_PX, bw))

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self._set_display()

    def big(self, letter, k):                                         # sprite scaled k times (nearest-neighbour), cached
        if (letter, k) not in self._big:
            n = S.SPRITE * k
            self._big[(letter, k)] = pygame.transform.scale(self.sprites[letter], (n, n))
        return self._big[(letter, k)]

    def mini(self, letter, px=18):                                    # small crisp sprite for move history icons
        key = ("mini", letter, px)
        if key not in self._big:
            self._big[key] = pygame.transform.scale(self.sprites[letter], (px, px))
        return self._big[key]

    def goto_menu(self): self.current = self.menu
    def goto_setup(self): self.current = self.setup

    def start_game(self, white_cfg, black_cfg):
        from chess_ai.ui.game import GameScreen
        self.current = GameScreen(self, white_cfg, black_cfg)

    def quit(self):
        pygame.quit()
        sys.exit()

    def run(self):
        clock = pygame.time.Clock()
        while True:
            for e in pygame.event.get():
                if e.type == pygame.QUIT: self.quit()
                if e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                    self.toggle_fullscreen()
                    continue
                if e.type == pygame.KEYDOWN and e.key == pygame.K_m:
                    self.sounds.muted = not self.sounds.muted
                    continue
                self.current.handle(e)
            now = time.time()
            self.current.update(now)
            self.current.draw(now)
            pygame.display.flip()
            clock.tick(60)
