import pytest
from grid_helpers import FlatGrid, place

from src.object_class.character import Character
from src.object_class.enemy import Enemy, EnemyState


def make_enemy(**kwargs):
    """An enemy at the origin of a flat grid (1 grid unit = 1 pixel)."""
    return place(Enemy(0, 0, **kwargs), 0, 0)


def make_player(x, y=0):
    return place(Character(), x, y)


def test_enemy_defaults():
    enemy = make_enemy()

    assert enemy.state == EnemyState.IDLE
    assert enemy.health == 50
    assert enemy.is_alive()


def test_idle_enemy_ignores_far_player():
    enemy = make_enemy(aggro_range=100)
    player = make_player(1000)

    enemy.update(player, 0)

    assert enemy.state == EnemyState.IDLE


def test_idle_enemy_aggros_when_player_close():
    enemy = make_enemy(aggro_range=250)
    player = make_player(100)

    enemy.update(player, 0)

    assert enemy.state == EnemyState.CHASE


def test_chasing_enemy_moves_toward_player():
    enemy = make_enemy(speed=1.5)  # grid units per second
    player = make_player(200)

    enemy.update(player, 0)   # IDLE -> CHASE
    enemy.update(player, 50)  # chase for 50 ms

    assert enemy.col == pytest.approx(1.5 * 0.05)
    assert enemy.row == 0
    assert enemy.x > 0
    assert enemy.y == 0


def test_chasing_enemy_stops_at_blocked_tiles():
    enemy = make_enemy(speed=1.5)
    # The footprint reaches 0.3 tiles out, so a 0.075 step would push a corner to 0.375.
    enemy.set_collision_map(FlatGrid(walkable=lambda row, col: col < 0.35))
    player = make_player(200)

    enemy.update(player, 0)
    enemy.update(player, 50)

    assert enemy.col == 0
    assert enemy.velocity.y == 0  # a blocked axis loses its velocity


def test_enemy_stops_moving_when_not_chasing():
    enemy = make_enemy()
    enemy.velocity.update(1, 1)
    enemy.state = EnemyState.COOLDOWN

    enemy.update(make_player(30), 10)

    assert (enemy.velocity.x, enemy.velocity.y) == (0, 0)


def test_huge_time_gap_is_clamped():
    enemy = make_enemy(speed=1.5)
    player = make_player(200)

    enemy.update(player, 0)
    enemy.update(player, 5000)  # a lag spike must not teleport the enemy

    assert enemy.col == pytest.approx(1.5 * 0.05)


def test_chasing_enemy_leashes_back_to_idle():
    enemy = make_enemy(aggro_range=100)
    player = make_player(1000)
    enemy.state = EnemyState.CHASE

    enemy.update(player, 0)

    assert enemy.state == EnemyState.IDLE


def test_enemy_in_range_starts_windup():
    enemy = make_enemy()
    player = make_player(30)
    enemy.update(player, 0)  # -> CHASE
    enemy.update(player, 1)  # -> WINDUP

    assert enemy.state == EnemyState.WINDUP


def test_windup_hits_player_then_cooldown_then_chase():
    enemy = make_enemy(damage=10, windup_ms=400, cooldown_ms=1000)
    player = make_player(30)
    enemy.update(player, 0)
    enemy.update(player, 1)  # WINDUP starts at t=1

    enemy.update(player, 200)  # still winding up
    assert player.health == 100

    enemy.update(player, 401)  # impact
    assert player.health == 90
    assert enemy.state == EnemyState.COOLDOWN

    enemy.update(player, 1401)
    assert enemy.state == EnemyState.CHASE


def test_player_can_dodge_windup():
    enemy = make_enemy(damage=10, windup_ms=400)
    player = make_player(30)
    enemy.update(player, 0)
    enemy.update(player, 1)

    place(player, 500, 0)  # move out of range before impact
    enemy.update(player, 401)

    assert player.health == 100
    assert enemy.state == EnemyState.COOLDOWN


def test_damage_staggers_when_hurt_ms_set():
    enemy = make_enemy(hurt_ms=100)
    player = make_player(30)

    enemy.take_damage(5)
    assert enemy.state == EnemyState.HURT

    enemy.update(player, 50)
    assert enemy.state == EnemyState.HURT
    enemy.update(player, 100)
    assert enemy.state == EnemyState.CHASE


def test_damage_does_not_stagger_when_hurt_ms_zero():
    enemy = make_enemy(hurt_ms=0)

    enemy.take_damage(5)

    assert enemy.state == EnemyState.IDLE
    assert enemy.health == 45


def test_lethal_damage_sets_dead_state():
    enemy = make_enemy()

    enemy.take_damage(999)

    assert enemy.state == EnemyState.DEAD
    assert not enemy.is_alive()


def test_dead_enemy_ignores_further_damage_and_updates():
    enemy = make_enemy()
    player = make_player(30)
    enemy.take_damage(999)

    enemy.take_damage(10)
    enemy.update(player, 5000)

    assert enemy.health == 0
    assert enemy.state == EnemyState.DEAD
    assert player.health == 100


def test_removable_only_after_death_time():
    enemy = make_enemy(death_ms=500)
    player = make_player(30)
    enemy.take_damage(999)

    assert enemy.removable is False
    enemy.update(player, 100)
    assert enemy.removable is False
    enemy.update(player, 500)
    assert enemy.removable is True


def test_living_enemy_is_not_removable():
    assert make_enemy().removable is False
