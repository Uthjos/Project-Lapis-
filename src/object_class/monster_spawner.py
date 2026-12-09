"""Which monsters can spawn, how often, and in which colour variant.

Tune SPAWN_TABLE to change the mix: a monster with weight 30 shows up three times as
often as one with weight 10. Set a weight to 0 to switch a monster off.
"""

import random
from dataclasses import dataclass
from pathlib import Path

from src.object_class.eclipse_wisp import EclipseWisp
from src.object_class.skeleton import Skeleton
from src.object_class.slime import Slime
from src.object_class.spider import Spider
from src.object_class.sprite_enemy import SpriteEnemy


@dataclass(frozen=True)
class SpawnEntry:
    """One kind of monster in the spawn pool."""
    monster: type[SpriteEnemy]
    folder: str  # folder under assets/sprites, holding "Sprite Sheets"
    weight: float


SPAWN_TABLE: tuple[SpawnEntry, ...] = (
    SpawnEntry(Slime, "Crypt Slime", 35),
    SpawnEntry(Skeleton, "Skeleton", 30),
    SpawnEntry(Spider, "Spider", 20),
    SpawnEntry(EclipseWisp, "Eclipse Wisp", 15),
)


def load_monster_assets(sprite_dir, table=SPAWN_TABLE):
    """Load the sheets of every monster in the table. Needs the display to exist."""
    for entry in table:
        entry.monster.load_assets(Path(sprite_dir) / entry.folder / "Sprite Sheets")


def make_rng(rng=None):
    """A random.Random from an existing one, a seed (int or str), or None for a fresh one."""
    return rng if isinstance(rng, random.Random) else random.Random(rng)


def pick_monster(rng, table=SPAWN_TABLE):
    """Weighted random (monster class, variant name). The class must have its assets loaded."""
    entries = [e for e in table if e.weight > 0]
    if not entries:
        raise ValueError("SPAWN_TABLE has no monster with a weight above 0")
    entry = rng.choices(entries, weights=[e.weight for e in entries])[0]
    variant = rng.choice(entry.monster.variant_names())
    return entry.monster, variant


def spawn_monsters(grid, spawn_tiles, rng=None, table=SPAWN_TABLE):
    """One random monster on each (row, col) in spawn_tiles.

    The same rng seed gives the same monsters and variants (e.g. for multiplayer).
    """
    rng = make_rng(rng)
    monsters = []
    for row, col in spawn_tiles:
        monster_cls, variant = pick_monster(rng, table)
        monster = monster_cls(row, col, variant=variant)
        monster.set_collision_map(grid)
        monsters.append(monster)
    return monsters
