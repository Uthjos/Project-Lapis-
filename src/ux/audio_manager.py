
from pathlib import Path

import pygame

from src.settings_config import load_settings, save_audio_settings


class AudioManager:

    def __init__(self, settings_path=None):
        if not pygame.mixer.get_init():
            pygame.mixer.init()

        self.sounds = {}
        self.master_volume = 1.0
        self.muted = False
        self.settings_path = settings_path
        self.audio_directory = (
            Path(__file__).resolve().parent.parent / "assets" / "audio"
        )
        if self.settings_path is not None:
            settings = load_settings(self.settings_path)
            self.master_volume = settings["audio"]["master_volume"]
            self.muted = settings["audio"]["muted"]

    def load_sound(self, name, filename):
        sound_path = self.audio_directory / "sfx" / filename
        self.sounds[name] = pygame.mixer.Sound(str(sound_path))
        self.sounds[name].set_volume(
            .0 if self.muted else self.master_volume)

    def play_sound(self, name):
        if not self.muted:
            self.sounds[name].play()

    def set_volume(self, volume):
        self.master_volume = max(0.0, min(1.0, volume))
        self._apply_volume()
        self._save_settings()

    def set_muted(self, muted):
        self.muted = muted
        self._apply_volume()

        if self.muted:
            for sound in self.sounds.values():
                sound.stop()
        self._save_settings()

    def _apply_volume(self):
        volume = 0.0 if self.muted else self.master_volume

        for sound in self.sounds.values():
            sound.set_volume(volume)

    def _save_settings(self):
        if self.settings_path is not None:
            save_audio_settings(
                self.master_volume,
                self.muted,
                self.settings_path,
            )