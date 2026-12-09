import random
from collections import Counter
from typing import ClassVar

import pygame
import pytest

from src.object_class.eclipse_wisp import EclipseWisp
from src.object_class.enemy import Enemy, EnemyState
from src.object_class.monster_spawner import (
    SPAWN_TABLE,
    SpawnEntry,
    pick_monster,
    spawn_monsters,
)
from src.object_class.skeleton import Skeleton
from src.object_class.slime import Slime
from src.object_class.spider import Spider
from src.object_class.sprite_enemy import DEFAULT_VARIANT, SpriteEnemy

MONSTERS = [Slime, Skeleton, Spider, EclipseWisp]

EXPECTED_VARIANTS = {
    Slime: [DEFAULT_VARIANT],
    Skeleton: ["Crimson", "Ghost", "Obsidian", "Original-Bone"],
    Spider: ["Bone", "Charcoal", "Dark Red", "Midnight Indigo", "Moon Silver", "Original Purple"],
    EclipseWisp: ["Bloodmoon", "Bone", "Eclipse", "Obsidian", "Witchfire"],
}


class FakeGrid:
    def grid_to_world(self, row, col):
        return (100 * col, 100 * row)

    def is_walkable_grid(self, row, col):
        return True


class FakePlayer:
    def __init__(self, x=0, y=0):
        self.hurtbox = pygame.Rect(x, y, 32, 32)
        self.row = self.col = 0.0
        self.damage_taken = 0

    def is_alive(self):
        return True

    def take_damage(self, damage):
        self.damage_taken += damage


# ---------- assets
def test_every_monster_is_in_the_spawn_table():
    assert {e.monster for e in SPAWN_TABLE} == set(MONSTERS)


@pytest.mark.parametrize("monster", MONSTERS)
def test_every_variant_loads(monster_assets, monster):
    assert monster.variant_names() == EXPECTED_VARIANTS[monster]
    for anims in monster.variants.values():
        assert set(anims) == set(monster.SHEETS)
        w, h = monster.frame_size()
        for anim in anims.values():
            assert all(f.get_size() == (w, h) for f in anim.frames)


@pytest.mark.parametrize("monster", MONSTERS)
def test_anchor_is_inside_the_frame(monster):
    w, h = monster.frame_size()
    ax, ay = monster.ANCHOR
    assert 0 <= ax < w and 0 <= ay <= h


@pytest.mark.parametrize("monster", MONSTERS)
def test_state_animations_point_at_real_sheets(monster):
    assert set(monster.STATE_ANIMATIONS.values()) <= set(monster.SHEETS)


def test_load_assets_rejects_a_folder_without_sheets(screen, tmp_path):
    class Empty(SpriteEnemy):
        SHEETS: ClassVar[dict] = {"idle": ("missing.png", [100], True)}

    with pytest.raises(FileNotFoundError):
        Empty.load_assets(tmp_path)


def test_spawning_before_loading_assets_is_a_clear_error():
    class NotLoaded(SpriteEnemy):
        pass

    with pytest.raises(RuntimeError):
        NotLoaded(0, 0)


# ---------- monsters
@pytest.mark.parametrize("monster", MONSTERS)
def test_monster_is_an_enemy_with_its_stats(monster_assets, monster):
    enemy = monster(1, 2, variant=monster.variant_names()[-1])

    assert isinstance(enemy, Enemy)
    assert enemy.variant == monster.variant_names()[-1]
    assert enemy.max_health == monster.STATS["base_health"]
    assert enemy.damage == monster.STATS["damage"]
    assert enemy.hurtbox.size == monster.HURTBOX_SIZE


@pytest.mark.parametrize("monster", MONSTERS)
def test_monster_defaults_to_its_first_variant(monster_assets, monster):
    assert monster(0, 0).variant == next(iter(monster.variants))


def test_hurtbox_sits_on_the_feet(monster_assets):
    skeleton = Skeleton(0, 0)
    skeleton.set_collision_map(FakeGrid())

    assert skeleton.hurtbox.midbottom == (skeleton.x + 16, skeleton.y + 32)


