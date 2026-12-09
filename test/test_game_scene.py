import math

import pygame
import pytest
from grid_helpers import place

from src import game_scene
from src.camera.camera import Camera
from src.game_scene import (
    ENEMY_COUNT,
    ENEMY_MIN_DISTANCE,
    FIREBALL_COOLDOWN_MS,
    FIREBALL_RADIUS,
    FIREBALL_SPREAD,
    PLAYER_SPEED,
    STAGE_COLS,
    STAGE_ROWS,
    TILESET,
    GameScene,
    draw_health_bar,
    draw_slash,
    generate_enemies,
    generate_stage,
    main_game,
)
from src.iso_math.tile_set import Tile
from src.object_class.character import Character
from src.object_class.enemy import Enemy
from src.object_class.entity import Entity
from src.object_class.fire_ball import FireBall
from src.object_class.sprite_enemy import SpriteEnemy
from src.object_class.stats import EntityStat
from src.object_class.weapon import Weapon
from src.scene_base import BaseScene
from src.scenes import Scene
from src.ux.attack_mapping import aoe_tiles
from src.ux.zones import AreaZone


class FakeGrid:
    def tile_center(self, row, col):
        return (100 * col, 100 * row)

    def grid_to_world(self, row, col):
        return (100 * col, 100 * row)

    def world_to_grid(self, px, py):
        return (py / 100, px / 100)

    def screen_to_grid_delta(self, dx, dy):
        return (dy / 100, dx / 100)

    def is_walkable_grid(self, row, col):
        return True

    def is_walkable(self, px, py):
        return True



def enemy_near_player(scene, dx, dy, **kwargs):
    """An Enemy dx, dy screen pixels away from the player, on the scene's real grid."""
    drow, dcol = scene.grid.screen_to_grid_delta(dx, dy)
    enemy = Enemy(scene.player.row + drow, scene.player.col + dcol, **kwargs)
    enemy.set_collision_map(scene.grid)
    return enemy


SEED = 1234  # fixed stage so GameScene tests are repeatable

@pytest.fixture
def scene(screen):
    return GameScene(screen, seed=SEED)

def make_camera(w=300, h=300):
    return Camera(w, h, w, h)

# ---------- map data ----------
@pytest.mark.parametrize("seed", range(10))
def test_generated_stage_uses_only_known_tiles(seed):
    stage = generate_stage(seed)

    assert len(stage.tiles) == STAGE_ROWS
    assert all(len(row) == STAGE_COLS for row in stage.tiles)
    for row in stage.tiles:
        for tile_id in row:
            assert tile_id in TILESET.types


def test_generate_stage_is_repeatable_by_seed():
    assert generate_stage(7).tiles == generate_stage(7).tiles
    assert generate_stage(7).tiles != generate_stage(8).tiles


def test_unseeded_stage_reports_a_seed_that_rebuilds_it():
    stage = generate_stage()

    assert generate_stage(stage.seed).tiles == stage.tiles


def test_tileset_walkability():
    assert TILESET.is_walkable(Tile.GRASS_CLEAN)
    assert not TILESET.is_walkable(Tile.WATER)
    assert not TILESET.is_walkable(Tile.LARGE_ROCK)


# ---------- helpers ----------


def test_generate_enemies_spawns_one_monster_per_spawn_tile(monster_assets):
    grid = FakeGrid()
    spawn_tiles = [(2, 6), (7, 5), (3, 5)]

    enemies = generate_enemies(grid, spawn_tiles)

    assert len(enemies) == len(spawn_tiles)
    for enemy, (row, col) in zip(enemies, spawn_tiles):
        assert (enemy.row, enemy.col) == (row, col)
        # feet box is centred on the tile: x = cx - 16, y = cy - 24
        assert (enemy.x, enemy.y) == (100 * col - 16, 100 * row - 24)
        assert enemy.collision_map is grid


def test_draw_health_bar_shows_remaining_health():
    surface = pygame.Surface((200, 200))
    entity = place(Entity(stat=EntityStat(base_health=30)), 50, 50)
    entity.take_damage(15)  # half health # half health

    draw_health_bar(surface, entity, make_camera())

    # Bar sits 8px above the hurtbox; left half is filled red, right half is empty.
    assert tuple(surface.get_at((60, 44)))[:3] == (220, 30, 30)
    assert tuple(surface.get_at((75, 44)))[:3] == (40, 0, 0)


