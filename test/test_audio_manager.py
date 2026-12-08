
from unittest.mock import Mock

import pygame
import pytest

from src.ux.audio_manager import AudioManager


@pytest.fixture
def audio():
    return AudioManager()


def test_default_volume(audio):
    assert audio.master_volume == 1.0


def test_default_mute_status(audio):
    assert audio.muted is False


def test_set_volume(audio):
    audio.set_volume(0.5)
    assert audio.master_volume == 0.5


def test_volume_upper_limit(audio):
    audio.set_volume(1.5)
    assert audio.master_volume == 1.0


def test_volume_lower_limit(audio):
    audio.set_volume(-0.5)
    assert audio.master_volume == 0.0


def test_mute(audio):
    audio.set_muted(True)
    assert audio.muted is True


def test_unmute_preserves_volume(audio):
    audio.set_volume(0.4)
    audio.set_muted(True)
    audio.set_muted(False)

    assert audio.muted is False
    assert audio.master_volume == 0.4


def test_load_sound(audio, monkeypatch):
    sound = Mock()
    monkeypatch.setattr(pygame.mixer, "Sound", Mock(return_value=sound))

    audio.load_sound("sword_attack", "sword_attack.ogg")

    assert audio.sounds["sword_attack"] is sound


def test_play_sound(audio):
    sound = Mock()
    audio.sounds["sword_attack"] = sound

    audio.play_sound("sword_attack")

    sound.play.assert_called_once()


def test_muted_sound_does_not_play(audio):
    sound = Mock()
    audio.sounds["sword_attack"] = sound

    audio.set_muted(True)
    audio.play_sound("sword_attack")

    sound.play.assert_not_called()


def test_volume_applied_to_sound(audio):
    sound = Mock()
    audio.sounds["sword_attack"] = sound

    audio.set_volume(0.5)

    sound.set_volume.assert_called_with(0.5)