def test_chasing_plays_the_walk_animation(monster_assets):
    spider = Spider(0, 0)
    spider._set_state(EnemyState.CHASE, 0)

    assert spider.anim.animation is spider.anims["walk"]


def test_attack_lands_after_the_windup(monster_assets):
    skeleton = Skeleton(0, 0)
    skeleton.set_collision_map(FakeGrid())
    player = FakePlayer(*skeleton.hurtbox.topleft)
    skeleton._set_state(EnemyState.WINDUP, 0)

    skeleton.update(player, Skeleton.STATS["windup_ms"] - 1)
    assert player.damage_taken == 0
    skeleton.update(player, Skeleton.STATS["windup_ms"])
    assert player.damage_taken == Skeleton.STATS["damage"]


def test_wisp_art_is_mirrored_when_facing_right(monster_assets):
    wisp = EclipseWisp(0, 0)
    wisp._set_state(EnemyState.WINDUP, 0)
    wisp.anim.index = 3  # tendrils flung out: a clearly lopsided frame
    feet_x = 150
    offset = (feet_x - (wisp.x + 16), 150)  # puts the feet at x = 150 on the surface

    drawn = {}
    for facing_right in (False, True):
        surface = pygame.Surface((2 * feet_x, 300), pygame.SRCALPHA)
        wisp.facing_right = facing_right
        wisp.draw(surface, offset)
        drawn[facing_right] = surface

    # Mirroring the whole surface around the feet must turn one into the other exactly.
    mirrored = pygame.transform.flip(drawn[False], True, False)
    assert pygame.image.tobytes(mirrored, "RGBA") == pygame.image.tobytes(drawn[True], "RGBA")
    assert pygame.image.tobytes(drawn[False], "RGBA") != pygame.image.tobytes(drawn[True], "RGBA")

    # The art itself faces left (the bolt leaves on the left), so facing left is unflipped.
    expected = pygame.Surface((2 * feet_x, 300), pygame.SRCALPHA)
    ax, ay = EclipseWisp.ANCHOR
    expected.blit(wisp.anim.image, (feet_x - ax, wisp.y + 32 + 150 - ay))
    assert pygame.image.tobytes(expected, "RGBA") == pygame.image.tobytes(drawn[False], "RGBA")


def test_unknown_variant_lists_the_valid_ones(monster_assets):
    with pytest.raises(ValueError, match="Moon Silver"):
        Spider(0, 0, variant="Purple")


def test_partly_copied_variant_folder_is_an_error(screen, tmp_path):
    class TwoSheets(SpriteEnemy):
        SHEETS: ClassVar[dict] = {
            "idle": ("idle.png", [100], True),
            "walk": ("walk.png", [100], True),
        }

    folder = tmp_path / "Half"
    folder.mkdir()
    pygame.image.save(pygame.Surface((80, 80)), str(folder / "idle.png"))

    with pytest.raises(FileNotFoundError, match="walk.png"):
        TwoSheets.load_assets(tmp_path)


def test_load_assets_skips_a_folder_it_already_loaded(monster_assets, monkeypatch):
    calls = []
    monkeypatch.setattr(Spider, "_load_sheets", classmethod(lambda cls, f: calls.append(f)))
    folder = Spider._loaded_from

    Spider.load_assets(folder)
    assert calls == []


def _kill(monster, now=1000):
    monster._now = now
    monster.take_damage(monster.health)
    assert monster.state == EnemyState.DEAD