def make_attacking_player(last_attack_time):
    player = Character(100, 100)
    sword = Weapon("Sword", damage=10, attack_speed=1.0, attack_range=40)
    player.inventory.add_item(sword)
    player.equip_item(sword)
    player.last_attack_time = last_attack_time
    return player


def surface_bytes(surface):
    return pygame.image.tobytes(surface, "RGB")


def test_draw_slash_draws_during_attack_window():
    surface = pygame.Surface((300, 300))
    surface.fill((0, 0, 0))
    before = surface_bytes(surface)
    slash = pygame.Surface((10, 10), pygame.SRCALPHA)
    slash.fill((255, 255, 255, 255))

    draw_slash(surface, slash, make_attacking_player(1000), 1010, make_camera())

    assert surface_bytes(surface) != before


def test_draw_slash_does_nothing_after_window():
    surface = pygame.Surface((300, 300))
    before = surface_bytes(surface)
    slash = pygame.Surface((10, 10), pygame.SRCALPHA)
    slash.fill((255, 255, 255, 255))

    draw_slash(surface, slash, make_attacking_player(1000), 1000 + game_scene.SLASH_MS, make_camera())

    assert surface_bytes(surface) == before


def test_draw_slash_does_nothing_without_weapon():
    surface = pygame.Surface((300, 300))
    before = surface_bytes(surface)
    slash = pygame.Surface((10, 10), pygame.SRCALPHA)
    slash.fill((255, 255, 255, 255))

    draw_slash(surface, slash, Character(100, 100), 0, make_camera())

    assert surface_bytes(surface) == before


# ---------- scene loop ----------
def test_main_game_returns_quit_on_window_close(screen):
    pygame.event.post(pygame.event.Event(pygame.QUIT))

    assert main_game(screen) == Scene.QUIT


def feed_events(monkeypatch, frames):
    """pygame.event.get() returns one list of events per frame, then QUIT forever."""
    frames = iter(frames)
    monkeypatch.setattr(
        pygame.event, "get", lambda: next(frames, [pygame.event.Event(pygame.QUIT)])
    )


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def test_escape_opens_pause_menu_instead_of_leaving(screen, monkeypatch):
    # Esc must not return to the menu any more; the loop keeps running until QUIT.
    feed_events(monkeypatch, [[key(pygame.K_ESCAPE)], []])

    assert main_game(screen) == Scene.QUIT


def test_pause_menu_quit_button_quits(screen, monkeypatch):
    # Esc opens the pause menu, Down selects Quit, Enter confirms.
    feed_events(
        monkeypatch,
        [[key(pygame.K_ESCAPE)], [key(pygame.K_DOWN)], [key(pygame.K_RETURN)]],
    )
    result = main_game(screen)

    assert result == Scene.QUIT


def test_pause_menu_continue_resumes_game(screen, monkeypatch):
    calls = {"n": 0}
    frames = [[key(pygame.K_ESCAPE)], [key(pygame.K_RETURN)], [], []]

    def fake_get():
        calls["n"] += 1
        return (
            frames[calls["n"] - 1]
            if calls["n"] <= len(frames)
            else [pygame.event.Event(pygame.QUIT)]
        )

    monkeypatch.setattr(pygame.event, "get", fake_get)

    assert main_game(screen) == Scene.QUIT
    # Loop kept running after Continue instead of exiting on it.
    assert calls["n"] == len(frames) + 1


def test_escape_closes_pause_menu(screen, monkeypatch):
    calls = {"n": 0}
    frames = [[key(pygame.K_ESCAPE)], [key(pygame.K_ESCAPE)], []]

    def fake_get():
        calls["n"] += 1
        return (
            frames[calls["n"] - 1]
            if calls["n"] <= len(frames)
            else [pygame.event.Event(pygame.QUIT)]
        )

    monkeypatch.setattr(pygame.event, "get", fake_get)

    assert main_game(screen) == Scene.QUIT
    assert calls["n"] == len(frames) + 1


def test_escape_closes_inventory_before_opening_pause(screen, monkeypatch):
    # I opens inventory, Esc closes it (no pause menu), second Esc opens pause,
    # then Down+Enter picks Quit.
    feed_events(
        monkeypatch,
        [
            [key(pygame.K_i)],
            [key(pygame.K_ESCAPE)],
            [key(pygame.K_ESCAPE)],
            [key(pygame.K_DOWN)],
            [key(pygame.K_RETURN)],
        ],
    )

    assert main_game(screen) == Scene.QUIT


