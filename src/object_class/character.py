import math
from typing import ClassVar

import pygame

from src.animation.animation_stack import Action, SpriteDirection
from src.animation.sprite_animation import Animation, AnimationPlayer, load_strip
from src.object_class.entity import Entity
from src.object_class.inventory import Inventory
from src.object_class.stats import EntityStat
from src.object_class.weapon import Weapon


class Character(Entity):
    """Character class"""

    # ---- Adventurer sheets: frames of FRAME_SIZE, one sheet per direction.
    FRAME_SIZE = (120, 100)
    ANCHOR = (58, 72)  # ground point of an unscaled frame: between the adventurer's feet
    SCALE = 1  # draw size multiplier; whole numbers keep the pixel art sharp
    # name -> (folder, ms per frame, loops?). Files are <folder>/<name>_<direction>.png
    SHEETS: ClassVar[dict[str, tuple[str, int, bool]]] = {
        "idle": ("IDLE", 120, True),
        "run": ("RUN", 80, True),
        "attack1": ("ATTACK 1", 60, False),
        "attack2": ("ATTACK 2", 60, False),
    }
    ATTACKS = ("attack1", "attack2")  # swings alternate between these
    # facing (dx, dy) -> sheet direction suffix
    DIRECTIONS: ClassVar[dict[tuple[int, int], str]] = {
        (0, -1): "up",
        (0, 1): "down",
        (-1, 0): "left",
        (1, 0): "right",
    }

    BASE_STATS: ClassVar[dict[str, float | int]] = {
        "base_level": 1,
        "base_health": 100,
        "base_mana": 100,
        "base_equip_load": 20.0,
        "base_speed": 3
    }

    SPRINT_MULTIPLIER: ClassVar[float] = 1.30  # holding Shift: +30% speed
    DASH_DISTANCE: ClassVar[float] = 1.0 # tiles
    DASH_MS: ClassVar[int] = 150              # how long the dash lasts
    DASH_COOLDOWN_MS: ClassVar[int] = 800     # time between dashes

    animations: ClassVar[dict[tuple[str, str], Animation]] = {}

    @classmethod
    def load_assets(cls, sprite_dir):
        """Load every animation once. Call after pygame.display.set_mode()."""
        cls.animations = {}
        for name, (folder, frame_ms, loop) in cls.SHEETS.items():
            for direction in cls.DIRECTIONS.values():
                path = sprite_dir / folder / f"{name}_{direction}.png"
                frames = load_strip(path, *cls.FRAME_SIZE, scale=cls.SCALE)
                cls.animations[name, direction] = Animation(
                    frames, [frame_ms] * len(frames), loop
                )

    def __init__(self, row=0.0, col=0.0):
        super().__init__(
            row,
            col,
            EntityStat(
                level=self.BASE_STATS["base_level"],
                base_health=self.BASE_STATS["base_health"],
                base_mana=self.BASE_STATS["base_mana"],
                base_speed=self.BASE_STATS["base_speed"],
                base_equip_load=self.BASE_STATS["base_equip_load"],
                stats=None,
                available_point=0
            )
        )

        self.direction = SpriteDirection.S
        self.action = Action.IDLE
        self.inventory = Inventory()
        self.equipped_item = None
        self.facing = (1, 0)
        self.last_attack_time = -math.inf
        self.anim = None  # stays None until load_assets() has run (headless tests)
        self._attack_count = 0
        self.dash_start = -math.inf
        self.dash_dir = (0.0, 0.0)   # grid (drow, dcol) per tile, set when a dash starts
        self._play("idle")

    def move(self, drow, dcol):
        """Move by (drow, dcol) grid tiles, one axis at a time so the character slides along walls."""
        moved_row, moved_col = self.move_grid(drow, dcol)
        return moved_row or moved_col

    def start_dash(self, now):
        """Begin a dash along the current facing. Returns False if on cooldown or mid-swing."""
        if self.attacking or now - self.dash_start < self.DASH_MS + self.DASH_COOLDOWN_MS:
            return False
        fx, fy = self.facing
        drow, dcol = fy - fx, fy + fx           # screen facing -> grid direction
        length = math.hypot(drow, dcol)
        self.dash_dir = (drow / length, dcol / length)
        self.dash_start = now
        return True

    def dashing(self, now):
        return now - self.dash_start < self.DASH_MS

    def update_state(self, action, direction):
        self.direction = direction
        self.action = action

    def equip_item(self, item):
        if not isinstance(item, Weapon):
            return False
        if not self.inventory.has_item(item):
            return False
        self.equipped_item = item
        return True
    def unequip_item(self):
        # Remove the equipped weapon without removing it from inventory
        if self.equipped_item is None:
            return False

        self.equipped_item = None
        return True

    def use_potion(self, item):
        # Check that the potion is in the inventory
        if not self.inventory.has_item(item):
            return False

        if item.item_type != "consumable":
            return False

        healing = getattr(item, "health", 0)

        # Only support healing potions for now
        if healing <= 0:
            return False

        # Do not waste a potion at full health
        if self.health >= self.max_health:
            return False

        # Restore health without going over max health
        self.health = min(self.health + healing, self.max_health)

        self.inventory.remove_item(item)
        return True
    def attack(self, targets, now, facing):
        weapon = self.equipped_item
        if not isinstance(weapon, Weapon) or not weapon.use(now):
            return []

        self.facing = facing

        self.last_attack_time = now
        self.action = Action.ATTACK
        self._play(self.ATTACKS[self._attack_count % len(self.ATTACKS)], restart=True)
        self._attack_count += 1

        hitbox = weapon.attack_rect(self.hurtbox.center, self.facing)
        hits = []
        for target in targets:
            if (
                target is not self
                and target.is_alive()
                and hitbox.colliderect(target.hurtbox)
            ):
                damage = weapon.damage * self.stat.affect_atk
                target.take_damage(damage)

                hits.append(target)
        return hits

    # ---------- animation
    @property
    def attacking(self):
        """True while a swing animation is still playing."""
        swinging = self.anim is not None and not self.anim.finished
        return self.action == Action.ATTACK and swinging

    def update(self, moving, dt):
        """Pick idle/run unless mid-swing, then advance the animation by dt ms."""
        if not self.attacking:
            new_action = Action.RUN if moving else Action.IDLE
            self.action = new_action

            direction = self.DIRECTIONS.get(tuple(self.facing))
            animation_key = (new_action.value, direction)

            if animation_key != getattr(self, "_current_animation", None):
                self._play(new_action.value)

        if self.anim:
            self.anim.update(dt)

    def _play(self, name, restart=False):
        """Play a sheet in the current facing. No-op if assets aren't loaded."""
        direction = self.DIRECTIONS.get(tuple(self.facing))

        if direction is None:
            return

        animation = self.animations.get((name, direction))

        if animation is None:
            return

        if self.anim is None:
            self.anim = AnimationPlayer(animation)
        else:
            self.anim.play(animation, restart)

        self._current_animation = (name, direction)

    # ---------- drawing
    def draw(self, surface, offset=(0, 0)):
        """Draw at the feet position. offset is the camera shift (-camera x, -camera y)."""
        ox, oy = offset
        if self.anim is None:  # no art loaded: show the body box instead
            pygame.draw.rect(surface, (50, 120, 220), self.hurtbox.move(ox, oy), width=2)
            return
        ax, ay = self.ANCHOR[0] * self.SCALE, self.ANCHOR[1] * self.SCALE
        # Entity x, y is the top-left of its 32x32 body, so the feet are at (x + 16, y + 32).
        feet_x, feet_y = self.x + 16, self.y + 32
        surface.blit(self.anim.image, (round(feet_x - ax + ox), round(feet_y - ay + oy)))