def test_corpse_fades_only_after_the_death_animation_finishes(monster_assets):
    spider = Spider(0, 0)
    player = FakePlayer(5000, 5000)
    _kill(spider)
    death_ms = spider.anims["death"].total_ms

    # A long frame stall: the animation only advances 100ms per update, so after
    # death_ms + FADE_MS of real time it has not finished and the corpse must stay.
    spider.update(player, 1000)
    spider.update(player, 1000 + death_ms + Spider.FADE_MS)
    assert not spider.anim.finished
    assert not spider.removable
    assert spider._death_fade_alpha() is None

    now = 1000 + death_ms + Spider.FADE_MS
    while not spider.anim.finished:
        now += 50
        spider.update(player, now)
    fade_start = now
    assert spider._death_fade_alpha() == 255

    spider.update(player, fade_start + Spider.FADE_MS // 2)
    assert 0 < spider._death_fade_alpha() < 255
    assert not spider.removable
    spider.update(player, fade_start + Spider.FADE_MS)
    assert spider.removable


def test_monster_without_death_sheet_fades_straight_away(screen, tmp_path):
    class NoDeath(SpriteEnemy):
        SHEETS: ClassVar[dict] = {"idle": ("idle.png", [100], True)}
        STATE_ANIMATIONS: ClassVar[dict] = {EnemyState.IDLE: "idle"}

    pygame.image.save(pygame.Surface((80, 80)), str(tmp_path / "idle.png"))
    NoDeath.load_assets(tmp_path)
    monster = NoDeath(0, 0)
    player = FakePlayer(5000, 5000)
    _kill(monster)

    monster.update(player, 1000)
    monster.update(player, 1000 + NoDeath.FADE_MS)
    assert monster.removable


@pytest.mark.parametrize("monster", [Skeleton, Spider, Slime, EclipseWisp])
def test_attack_wind_up_is_long_enough_to_dodge(monster):
    assert monster.STATS["windup_ms"] >= 250


@pytest.mark.parametrize("monster", MONSTERS)
def test_windup_ends_inside_the_attack_animation(monster):
    attack = monster.STATE_ANIMATIONS[EnemyState.WINDUP]
    assert monster.STATS["windup_ms"] < sum(monster.SHEETS[attack][1])


def test_slime_still_only_moves_while_airborne(monster_assets):
    slime = Slime(0, 0)
    target = FakePlayer()
    target.row, target.col = 5.0, 5.0

    slime.anim.index = 0
    slime._step_toward(target)
    assert slime.velocity.length() == 0

    slime.anim.index = Slime.HOP_AIR_FRAMES[0]
    slime._step_toward(target)
    assert slime.velocity.length() > 0


# ---------- spawning
def test_pick_monster_follows_the_weights(monster_assets):
    rng = random.Random(0)
    counts = Counter(pick_monster(rng)[0] for _ in range(5000))

    total = sum(e.weight for e in SPAWN_TABLE)
    for entry in SPAWN_TABLE:
        share = counts[entry.monster] / 5000
        assert share == pytest.approx(entry.weight / total, abs=0.03)


def test_pick_monster_skips_zero_weights(monster_assets):
    table = (SpawnEntry(Slime, "Crypt Slime", 0), SpawnEntry(Spider, "Spider", 1))
    rng = random.Random(1)

    assert {pick_monster(rng, table)[0] for _ in range(50)} == {Spider}


def test_pick_monster_needs_one_spawnable_monster(monster_assets):
    with pytest.raises(ValueError):
        pick_monster(random.Random(0), (SpawnEntry(Slime, "Crypt Slime", 0),))


def test_pick_monster_uses_every_variant(monster_assets):
    table = (SpawnEntry(Spider, "Spider", 1),)
    rng = random.Random(2)

    seen = {pick_monster(rng, table)[1] for _ in range(200)}
    assert seen == set(Spider.variant_names())


def test_spawn_monsters_is_repeatable_by_seed(monster_assets):
    tiles = [(r, c) for r in range(4) for c in range(4)]

    def kinds(seed):
        return [(type(m), m.variant) for m in spawn_monsters(FakeGrid(), tiles, rng=seed)]

    assert kinds("stage-7") == kinds("stage-7")
    assert kinds("stage-7") != kinds("stage-8")


def test_spawn_monsters_places_one_per_tile_on_the_grid(monster_assets):
    grid = FakeGrid()
    tiles = [(2, 6), (7, 5), (3, 5)]

    monsters = spawn_monsters(grid, tiles, rng=3)

    assert [(m.row, m.col) for m in monsters] == tiles
    assert all(m.collision_map is grid for m in monsters)
