"""Sound effects loader and player for assets/sounds/."""
from pathlib import Path
import pygame

SOUND_DIR = Path(__file__).resolve().parents[3] / "assets" / "sounds"
FILES = {
    "move": "move-self.mp3",
    "capture": "capture.mp3",
    "castle": "castle.mp3",
    "check": "move-check.mp3",
    "promote": "promote.mp3",
    "game_end": "game-end.mp3",
    "click": "click sound.mp3",
}


class SoundBank:
    def __init__(self):
        self.sounds = {}
        self.muted = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
        except Exception:
            return
        for key, filename in FILES.items():
            path = SOUND_DIR / filename
            if path.exists():
                try:
                    self.sounds[key] = pygame.mixer.Sound(str(path))
                except Exception:
                    pass

    def play(self, key: str):
        if self.muted:
            return
        snd = self.sounds.get(key)
        if snd is not None:
            try:
                snd.play()
            except Exception:
                pass
