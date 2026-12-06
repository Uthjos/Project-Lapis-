from pygame import Rect
from pygame import Vector2

FOOT_RADIUS = 0.3   # half-sized of the feet footprint, in tiles

class Entity:
    """Entity class."""
    def __init__(self, row=0.0, col=0.0, health=100):
        self.row = row  # position on the grid
        self.col = col  # position on the grid
        self.velocity = Vector2(0, 0) # x= rows/second, y = cols/second
        self.x = 0      # screen position
        self.y = 0      # screen position
        self.health = health
        self.max_health = health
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
        Check whether the character  can move to a particular grid position.

        Returns True if the character's feet hitbox is entirely on walkable ground.
        """
        if self.collision_map is None:
            return True

        # Calculate the character's potential new grid position.
        # drow = change in row.
        # dcol = change in column.
        # FOOT_RADIUS = distance from the character's center
        # used to check the surrounding ground.
        r, c, k = self.row + drow, self.col + dcol, FOOT_RADIUS

        # Check all four corners of the character's feet area.
        #
        # The loops test:
        # (-k, -k), (-k, k), (k, -k), (k, k)
        #
        # Every checked position must contain a walkable tile.
        # all() returns True only if every position passes the check.
        return all(
            self.collision_map.is_walkable_grid(r + i, c + j)
            for i in (-k, k)
            for j in (-k, k)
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
        """
        Move by velocity * dt (dt in seconds).
        A blocked axis loses its velocity.
        """
        if not (self.velocity.x or self.velocity.y):
            return
        moved_row, moved_col = self.move_grid(self.velocity.x * dt, self.velocity.y * dt)
        if not moved_row:
            self.velocity.x = 0
        if not moved_col:
            self.velocity.y = 0

    def take_damage(self, damage):
        """apply damage to character"""
        self.health = max(self.health - damage, 0)

    def is_alive(self):
        """return True if entity health is greater than 0"""
        return self.health > 0
