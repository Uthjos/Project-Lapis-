import math
from dataclasses import dataclass

from src.animation.animation_stack import SpriteDirection

# Currently we only have 4 directions, so I only add the 4 at 90 degrees
MOUSE_DIRECTIONS = {
    SpriteDirection.E: (315, 45),
    SpriteDirection.N: (45, 135),
    SpriteDirection.W: (135, 225),
    SpriteDirection.S: (225, 315),
}

FACING = {
    SpriteDirection.N:  (0, -1),
    SpriteDirection.E: (1, 0),
    SpriteDirection.S: (0, 1),
    SpriteDirection.W: (-1, 0),
}

DEAD_ZONE = 0.2  # tiles: closer than this to the player, keep the current facing

def aim_angle(drow, dcol):
    """
    Ground-plane in degrees [0, 360) of a grid offset (drow, dcol).

    Screen right is (drow, dcol) = (-1, +1) and screen down is (+1, +1),
    so (dcol - drow) is the rightward part and (dcol + drow) the downward part.
    """

    right = dcol - drow
    down = dcol + drow
    return math.degrees(math.atan2(-down, right)) % 360

def direction_from_angle(angle):
    """The SpriteDirection whose sector contains angle (degrees, 0-360)."""
    angle %= 360
    for direction, (start, end) in MOUSE_DIRECTIONS.items():
        if start < end:
            if start <= angle < end:
                return direction
        elif angle >= start or angle < end: # sector wraps through 0
            return direction
    raise AssertionError("unreachable: the sectors cover the full circle")

def aoe_tiles(center, radius, spread, line=False, grid=None):
    """Integer (row, col) tiles hit by an AOE around `center`. Returns a set."""
    if line:
        raise NotImplementedError("line AOE needs the aim direction")
    crow, ccol = center
    tiles = {(crow, ccol)}
    for k in range(1, radius + 1):                 # col-axis arm
        tiles.add((crow, ccol + k)); tiles.add((crow, ccol - k))
    for i in range(1, radius + 1):                 # rows on both sides
        half = radius if spread > radius else max(spread - (i - 1), 0)
        for dr in (i, -i):
            for dc in range(-half, half + 1):
                tiles.add((crow + dr, ccol + dc))
    if grid is not None:
        tiles = {(r, c) for r, c in tiles
                 if 0 <= r < grid.rows and 0 <= c < len(grid.tile_map[r])}
    return tiles


@dataclass
class MouseTarget:
    """Where the mouse is, in world pixels and in grid coordinates."""

    x: float
    y: float
    row: float
    col: float

    @classmethod
    def from_screen(cls, screen_pos, camera, grid):
        """Build a target from a screen position, accounting for camera scroll and zoom."""
        x, y = camera.to_world(*screen_pos)
        row, col = grid.world_to_grid(x, y)
        return cls(x=x, y=y, row=row, col=col)

    def aim(self, row, col):
        """
        (SpriteDirection, facing vector) from grid position (row, col) to the mouse.

        returns None when the mouse is inside the dead zone around that position.
        """

        drow, dcol = self.row - row, self.col - col
        if math.hypot(drow, dcol) < DEAD_ZONE:
            return None
        angle = aim_angle(drow, dcol)

        direction = direction_from_angle(angle)
        return direction, FACING[direction]

    def create_aoe(self, line, tile_from_center, spread, *effects, grid=None):
        """Set of integer (row, col) tiles around the mouse tile. *effects is still unused."""
        center = (math.floor(self.row + 0.5), math.floor(self.col + 0.5))
        return aoe_tiles(center, tile_from_center, spread, line, grid)
