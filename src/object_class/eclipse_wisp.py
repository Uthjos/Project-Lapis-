"""Eclipse Wisp: a floating eye that keeps its distance and fires Crimson Bolts."""

from pathlib import Path
from typing import ClassVar

from src.animation.sprite_animation import Animation
from src.object_class.crimson_bolt import CrimsonBolt
from src.object_class.enemy import EnemyState
from src.object_class.projectile import clear_line
from src.object_class.sprite_enemy import SpriteEnemy


class EclipseWisp(SpriteEnemy):
    """Eclipse Wisp class. Variants: Eclipse, Bloodmoon, Bone, Obsidian, Witchfire.

    Ranged: when the wind-up ends it fires a CrimsonBolt projectile at the player instead
    of hitting them directly, so the player can sidestep it. It only starts an attack
    when no rock is in the way; otherwise it keeps closing in.
    """
    # ---- sprite sheets: 128x128 frames; per-frame ms read from the pack's .aseprite files
    FRAME_SIZE = 128
    ANCHOR = (64, 104)  # 8px below the body, so the wisp hovers above the ground
    SHEETS: ClassVar[dict[str, tuple[str, list[int], bool]]] = {
        "idle": ("eclipse-wisp-idle-sheet.png", [500, 130, 80, 80, 130, 120], True),
        "walk": ("eclipse-wisp-walk-sheet.png", [140] * 8, True),
        # Plain attack (no bolt drawn on it). Its first CHARGE_FRAMES frames are swapped
        # for the attack-vfx ones in _finish_animations, see below.
        "attack": (
            "eclipse-wisp-attack-sheet.png",
            [80, 80, 120, 60, 60, 70, 80, 100],
            False,
        ),
        "attack-vfx": (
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

    # Frames 0-2 of attack-vfx show the bolt charging at the eye (the telegraph). From
    # frame 3 on, the CrimsonBolt projectile draws the bolt, so those frames come from the
    # plain sheet to avoid drawing it twice.
    CHARGE_FRAMES = 3
    BOLT_SHEET = "crimson-bolt-sheet.png"  # in the monster's Sprite Sheets folder
    # Where the bolt appears: px in front of and above the ground anchor. This is the
    # centre of the burst in the art (frame 3 of the crimson-bolt sheet).
    BOLT_MUZZLE = (26, 30)

    HURTBOX_SIZE = (36, 70)  # includes the hover gap, so the health bar clears the tendrils
    STATS: ClassVar[dict] = {
        "base_health": 20,
        "speed": 1.2,
        "damage": 9,
        "aggro_range": 320,
        "attack_range": 200,  # stops this far away and shoots; bolts fly up to 340px
        "windup_ms": 280,  # = start of attack frame 3, when the bolt leaves
        "cooldown_ms": 1500,  # attack anim is 650ms; the rest is recovery
    }

    @classmethod
    def load_assets(cls, sprite_dir, reload=False):
        super().load_assets(sprite_dir, reload=reload)
        CrimsonBolt.load_assets(Path(sprite_dir) / cls.BOLT_SHEET)

    @classmethod
    def _finish_animations(cls, anims):
        plain, vfx = anims["attack"], anims["attack-vfx"]
        n = cls.CHARGE_FRAMES
        anims["attack"] = Animation(
            vfx.frames[:n] + plain.frames[n:], list(plain.durations), plain.loop
        )
        return anims

    def muzzle_position(self, facing_right=None):
        """World point where a bolt appears, on the given side (default: the facing side)."""
        if facing_right is None:
            facing_right = self.facing_right
        forward, up = self.BOLT_MUZZLE
        feet_x, feet_y = self.x + 16, self.y + 32
        return (feet_x + (forward if facing_right else -forward), feet_y - up)

    @staticmethod
    def _aim_point(player):
        """Where bolts aim (the middle of the body) and how high above the ground that is."""
        box = player.hurtbox
        return box.center, box.bottom - box.centery

    def _faces_toward(self, player):
        return player.hurtbox.centerx >= self.hurtbox.centerx

    def _can_attack(self, player):
        """Only wind up when a bolt from the eye could reach the player unblocked."""
        if self.collision_map is None:
            return True
        aim, aim_height = self._aim_point(player)
        return clear_line(
            self.collision_map,
            self.muzzle_position(self._faces_toward(player)),
            aim,
            start_height=CrimsonBolt.HEIGHT,
            end_height=aim_height,
        )

    def _perform_attack(self, player):
        """Turn to the player and fire a bolt at where they are now. Dodging is up to them."""
        if not player.is_alive():
            return
        # Facing is locked during the wind-up; if the player slipped behind, turn to shoot
        # so the bolt doesn't leave from the far side and fly back through the wisp.
        self.facing_right = self._faces_toward(player)
        aim, aim_height = self._aim_point(player)
        bolt = CrimsonBolt(
            self.muzzle_position(),
            aim,
            self.damage,
            grid=self.collision_map,
            owner=self,
            target_height=aim_height,
        )
        self.projectiles.append(bolt)