def test_inventory_key_ignored_while_paused(screen, monkeypatch):
    # With the pause menu open, I must not open the inventory; Enter hits Continue.
    calls = {"n": 0}
    frames = [[key(pygame.K_ESCAPE)], [key(pygame.K_i)], [key(pygame.K_RETURN)], []]

    def fake_get():
        calls["n"] += 1
        return (
            frames[calls["n"] - 1]
            if calls["n"] <= len(frames)
            else [pygame.event.Event(pygame.QUIT)]
        )

    monkeypatch.setattr(pygame.event, "get", fake_get)

    assert main_game(screen) == Scene.QUIT


# ---------- GameScene ----------
class Pressed:
    """Stands in for the object pygame.key.get_pressed() returns."""

    def __init__(self, *keys):
        self.keys = set(keys)

    def __getitem__(self, k):
        return k in self.keys


def press(monkeypatch, *keys):
    monkeypatch.setattr(pygame.key, "get_pressed", lambda: Pressed(*keys))


def test_game_scene_is_a_base_scene(scene):
    assert isinstance(scene, BaseScene)
    assert scene.FPS == game_scene.FPS


def test_game_scene_uses_generated_stage(scene):
    assert scene.grid.tile_map is scene.stage.tiles
    assert scene.stage.seed == SEED


def test_each_game_gets_its_own_random_stage(screen):
    assert GameScene(screen).stage.seed != GameScene(screen).stage.seed


@pytest.mark.parametrize("seed", range(10))
def test_player_spawns_standing_on_walkable_ground(screen, seed):
    game = GameScene(screen, seed=seed)
    row, col = game.stage.spawn

    assert game.stage.is_walkable(row, col)
    assert game.grid.tile_at(*game.player.movement_hitbox.center) == game.stage.tiles[row][col]
    assert game.player._can_stand(0, 0)  # feet box fully on walkable tiles


@pytest.mark.parametrize("seed", range(10))
def test_enemies_spawn_on_walkable_ground_away_from_player(screen, seed):
    game = GameScene(screen, seed=seed)
    spawn_center = game.grid.tile_center(*game.stage.spawn)

    assert len(game.enemies) == ENEMY_COUNT
    for enemy in game.enemies:
        assert enemy._can_stand(0, 0)
        assert enemy.movement_hitbox.center != spawn_center
    # Distance check in tile units, using the generator's own spawn list.
    for row, col in game.stage.pick_spawn_tiles(
        ENEMY_COUNT, rng=game.stage.seed, min_distance=ENEMY_MIN_DISTANCE
    ):
        sr, sc = game.stage.spawn
        assert abs(row - sr) + abs(col - sc) >= ENEMY_MIN_DISTANCE


def test_same_seed_spawns_the_same_monsters(screen):
    first = GameScene(screen, seed=SEED).enemies
    second = GameScene(screen, seed=SEED).enemies

    assert [(type(e), e.variant, e.row, e.col) for e in first] == [
        (type(e), e.variant, e.row, e.col) for e in second
    ]


def test_game_scene_starts_with_monsters_and_armed_player(scene):
    assert len(scene.enemies) == ENEMY_COUNT
    assert all(isinstance(e, SpriteEnemy) for e in scene.enemies)
    assert isinstance(scene.player.equipped_item, Weapon)
    assert scene.frozen is False
    assert scene.player.anim is not None  # Adventurer art loaded


@pytest.mark.parametrize(
    "inventory_open,pause_open,expected",
    [(False, False, False), (True, False, True), (False, True, True), (True, True, True)],
)
def test_frozen_when_any_overlay_is_open(scene, inventory_open, pause_open, expected):
    scene.inventory_open = inventory_open
    scene.pause_open = pause_open

    assert scene.frozen is expected


# ----- begin_frame
def test_begin_frame_only_counts_paused_time_when_frozen(scene):
    scene.begin_frame(16)
    assert scene.paused_ms == 0

    scene.inventory_open = True
    scene.begin_frame(16)
    assert scene.paused_ms == 16

    scene.inventory_open = False
    scene.pause_open = True
    scene.begin_frame(10)
    assert scene.paused_ms == 26


