
import json
import logging
from pathlib import Path

SETTINGS_PATH = Path.home() / ".project_lapis" / "settings.json"


def load_settings(path=SETTINGS_PATH):
    defaults = {
        "audio": {
            "master_volume": 1.0,
            "muted": False,
        }
    }

    try:
        settings = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defaults

    if not isinstance(settings, dict):
        return defaults

    audio = settings.get("audio")

    if not isinstance(audio, dict):
        settings["audio"] = defaults["audio"]
        return settings

    volume = audio.get("master_volume")
    muted = audio.get("muted")

    if type(volume) not in (int, float) or not 0 <= volume <= 1:
        audio["master_volume"] = 1.0

    if not isinstance(muted, bool):
        audio["muted"] = False

    return settings


def save_audio_settings(volume, muted, path=SETTINGS_PATH):
    settings = load_settings(path)

    settings["audio"] = {
        "master_volume": volume,
        "muted": muted,
    }

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(settings, indent=4),
            encoding="utf-8",
        )
    except OSError as error:
        logging.getLogger(__name__).warning(
            "Could not save settings: %s", error
        )
