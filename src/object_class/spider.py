"""Spider: a fast, fragile monster that scuttles in and bites."""

from typing import ClassVar

from src.object_class.enemy import EnemyState
from src.object_class.sprite_enemy import SpriteEnemy


class Spider(SpriteEnemy):
    """Spider class. Variants: Original Purple, Bone, Charcoal, Dark Red, Midnight Indigo,
    Moon Silver."""
    # ---- sprite sheets: 80x80 frames; per-frame ms read from the pack's .aseprite files
    FRAME_SIZE = 80
    ANCHOR = (40, 71)  # under the body, between the legs
    SHEETS: ClassVar[dict[str, tuple[str, list[int], bool]]] = {
        "idle": ("spider-idle-sheet.png", [900, 520, 1060, 520], True),
        "walk": ("spider-walk-sheet.png", [170, 160, 170, 170, 160, 80, 90], True),
        "attack": ("spider-attack-sheet.png", [90, 70, 60, 50, 80, 80, 80, 90, 90], False),
        "hit": ("spider-hit-sheet.png", [80, 50, 60, 70, 80, 70, 70, 60], False),
        "death": ("spider-death-sheet.png", [70, 50, 60, 70, 1000], False),
    }
    STATE_ANIMATIONS: ClassVar[dict[EnemyState, str]] = {
        EnemyState.IDLE: "idle",
        EnemyState.CHASE: "walk",
        EnemyState.WINDUP: "attack",
        EnemyState.HURT: "hit",
        EnemyState.DEAD: "death",
    }
    SPRITE_FACES_RIGHT = True  # the art faces the viewer, so flipping is harmless

    HURTBOX_SIZE = (52, 54)  # wide; tall enough that the health bar clears the body
    STATS: ClassVar[dict] = {
        "health": 22,
        "speed": 3,
        "damage": 6,
        "aggro_range": 280,
        "attack_range": 44,
        "windup_ms": 270,  # = start of attack frame 4, the bite
        "cooldown_ms": 1100,  # attack anim is 690ms; the rest is recovery
    }
