"""Crypt Slime: an Enemy with sprite animations that hops toward the player."""

from typing import ClassVar

from src.object_class.enemy import EnemyState
from src.object_class.sprite_enemy import SpriteEnemy


class Slime(SpriteEnemy):
    """Slime class"""
    # ---- sprite sheets: 80x80 frames; (file, per-frame ms read from Crypt-Slime.aseprite, loops?)
    FRAME_SIZE = 80
    ANCHOR = (32, 50)  # ground point of a frame: bottom-centre of the slime's body
    SHEETS: ClassVar[dict[str, tuple[str, list[int], bool]]] = {
        "idle": ("crypt-slime-idle-sheet.png", [800], True),
        "hop": (
            "crypt-slime-hop-sheet.png",
            [160, 80, 90, 60, 110, 70, 50, 80, 100],
            True,
        ),
        "attack": (
            "crypt-slime-attack-sheet.png",
            [100, 70, 120, 40, 50, 70, 80, 100, 170],
            False,
        ),
        "hurt": ("crypt-slime-hurt-sheet.png", [60, 60, 80, 90, 90, 120], False),
        "death": (
            "crypt-slime-death-sheet.png",
            [80, 70, 70, 90, 100, 120, 140, 700],
            False,
        ),
    }
    # Which sheet plays in each AI state. COOLDOWN is absent on purpose: the attack
    # animation keeps playing through it, then the slime settles back to idle.
    STATE_ANIMATIONS: ClassVar[dict[EnemyState, str]] = {
        EnemyState.IDLE: "idle",
        EnemyState.CHASE: "hop",
        EnemyState.WINDUP: "attack",
        EnemyState.HURT: "hurt",
        EnemyState.DEAD: "death",
    }
    SPRITE_FACES_RIGHT = True  # flip this if the art looks mirrored in game
    HOP_AIR_FRAMES = (3, 4, 5)  # hop frames where the slime is off the ground
    FADE_MS = 400  # corpse fade-out after the death animation

    HURTBOX_SIZE = (32, 24)  # the slime is shorter than a 32x32 body
    STATS: ClassVar[dict] = {
        "base_health": 30,
        "speed": 4.0,
        "damage": 8,
        "aggro_range": 260,
        "attack_range": 40,
        "windup_ms": 330,  # = start of attack frame 4, the lunge
        "cooldown_ms": 1300,  # attack anim is 800ms; the rest is recovery
    }

    def _step_toward(self, target):
        """Only advance while airborne, so the slime hops instead of gliding."""
        if self.anim.index in self.HOP_AIR_FRAMES:
            super()._step_toward(target)
        else:
            self.velocity.update(0, 0)
