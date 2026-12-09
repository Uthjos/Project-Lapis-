"""Skeleton: a slow, sturdy melee monster that swings a bone at the player."""

from typing import ClassVar

from src.object_class.enemy import EnemyState
from src.object_class.sprite_enemy import SpriteEnemy


class Skeleton(SpriteEnemy):
    """Skeleton class. Variants: Original-Bone, Crimson, Ghost, Obsidian."""
    # ---- sprite sheets: 80x80 frames; per-frame ms read from the pack's .aseprite files
    FRAME_SIZE = 80
    ANCHOR = (40, 70)  # between the feet
    SHEETS: ClassVar[dict[str, tuple[str, list[int], bool]]] = {
        "idle": ("skeleton-idle-sheet.png", [250, 170, 170, 750, 170, 490], True),
        "walk": ("skeleton-walk-sheet.png", [120, 130, 120, 130, 120, 130, 120, 130], True),
        # Frames 0-1 (wind-up) are held longer than in the pack (50, 90) so the swing on
        # frame 2 is telegraphed long enough to dodge.
        "attack": ("skeleton-attack-sheet.png", [150, 150, 70, 60, 60, 70], False),
        "hurt": ("skeleton-hurt-white-flash-sheet.png", [60, 40, 40, 100, 80, 100], False),
        "death": ("skeleton-death-sheet.png", [60, 120, 80, 80, 1000], False),
    }
    STATE_ANIMATIONS: ClassVar[dict[EnemyState, str]] = {
        EnemyState.IDLE: "idle",
        EnemyState.CHASE: "walk",
        EnemyState.WINDUP: "attack",
        EnemyState.HURT: "hurt",
        EnemyState.DEAD: "death",
    }
    SPRITE_FACES_RIGHT = True

    HURTBOX_SIZE = (28, 56)
    STATS: ClassVar[dict] = {
        "base_health": 45,
        "speed": 1.5,
        "damage": 10,
        "aggro_range": 240,
        "attack_range": 40,
        "windup_ms": 300,  # = start of attack frame 2, the bone swing
        "cooldown_ms": 1100,  # attack anim is 560ms; the rest is recovery
    }
