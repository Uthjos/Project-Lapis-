from pygame import Rect, Vector2

from src.object_class.stats import EntityStat

FOOT_RADIUS = 0.3   # half-sized of the feet footprint, in tiles

def approach(velocity, target, rate, dt):
    """Move velocity toward target by at most rate * dt."""
    diff = target - velocity
    step = rate * dt
    if diff.length() <= step:
        return Vector2(target)
    return velocity + diff.normalize() * step

class Entity:
    """Entity class."""
    def __init__(self, row=0.0, col=0.0, stat=None):
        self.row = row  # position on the grid
        self.col = col  # position on the grid
        self.velocity = Vector2(0, 0) # iso grid position per second
        self.x = 0
        self.y = 0

        self.stat = stat if stat is not None else EntityStat()
        self.health = self.max_health  # start at full health
        self.mana = self.max_mana

        self.hurtbox = Rect(0, 0, 32, 32)  # body: where this entity can be hit
        self.movement_hitbox = Rect(0, 0, 32, 16)  # feet: used for terrain collision
        self.collision_map = None
        self._sync_hitboxes()

    def set_collision_map(self, grid):
        """Assign an isometric grid as the character's collision map."""
        self.collision_map = grid
        self._sync_hitboxes()

    def _sync_hitboxes(self):
        """
        Synchronize the Character's pixel position and collision
        rectangles with its current grid position.
        """
        # Only convert grid coordinates if a collision map exists.
        if self.collision_map is not None:

            # Convert the character's logical grid position
            # (row, col) into world pixel coordinates.
            fx, fy = self.collision_map.grid_to_world(self.row, self.col)

            # Adjust the character's pixel position so its sprite
            # is positioned correctly relative to the tile center.
            #
            # Subtracting 16 moves the sprite left.
            # Subtracting 24 moves the sprite upward.
            self.x, self.y = fx - 16, fy - 24

        # position the character's hurt box at its current pixel position.
        self.hurtbox.topleft = (self.x, self.y)

        # Now only used for draw order/debug
        self.movement_hitbox.midbottom = (self.x + 16, self.y + 32)

    def _can_stand(self, drow, dcol):
        """
        Check whether the character can stand at its position shifted by (drow, dcol).

        Returns True if all four corners of the feet footprint are on walkable tiles.
        """
        if self.collision_map is None:
            return True

        r, c = self.row + drow, self.col + dcol
        return all(
            self.collision_map.is_walkable_grid(r + i, c + j)
            for i in (-FOOT_RADIUS, FOOT_RADIUS)
            for j in (-FOOT_RADIUS, FOOT_RADIUS)
        )

    def move_grid(self, drow, dcol):
        """
        Move the character along the isometric grid.

        Movement is checked one grid axis at a time so the
        character can slide along tile edges.
        """
        moved_row = moved_col = False
        if drow and self._can_stand(drow, 0):
            self.row += drow
            moved_row = True
        if dcol and self._can_stand(0, dcol):
            self.col += dcol
            moved_col = True
        self._sync_hitboxes()
        return moved_row, moved_col

    def apply_velocity(self, dt):
        """Apply velocity over time and stop movement on blocked axes."""

        if dt <= 0:
            return

        row_delta = self.velocity.x * dt
        col_delta = self.velocity.y * dt

        moved_row, moved_col = self.move_grid(row_delta, col_delta)

        if not moved_row:
            self.velocity.x = 0

        if not moved_col:
            self.velocity.y = 0

    @property
    def max_health(self):
        """Max HP comes from the stats, so spending points or leveling up raises it."""
        return round(self.stat.affect_health)

    def max_mana(self):
        return round(self.stat.affect_mana)

    def take_damage(self, damage):
        """apply damage to character"""
        self.health = max(self.health - damage, 0)

    def is_alive(self):
        """return True if entity health is greater than 0"""
        return self.health > 0
