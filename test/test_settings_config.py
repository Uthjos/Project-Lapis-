
from src.settings_config import load_settings, save_audio_settings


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
