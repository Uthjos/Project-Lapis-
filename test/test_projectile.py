import pygame
import pytest

from src.game_scene import GameScene
from src.iso_math.tile_set import Tile, TileSet, TileType
from src.object_class.crimson_bolt import FRAME_MS, CrimsonBolt
from src.object_class.eclipse_wisp import EclipseWisp
from src.object_class.enemy import Enemy, EnemyState
from src.object_class.projectile import Projectile, ProjectileState, clear_line

TILES = TileSet(
    {
        Tile.GRASS_CLEAN: TileType("grass", walkable=True),
        Tile.WATER: TileType("water", walkable=False),
        Tile.LARGE_ROCK: TileType("large_rock", walkable=False, sight_blocking=True),
    }
)


class StripGrid:
    """Grass everywhere, with one column of `tile` from x = wall_x (world px) onwards."""

    tileset = TILES

    def __init__(self, wall_x=None, tile=Tile.LARGE_ROCK):
        self.wall_x = wall_x
        self.tile = tile

    def tile_at(self, px, py):
        if self.wall_x is not None and self.wall_x <= px < self.wall_x + 10:
            return self.tile
        return Tile.GRASS_CLEAN

    def blocks_projectiles(self, px, py):  # same rule as IsoGrid.blocks_projectiles
        tile = self.tile_at(px, py)
        return tile == Tile.VOID or self.tileset.is_sight_blocking(tile)


class Target:
    def __init__(self, x, y, size=32, health=50):
        self.hurtbox = pygame.Rect(0, 0, size, size)
        self.hurtbox.center = (x, y)
        self.health = health

    def is_alive(self):
        return self.health > 0

    def take_damage(self, damage):
        self.health -= damage


def run(projectile, until_ms, targets=(), step=16, start=0):
    """Update every `step` ms of scene time from start to until_ms."""
    now = start
    projectile.update(now, targets)
    while now < until_ms:
        now = min(now + step, until_ms)
        projectile.update(now, targets)
    return now


# ---------- Projectile basics
def test_flies_toward_the_target_at_its_speed():
    shot = Projectile((0, 0), (100, 0), damage=5)

    run(shot, 250)

    assert shot.state == ProjectileState.FLYING
    assert shot.pos.x == pytest.approx(Projectile.SPEED * 0.25)
    assert shot.pos.y == pytest.approx(0)


def test_aims_along_the_line_to_the_target():
    shot = Projectile((0, 0), (30, 40), damage=5)

    assert (shot.direction.x, shot.direction.y) == pytest.approx((0.6, 0.8))
    assert shot.angle == pytest.approx(-53.13, abs=0.01)  # pygame angles: y points down


def test_aimed_at_its_own_position_it_still_has_a_direction():
    shot = Projectile((5, 5), (5, 5), damage=5)

    assert shot.direction.length() == pytest.approx(1)


def test_hits_the_first_target_in_its_path_once():
    near, far = Target(60, 0), Target(120, 0)
    shot = Projectile((0, 0), (200, 0), damage=7)

    run(shot, 1000, (far, near))

    assert near.health == 43
    assert far.health == 50
    assert shot.hit_target is near
    assert shot.finished


def test_ignores_its_owner_and_dead_targets():
    owner, corpse = Target(30, 0), Target(60, 0, health=0)
    living = Target(120, 0)
    shot = Projectile((0, 0), (200, 0), damage=7, owner=owner)

    run(shot, 1000, (owner, corpse, living))

    assert owner.health == 50
    assert corpse.health == 0
    assert living.health == 43


def test_fast_projectile_cannot_skip_over_a_thin_target():
    class Fast(Projectile):
        SPEED = 5000.0
        MAX_RANGE = 2000.0

    thin = Target(400, 0, size=4)
    shot = Fast((0, 0), (1000, 0), damage=1)

    run(shot, 200, (thin,), step=50)

    assert shot.hit_target is thin


def test_fizzles_out_at_max_range():
    shot = Projectile((0, 0), (1, 0), damage=5)

    run(shot, 5000)

    assert shot.finished
    assert shot.hit_target is None
    assert shot.travelled == pytest.approx(Projectile.MAX_RANGE)


