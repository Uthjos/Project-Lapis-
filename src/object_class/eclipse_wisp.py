"""Eclipse Wisp: a floating eye that fires a short crimson bolt from a distance."""

from typing import ClassVar

from src.object_class.enemy import EnemyState
from src.object_class.sprite_enemy import SpriteEnemy


class EclipseWisp(SpriteEnemy):
    """Eclipse Wisp class. Variants: Eclipse, Bloodmoon, Bone, Obsidian, Witchfire.

    The attack sheet already includes the bolt (attack-vfx). The plain attack sheet and a
    stand-alone crimson-bolt sheet are in the asset folder too, for a projectile later on.
    """
    # ---- sprite sheets: 128x128 frames; per-frame ms read from the pack's .aseprite files
    FRAME_SIZE = 128
    ANCHOR = (64, 104)  # 8px below the body, so the wisp hovers above the ground
    SHEETS: ClassVar[dict[str, tuple[str, list[int], bool]]] = {
        "idle": ("eclipse-wisp-idle-sheet.png", [500, 130, 80, 80, 130, 120], True),
        "walk": ("eclipse-wisp-walk-sheet.png", [140] * 8, True),
        "attack": (
            "eclipse-wisp-attack-vfx-sheet.png",
            [80, 80, 120, 60, 60, 70, 80, 100],
            False,
        ),
        "hit": ("eclipse-wisp-hit-sheet.png", [40, 60, 90, 60, 70, 70, 90], False),
        "death": (
            "eclipse-wisp-death-sheet.png",
            [40, 60, 70, 60, 70, 70, 70, 70, 70, 70, 70, 70, 120],
            False,
        ),
    }
    STATE_ANIMATIONS: ClassVar[dict[EnemyState, str]] = {
        EnemyState.IDLE: "idle",
        EnemyState.CHASE: "walk",
        EnemyState.WINDUP: "attack",
        EnemyState.HURT: "hit",
        EnemyState.DEAD: "death",
    }
    SPRITE_FACES_RIGHT = False  # the bolt fires to the left in the art

    HURTBOX_SIZE = (36, 70)  # includes the hover gap, so the health bar clears the tendrils
    STATS: ClassVar[dict] = {
        "health": 20,
        "speed": 1.2,
        "damage": 9,
        "aggro_range": 320,
        "attack_range": 70,  # the bolt reaches about 60px in front of the eye
        "windup_ms": 280,  # = start of attack frame 3, when the bolt leaves
        "cooldown_ms": 1500,  # attack anim is 650ms; the rest is recovery
    }
