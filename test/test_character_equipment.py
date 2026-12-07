import math

import pytest
from grid_helpers import FlatGrid, place

from src.animation.animation_stack import Action, SpriteDirection
from src.object_class.character import Character
from src.object_class.entity import Entity
from src.object_class.item import Item
from src.object_class.weapon import Weapon


class WallMap(FlatGrid):
    """Nothing is walkable at col < 0."""

    def __init__(self):
        super().__init__(walkable=lambda row, col: col >= 0)


def make_sword():
    return Weapon("Sword", damage=10, attack_speed=1.0, attack_range=40)


def make_armed_character():
    player = place(Character(), 0, 0)
    sword = make_sword()
    player.inventory.add_item(sword)
    player.equip_item(sword)
    return player, sword


def test_character_defaults():
    player = Character()

    assert player.direction == SpriteDirection.S
    assert player.action == Action.IDLE
    assert player.facing == (1, 0)
    assert player.equipped_item is None
    assert player.last_attack_time == -math.inf


def test_update_state():
    player = Character()

    player.update_state(Action.WALK, SpriteDirection.NE)

    assert player.action == Action.WALK
    assert player.direction == SpriteDirection.NE


def test_equip_item_in_inventory():
    player = Character()
    item = Item("Rock")
    player.inventory.add_item(item)

    assert player.equip_item(item) is True
    assert player.equipped_item is item


def test_equip_item_not_in_inventory_fails():
    player = Character()

    assert player.equip_item(Item("Rock")) is False
    assert player.equipped_item is None


def test_move_blocked_by_collision_map_slides_on_other_axis():
    # Start at col 1 so the whole footprint is on walkable ground.
    player = place(Character(), 1, 0, WallMap())

    player.move(7, -5)  # (drow, dcol): rows are free, columns run into the wall

    assert player.col == 1  # blocked
    assert player.row == 7  # free axis still moves
    assert (player.x, player.y) == (1, 7)


def test_attack_without_weapon_does_nothing():
    player = Character()
    target = place(Entity(), 40, 0)

    assert player.attack([target], 0, (1, 0)) == []
    assert target.health == 100


def test_attack_with_non_weapon_item_does_nothing():
    player = Character()
    item = Item("Rock")
    player.inventory.add_item(item)
    player.equip_item(item)
    target = place(Entity(), 40, 0)

    assert player.attack([target], 0, (1, 0)) == []


def test_attack_damages_target_in_front():
    player, sword = make_armed_character()
    target = place(Entity(), 50, 0)

    hits = player.attack([target], 0, (1, 0))

    assert hits == [target]
    assert target.health == 100 - sword.damage
    assert player.last_attack_time == 0


def test_attack_misses_target_behind():
    player, _ = make_armed_character()
    target = place(Entity(), -50, 0)

    assert player.attack([target], 0, (1, 0)) == []
    assert target.health == 100


def test_attack_respects_weapon_cooldown():
    player, _ = make_armed_character()
    target = place(Entity(), 50, 0)

    player.attack([target], 0, (1, 0))
    assert player.attack([target], 100, (1, 0)) == []
    assert target.health == 90


def test_attack_skips_dead_targets_and_self():
    player, _ = make_armed_character()
    dead = place(Entity(), 50, 0)
    dead.take_damage(999)

    assert player.attack([dead, player], 0, (1, 0)) == []
    assert player.health == 100


# ---------- attacks use the facing they are given ----------
# (player at the origin, sword range 40: the hit box sits 40 px out in the faced direction)
DIRECTIONS = [
    ((1, 0), (50, 0)),
    ((-1, 0), (-50, 0)),
    ((0, 1), (0, 50)),
    ((0, -1), (0, -50)),
]


@pytest.mark.parametrize("facing,target_at", DIRECTIONS)
def test_attack_hits_target_in_the_faced_direction(facing, target_at):
    player, sword = make_armed_character()
    target = place(Entity(), *target_at)

    hits = player.attack([target], 0, facing)

    assert hits == [target]
    assert target.health == 100 - sword.damage


@pytest.mark.parametrize("facing,target_at", DIRECTIONS)
def test_attack_misses_target_in_the_opposite_direction(facing, target_at):
    player, _ = make_armed_character()
    target = place(Entity(), *target_at)
    opposite = (-facing[0], -facing[1])

    assert player.attack([target], 0, opposite) == []
    assert target.health == 100


def test_attack_sets_the_facing():
    player, _ = make_armed_character()

    player.attack([], 0, (0, 1))

    assert player.facing == (0, 1)


def test_attack_without_weapon_keeps_the_facing():
    player = Character()

    player.attack([], 0, (0, 1))

    assert player.facing == (1, 0)


def test_attack_on_cooldown_keeps_the_facing():
    player, _ = make_armed_character()
    player.attack([], 0, (0, 1))

    player.attack([], 100, (-1, 0))  # still cooling down

    assert player.facing == (0, 1)