def test_stops_at_a_sight_blocking_tile():
    shot = Projectile((0, 0), (1, 0), damage=5, grid=StripGrid(wall_x=100))

    run(shot, 5000)

    assert shot.finished
    # It stops on its first step inside the wall (steps are at most half its hitbox).
    assert 100 <= shot.pos.x <= 100 + min(Projectile.HITBOX_SIZE) / 2


def test_flies_over_water():
    shot = Projectile((0, 0), (1, 0), damage=5, grid=StripGrid(wall_x=100, tile=Tile.WATER))

    run(shot, 5000)

    assert shot.travelled == pytest.approx(Projectile.MAX_RANGE)


def test_stops_at_the_edge_of_the_map():
    shot = Projectile((0, 0), (1, 0), damage=5, grid=StripGrid(wall_x=100, tile=Tile.VOID))

    run(shot, 5000)

    assert shot.finished
    assert 100 <= shot.pos.x <= 100 + min(Projectile.HITBOX_SIZE) / 2


def test_checks_the_tile_under_it_not_the_one_it_is_drawn_over():
    class High(Projectile):
        HEIGHT = 30.0

    class RowGrid(StripGrid):
        def tile_at(self, px, py):
            return Tile.LARGE_ROCK if py >= 25 else Tile.GRASS_CLEAN

    shot = High((0, 0), (1, 0), damage=5, grid=RowGrid())

    run(shot, 100)
    assert shot.finished  # drawn at y=0 but its ground point (y=30) is on the rock


def test_launch_and_impact_phases_take_their_time():
    class Timed(Projectile):
        LAUNCH_MS = 100
        IMPACT_MS = 80

    target = Target(50, 0)
    shot = Timed((0, 0), (100, 0), damage=5)

    run(shot, 99, (target,))
    assert shot.state == ProjectileState.LAUNCH
    assert shot.pos.x == 0  # waits at the muzzle

    now = run(shot, 400, (target,), start=99)
    assert shot.state in (ProjectileState.IMPACT, ProjectileState.DONE)
    assert shot.hit_target is target
    hit_pos = pygame.Vector2(shot.pos)

    run(shot, now + 200, (target,), start=now)
    assert shot.finished
    assert shot.pos == hit_pos  # the impact stays where it landed


def test_a_long_stall_is_capped_like_enemy_updates():
    shot = Projectile((0, 0), (1, 0), damage=5)
    shot.update(0)
    shot.update(10_000)

    assert shot.pos.x == pytest.approx(Projectile.SPEED * Projectile.MAX_DT_MS / 1000)


def test_base_projectile_draws_a_circle_until_finished(screen):
    surface = pygame.Surface((50, 50), pygame.SRCALPHA)
    shot = Projectile((10, 10), (20, 10), damage=1)

    shot.draw(surface, (5, 5))
    assert surface.get_at((15, 15)).a == 255

    shot._set_state(ProjectileState.DONE)
    surface.fill((0, 0, 0, 0))
    shot.draw(surface)
    assert surface.get_bounding_rect().width == 0


# ---------- Crimson Bolt
def test_bolt_needs_its_art_loaded(monkeypatch):
    monkeypatch.setattr(CrimsonBolt, "frames", [])
    with pytest.raises(RuntimeError):
        CrimsonBolt((0, 0), (1, 0), damage=1)


def test_bolt_frames_are_cropped_from_the_sheet(monster_assets):
    assert len(CrimsonBolt.frames) == len(FRAME_MS)
    streak = CrimsonBolt.frames[CrimsonBolt.FLIGHT_FRAME]
    assert streak.get_width() > streak.get_height()  # a horizontal streak, not a 128 frame
    assert streak.get_bounding_rect().size == streak.get_size()


def test_bolt_timings_come_from_the_art():
    assert CrimsonBolt.LAUNCH_MS == FRAME_MS[3]
    assert CrimsonBolt.IMPACT_MS == FRAME_MS[5] + FRAME_MS[6]


