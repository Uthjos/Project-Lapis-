
from pathlib import Path

import pygame


class AudioManager:

    def __init__(self):
        if not pygame.mixer.get_init():
            pygame.mixer.init()

        self.sounds = {}
        self.audio_directory = (
            Path(__file__).resolve().parent.parent / "assets" / "audio"
        )

    def load_sound(self, name, filename):
        sound_path = self.audio_directory / "sfx" / filename
        self.sounds[name] = pygame.mixer.Sound(str(sound_path))

    def play_sound(self, name):
        self.sounds[name].play()
