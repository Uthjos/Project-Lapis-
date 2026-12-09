"""Pygame inventory overlay for viewing and equipping carried items."""

import pygame

from src.ui import ui_helpers as ui

from src.object_class.weapon import Weapon

class InventoryUI:
    """Overlay listing carried items, with selection and an Equip button."""

    PANEL_WIDTH = 440
    PANEL_HEIGHT = 360
    VISIBLE_ROWS = 5

    def __init__(self, inventory, character):
        self.inventory = inventory
        self.character = character
        self.selected_index = 0 if inventory.get_items() else None
        self.scroll_offset = 0
        self.font = pygame.font.Font(None, 26)
        self.small_font = pygame.font.Font(None, 21)
        self.equip_button = pygame.Rect(0, 0, 120, 38)
        self.message = ""

    # ---------- input
    def handle_event(self, event, screen_size):
        """Handle selection and equip input. Return True when an item was equipped."""
        if event.type == pygame.KEYDOWN:
            return self._handle_key(event)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return self._handle_click(event.pos, screen_size)
        return False

    def _handle_key(self, event):
        if event.key in (pygame.K_UP, pygame.K_DOWN):
            self._move_selection(-1 if event.key == pygame.K_UP else 1)
            return False
        if event.key in (pygame.K_RETURN, pygame.K_e):
            return self.equip_selected()
        return False

    def _handle_click(self, pos, screen_size):
        panel = self._panel_rect(screen_size)
        clicked_index = self._row_at(panel, pos)
        if clicked_index is not None:
            self.selected_index = clicked_index
            return False
        self.equip_button = self._equip_button_rect(panel)
        if self.equip_button.collidepoint(pos):
            return self.equip_selected()
        return False

    def _move_selection(self, step):
        """Move the highlight up or down one row, wrapping at the ends."""
        items = self.inventory.get_items()
        if not items:
            return
        current = self.selected_index or 0
        self.selected_index = (current + step) % len(items)
        self._keep_selection_visible()

    def _row_at(self, panel, pos):
        """Return the item index of the visible row under pos, or None."""
        items = self.inventory.get_items()
        for visible_index, index in self._visible_rows(items):
            if self._row_rect(panel, visible_index).collidepoint(pos):
                return index
        return None

    def equip_selected(self):
        """Equip the highlighted item. Return True when it was equipped."""
        items = self.inventory.get_items()
        if self.selected_index is None or not items:
            self.message = "Your inventory is empty."
            return False
        item = items[self.selected_index]

        # Use a potion instead of equipping it
        if item.item_type == "consumable":
            if getattr(item, "health", 0) <= 0:
                self.message = "This potion is not supported yet."
                return False

            if self.character.health >= self.character.max_health:
                self.message = "Your health is already full."
                return False

            old_health = self.character.health

            if self.character.use_potion(item):
                restored = self.character.health - old_health
                self.message = f"Restored {restored} health."

                # Update selection after removing the potion
                remaining = self.inventory.get_items()
                self.selected_index = (
                    min(self.selected_index, len(remaining) - 1)
                    if remaining else None
                )
                self.scroll_offset = 0
                return True

            self.message = "Unable to use potion."
            return False

        # Only weapons can be equipped
        if not isinstance(item, Weapon):
            self.message = "This item cannot be equipped."
            return False

        # Unequip the weapon if it is already equipped
        if item is self.character.equipped_item:
            if self.character.unequip_item():
                self.message = f"Unequipped {item.name}."
                return True


        if self.character.equip_item(item):
            self.message = f"Equipped {item.name}."
            return True
        self.message = "That item is no longer in your inventory."
        return False

    # ---------- drawing
    def draw(self, surface):
        """Draw the dimmed backdrop, item list, equipped item and footer."""
        ui.dim_screen(surface)
        panel = self._panel_rect(surface.get_size())
        pygame.draw.rect(surface, (28, 25, 32), panel, border_radius=8)
        pygame.draw.rect(surface, (191, 157, 91), panel, width=3, border_radius=8)
        ui.draw_label(
            surface, "Inventory", self.font, (240, 221, 177), (panel.x + 24, panel.y + 18)
        )

        self._draw_items(surface, panel)
        self._draw_footer(surface, panel)

    def _draw_items(self, surface, panel):
        items = self.inventory.get_items()
        if not items:
            ui.draw_label(
                surface,
                "No items yet",
                self.small_font,
                (205, 199, 190),
                (panel.x + 26, panel.y + 83),
            )
            return

        self.selected_index = min(self.selected_index or 0, len(items) - 1)
        self._keep_selection_visible()
        for visible_index, index in self._visible_rows(items):
            item = items[index]
            row = self._row_rect(panel, visible_index)
            selected = index == self.selected_index
            pygame.draw.rect(
                surface, (91, 71, 44) if selected else (47, 43, 48), row, border_radius=4
            )
            if selected:
                pygame.draw.rect(surface, (232, 190, 104), row, width=2, border_radius=4)
            ui.draw_label(
                surface, item.name, self.small_font, (245, 241, 232), (row.x + 10, row.y + 8)
            )
            item_type = item.item_type.replace("_", " ").title()
            type_text = self.small_font.render(item_type, True, (192, 184, 168))
            surface.blit(type_text, (row.right - type_text.get_width() - 10, row.y + 8))

    def _draw_footer(self, surface, panel):
        equipped = getattr(self.character, "equipped_item", None)
        equipped_name = equipped.name if equipped else "None"

        # Change the button depending on the selected item
        button_text = "Equip (E)"
        items = self.inventory.get_items()

        if items and self.selected_index is not None:
            selected = items[self.selected_index]

            if selected.item_type == "consumable":
                button_text = "Use (E)"
            elif selected is equipped:
                button_text = "Unequip (E)"
        ui.draw_label(
            surface,
            f"Equipped: {equipped_name}",
            self.small_font,
            (220, 214, 200),
            (panel.x + 24, panel.bottom - 50),
        )
        self.equip_button = self._equip_button_rect(panel)
        pygame.draw.rect(surface, (113, 78, 34), self.equip_button, border_radius=5)
        pygame.draw.rect(
            surface, (232, 190, 104), self.equip_button, width=2, border_radius=5
        )
        ui.draw_label(
            surface,
            button_text,
            self.small_font,
            (255, 245, 221),
            self.equip_button.center,
            centered=True,
        )
        footer = self.message or "Up/Down: select   |   I/Esc: close"
        ui.draw_label(
            surface, footer, self.small_font, (185, 179, 169), (panel.x + 24, panel.bottom + 12)
        )

    # ---------- layout helpers
    def _panel_rect(self, screen_size):
        return ui.panel_rect(screen_size, self.PANEL_WIDTH, self.PANEL_HEIGHT)

    @staticmethod
    def _row_rect(panel, visible_index):
        return pygame.Rect(
            panel.x + 24, panel.y + 72 + visible_index * 42, panel.width - 48, 36
        )

    @staticmethod
    def _equip_button_rect(panel):
        return pygame.Rect(panel.right - 144, panel.bottom - 54, 120, 36)

    def _visible_rows(self, items):
        """Yield (row position on screen, index into items) for the rows shown."""
        end = min(len(items), self.scroll_offset + self.VISIBLE_ROWS)
        return enumerate(range(self.scroll_offset, end))

    def _keep_selection_visible(self):
        """Scroll the list so the selected row is inside the visible window."""
        if self.selected_index < self.scroll_offset:
            self.scroll_offset = self.selected_index
        elif self.selected_index >= self.scroll_offset + self.VISIBLE_ROWS:
            self.scroll_offset = self.selected_index - self.VISIBLE_ROWS + 1