def _head_direction(img):
    """Unit vector from the image centre to its brightest pixel (the head of the streak)."""
    w, h = img.get_size()
    _, x, y = max(
        (sum(img.get_at((x, y))[:3]), x, y)
        for x in range(w)
        for y in range(h)
        if img.get_at((x, y)).a > 200
    )
    return pygame.Vector2(x - (w - 1) / 2, y - (h - 1) / 2).normalize()


# All 8 directions: left/right alone can't tell a correct angle from a mirrored one.
@pytest.mark.parametrize(
    "target",
    [(100, 0), (-100, 0), (0, 100), (0, -100), (100, 100), (100, -100), (-100, 100),
     (-100, -100)],
)
def test_bolt_streak_points_where_it_flies(monster_assets, target):
    bolt = CrimsonBolt((0, 0), target, damage=1)
    head = _head_direction(bolt._images[CrimsonBolt.FLIGHT_FRAME])

    assert head.dot(pygame.Vector2(target).normalize()) > 0.7  # within ~45 degrees


def test_bolt_shows_burst_then_streak_then_sparks(monster_assets):
    bolt = CrimsonBolt((0, 0), (100, 0), damage=1)
    assert bolt._frame_index() == CrimsonBolt.LAUNCH_FRAME

    bolt._set_state(ProjectileState.FLYING)
    assert bolt._frame_index() == CrimsonBolt.FLIGHT_FRAME

    bolt._set_state(ProjectileState.IMPACT)
    assert bolt._frame_index() == 5
    bolt.state_ms = FRAME_MS[5]
    assert bolt._frame_index() == 6


def test_bolt_draws_in_every_phase(monster_assets):
    surface = pygame.Surface((200, 200), pygame.SRCALPHA)
    bolt = CrimsonBolt((100, 100), (200, 100), damage=1)
    for state in (ProjectileState.LAUNCH, ProjectileState.FLYING, ProjectileState.IMPACT):
        surface.fill((0, 0, 0, 0))
        bolt._set_state(state)
        bolt.draw(surface)
        assert surface.get_bounding_rect().collidepoint(100, 100)


# ---------- Enemy hooks
def test_melee_enemies_still_hit_directly_and_fire_nothing():
    enemy = Enemy(0, 0, windup_ms=100)
    player = Target(*enemy.hurtbox.center)
    enemy._set_state(EnemyState.WINDUP, 0)

    enemy.update(player, 100)

    assert player.health == 50 - enemy.damage
    assert enemy.take_projectiles() == []


def test_take_projectiles_hands_them_over_once():
    enemy = Enemy(0, 0)
    shot = Projectile((0, 0), (1, 0), damage=1)
    enemy.projectiles.append(shot)

    assert enemy.take_projectiles() == [shot]
    assert enemy.take_projectiles() == []


# ---------- Eclipse Wisp
def test_wisp_fires_a_bolt_instead_of_hitting_directly(monster_assets):
    wisp = EclipseWisp(0, 0)
    player = Target(wisp.hurtbox.centerx - 150, wisp.hurtbox.centery)
    wisp.facing_right = False
    wisp._set_state(EnemyState.WINDUP, 0)

    wisp.update(player, EclipseWisp.STATS["windup_ms"])

    assert player.health == 50  # nothing lands until the bolt arrives
    (bolt,) = wisp.take_projectiles()
    assert isinstance(bolt, CrimsonBolt)
    assert bolt.owner is wisp
    assert bolt.damage == wisp.damage
    assert bolt.pos == pygame.Vector2(wisp.muzzle_position())
    assert bolt.direction.x < 0  # toward the player


def test_wisp_does_not_fire_at_a_dead_player(monster_assets):
    wisp = EclipseWisp(0, 0)
    wisp._perform_attack(Target(0, 0, health=0))

    assert wisp.take_projectiles() == []


