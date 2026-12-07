"""Mouse attacks in GameScene: the click triggers the swing, the mouse picks the direction."""

import math

import pygame
import pytest

from src.animation.animation_stack import Action
from src.game_scene import GameScene
from src.object_class.character import Character
from src.object_class.enemy import Enemy
from src.scenes import Scene

SEED = 1234  # fixed stage so the tests are repeatable
AIM_DISTANCE = 100  # px between the player's feet and the mouse

# direction name -> (screen facing vector, matching animation direction)
DIRECTIONS = [
    ((1, 0), "right"),
    ((-1, 0), "left"),
    ((0, 1), "down"),
    ((0, -1), "up"),
]


# ---------- helpers ----------
class Pressed:
    """Stands in for the object pygame.key.get_pressed() returns."""

    def __init__(self, *keys):
        self.keys = set(keys)

    def __getitem__(self, k):
        return k in self.keys


def press_keys(monkeypatch, *keys):
    monkeypatch.setattr(pygame.key, "get_pressed", lambda: Pressed(*keys))


def mouse_at(monkeypatch, scene, dx, dy, pressed=True):
    """Put the mouse dx, dy screen pixels from the player's feet (at the current camera)."""
    fx, fy = scene.grid.grid_to_world(scene.player.row, scene.player.col)
    sx, sy = scene.camera.to_screen(fx + dx, fy + dy)
    monkeypatch.setattr(pygame.mouse, "get_pos", lambda: (round(sx), round(sy)))
    monkeypatch.setattr(
        pygame.mouse, "get_pressed", lambda *a, **k: (pressed, False, False)
    )


def mouse_down(pos=(0, 0)):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)


def mouse_up(pos=(0, 0)):
    return pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=pos)


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def enemy_at(scene, dx, dy):
    """A plain Enemy dx, dy screen pixels from the player, on the scene's real grid."""
    drow, dcol = scene.grid.screen_to_grid_delta(dx, dy)
    enemy = Enemy(scene.player.row + drow, scene.player.col + dcol)
    enemy.set_collision_map(scene.grid)
    return enemy


def weapon_range(scene):
    return scene.player.equipped_item.attack_range


def swing(scene, monkeypatch, dx, dy):
    """Aim at (dx, dy), click, and run one frame."""
    mouse_at(monkeypatch, scene, dx, dy)
    scene.handle_event(mouse_down())
    scene.update(16)


@pytest.fixture
def scene(screen):
    game = GameScene(screen, seed=SEED)
    game.enemies = []
    game.now = 0
    return game


# ---------- the click attacks in the aimed direction ----------
@pytest.mark.parametrize("facing,_", DIRECTIONS)
def test_click_attacks_an_enemy_in_the_aimed_direction(scene, monkeypatch, facing, _):
    press_keys(monkeypatch)
    reach = weapon_range(scene)
    enemy = enemy_at(scene, facing[0] * reach, facing[1] * reach)
    scene.enemies = [enemy]

    swing(scene, monkeypatch, facing[0] * AIM_DISTANCE, facing[1] * AIM_DISTANCE)

    assert enemy.health == 50 - scene.player.equipped_item.damage
    assert tuple(scene.player.facing) == facing


@pytest.mark.parametrize("facing,_", DIRECTIONS)
def test_click_misses_an_enemy_behind_the_aim(scene, monkeypatch, facing, _):
    press_keys(monkeypatch)
    reach = weapon_range(scene)
    enemy = enemy_at(scene, -facing[0] * reach, -facing[1] * reach)  # opposite side
    scene.enemies = [enemy]

    swing(scene, monkeypatch, facing[0] * AIM_DISTANCE, facing[1] * AIM_DISTANCE)

    assert enemy.health == 50


@pytest.mark.parametrize("facing,direction", DIRECTIONS)
def test_swing_animation_follows_the_aim(scene, monkeypatch, facing, direction):
    press_keys(monkeypatch)

    swing(scene, monkeypatch, facing[0] * AIM_DISTANCE, facing[1] * AIM_DISTANCE)

    assert scene.player.action == Action.ATTACK
    assert scene.player.anim.animation is Character.animations["attack1", direction]


def test_mouse_on_top_of_the_player_does_not_attack(scene, monkeypatch):
    press_keys(monkeypatch)

    swing(scene, monkeypatch, 0, 0)  # inside the dead zone

    assert scene.player.last_attack_time == -math.inf


