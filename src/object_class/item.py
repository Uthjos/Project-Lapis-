"""Simple data model for an item the player can carry."""


class Item:
    """Item class."""
    def __init__(self, name, item_type="item", description=""):
        if not name:
            raise ValueError("Item name cannot be empty")
        self.name = name
        self.item_type = item_type
        self.description = description
        self.weight = 0.0   # we may want to implement this in the future

    def __repr__(self):
        return f"Item({self.name!r}, {self.item_type!r})"