def test_muzzle_is_in_front_of_the_eye_on_the_facing_side(monster_assets):
    wisp = EclipseWisp(0, 0)
    feet_x, feet_y = wisp.x + 16, wisp.y + 32
    forward, up = EclipseWisp.BOLT_MUZZLE

    wisp.facing_right = False
    assert wisp.muzzle_position() == (feet_x - forward, feet_y - up)
    wisp.facing_right = True
    assert wisp.muzzle_position() == (feet_x + forward, feet_y - up)


def test_muzzle_matches_the_burst_in_the_art():
    # Centre of the burst pixels in frame 3 of crimson-bolt-sheet.png is (38, 73.5)
    # inside the 128x128 frame; the wisp's ground anchor is (64, 104).
    ax, ay = EclipseWisp.ANCHOR
    assert EclipseWisp.BOLT_MUZZLE == pytest.approx((ax - 38, ay - 73.5), abs=1)
    assert CrimsonBolt.HEIGHT == pytest.approx(EclipseWisp.BOLT_MUZZLE[1], abs=1)


def test_wisp_attack_keeps_the_charge_spark_but_not_the_flying_bolt(monster_assets):
    n = EclipseWisp.CHARGE_FRAMES
    for anims in EclipseWisp.variants.values():
        attack, vfx = anims["attack"], anims["attack-vfx"]
        assert len(attack.frames) == len(attack.durations) == len(vfx.frames)
        # The charge frames are the VFX ones, spark and all.
        assert attack.frames[:n] == vfx.frames[:n]
        # After that the VFX frames have the bolt streaking off to the left; the spliced
        # attack must not, so its pixels never reach as far left.
        lefts = [
            (a.get_bounding_rect().left, v.get_bounding_rect().left)
            for a, v in zip(attack.frames[n:], vfx.frames[n:], strict=True)
        ]
        assert all(a >= v for a, v in lefts)
        assert any(a > v + 10 for a, v in lefts)


def test_bolt_leaves_when_the_wind_up_ends():
    durations = EclipseWisp.SHEETS["attack"][1]
    assert EclipseWisp.STATS["windup_ms"] == sum(durations[: EclipseWisp.CHARGE_FRAMES])


def test_bolt_can_reach_past_the_wisps_attack_range():
    assert CrimsonBolt.MAX_RANGE > EclipseWisp.STATS["attack_range"] * 1.25


# ---------- in the game scene
# Spots around the player to try, in screen px: about 140px away, in several directions.
WISP_SPOTS = [(-140, 0), (140, 0), (0, -140), (0, 140), (-100, -100), (100, -100),
              (-100, 100), (100, 100)]


def _scene_with_wisp(screen, seed=1234):
    """A scene with one wisp ~140px from the player, standing somewhere with a clear shot.

    Searches instead of hard-coding a spot, so a change to map generation can't quietly put
    a rock in the way and make these tests fail for a reason unrelated to projectiles.
    """
    scene = GameScene(screen, seed=seed)
    player = scene.player
    for dx, dy in WISP_SPOTS:
        drow, dcol = scene.grid.screen_to_grid_delta(dx, dy)
        wisp = EclipseWisp(player.row + drow, player.col + dcol)
        wisp.set_collision_map(scene.grid)
        if wisp._can_stand(0, 0) and wisp._can_attack(player):
            wisp.facing_right = wisp._faces_toward(player)
            scene.enemies = [wisp]
            return scene, wisp
    pytest.fail(f"seed {seed}: no spot near the player with a clear shot; pick another seed")


def _advance(scene, until_ms, step=16):
    while scene.now < until_ms:
        scene.now += step
        scene._update_world()


def test_scene_bolt_flies_and_hurts_the_player(screen):
    scene, wisp = _scene_with_wisp(screen)
    scene.now = 1000
    wisp._set_state(EnemyState.WINDUP, scene.now)
    start_health = scene.player.health

    _advance(scene, 1000 + EclipseWisp.STATS["windup_ms"] + 16)
    assert len(scene.projectiles) == 1
    assert scene.player.health == start_health  # still in the air

    _advance(scene, 3000)
    assert scene.player.health < start_health
    assert scene.projectiles == []  # finished bolts are dropped


