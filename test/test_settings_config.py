
from src.settings_config import (
    load_settings,
    save_audio_settings,
    save_graphics_settings,
)


def test_default_settings(tmp_path):
    path = tmp_path / "settings.json"

    settings = load_settings(path)

    assert settings["audio"]["master_volume"] == 1.0
    assert settings["audio"]["muted"] is False


def test_save_settings(tmp_path):
    path = tmp_path / "settings.json"

    save_audio_settings(0.5, False, path)

    assert path.exists()


def test_load_saved_volume(tmp_path):
    path = tmp_path / "settings.json"

    save_audio_settings(0.4, False, path)
    settings = load_settings(path)

    assert settings["audio"]["master_volume"] == 0.4


def test_load_saved_mute_status(tmp_path):
    path = tmp_path / "settings.json"

    save_audio_settings(0.7, True, path)
    settings = load_settings(path)

    assert settings["audio"]["muted"] is True


def test_corrupted_settings(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text("invalid JSON", encoding="utf-8")

    settings = load_settings(path)

    assert settings["audio"]["master_volume"] == 1.0
    assert settings["audio"]["muted"] is False


def test_invalid_volume(tmp_path):
    path = tmp_path / "settings.json"

    save_audio_settings(2.0, False, path)
    settings = load_settings(path)

    assert settings["audio"]["master_volume"] == 1.0


def test_invalid_mute_status(tmp_path):
    path = tmp_path / "settings.json"

    save_audio_settings(0.5, "invalid", path)
    settings = load_settings(path)

    assert settings["audio"]["muted"] is False


def test_default_graphics_settings(tmp_path):
    path = tmp_path / "settings.json"
    graphics = load_settings(path)["graphics"]

    assert graphics["width"] == 1280
    assert graphics["height"] == 720
    assert graphics["fullscreen"] is False
    assert graphics["fps_limit"] == 60


def test_save_graphics_resolution(tmp_path):
    path = tmp_path / "settings.json"

    save_graphics_settings(1600, 900, False, 60, path)
    graphics = load_settings(path)["graphics"]

    assert graphics["width"] == 1600
    assert graphics["height"] == 900


def test_save_fullscreen(tmp_path):
    path = tmp_path / "settings.json"

    save_graphics_settings(1280, 720, True, 60, path)

    assert load_settings(path)["graphics"]["fullscreen"] is True


def test_save_fps_limit(tmp_path):
    path = tmp_path / "settings.json"

    save_graphics_settings(1280, 720, False, 120, path)

    assert load_settings(path)["graphics"]["fps_limit"] == 120


def test_invalid_resolution(tmp_path):
    path = tmp_path / "settings.json"

    save_graphics_settings(-100, 500, False, 60, path)
    graphics = load_settings(path)["graphics"]

    assert graphics["width"] == 1280
    assert graphics["height"] == 720


def test_invalid_fps_limit(tmp_path):
    path = tmp_path / "settings.json"

    save_graphics_settings(1280, 720, False, 999, path)

    assert load_settings(path)["graphics"]["fps_limit"] == 60


def test_invalid_fullscreen(tmp_path):
    path = tmp_path / "settings.json"

    save_graphics_settings(1280, 720, "invalid", 60, path)

    assert load_settings(path)["graphics"]["fullscreen"] is False


def test_graphics_preserves_audio_settings(tmp_path):
    path = tmp_path / "settings.json"

    save_audio_settings(0.4, True, path)
    save_graphics_settings(1600, 900, False, 120, path)

    audio = load_settings(path)["audio"]

    assert audio["master_volume"] == 0.4
    assert audio["muted"] is True


def test_audio_preserves_graphics_settings(tmp_path):
    path = tmp_path / "settings.json"

    save_graphics_settings(1600, 900, True, 120, path)
    save_audio_settings(0.5, False, path)

    graphics = load_settings(path)["graphics"]

    assert graphics["width"] == 1600
    assert graphics["height"] == 900
    assert graphics["fullscreen"] is True
    assert graphics["fps_limit"] == 120
