"""Crimson Bolt: the Eclipse Wisp's ranged attack.

The pack's crimson-bolt sheet is a muzzle effect drawn in the wisp's own 128x128 frame,
not a looping in-flight sprite, so the bolt uses pieces of it:

    frames 1-2  charge spark at the eye   -> part of the wisp's attack animation
    frame 3     burst at the eye          -> LAUNCH (muzzle flash)
    frame 4     streak with a trail       -> FLYING, rotated to the travel direction
    frames 5-6  spark breaking up         -> IMPACT, on a hit or at max range

Each piece is cropped to its pixels and drawn centred on the bolt's position.
"""

from pathlib import Path
from typing import ClassVar

import pygame

from src.object_class.projectile import Projectile, ProjectileState

# Per-frame ms of crimson-bolt.aseprite (8 frames, 128x128).
FRAME_MS = (80, 80, 120, 60, 60, 70, 80, 100)
FRAME_SIZE = 128


class CrimsonBolt(Projectile):
    """A fast red bolt that flies straight at where the player was when it was fired."""

    SPEED = 260.0
    MAX_RANGE = 340.0
    HITBOX_SIZE = (12, 12)
    HEIGHT = 30.0  # fired from the wisp's eye, about 30px above the ground
    LAUNCH_FRAME = 3
    FLIGHT_FRAME = 4
    IMPACT_FRAMES = (5, 6)
    LAUNCH_MS = FRAME_MS[LAUNCH_FRAME]
    IMPACT_MS = sum(FRAME_MS[i] for i in IMPACT_FRAMES)
    ART_ANGLE = 180  # the art points left

    frames: ClassVar[list[pygame.Surface]] = []  # cropped frames of the sheet, unrotated
    _loaded_from: ClassVar[Path | None] = None

    @classmethod
    def load_assets(cls, sheet_path):
        """Load and crop the sheet once. Call after pygame.display.set_mode()."""
        sheet_path = Path(sheet_path).resolve()
        if cls.frames and cls._loaded_from == sheet_path:
            return
        sheet = pygame.image.load(str(sheet_path)).convert_alpha()
        frames = []
        for i in range(sheet.get_width() // FRAME_SIZE):
            frame = sheet.subsurface((i * FRAME_SIZE, 0, FRAME_SIZE, FRAME_SIZE))
            frames.append(frame.subsurface(frame.get_bounding_rect()).copy())
        if len(frames) != len(FRAME_MS):
            raise ValueError(f"{sheet_path} has {len(frames)} frames, expected {len(FRAME_MS)}")
        cls.frames = frames
        cls._loaded_from = sheet_path

    def __init__(self, pos, target_pos, damage, grid=None, owner=None, target_height=None):
        if not self.frames:
            raise RuntimeError("Call CrimsonBolt.load_assets() before firing one")
        super().__init__(
            pos, target_pos, damage, grid=grid, owner=owner, target_height=target_height
        )
        # The direction never changes, so rotate the few frames it uses once, up front.
        turn = self.angle - self.ART_ANGLE
        used = (self.LAUNCH_FRAME, self.FLIGHT_FRAME, *self.IMPACT_FRAMES)
        self._images = {i: pygame.transform.rotate(self.frames[i], turn) for i in used}

    def _frame_index(self):
        if self.state == ProjectileState.LAUNCH:
            return self.LAUNCH_FRAME
        if self.state == ProjectileState.FLYING:
            return self.FLIGHT_FRAME
        elapsed = self.state_ms
        for i in self.IMPACT_FRAMES:
            if elapsed < FRAME_MS[i]:
                return i
            elapsed -= FRAME_MS[i]
        return self.IMPACT_FRAMES[-1]

    def draw(self, surface, offset=(0, 0)):
        if self.state == ProjectileState.DONE:
            return
        img = self._images[self._frame_index()]
        ox, oy = offset
        surface.blit(img, img.get_rect(center=(round(self.pos.x + ox), round(self.pos.y + oy))))