def test_begin_frame_sets_now_without_paused_time(scene, monkeypatch):
    monkeypatch.setattr(pygame.time, "get_ticks", lambda: 1000)

    scene.begin_frame(0)
    assert scene.now == 1000

    scene.pause_open = True
    scene.begin_frame(100)
    assert scene.now == 900


# ----- handle_event
def test_window_close_returns_quit(scene):
    assert scene.handle_event(pygame.event.Event(pygame.QUIT)) == Scene.QUIT


def test_escape_opens_then_closes_pause_menu(scene):
    assert scene.handle_event(key(pygame.K_ESCAPE)) is None
    assert scene.pause_open is True

    assert scene.handle_event(key(pygame.K_ESCAPE)) is None
    assert scene.pause_open is False


def test_escape_closes_inventory_without_opening_pause(scene):
    scene.inventory_open = True

    scene.handle_event(key(pygame.K_ESCAPE))

    assert scene.inventory_open is False
    assert scene.pause_open is False


def test_escape_resets_pause_menu_selection(scene):
    scene.pause_menu.selected_index = 1

    scene.handle_event(key(pygame.K_ESCAPE))

    assert scene.pause_menu.selected_index == 0


def test_i_toggles_inventory(scene):
    scene.handle_event(key(pygame.K_i))
    assert scene.inventory_open is True

    scene.handle_event(key(pygame.K_i))
    assert scene.inventory_open is False


def test_i_is_ignored_while_paused(scene):
    scene.pause_open = True

    scene.handle_event(key(pygame.K_i))

    assert scene.inventory_open is False


def test_pause_menu_continue_closes_it(scene):
    scene.handle_event(key(pygame.K_ESCAPE))

    assert scene.handle_event(key(pygame.K_RETURN)) is None
    assert scene.pause_open is False


def test_pause_menu_quit_returns_quit(scene):
    scene.handle_event(key(pygame.K_ESCAPE))
    scene.handle_event(key(pygame.K_DOWN))

    assert scene.handle_event(key(pygame.K_RETURN)) == Scene.QUIT


def test_events_go_to_inventory_ui_only_while_it_is_open(scene, screen, monkeypatch):
    seen = []
    monkeypatch.setattr(
        scene.inventory_ui, "handle_event", lambda e, size: seen.append((e, size))
    )
    event = key(pygame.K_DOWN)

    scene.handle_event(event)
    assert seen == []

    scene.inventory_open = True
    scene.handle_event(event)
    assert seen == [(event, screen.get_size())]


def test_unrelated_event_returns_none(scene):
    assert scene.handle_event(pygame.event.Event(pygame.USEREVENT)) is None


# ----- update: movement
DT_MS = 16
STEP = PLAYER_SPEED * DT_MS / 1000  # grid units moved in one frame


@pytest.mark.parametrize(
    "pressed_key,drow,dcol,facing",
    [
        (pygame.K_w, -1, -1, (0, -1)),
        (pygame.K_s, 1, 1, (0, 1)),
        (pygame.K_a, 1, -1, (-1, 0)),
        (pygame.K_d, -1, 1, (1, 0)),
    ],
)
def test_update_moves_and_turns_player(scene, monkeypatch, pressed_key, drow, dcol, facing):
    scene.enemies = []
    press(monkeypatch, pressed_key)
    row, col = scene.player.row, scene.player.col
    s = STEP / math.sqrt(2)  # a single key splits the step across both grid axes

    assert scene.update(DT_MS) is None

    assert scene.player.row - row == pytest.approx(drow * s, abs=1e-9)
    assert scene.player.col - col == pytest.approx(dcol * s, abs=1e-9)
    assert tuple(scene.player.facing) == facing


def test_movement_plays_run_animation_in_facing_direction(scene, monkeypatch):
    scene.enemies = []
    animations = Character.animations

    press(monkeypatch, pygame.K_a)
    scene.update(16)
    assert scene.player.anim.animation is animations["run", "left"]

    press(monkeypatch, pygame.K_w)
    scene.update(16)
    assert scene.player.anim.animation is animations["run", "up"]


def test_standing_still_plays_idle_animation(scene, monkeypatch):
    scene.enemies = []
    press(monkeypatch, pygame.K_d)
    scene.update(16)

    press(monkeypatch)
    scene.update(16)

    assert scene.player.anim.animation is Character.animations["idle", "right"]


