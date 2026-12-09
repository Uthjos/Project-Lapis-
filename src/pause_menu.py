"""Pygame pause menu overlay with Continue and Quit buttons."""

from enum import Enum, auto

import pygame

from src.settings import SCREEN_HEIGHT, SCREEN_WIDTH
from src.settings_config import (
    SUPPORTED_FPS,
    SUPPORTED_RESOLUTIONS,
    load_settings,
    save_graphics_settings,
)
from src.ui import ui_helpers as ui


class PauseAction(Enum):
    """Options for pause menu buttons"""
    CONTINUE = auto()
    QUIT = auto()


class PauseMenu:
    """Overlay with Continue and Quit buttons, drawn over the paused game."""

    PANEL_WIDTH = 320
    PANEL_HEIGHT = 240
    BUTTON_WIDTH = 220
    BUTTON_HEIGHT = 48
    BUTTON_GAP = 18
    BUTTONS = (("Continue", PauseAction.CONTINUE), ("Quit", PauseAction.QUIT))

    def __init__(self, audio=None):
        self.selected_index = 0
        self.audio = audio
        self.title_font = pygame.font.Font(None, 42)
        self.font = pygame.font.Font(None, 30)
        self.small_font = pygame.font.Font(None, 21)
        self.graphics_path = None
        self.graphics = None


    def enable_graphics(self, path):
        self.graphics_path = path
        self.graphics = load_settings(path)["graphics"]

    def _handle_graphics_key(self, key):
        graphics = self.graphics

        if graphics is None:
            return False

        if key == pygame.K_r:
            resolution = (graphics["width"], graphics["height"])
            index = SUPPORTED_RESOLUTIONS.index(resolution)

            width, height = SUPPORTED_RESOLUTIONS[
                (index + 1) % len(SUPPORTED_RESOLUTIONS)
            ]

            graphics["width"] = width
            graphics["height"] = height

        elif key == pygame.K_f:
            graphics["fullscreen"] = not graphics["fullscreen"]

        elif key == pygame.K_p:
            index = SUPPORTED_FPS.index(graphics["fps_limit"])

            graphics["fps_limit"] = SUPPORTED_FPS[
                (index + 1) % len(SUPPORTED_FPS)
            ]

        elif key == pygame.K_g:
            graphics.update(
                width=SCREEN_WIDTH,
                height=SCREEN_HEIGHT,
                fullscreen=False,
                fps_limit=60,
            )

        else:
            return False

        save_graphics_settings(
            graphics["width"],
            graphics["height"],
            graphics["fullscreen"],
            graphics["fps_limit"],
            path=self.graphics_path,
        )

        return True

    def reset(self):
        """Put the highlight back on Continue. Call whenever the menu is opened."""
        self.selected_index = 0


    def handle_event(self, event, screen_size):
        """Return a PauseAction when a button is activated, otherwise None."""
        if event.type == pygame.KEYDOWN and self._handle_graphics_key(event.key):
            return None

        if self.audio is not None and event.type == pygame.KEYDOWN:
            if event.key == pygame.K_LEFT:
                self.audio.set_volume(self.audio.master_volume - 0.1)
                return None

            if event.key == pygame.K_RIGHT:
                self.audio.set_volume(self.audio.master_volume + 0.1)
                return None

            if event.key == pygame.K_m:
                self.audio.set_muted(not self.audio.muted)
                return None
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected_index = (self.selected_index - 1) % len(self.BUTTONS)

            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected_index = (self.selected_index + 1) % len(self.BUTTONS)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                return self.BUTTONS[self.selected_index][1]
            return None

        if event.type == pygame.MOUSEMOTION:
            index = self._button_at(event.pos, screen_size)
            if index is not None:
                self.selected_index = index
            return None

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            index = self._button_at(event.pos, screen_size)
            if index is not None:
                self.selected_index = index
                return self.BUTTONS[index][1]
        return None

    def draw(self, surface):
        """Draw the dimmed backdrop, panel, title, buttons and key hints."""
        size = surface.get_size()
        ui.dim_screen(surface)

        panel = self._panel_rect(size)
        pygame.draw.rect(surface, (28, 25, 32), panel, border_radius=8)  # background
        pygame.draw.rect(surface, (156, 21, 4), panel, width=3, border_radius=8)  # outline
        ui.draw_label(
            surface,
            "Paused",
            self.title_font,
            (240, 221, 177),
            (panel.centerx, panel.y + 36),
            centered=True,
        )

        for index, ((text, _), rect) in enumerate(zip(self.BUTTONS, self.button_rects(size))):
            selected = index == self.selected_index
            pygame.draw.rect(
                surface, (113, 78, 34) if selected else (47, 43, 48), rect, border_radius=5
            )
            pygame.draw.rect(
                surface,
                (156, 21, 4) if selected else (91, 85, 92),
                rect,
                width=2,
                border_radius=5,
            )
            ui.draw_label(surface, text, self.font, (255, 245, 221), rect.center, centered=True)

        ui.draw_label(
            surface,
            "Up/Down: select   |   Enter: confirm   |   Esc: continue",
            self.small_font,
            (185, 179, 169),
            (panel.centerx, panel.bottom + 18),
            centered=True,
        )
        if self.audio is not None:
            volume = round(self.audio.master_volume * 100)
            status = "Muted" if self.audio.muted else "Unmuted"

            ui.draw_label(
                surface,
                f"Volume: {volume}% | {status}",
                self.font,
                (240, 221, 177),
                (panel.centerx, panel.bottom + 48),
                centered=True,
            )

            ui.draw_label(
                surface,
                "Left/Right: Volume | M: Mute",
                self.small_font,
                (185, 179, 169),
                (panel.centerx, panel.bottom + 78),
                centered=True,
            )

            if self.graphics is not None:
                self._draw_graphics_settings(surface, panel)

    def _draw_graphics_settings(self, surface, panel):
        graphics = self.graphics
        width = graphics["width"]
        height = graphics["height"]
        fps = graphics["fps_limit"]
        mode = "Fullscreen" if graphics["fullscreen"] else "Windowed"

        lines = (
            "Graphics Settings",
            f"{width} x {height} | {mode} | {fps} FPS",
            "R: Resolution | F: Fullscreen | P: FPS | G: Defaults",
            "Restart game to apply graphics changes",
        )

        for index, text in enumerate(lines):
            ui.draw_label(
                surface,
                text,
                self.small_font,
                (240, 221, 177),
                (panel.centerx, panel.bottom + 108 + index * 24),
                centered=True,
            )

    def button_rects(self, screen_size):
        """One Rect per entry in BUTTONS, stacked and centred inside the panel."""
        panel = self._panel_rect(screen_size)
        top = panel.y + 80
        return [
            pygame.Rect(
                panel.centerx - self.BUTTON_WIDTH // 2,
                top + i * (self.BUTTON_HEIGHT + self.BUTTON_GAP),
                self.BUTTON_WIDTH,
                self.BUTTON_HEIGHT,
            )
            for i in range(len(self.BUTTONS))
        ]

    def _button_at(self, pos, screen_size):
        for index, rect in enumerate(self.button_rects(screen_size)):
            if rect.collidepoint(pos):
                return index
        return None

    def _panel_rect(self, screen_size):
        return ui.panel_rect(screen_size, self.PANEL_WIDTH, self.PANEL_HEIGHT)
