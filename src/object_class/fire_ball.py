import math

from pygame import Vector2

from src.object_class.projectile import Projectile

# World px of one tile along a grid axis at TILE_SCALE 3 (step 48 x 24), used without a grid.
DEFAULT_TILE_PX = math.hypot(48, 24)


class FireBall(Projectile):
    """Player spell: flies at the clicked point and bursts into a fire zone where it stops."""

    SPEED = 200.0
    MAX_RANGE_TILES = 12       # never flies farther than this, even if you click farther away
    HITBOX_SIZE = (14, 14)
    COLOR = (255, 110, 20)
    RADIUS = 6
    HIT_DAMAGE = 10            # extra damage to whoever it hits directly

    def __init__(self, pos, target_pos, grid=None, owner=None):
        super().__init__(pos, target_pos, self.HIT_DAMAGE, grid=grid, owner=owner)
        tile_px = math.hypot(grid.step_x, grid.step_y) if grid is not None else DEFAULT_TILE_PX
        # Burst at the clicked point, unless that's past the max range.
        # (Set on the instance, so it overrides Projectile.MAX_RANGE for this fireball only.)
        self.MAX_RANGE = min(
            self.MAX_RANGE_TILES * tile_px, Vector2(target_pos).distance_to(pos)
        )
        self.burst_point = None  # ground point (world px) where it stopped; the scene reads it

    def _stop(self):
        self.burst_point = self.ground_point
        super()._stop()