def test_diagonal_input_moves_along_one_grid_axis(scene, monkeypatch):
    scene.enemies = []
    press(monkeypatch, pygame.K_w, pygame.K_d)
    row, col = scene.player.row, scene.player.col

    scene.update(DT_MS)

    assert scene.player.row - row == pytest.approx(-STEP, abs=1e-9)  # W + D
    assert scene.player.col - col == pytest.approx(0, abs=1e-9)
    assert tuple(scene.player.facing) == (1, 0)  # D is applied after W


def test_opposite_keys_cancel(scene, monkeypatch):
    scene.enemies = []
    press(monkeypatch, pygame.K_a, pygame.K_d)
    row, col = scene.player.row, scene.player.col

    scene.update(DT_MS)

    assert (scene.player.row, scene.player.col) == (row, col)


def test_movement_scales_with_dt(scene, monkeypatch):
    scene.enemies = []
    press(monkeypatch, pygame.K_d)
    col = scene.player.col

    scene.update(2 * DT_MS)  # twice the frame time, twice the distance

    assert scene.player.col - col == pytest.approx(2 * STEP / math.sqrt(2), abs=1e-9)


def test_huge_dt_is_clamped(scene, monkeypatch):
    scene.enemies = []
    press(monkeypatch, pygame.K_d)
    col = scene.player.col

    scene.update(5000)  # a lag spike

    assert scene.player.col - col == pytest.approx(PLAYER_SPEED * 0.05 / math.sqrt(2), abs=1e-9)


def test_update_does_nothing_while_frozen(scene, monkeypatch):
    press(monkeypatch, pygame.K_d, pygame.K_SPACE)
    x = scene.player.x
    enemy = enemy_near_player(scene, 40, 0)
    scene.enemies = [enemy]

    for flag in ("inventory_open", "pause_open"):
        setattr(scene, flag, True)
        assert scene.update(16) is None
        setattr(scene, flag, False)

    assert scene.player.x == x
    assert enemy.health == 50


# ----- update: combat and enemies

def test_update_removes_dead_enemies(scene, monkeypatch):
    press(monkeypatch)
    dead = enemy_near_player(scene, 0, 0)
    alive = enemy_near_player(scene, 9000, 0)  # far outside aggro range
    dead.take_damage(999)
    scene.enemies = [dead, alive]

    scene.update(16)

    assert scene.enemies == [alive]


def test_update_advances_enemy_ai_with_scene_time(scene, monkeypatch):
    press(monkeypatch)
    enemy = enemy_near_player(scene, 100, 0, aggro_range=250)
    scene.enemies = [enemy]
    scene.now = 5000

    scene.update(16)

    assert enemy._now == 5000


# ----- fireball (key 1)
def aim_mouse_at_tile(scene, monkeypatch, row, col):
    """Point the mouse at the centre of grid tile (row, col) as the camera sees it."""
    sx, sy = scene.camera.to_screen(*scene.grid.grid_to_world(row, col))
    monkeypatch.setattr(pygame.mouse, "get_pos", lambda: (round(sx), round(sy)))


def fireballs(scene):
    return [p for p in scene.projectiles if isinstance(p, FireBall)]


def player_tile(scene):
    return round(scene.player.row), round(scene.player.col)


def fly_fireballs(scene, max_frames=200):
    """Advance scene time in 16 ms frames until every fireball in flight has burst."""
    for _ in range(max_frames):
        if not fireballs(scene):
            return
        scene._update_projectiles()
        scene.now += 16
    raise AssertionError("fireball never finished")


def test_key_1_throws_a_fireball_at_the_mouse(scene, monkeypatch):
    scene.now = 10_000
    aim_mouse_at_tile(scene, monkeypatch, *player_tile(scene))

    scene.handle_event(key(pygame.K_1))

    [ball] = fireballs(scene)
    assert ball.owner is scene.player
    assert scene.zones == []  # no fire until it lands


def test_fireball_bursts_into_a_zone_where_it_lands(scene, monkeypatch):
    scene.now = 10_000
    aim_mouse_at_tile(scene, monkeypatch, *player_tile(scene))
    scene.handle_event(key(pygame.K_1))
    ball = fireballs(scene)[0]

    fly_fireballs(scene)

    assert len(scene.zones) == 1
    row, col = scene.grid.world_to_grid(*ball.ground_point)
    center = (math.floor(row + 0.5), math.floor(col + 0.5))
    expected = aoe_tiles(center, FIREBALL_RADIUS, FIREBALL_SPREAD, grid=scene.grid)
    assert scene.zones[0].tiles == expected


