from grid_helpers import FlatGrid, place

from src.object_class.entity import Entity
from src.object_class.stats import EntityStat


def test_entity_defaults():
    e = Entity()

    assert (e.row, e.col) == (0, 0)
    assert (e.x, e.y) == (0, 0)
    assert e.health == 100
    assert e.max_health == 100
    assert e.collision_map is None


def test_hitboxes_follow_position():
    e = place(Entity(), 10, 20)

    assert e.hurtbox.topleft == (10, 20)
    assert e.movement_hitbox.midbottom == (26, 52)


def test_hitboxes_follow_grid_position_after_moving():
    e = place(Entity(), 0, 0)

    e.move_grid(5, 3)

    assert (e.row, e.col) == (5, 3)
    assert e.hurtbox.topleft == (3, 5)


def test_take_damage_and_floor_at_zero():
    e = Entity(stat=EntityStat(base_health=50))

    e.take_damage(20)
    assert e.health == 30

    e.take_damage(999)
    assert e.health == 0
    assert e.is_alive() is False


def test_max_health_unchanged_by_damage():
    e = Entity(stat=EntityStat(base_health=40))
    e.take_damage(10)

    assert e.max_health == 40


def test_can_stand_without_map_is_always_true():
    e = Entity()

    assert e.collision_map is None
    assert e._can_stand(100, 100) is True


def test_can_stand_uses_collision_map():
    # Only columns >= 0 are walkable. The footprint reaches 0.3 tiles around the
    # entity, so standing at col 1 is fine but col 0 puts a corner at -0.3.
    e = place(Entity(), 1, 0, FlatGrid(walkable=lambda row, col: col >= 0))

    assert e._can_stand(0, 0) is True
    assert e._can_stand(0, -0.5) is True
    assert e._can_stand(0, -1) is False
    assert e._can_stand(5, 0) is True  # rows are unrestricted


def test_one_blocked_corner_blocks_standing():
    grid = FlatGrid(walkable=lambda row, col: row < 0.5)

    assert place(Entity(), 0, 0.1, grid)._can_stand(0, 0) is True   # rows -0.2..0.4
    assert place(Entity(), 0, 0.3, grid)._can_stand(0, 0) is False  # rows 0.0..0.6


def test_move_grid_updates_row_and_col():
    e = place(Entity(), 0, 0)

    e.move_grid(2, 3)

    assert (e.row, e.col) == (2, 3)


def test_move_grid_slides_along_the_free_axis():
    e = place(Entity(), 1, 0, FlatGrid(walkable=lambda row, col: col < 3))

    e.move_grid(2, 5)  # columns are blocked past 3, rows are free

    assert (e.row, e.col) == (2, 1)
