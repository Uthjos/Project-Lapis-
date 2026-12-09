import os
import sys
from pathlib import Path

# Must be set before pygame is imported anywhere so no real window/audio opens.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pygame
import pytest

SPRITE_DIR = PROJECT_ROOT / "src" / "assets" / "sprites"
SLIME_DIR = SPRITE_DIR / "Crypt Slime" / "Sprite Sheets"
CHARACTER_DIR = SPRITE_DIR / "Adventurer"


@pytest.fixture
def screen():
    """A headless 1280x720 display (needed for convert_alpha and image loading)."""
    pygame.init()
    surface = pygame.display.set_mode((1280, 720))
    pygame.event.clear()
    yield surface


@pytest.fixture
def slime_assets(screen):
    """Slime sprite sheets loaded once into the class."""
    from src.object_class.slime import Slime
    Slime.load_assets(SLIME_DIR)
    return Slime


@pytest.fixture
def monster_assets(screen):
    """Sprite sheets of every monster in the spawn table, loaded once into their classes."""
    from src.object_class.monster_spawner import load_monster_assets

    load_monster_assets(SPRITE_DIR)


@pytest.fixture
def character_assets(screen):
    """Adventurer sprite sheets loaded once into the class."""
    from src.object_class.character import Character

    Character.load_assets(CHARACTER_DIR)
    return Character