def test_fireball_respects_its_cooldown(scene, monkeypatch):
    scene.now = 10_000
    aim_mouse_at_tile(scene, monkeypatch, *player_tile(scene))

    scene.handle_event(key(pygame.K_1))
    scene.now += FIREBALL_COOLDOWN_MS - 1
    scene.handle_event(key(pygame.K_1))
    assert len(fireballs(scene)) == 1

    scene.now += 1
    scene.handle_event(key(pygame.K_1))
    assert len(fireballs(scene)) == 2


@pytest.mark.parametrize("flag", ["pause_open", "inventory_open"])
def test_fireball_cannot_be_cast_while_a_menu_is_open(scene, monkeypatch, flag):
    aim_mouse_at_tile(scene, monkeypatch, 10, 10)
    setattr(scene, flag, True)

    scene.handle_event(key(pygame.K_1))

    assert fireballs(scene) == []


def test_fireball_hurts_an_enemy_standing_in_it(scene, monkeypatch):
    press(monkeypatch)
    enemy = Enemy(*player_tile(scene))
    enemy.set_collision_map(scene.grid)
    scene.enemies = [enemy]
    scene.now = 10_000
    aim_mouse_at_tile(scene, monkeypatch, *player_tile(scene))
    scene.handle_event(key(pygame.K_1))

    fly_fireballs(scene)
    scene._update_zones()

    # direct hit, then the first tick of the fire zone
    assert enemy.health == 50 - FireBall.HIT_DAMAGE - scene.zones[0].damage


def test_fireball_leaves_an_enemy_outside_it_alone(scene, monkeypatch):
    press(monkeypatch)
    prow, pcol = player_tile(scene)
    far = 6  # tiles away: well outside the burst and the fireball's path
    erow = prow + far if prow + far < STAGE_ROWS else prow - far
    enemy = Enemy(erow, pcol)
    enemy.set_collision_map(scene.grid)
    scene.enemies = [enemy]
    scene.now = 10_000
    aim_mouse_at_tile(scene, monkeypatch, prow, pcol)
    scene.handle_event(key(pygame.K_1))

    fly_fireballs(scene)
    scene._update_zones()

    assert enemy.health == 50


def test_expired_zones_are_removed(scene, monkeypatch):
    press(monkeypatch)
    scene.enemies = []
    scene.zones = [AreaZone({(1, 1)}, start=0, duration_ms=2000)]

    scene.now = 1999
    scene.update(16)
    assert len(scene.zones) == 1

    scene.now = 2000
    scene.update(16)
    assert scene.zones == []


def test_zones_do_not_advance_while_frozen(scene, monkeypatch):
    press(monkeypatch)
    scene.enemies = []
    scene.zones = [AreaZone({(1, 1)}, start=0, duration_ms=2000)]
    scene.now = 5000
    scene.pause_open = True

    scene.update(16)

    assert len(scene.zones) == 1


def test_draw_shows_an_active_fireball(scene, screen):
    scene.enemies = []
    scene.now = 0
    scene.draw()
    before = surface_bytes(screen)
    tile = (round(scene.player.row), round(scene.player.col))   # on screen: camera follows the player
    scene.zones = [AreaZone({tile}, start=0)]

    scene.draw()

    assert surface_bytes(screen) != before


# ----- draw
def test_draw_renders_world_without_crashing(scene, screen):
    scene.draw()

    assert screen.get_size() == (1280, 720)


def test_draw_overlays_change_the_picture(scene, screen):
    scene.draw()
    world = surface_bytes(screen)

    scene.inventory_open = True
    scene.draw()
    with_inventory = surface_bytes(screen)
    assert with_inventory != world

    scene.inventory_open = False
    scene.pause_open = True
    scene.draw()
    assert surface_bytes(screen) != world


def test_draw_debug_overlay_does_not_crash(scene, monkeypatch):
    scene.debug = True

    scene.draw()


def test_main_game_wrapper_runs_a_game_scene(screen, monkeypatch):
    # The wrapper must hand back whatever scene GameScene.run() asks for.
    monkeypatch.setattr(GameScene, "run", lambda self: Scene.MENU)

    assert main_game(screen) == Scene.MENU
