"""SpriteEnemy: an Enemy drawn from sprite-sheet animations, with optional colour variants.

Every monster (Slime, Skeleton, Spider, ...) is a small subclass that only fills in
class constants: its sheets, frame size, ground anchor, hurtbox and combat stats.

Sprite folder layout (same as Crypt Slime):

    <Monster>/Sprite Sheets/<sheet files>               one look, loaded as "default"
    <Monster>/Sprite Sheets/<Variant>/<sheet files>     one folder per colour variant
"""

from pathlib import Path
from typing import Any, ClassVar

import pygame

from src.animation.sprite_animation import Animation, AnimationPlayer, load_strip
from src.object_class.enemy import Enemy, EnemyState

DEFAULT_VARIANT = "default"


class SpriteEnemy(Enemy):
    """Base class for animated monsters. Subclasses set the constants below."""

    # ---- art
    FRAME_SIZE: ClassVar[int | tuple[int, int]] = 80  # int for square frames, or (w, h)
    ANCHOR: ClassVar[tuple[int, int]] = (40, 70)  # ground point of a frame (between the feet)
    # name -> (file in the Sprite Sheets folder, per-frame ms from the .aseprite, loops?)
    SHEETS: ClassVar[dict[str, tuple[str, list[int], bool]]] = {}
    # Which sheet plays in each AI state. Leave COOLDOWN out so the attack animation
    # keeps playing through it before the monster settles back to idle.
    STATE_ANIMATIONS: ClassVar[dict[EnemyState, str]] = {}
    SPRITE_FACES_RIGHT: ClassVar[bool] = True  # flip this if the art looks mirrored in game
    FADE_MS: ClassVar[int] = 400  # corpse fade-out after the death animation
    HURT_TINT: ClassVar[tuple[int, int, int]] = (255, 110, 110)  # used when there is no hurt sheet
    FALLBACK_HURT_MS: ClassVar[int] = 250  # stagger time when there is no hurt sheet

    # ---- body and combat
    HURTBOX_SIZE: ClassVar[tuple[int, int]] = (32, 32)  # sits on the feet, centred
    STATS: ClassVar[dict[str, Any]] = {}  # keyword arguments for Enemy.__init__

    variants: ClassVar[dict[str, dict[str, Animation]]] = {}
    _loaded_from: ClassVar[Path | None] = None  # folder the variants were loaded from
    animations: ClassVar[dict[str, Animation]] = {}  # the first variant, for convenience

    # ---------- assets
    @classmethod
    def frame_size(cls):
        """(width, height) of one frame."""
        size = cls.FRAME_SIZE
        return (size, size) if isinstance(size, int) else tuple(size)

    @classmethod
    def _missing_sheets(cls, folder):
        """Sheet files from SHEETS that are not in folder."""
        return [f for f, _, _ in cls.SHEETS.values() if not (folder / f).is_file()]

    @classmethod
    def _has_sheets(cls, folder):
        return not cls._missing_sheets(folder)

    @classmethod
    def _check_complete(cls, folder):
        """Raise if folder holds some of this monster's sheets but not all of them.

        A half-copied colour would otherwise be skipped silently and never spawn.
        """
        missing = cls._missing_sheets(folder)
        if missing and len(missing) < len(cls.SHEETS):
            raise FileNotFoundError(
                f"{cls.__name__} sprite folder {folder} is missing {', '.join(missing)}"
            )

    @classmethod
    def _load_sheets(cls, folder):
        w, h = cls.frame_size()
        anims = {}
        for name, (filename, durations, loop) in cls.SHEETS.items():
            frames = load_strip(folder / filename, w, h)
            anims[name] = Animation(frames, durations, loop)
        return cls._finish_animations(anims)

    @classmethod
    def _finish_animations(cls, anims):
        """Hook to adjust one variant's loaded animations (e.g. splice two sheets together)."""
        return anims

    @classmethod
    def load_assets(cls, sprite_dir, reload=False):
        """Load every animation of every variant once. Call after pygame.display.set_mode().

        sprite_dir is the monster's "Sprite Sheets" folder. Sheets directly inside it are the
        "default" variant; each sub-folder holding a full set of sheets is a named variant.
        A sub-folder with only some of the sheets is an error. Loading the same folder again
        is skipped (each new game calls this) unless reload=True.
        """
        sprite_dir = Path(sprite_dir).resolve()
        if not reload and cls.variants and cls.__dict__.get("_loaded_from") == sprite_dir:
            return
        variants = {}
        cls._check_complete(sprite_dir)
        if cls._has_sheets(sprite_dir):
            variants[DEFAULT_VARIANT] = cls._load_sheets(sprite_dir)
        if sprite_dir.is_dir():
            for sub in sorted(p for p in sprite_dir.iterdir() if p.is_dir()):
                cls._check_complete(sub)
                if cls._has_sheets(sub):
                    variants[sub.name] = cls._load_sheets(sub)
        if not variants:
            raise FileNotFoundError(f"No complete {cls.__name__} sprite sheets in {sprite_dir}")
        cls.variants = variants
        cls.animations = next(iter(variants.values()))
        cls._loaded_from = sprite_dir

    @classmethod
    def variant_names(cls):
        """Loaded variant names, in a stable (sorted) order."""
        return sorted(cls.variants)

    # ---------- setup
    def __init__(self, row, col, variant=None):
        if not self.variants:
            raise RuntimeError(f"Call {type(self).__name__}.load_assets() before spawning one")
        if variant is None:
            variant = next(iter(self.variants))
        elif variant not in self.variants:
            raise ValueError(
                f"Unknown {type(self).__name__} variant {variant!r}; "
                f"choose from {', '.join(self.variant_names())}"
            )
        self.variant = variant
        self.anims = self.variants[variant]

        hurt_anim = self.STATE_ANIMATIONS.get(EnemyState.HURT)
        death_anim = self.STATE_ANIMATIONS.get(EnemyState.DEAD)
        stats = {
            "hurt_ms": self.anims[hurt_anim].total_ms if hurt_anim else self.FALLBACK_HURT_MS,
            "death_ms": (self.anims[death_anim].total_ms if death_anim else 0) + self.FADE_MS,
            **self.STATS,
        }
        super().__init__(row, col, **stats)
        self.hurtbox.size = self.HURTBOX_SIZE
        self._sync_hitboxes()
        self.anim = AnimationPlayer(self.anims[self.STATE_ANIMATIONS.get(EnemyState.IDLE, "idle")])
        self.facing_right = True
        self._last_now = None
        self._fade_start = None  # when the corpse started fading (death animation done)

    def _sync_hitboxes(self):
        super()._sync_hitboxes()
        self.hurtbox.midbottom = (self.x + 16, self.y + 32)  # sit on the feet, not float above

    # ---------- Enemy hooks
    def _set_state(self, state, now):
        super()._set_state(state, now)
        name = self.STATE_ANIMATIONS.get(state)
        if name:
            self.anim.play(self.anims[name], restart=True)

    def update(self, player, now):
        dt = 0 if self._last_now is None else min(now - self._last_now, 100)
        self._last_now = now

        # Face the player, except while committed to an attack.
        if self.is_alive() and self.state not in (EnemyState.WINDUP, EnemyState.COOLDOWN):
            self.facing_right = player.hurtbox.centerx >= self.hurtbox.centerx

        super().update(player, now)
        self.anim.update(dt)
        if self.state == EnemyState.DEAD and self._fade_start is None and self._death_anim_done():
            self._fade_start = now
        if self.state == EnemyState.COOLDOWN and self.anim.finished:
            self.anim.play(self.anims[self.STATE_ANIMATIONS.get(EnemyState.IDLE, "idle")])

    # ---------- death and fade-out
    def _death_anim_done(self):
        """True once the death animation has really finished playing (or there is none)."""
        return EnemyState.DEAD not in self.STATE_ANIMATIONS or self.anim.finished

    @property
    def removable(self):
        """Dead, death animation played to the end and the fade-out complete.

        Counted from when the animation actually finished, not from the moment of death, so a
        laggy frame (animation time is capped per frame) can't remove a corpse mid-fade.
        """
        return (
            self.state == EnemyState.DEAD
            and self._fade_start is not None
            and self._now - self._fade_start >= self.FADE_MS
        )

    # ---------- drawing
    def _death_fade_alpha(self):
        """0-255 opacity while the corpse fades, or None when not fading yet."""
        if self.state != EnemyState.DEAD or self._fade_start is None:
            return None
        faded = self._now - self._fade_start
        return max(0, min(255, int(255 * (1 - faded / self.FADE_MS))))

    def draw(self, surface, offset=(0, 0)):
        img = self.anim.image
        ax, ay = self.ANCHOR
        if self.facing_right != self.SPRITE_FACES_RIGHT:
            img = pygame.transform.flip(img, True, False)
            ax = img.get_width() - ax
        if self.state == EnemyState.HURT and EnemyState.HURT not in self.STATE_ANIMATIONS:
            img = img.copy()
            img.fill(self.HURT_TINT, special_flags=pygame.BLEND_RGB_MULT)
        alpha = self._death_fade_alpha()
        if alpha is not None:
            img = img.copy()
            img.set_alpha(alpha)

        # add offset created from camera
        ox, oy = offset

        # Entity x, y is the top-left of its 32x32 body, so the feet are at (x + 16, y + 32).
        surface.blit(img, (round(self.x + 16 - ax + ox), round(self.y + 32 - ay + oy)))
