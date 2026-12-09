from collections import Counter

import pytest
from grid_helpers import FlatGrid

from src.animation.animation_stack import SpriteDirection
from src.camera.camera import Camera
from src.object_class.character import Character
from src.ux.attack_mapping import (
    DEAD_ZONE,
    FACING,
    MOUSE_DIRECTIONS,
    MouseTarget,
    aim_angle,
    aoe_tiles,
    direction_from_angle,
)

N, E, S, W = SpriteDirection.N, SpriteDirection.E, SpriteDirection.S, SpriteDirection.W


@pytest.mark.parametrize(
    "drow,dcol,expected",
    [
        (-1, 1, E),      # screen right
        (-1, -1, N),     # screen up
        (1, -1, W),      # screen left
        (1, 1, S),       # screen down
        (-1, 0.3, E),    # just on the right side of the -row axis (up-right)
        (-1, -0.3, N),   # just on the up side of the -row axis
        (0.3, -1, W),    # just on the left side of the -col axis (up-left)
        (-0.3, -1, N),   # just on the up side of the -col axis
        (0.3, 1, S),     # just on the down side of the +col axis (down-right)
        (1, 0.3, S),     # just on the down side of the +row axis (down-left)
        (1, -0.3, W),    # just on the left side of the +row axis
        (-0.3, 1, E),    # just on the right side of the +col axis
    ],
)
def test_direction_from_grid_offset(drow, dcol, expected):
    assert direction_from_angle(aim_angle(drow, dcol)) == expected


@pytest.mark.parametrize(
    "drow,dcol,expected",
    [(0, 1, E), (-1, 0, N), (0, -1, W), (1, 0, S)],
)
def test_exactly_on_a_grid_axis_goes_to_the_sector_that_starts_there(drow, dcol, expected):
    # The grid axes are the sector borders. Starts are inclusive, so ties are stable.
    assert direction_from_angle(aim_angle(drow, dcol)) == expected


def test_aim_angle_of_the_four_screen_directions():
    assert aim_angle(-1, 1) == pytest.approx(0)
    assert aim_angle(-1, -1) == pytest.approx(90)
    assert aim_angle(1, -1) == pytest.approx(180)
    assert aim_angle(1, 1) == pytest.approx(270)


def test_aim_angle_ignores_the_distance():
    assert aim_angle(-3, -3) == pytest.approx(aim_angle(-0.5, -0.5))


def test_sectors_cover_the_whole_circle_evenly():
    counts = Counter(direction_from_angle(angle) for angle in range(360))

    assert counts == {N: 90, E: 90, S: 90, W: 90}


def test_angles_wrap_around():
    assert direction_from_angle(-10) == E
    assert direction_from_angle(370) == E


def test_every_direction_has_a_sector_and_a_facing_vector():
    assert set(MOUSE_DIRECTIONS) == set(FACING) == {N, E, S, W}


def test_facing_vectors_match_the_character_sprite_sheets():
    assert set(FACING.values()) == set(Character.DIRECTIONS)


def test_aim_uses_the_player_grid_position():
    target = MouseTarget(x=0, y=0, row=5, col=5)

    assert target.aim(7, 3)[0] == E      # mouse is (-2, +2) away: screen right
    assert target.aim(7, 5.5)[0] == N    # (-2, -0.5): up on screen
    assert target.aim(3, 6)[0] == W      # (+2, -1): left on screen
    assert target.aim(4.5, 3)[0] == S    # (+0.5, +2): down on screen


def test_aim_returns_facing_vector():
    target = MouseTarget(x=0, y=0, row=3, col=5)   # (-2, +2) from the player at (5, 3)

    direction, facing = target.aim(5, 3)

    assert direction == E
    assert facing == (1, 0)


def test_aim_inside_dead_zone_is_none():
    target = MouseTarget(x=0, y=0, row=4.0 + DEAD_ZONE / 2, col=4.0)

    assert target.aim(4.0, 4.0) is None


def test_aim_just_outside_dead_zone_picks_a_direction():
    target = MouseTarget(x=0, y=0, row=4.0 - DEAD_ZONE * 2, col=4.0 + DEAD_ZONE * 2)

    assert target.aim(4.0, 4.0)[0] == E


