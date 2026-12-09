import math

import pygame

from src.iso_math.tile_set import Tile


class IsoGrid:
    """Grid class for all game scenes
    creates a grid of tiles and provides methods to render them.
    Contains attributes about the tiles in the grid, such as height and width, walkability
    """
    def __init__(self, tile_map, tileset, width, height, top_height=None):
        self.tile_map = tile_map
        self.tileset = tileset
        self.width, self.height = width, height

        self.tile_w, self.tile_h = tileset.tile_size
        self.top_h = top_height or self.tile_w // 2
        self.step_x = self.tile_w // 2
        self.step_y = self.top_h // 2
        self.rows = len(tile_map)
        self.cols = max(len(r) for r in tile_map)

        # World size of the whole map in pixels
        self.map_w = (self.rows + self.cols - 2) * self.step_x + self.tile_w
        self.map_h = (self.rows + self.cols - 2) * self.step_y + self.tile_h

        # Tile (0,0) sits so the map's left corner is at world x = 0, top at y = 0
        self.origin_x = (self.rows - 1) * self.step_x
        self.origin_y = 0

    # ---------- geometry (unchanged) ----------
    def tile_topleft(self, row, col):
        """returns the top left corner of the tile"""
        return (
            self.origin_x + (col - row) * self.step_x,
            self.origin_y + (col + row) * self.step_y,
        )

    def tile_center(self, row, col):
        """returns the center position of the tile"""
        x, y = self.tile_topleft(row, col)
        return x + self.tile_w / 2, y + self.top_h / 2

    def tile_diamond(self, row, col):
        """returns the diamond position of the tile"""
        cx, cy = self.tile_center(row, col)
        return [
            (cx, cy - self.step_y),
            (cx + self.step_x, cy),
            (cx, cy + self.step_y),
            (cx - self.step_x, cy),
        ]

    # ---------- lookup ----------
    def tile_at(self, px, py):
        """returns the tile at a particular position"""
        return self.tile_at_grid(*self.world_to_grid(px, py))

    def is_walkable(self, px, py):
        return self.tileset.is_walkable(self.tile_at(px, py))

    def blocks_projectiles(self, px, py):
        """True over the map edge (void) or a sight-blocking tile, e.g. a large rock."""
        tile = self.tile_at(px, py)
        return tile == Tile.VOID or self.tileset.is_sight_blocking(tile)

    # ---------- drawing (moved here from main.py) ----------
    def render(self, background_color=(0, 0, 0)):
        """Pre-render the whole map to one surface so each frame is a single blit."""
        surface = pygame.Surface((self.map_w, self.map_h)) # will now render the whole map no matter how bit it is
        surface.fill(background_color)
        for row in range(self.rows):
            for col in range(len(self.tile_map[row])):
                tex = self.tileset.texture(self.tile_map[row][col])
                if tex is None:
                    continue
                x, y = self.tile_topleft(row, col)
                # Bottom-align so taller sprites (walls) rise upward from the same base
                y += self.tile_h - tex.get_height()
                surface.blit(tex, (x, y))
        return surface

    # ---------- coordinate conversion from screen to IsoGrid ----------
    def grid_to_world(self, row, col):
        """
        Convert an isometric grid coordinate (row, col) into pixel position in game world
        Also handles Fractional grid coordinates
        """

        # Convert the grid coordinates into world pixel coordinates.
        #
        # Horizontal movement:
        # Moving right (column) increases X.
        # Moving down (row) decreases X.
        #
        # Vertical movement:
        # Moving either right or down increases Y.
        cx, cy = self.tile_center(0,0)
        return (
            cx + (col - row) * self.step_x,
            cy + (col + row) * self.step_y
        )

    def world_to_grid(self, px, py):
        """
        Convert world pixel coordinates into fractional isometric grid coordinates (row, col)
        """

        # Get the pixel center of the first tile.
        cx, cy = self.tile_center(0,0)

        # Calculate the horizontal and vertical displacement
        # relative to the first tile's center
        x = (px - cx) / self.step_x
        y = (py - cy) / self.step_y

        # Reverse the isometric coordinate transformation.
        # Returns fractional row and column coordinates.
        return (
            (y - x) / 2,
            (x + y) / 2
        )

    def screen_to_grid_delta(self, dx, dy):
        """
        Convert a pixel movement into an isometric grid movement.

        This allows keyboard or mouse movement in screen pixels to
        be translated into row and column movement.
        """
        return (
            (dy / self.step_y - dx / self.step_x) / 2,
            (dx / self.step_x + dy / self.step_y) / 2,
        )

    def tile_at_grid(self, row, col):
        """
        Retrieve the tile at a give ngrid coordinate.

        Rounds fractional coordinates to nearest tile.
        Returns Tile.VOID if the request position is outside the map.
        """
        # Round the row and column to the nearest whole numbers
        r, c = math.floor(row + 0.5), math.floor(col + 0.5)

        # make sure the requested coordinates are within the map.
        if 0 <= r < self.rows and 0 <= c < len(self.tile_map[r]):
            return self.tile_map[r][c]
        return Tile.VOID

    def is_walkable_grid(self, row, col):
        """
        Determine whether a grid coordinate contains a walkable tile
        """
        return self.tileset.is_walkable(
            self.tile_at_grid(row, col)
        )
