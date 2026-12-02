class FlatGrid:
    """Test grid: 1 grid unit = 1 pixel, so x == col and y == row."""

    def __init__(self, walkable=lambda row, col: True):
        self.walkable = walkable

    def tile_center(self, row, col):
        return (col, row)

    def grid_to_world(self, row, col):
        return (col + 16, row + 24)   # cancels the -16/-24 in Entity._sync_hitboxes

    def world_to_grid(self, px, py):
        return (py - 24, px - 16)

    def screen_to_grid_delta(self, dx, dy):
        return (dy, dx)

    def is_walkable_grid(self, row, col):
        return self.walkable(row, col)

    def is_walkable(self, px, py):
        return self.walkable(*self.world_to_grid(px, py))


def place(entity, x, y, grid=None):
    """Put an entity at pixel-style (x, y) using a flat grid."""
    entity.row, entity.col = y, x
    entity.set_collision_map(grid or FlatGrid())
    return entity
