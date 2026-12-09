
import json
import logging
from pathlib import Path

from src.settings import SCREEN_HEIGHT, SCREEN_WIDTH

SETTINGS_PATH = Path.home() / ".project_lapis" / "settings.json"

SUPPORTED_RESOLUTIONS = (
    (1280, 720),
    (1600, 900),
    (1920, 1080),
)

SUPPORTED_FPS = (30, 60, 120)


def load_settings(path=SETTINGS_PATH):
    defaults = {
        "audio": {
            "master_volume": 1.0,
            "muted": False,
        },

        "graphics": {
            "width": SCREEN_WIDTH,
            "height": SCREEN_HEIGHT,
            "fullscreen": False,
            "fps_limit": 60,
        },
    }

    try:
        settings = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defaults

    if not isinstance(settings, dict):
        return defaults

    audio = settings.get("audio")

    if not isinstance(audio, dict):
        audio = defaults["audio"]

    volume = audio.get("master_volume")
    muted = audio.get("muted")

    if type(volume) not in (int, float) or not 0 <= volume <= 1:
        audio["master_volume"] = 1.0

    if not isinstance(muted, bool):
        audio["muted"] = False


    settings["audio"] = audio

    # Validate graphics settings
    graphics = settings.get("graphics")

    if not isinstance(graphics, dict):
        graphics = defaults["graphics"]

    width = graphics.get("width")
    height = graphics.get("height")

    if (
        type(width) is not int
        or type(height) is not int
        or (width, height) not in SUPPORTED_RESOLUTIONS
    ):
        graphics["width"] = SCREEN_WIDTH
        graphics["height"] = SCREEN_HEIGHT

    if not isinstance(graphics.get("fullscreen"), bool):
        graphics["fullscreen"] = False

    fps = graphics.get("fps_limit")

    if type(fps) is not int or fps not in SUPPORTED_FPS:
        graphics["fps_limit"] = 60

    settings["graphics"] = graphics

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


def save_graphics_settings(
    width, height, fullscreen, fps_limit, path=SETTINGS_PATH
):
    settings = load_settings(path)

    settings["graphics"] = {
        "width": width,
        "height": height,
        "fullscreen": fullscreen,
        "fps_limit": fps_limit,
    }

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(settings, indent=4),
            encoding="utf-8",
        )
    except OSError as error:
        logging.getLogger(__name__).warning(
            "Could not save graphics settings: %s", error
        )
