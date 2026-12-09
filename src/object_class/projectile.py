"""Projectile: something fired across the world that hits the first target it touches.

A projectile moves in a straight line in world pixels (the same space as hurtboxes) and
goes through three phases:

    LAUNCH  - sits at the muzzle for LAUNCH_MS (a muzzle flash); cannot hit yet
    FLYING  - moves at SPEED; hits a target, or stops at MAX_RANGE / a blocking tile
    IMPACT  - stays where it stopped for IMPACT_MS (a hit spark), then it is finished

The scene owns projectiles: it updates them with the targets they may hit, draws them,
and drops them once `finished` is True. Time comes from the scene clock (`now`, in ms),
like enemies, so projectiles freeze while a menu is open.
"""

import math
from enum import Enum, auto
from typing import ClassVar

import pygame
from pygame import Rect, Vector2


def clear_line(grid, start, end, start_height=0.0, end_height=0.0, step=4.0):
    """True if a projectile from start to end (world px, as drawn) meets no blocking tile.

    Heights are how far above the ground the line is at each end, used to find the tile
    underneath each point. Works with any grid that has blocks_projectiles(px, py).
    """
    start, end = Vector2(start), Vector2(end)
    length = start.distance_to(end)
    steps = max(1, math.ceil(length / step))
    for i in range(steps + 1):
        t = i / steps
        point = start.lerp(end, t)
        height = start_height + (end_height - start_height) * t
        if grid.blocks_projectiles(point.x, point.y + height):
            return False
    return True


class ProjectileState(Enum):
    """Projectile phases."""
    LAUNCH = auto()
    FLYING = auto()
    IMPACT = auto()
    DONE = auto()


class Projectile:
    """Base projectile. Draws as a plain circle; subclasses add art."""

    SPEED: ClassVar[float] = 240.0  # world pixels per second
    MAX_RANGE: ClassVar[float] = 320.0  # pixels travelled before it fizzles out
    HITBOX_SIZE: ClassVar[tuple[int, int]] = (10, 10)
    LAUNCH_MS: ClassVar[int] = 0
    IMPACT_MS: ClassVar[int] = 0
    # How far above the ground it is drawn when fired. pos is where it appears on screen,
    # so the ground point below it (for tiles and draw order) is pos + HEIGHT straight down.
    HEIGHT: ClassVar[float] = 0.0
    COLOR: ClassVar[tuple[int, int, int]] = (255, 255, 255)
    RADIUS: ClassVar[int] = 4
    MAX_DT_MS: ClassVar[int] = 50  # cap per update, like enemies, so a stall can't teleport it

    def __init__(self, pos, target_pos, damage, grid=None, owner=None, target_height=None):
        """pos: where it appears (world px). target_pos: the point it is aimed at.

        target_height: how far above the ground target_pos is (e.g. the middle of a body).
        The flight line drops (or rises) from HEIGHT to it, and keeps that slope after,
        so the ground point under the projectile stays right all the way. Default: level.
        """
        self.pos = Vector2(pos)
        aim = Vector2(target_pos) - self.pos
        self.direction = aim.normalize() if aim.length_squared() else Vector2(1, 0)
        end_height = self.HEIGHT if target_height is None else target_height
        aim_length = aim.length()
        self._height_slope = (end_height - self.HEIGHT) / aim_length if aim_length else 0.0
        self.damage = damage
        self.grid = grid
        self.owner = owner
        self.travelled = 0.0
        self.hit_target = None  # who it hit, if anyone
        self.state = ProjectileState.LAUNCH if self.LAUNCH_MS > 0 else ProjectileState.FLYING
        self.state_ms = 0  # time spent in the current state
        self._last_now = None
        self.hitbox = Rect((0, 0), self.HITBOX_SIZE)
        self._sync_hitbox()

    # ---------- state
    @property
    def finished(self):
        """True once it has hit or fizzled and its impact effect is over."""
        return self.state == ProjectileState.DONE

    @property
    def angle(self):
        """Travel direction in degrees, counter-clockwise from screen-right (pygame rotate)."""
        return math.degrees(math.atan2(-self.direction.y, self.direction.x))

    def _set_state(self, state):
        self.state = state
        self.state_ms = 0

    @property
    def height(self):
        """Current height above the ground (never below it)."""
        return max(0.0, self.HEIGHT + self._height_slope * self.travelled)

    @property
    def ground_point(self):
        """The point on the ground straight below the projectile (world px)."""
        return (self.pos.x, self.pos.y + self.height)

    def _sync_hitbox(self):
        self.hitbox.center = (round(self.pos.x), round(self.pos.y))

    # ---------- update
    def update(self, now, targets=()):
        """Advance to scene time `now`, hitting at most one of `targets`."""
        dt = 0 if self._last_now is None else min(max(now - self._last_now, 0), self.MAX_DT_MS)
        self._last_now = now
        self.state_ms += dt

        if self.state == ProjectileState.LAUNCH:
            if self.state_ms >= self.LAUNCH_MS:
                self._set_state(ProjectileState.FLYING)
        elif self.state == ProjectileState.FLYING:
            self._fly(dt, targets)
        elif self.state == ProjectileState.IMPACT and self.state_ms >= self.IMPACT_MS:
            self._set_state(ProjectileState.DONE)

    def _fly(self, dt_ms, targets):
        distance = min(self.SPEED * dt_ms / 1000, self.MAX_RANGE - self.travelled)
        # Move in short steps so a fast projectile can't skip over a small target or tile.
        max_step = max(1, min(self.HITBOX_SIZE) / 2)
        steps = max(1, math.ceil(distance / max_step))
        step = distance / steps
        for _ in range(steps):
            self.pos += self.direction * step
            self.travelled += step
            self._sync_hitbox()
            target = self._target_hit(targets)
            if target is not None:
                self._on_hit(target)
                return
            if self._blocked():
                self._stop()
                return
        if self.travelled >= self.MAX_RANGE - 1e-6:
            self._stop()

    def _target_hit(self, targets):
        for target in targets:
            if target is self.owner or not target.is_alive():
                continue
            if self.hitbox.colliderect(target.hurtbox):
                return target
        return None

    def _blocked(self):
        """True when the ground below it is off the map or blocks projectiles (a rock)."""
        return self.grid is not None and self.grid.blocks_projectiles(*self.ground_point)

    def _on_hit(self, target):
        target.take_damage(self.damage)
        self.hit_target = target
        self._stop()

    def _stop(self):
        self._set_state(ProjectileState.IMPACT if self.IMPACT_MS > 0 else ProjectileState.DONE)

    # ---------- drawing
    def draw(self, surface, offset=(0, 0)):
        if self.state == ProjectileState.DONE:
            return
        ox, oy = offset
        center = (round(self.pos.x + ox), round(self.pos.y + oy))
        pygame.draw.circle(surface, self.COLOR, center, self.RADIUS)
