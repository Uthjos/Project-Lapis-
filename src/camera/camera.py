import math
import pygame

class Camera:
    def __init__(self, screen_w, screen_h, world_w, world_h):
        # size of the screen window in terms of pixels
        self.screen_w, self.screen_h = screen_w, screen_h

        # size of the world in terms of pixels
        # world can now be larger than the whole screen
        self.world_w, self.world_h = world_w, world_h

        # a scaler for pygame.transform.scale
        # use this to apply to everything
        self.zoom = 1.0
        self.min_zoom, self.max_zoom = 0.5, 3.0

        # Camera's current position in the world, use def follow to change to
        # follow a Sprite rect
        self.x = self.y = 0.0

    @property
    def view_w(self):
        """Calculate how much of the map is visible horizontally."""
        return self.screen_w / self.zoom

    @property
    def view_h(self):
        """Calculate how much of the map is visible vertically."""
        return self.screen_h / self.zoom

    def change_zoom(self, factor):
        """Change the zoom level to factor."""
        self.zoom = max(self.min_zoom, min(self.max_zoom, self.zoom * factor))

    def follow(self, target_rect):
        """
        Center on target. Clamp to the map, or center the map if it is smaller than the view.
        target_rect.centerx and century give target's center position
        Subtract half the camera's visible width and height to center it.

        _clamp() prevents  the camera from showing areas outside the map.
        If the world is smaller than camera view, it centers on the map
        """
        self.x = self._clamp(target_rect.centerx - self.view_w / 2, self.world_w, self.view_w)
        self.y = self._clamp(target_rect.centery - self.view_h / 2, self.world_h, self.view_h)

    @staticmethod
    def _clamp(pos, world, view):
        """
        IF the world is smaller than the camera's visible area,
        center the world inside the camera view.
        The result is negative, allowing empty margins around the map.
        """
        if world <= view:
            return (world - view) / 2   # negative: shows margins around the map

        # Otherwise, restrict the camera position so it cannot move

        return max(0, min(pos, world - view))

    @property
    def ix(self):
        """
        Convert the camera's horizontal position to an integer
        since we are using pixels to calculate position on screen
        """
        return int(self.x)

    @property
    def iy(self):
        """
        Convert the camera's vertical position to an integer
        since we are using pixels to calculate position on screen
        """
        return int(self.y)

    def view_size(self):
        """
        Return the visible camera area as integer dimensions.
        ceil() rounds upward so the camera view covers all necessary pixels.
        """
        return math.ceil(self.view_w), math.ceil(self.view_h)

    def to_screen(self, wx, wy):
        """
        Convert world coordinates into  screen coordinates.

        Subtract the camera position to determine where the object
        appears relative to the camera.
        Multiply by zoom to scale the position to the screen.

        wx, wy = position in the game world.
        Result = position on the game window.
        """
        return (wx - self.x) * self.zoom, (wy - self.y) * self.zoom

    def to_world(self, sx, sy):
        """
        Convert screen coordinates into  world coordinates.

        divide by zoom to reverse the scaling.
        Add the camera position to recover  the original world position.

        sx, sy = position on the game window
        Result = position in the game map.
        """
        return sx / self.zoom + self.x, sy / self.zoom + self.y