def test_aim_works_after_the_camera_has_scrolled_and_zoomed(scene, monkeypatch):
    press_keys(monkeypatch)
    scene.camera.change_zoom(1.5)
    scene.camera.follow(scene.player.hurtbox)
    reach = weapon_range(scene)
    enemy = enemy_at(scene, 0, reach)  # straight below the player
    scene.enemies = [enemy]

    swing(scene, monkeypatch, 0, AIM_DISTANCE)

    assert enemy.health == 50 - scene.player.equipped_item.damage


# ---------- holding the button ----------
def test_holding_the_button_keeps_swinging(scene, monkeypatch):
    press_keys(monkeypatch)
    mouse_at(monkeypatch, scene, AIM_DISTANCE, 0)
    scene.handle_event(mouse_down())

    scene.update(16)
    assert scene.player.last_attack_time == 0

    scene.now += 10_000  # past the weapon cooldown, button still held
    scene.update(16)
    assert scene.player.last_attack_time == scene.now


def test_releasing_the_button_stops_swinging(scene, monkeypatch):
    press_keys(monkeypatch)
    mouse_at(monkeypatch, scene, AIM_DISTANCE, 0)
    scene.handle_event(mouse_down())
    scene.update(16)

    scene.handle_event(mouse_up())
    scene.now += 10_000
    scene.update(16)

    assert scene.player.last_attack_time == 0  # no second swing


def test_walking_does_not_turn_the_player_away_from_the_aim(scene, monkeypatch):
    # Holding D to walk right while aiming down: facing must stay on the aim,
    # including on frames where the weapon is cooling down and no swing happens.
    press_keys(monkeypatch, pygame.K_d)
    mouse_at(monkeypatch, scene, 0, AIM_DISTANCE)
    scene.handle_event(mouse_down())

    scene.update(16)  # swings, facing down
    scene.update(16)  # cooling down, still holding

    assert tuple(scene.player.facing) == (0, 1)


# ---------- menus and other input must not be eaten by the attack ----------
@pytest.mark.parametrize("flag", ["pause_open", "inventory_open"])
def test_no_attack_while_a_menu_is_open(scene, monkeypatch, flag):
    press_keys(monkeypatch)
    enemy = enemy_at(scene, weapon_range(scene), 0)
    scene.enemies = [enemy]
    setattr(scene, flag, True)
    mouse_at(monkeypatch, scene, AIM_DISTANCE, 0)

    scene.handle_event(mouse_down())
    scene.update(16)

    assert enemy.health == 50
    assert scene.player.last_attack_time == -math.inf


def test_clicking_a_pause_menu_button_reaches_the_menu(scene, monkeypatch):
    # The left button is down during the click. It must go to the menu, not start a swing.
    press_keys(monkeypatch)
    scene.pause_open = True
    quit_button = scene.pause_menu.button_rects(scene.screen.get_size())[1]
    monkeypatch.setattr(pygame.mouse, "get_pressed", lambda *a, **k: (True, False, False))

    result = scene.handle_event(mouse_down(quit_button.center))

    assert result == Scene.QUIT
    assert scene.player.last_attack_time == -math.inf


def test_escape_still_opens_the_pause_menu_while_the_button_is_held(scene, monkeypatch):
    press_keys(monkeypatch)
    mouse_at(monkeypatch, scene, AIM_DISTANCE, 0)
    scene.handle_event(mouse_down())

    scene.handle_event(key(pygame.K_ESCAPE))

    assert scene.pause_open is True


def test_opening_a_menu_cancels_a_held_attack(scene, monkeypatch):
    press_keys(monkeypatch)
    mouse_at(monkeypatch, scene, AIM_DISTANCE, 0)
    scene.handle_event(mouse_down())
    assert scene.attack_held is True

    scene.pause_open = True
    scene.begin_frame(16)

    assert scene.attack_held is False

    scene.pause_open = False  # closing the menu must not resume the old click
    scene.begin_frame(16)
    scene.update(16)
    assert scene.player.last_attack_time == -math.inf


def test_space_no_longer_attacks(scene, monkeypatch):
    press_keys(monkeypatch, pygame.K_SPACE)
    enemy = enemy_at(scene, weapon_range(scene), 0)
    scene.enemies = [enemy]

    scene.update(16)

    assert enemy.health == 50