def test_scene_bolt_keeps_flying_after_the_wisp_dies(screen):
    scene, wisp = _scene_with_wisp(screen)
    scene.now = 1000
    wisp._set_state(EnemyState.WINDUP, scene.now)
    _advance(scene, 1000 + EclipseWisp.STATS["windup_ms"] + 16)

    wisp.take_damage(wisp.health)
    start_health = scene.player.health
    _advance(scene, 4000)

    assert scene.player.health < start_health
    assert wisp not in scene.enemies


def test_scene_bolts_freeze_while_paused(screen):
    scene, _ = _scene_with_wisp(screen)
    bolt = CrimsonBolt((0, 0), (1, 0), damage=1)
    bolt._set_state(ProjectileState.FLYING)
    scene.projectiles = [bolt]
    scene.enemies = []
    scene.pause_open = True

    for _ in range(10):
        scene.begin_frame(16)
        scene.update(16)

    assert bolt.pos.x == 0


def test_scene_draws_bolts(screen):
    scene, _ = _scene_with_wisp(screen)
    bolt = CrimsonBolt(scene.player.hurtbox.center, (0, 0), damage=1)
    scene.projectiles = [bolt]
    calls = []
    original = CrimsonBolt.draw

    def spy(self, surface, offset=(0, 0)):
        calls.append(offset)
        original(self, surface, offset)

    CrimsonBolt.draw = spy
    try:
        scene.draw()
    finally:
        CrimsonBolt.draw = original
    assert calls == [(-scene.camera.ix, -scene.camera.iy)]


def test_large_rocks_block_projectiles_in_the_game_tileset():
    from src.game_scene import TILESET

    assert TILESET.is_sight_blocking(Tile.LARGE_ROCK)
    assert not TILESET.is_sight_blocking(Tile.WATER)


# ---------- grid rule and line of fire
def test_iso_grid_blocks_projectiles_at_rocks_and_the_map_edge(screen):
    scene = GameScene(screen, seed=1234)
    grid = scene.grid
    tiles = {
        tile: (r, c)
        for r, row in enumerate(grid.tile_map)
        for c, tile in enumerate(row)
    }
    assert Tile.LARGE_ROCK in tiles and Tile.GRASS_CLEAN in tiles

    assert grid.blocks_projectiles(*grid.tile_center(*tiles[Tile.LARGE_ROCK]))
    assert not grid.blocks_projectiles(*grid.tile_center(*tiles[Tile.GRASS_CLEAN]))
    assert grid.blocks_projectiles(-10_000, -10_000)  # off the map
    if Tile.WATER in tiles:
        assert not grid.blocks_projectiles(*grid.tile_center(*tiles[Tile.WATER]))


def test_clear_line_sees_a_rock_in_the_way():
    grid = StripGrid(wall_x=100)

    assert clear_line(grid, (0, 0), (90, 0))
    assert not clear_line(grid, (0, 0), (200, 0))
    assert clear_line(StripGrid(wall_x=100, tile=Tile.WATER), (0, 0), (200, 0))


def test_clear_line_checks_the_ground_under_a_sloping_line():
    class RowGrid(StripGrid):
        def tile_at(self, px, py):
            return Tile.LARGE_ROCK if py >= 25 else Tile.GRASS_CLEAN

    # Drawn at y=0 all along, but the ground point drops from y=30 (rock) to y=10 (grass).
    assert not clear_line(RowGrid(), (0, 0), (100, 0), start_height=30, end_height=10)
    assert clear_line(RowGrid(), (0, 0), (100, 0), start_height=10, end_height=10)


# ---------- height along the flight line
def test_height_slopes_from_launch_to_target_and_beyond():
    class High(Projectile):
        HEIGHT = 30.0

    shot = High((0, 0), (100, 0), damage=1, target_height=10)
    assert shot.height == 30
    shot.travelled = 50
    assert shot.height == pytest.approx(20)
    shot.travelled = 100
    assert shot.height == pytest.approx(10)
    shot.travelled = 200
    assert shot.height == pytest.approx(0)  # keeps dropping past the target, not below 0
    shot.travelled = 400
    assert shot.height == 0


