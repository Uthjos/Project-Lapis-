import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import pygame

from src.game_scene import main_game
from src.main_menu_scene import main_menu
from src.scenes import Scene
from src.settings import SCREEN_HEIGHT, SCREEN_WIDTH
from src.settings_config import load_settings

SCENES = {
    Scene.MENU: main_menu,
    Scene.GAME: main_game,
}


def main():
    pygame.init()

    graphics = load_settings()["graphics"]

    resolution = (graphics["width"], graphics["height"])
    flags = pygame.FULLSCREEN if graphics["fullscreen"] else 0

    try:
        screen = pygame.display.set_mode(resolution, flags)
    except pygame.error:
        screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))

    pygame.display.set_caption("Project Lapis")

    scene = Scene.MENU
    while scene != Scene.QUIT:
        scene = SCENES[scene](screen)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
