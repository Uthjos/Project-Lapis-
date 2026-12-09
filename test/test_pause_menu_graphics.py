
import pygame
import pytest

from src.pause_menu import PauseMenu
from src.settings_config import load_settings


@pytest.fixture
def graphics_menu(tmp_path):
    pygame.font.init()

    path = tmp_path / "settings.json"
    menu = PauseMenu()
    menu.enable_graphics(path)

    return menu, path


def press_key(menu, key):
    event = pygame.event.Event(pygame.KEYDOWN, key=key)
    menu.handle_event(event, (1280, 720))


def test_cycle_resolution(graphics_menu):
    menu, path = graphics_menu

    press_key(menu, pygame.K_r)

    graphics = load_settings(path)["graphics"]

    assert graphics["width"] == 1600
    assert graphics["height"] == 900


def test_toggle_fullscreen(graphics_menu):
    menu, path = graphics_menu

    press_key(menu, pygame.K_f)

    assert load_settings(path)["graphics"]["fullscreen"] is True

    press_key(menu, pygame.K_f)

    assert load_settings(path)["graphics"]["fullscreen"] is False


def test_cycle_fps(graphics_menu):
    menu, path = graphics_menu

    press_key(menu, pygame.K_p)

    assert load_settings(path)["graphics"]["fps_limit"] == 120

    press_key(menu, pygame.K_p)

    assert load_settings(path)["graphics"]["fps_limit"] == 30


def test_restore_graphics_defaults(graphics_menu):
    menu, path = graphics_menu

    press_key(menu, pygame.K_r)
    press_key(menu, pygame.K_f)
    press_key(menu, pygame.K_p)
    press_key(menu, pygame.K_g)

    graphics = load_settings(path)["graphics"]

    assert graphics["width"] == 1280
    assert graphics["height"] == 720
    assert graphics["fullscreen"] is False
    assert graphics["fps_limit"] == 60


def test_unrelated_key_preserves_graphics(graphics_menu):
    menu, path = graphics_menu

    before = load_settings(path)["graphics"]

    press_key(menu, pygame.K_z)

    after = load_settings(path)["graphics"]

    assert before == after


def test_draw_graphics_menu(graphics_menu):
    menu, _ = graphics_menu

    surface = pygame.Surface((1280, 720))
    menu.draw(surface)