def test_level_flight_by_default():
    class High(Projectile):
        HEIGHT = 30.0

    shot = High((0, 0), (100, 0), damage=1)
    shot.travelled = 250
    assert shot.height == 30
    assert shot.ground_point == (shot.pos.x, shot.pos.y + 30)


def test_stops_where_the_sloping_ground_point_meets_the_rock():
    class High(Projectile):
        HEIGHT = 30.0
        MAX_RANGE = 500.0

    class RowGrid(StripGrid):
        def tile_at(self, px, py):
            return Tile.LARGE_ROCK if py <= 15 else Tile.GRASS_CLEAN

    # Ground point starts at y=30 and reaches y=15 halfway to a target at height 0.
    shot = High((0, 0), (200, 0), damage=1, grid=RowGrid(), target_height=0)
    run(shot, 5000)

    assert shot.finished
    assert shot.pos.x == pytest.approx(100, abs=5)


# ---------- wisp: line of fire and turning to shoot
def test_wisp_does_not_wind_up_with_a_rock_in_the_way(monster_assets):
    class Wall(StripGrid):
        def grid_to_world(self, row, col):
            return (100 * col, 100 * row)

        def is_walkable_grid(self, row, col):
            return True

    player = Target(0, 0)
    wisp = EclipseWisp(0, 1.5)  # 150px to the right of the player, at the same height
    wisp.set_collision_map(Wall(wall_x=60))
    player.hurtbox.midbottom = (wisp.x + 16 - 150, wisp.y + 32)
    player.row, player.col = 0, 0
    wisp._set_state(EnemyState.CHASE, 0)

    wisp.update(player, 16)
    assert wisp.state == EnemyState.CHASE  # in range, but no clear shot: keep moving

    wisp.set_collision_map(Wall())  # rock gone
    wisp.update(player, 32)
    assert wisp.state == EnemyState.WINDUP


def test_wisp_turns_to_shoot_a_player_who_slipped_behind_it(monster_assets):
    wisp = EclipseWisp(0, 0)
    behind = Target(wisp.hurtbox.centerx + 150, wisp.hurtbox.centery)
    wisp.facing_right = False  # was facing left when the wind-up started

    wisp._perform_attack(behind)

    (bolt,) = wisp.take_projectiles()
    assert wisp.facing_right is True
    assert bolt.pos.x > wisp.hurtbox.centerx  # leaves from the side facing the player
    assert bolt.direction.x > 0


def test_wisp_bolt_aims_at_the_body_and_drops_to_it(monster_assets):
    wisp = EclipseWisp(0, 0)
    player = Target(wisp.hurtbox.centerx - 150, wisp.hurtbox.centery)

    wisp._perform_attack(player)

    (bolt,) = wisp.take_projectiles()
    aim_height = player.hurtbox.bottom - player.hurtbox.centery
    distance = pygame.Vector2(bolt.pos).distance_to(player.hurtbox.center)
    bolt.travelled = distance
    assert bolt.height == pytest.approx(aim_height)


# ---------- draw order
def test_projectiles_are_drawn_in_depth_order_with_characters(screen):
    scene, wisp = _scene_with_wisp(screen)
    player_feet_y = scene.player.movement_hitbox.bottom
    behind = CrimsonBolt((0, 0), (1, 0), damage=1)
    in_front = CrimsonBolt((0, 0), (1, 0), damage=1)
    behind.pos.y = player_feet_y - CrimsonBolt.HEIGHT - 20  # ground point above the feet
    in_front.pos.y = player_feet_y - CrimsonBolt.HEIGHT + 20  # ground point below them
    scene.projectiles = [in_front, behind]
    order = []

    def recorder(name):
        return lambda surface, offset=(0, 0): order.append(name)

    scene.player.draw = recorder("player")
    wisp.draw = recorder("wisp")
    behind.draw = recorder("behind")
    in_front.draw = recorder("in_front")
    scene._draw_characters(pygame.Surface((10, 10)), scene.camera)

    assert order.index("behind") < order.index("player") < order.index("in_front")