def test_from_screen_accounts_for_camera_scroll_and_zoom():
    camera = Camera(100, 100, 400, 400)
    camera.x, camera.y, camera.zoom = 10, 20, 2.0

    # screen (60, 80) -> world (60/2 + 10, 80/2 + 20) = (40, 60)
    # FlatGrid maps world (px, py) -> grid (py - 24, px - 16) = (36, 24)
    target = MouseTarget.from_screen((60, 80), camera, FlatGrid())

    assert target == MouseTarget(x=40, y=60, row=36, col=24)


# ---------- area of effect ----------
class BoundedGrid:
    """Just enough of IsoGrid for the AOE bounds filter."""

    def __init__(self, tile_map):
        self.tile_map = tile_map
        self.rows = len(tile_map)


def test_aoe_always_includes_the_center_tile():
    assert aoe_tiles((5, 5), 0, 0) == {(5, 5)}


def test_aoe_returns_a_set_of_integer_tiles():
    tiles = aoe_tiles((5, 5), 2, 1)

    assert isinstance(tiles, set)
    assert all(isinstance(r, int) and isinstance(c, int) for r, c in tiles)


def test_aoe_radius_one_spread_one_is_a_three_by_three_block():
    tiles = aoe_tiles((5, 5), 1, 1)

    assert tiles == {(r, c) for r in (4, 5, 6) for c in (4, 5, 6)}


def test_aoe_spread_wider_than_radius_fills_a_square():
    tiles = aoe_tiles((10, 10), 2, 3)

    assert tiles == {(r, c) for r in range(8, 13) for c in range(8, 13)}


def test_aoe_taper_narrows_to_a_point():
    tiles = aoe_tiles((5, 5), 4, 1)

    expected = {(5, c) for c in range(1, 10)}                   # col-axis arm
    expected |= {(r, c) for r in (4, 6) for c in (4, 5, 6)}      # first row: full spread
    expected |= {(r, 5) for r in (1, 2, 3, 7, 8, 9)}             # the tail is a single tile
    assert tiles == expected


@pytest.mark.parametrize("radius,spread", [(1, 1), (3, 1), (4, 2), (3, 3), (2, 5)])
def test_aoe_is_symmetric_on_both_axes(radius, spread):
    tiles = aoe_tiles((5, 5), radius, spread)

    assert {(10 - r, c) for r, c in tiles} == tiles   # mirrored over the row axis
    assert {(r, 10 - c) for r, c in tiles} == tiles   # mirrored over the col axis


def test_aoe_line_is_not_implemented_yet():
    with pytest.raises(NotImplementedError):
        aoe_tiles((5, 5), 2, 1, line=True)


def test_aoe_drops_tiles_outside_the_map():
    grid = BoundedGrid([[0] * 3 for _ in range(3)])

    assert aoe_tiles((0, 0), 1, 1, grid=grid) == {(0, 0), (0, 1), (1, 0), (1, 1)}


def test_aoe_respects_short_rows():
    grid = BoundedGrid([[0, 0, 0], [0]])

    assert aoe_tiles((0, 1), 1, 1, grid=grid) == {(0, 0), (0, 1), (0, 2), (1, 0)}


@pytest.mark.parametrize(
    "row,col,center",
    [(4.4, 5.6, (4, 6)), (4.5, 5.49, (5, 5)), (-0.4, 0.4, (0, 0)), (2.0, 3.0, (2, 3))],
)
def test_create_aoe_centers_on_the_nearest_tile(row, col, center):
    target = MouseTarget(x=0, y=0, row=row, col=col)

    assert target.create_aoe(False, 0, 0) == {center}


def test_create_aoe_matches_aoe_tiles_and_filters_by_grid():
    target = MouseTarget(x=0, y=0, row=0.2, col=-0.2)
    grid = BoundedGrid([[0] * 3 for _ in range(3)])

    assert target.create_aoe(False, 1, 1) == aoe_tiles((0, 0), 1, 1)
    assert target.create_aoe(False, 1, 1, grid=grid) == {(0, 0), (0, 1), (1, 0), (1, 1)}
