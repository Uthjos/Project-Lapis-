from __future__ import annotations

import math
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # type hint only, no runtime import
    from src.object_class.item import Item

STAT_NAMES = (
    "strength",
    "agility",
    "intelligence",
    "vigor",
    "endurance"
)
MAX_OVERLOAD_PENALTY = 0.25  # at most 25% speed lost when overloaded


def _mult(points: int) -> float:
    """Diminishing bonus from a stat: 0 at 1 point, grows with log."""
    return math.log(points) * 0.1 if points > 1 else 0.0


class EntityStat:
    """Entity Stat class"""

    def __init__(
        self,
        level: int = 1,
        base_health: int = 100,
        base_speed: float = 3,  # tiles per second
        base_mana: int = 100,
        base_atk: int = 30,
        base_matk: int = 30,
        base_equip_load: float = 20.0,
        stats: dict[str, int] | None = None,
        available_point: int = 0,
    ):
        self.level = level
        self.base_health = base_health
        self.base_speed = base_speed
        self.base_mana = base_mana
        self.base_atk = base_atk
        self.base_matk = base_matk
        self.base_equip_load = base_equip_load
        self.current_load: float = 0.0

        self.stats = {name: 1 for name in STAT_NAMES}
        if stats:
            self.stats.update(stats)  # copy, so saves don't alias the live dict
        self.available_point = available_point

        # Derived values; filled in immediately so they are never left at 0.
        self.affect_equip_load = 0.0
        self.affect_health = 0.0
        self.affect_speed = 0.0
        self.affect_mana = 0.0
        self.affect_atk = 0.0
        self.affect_matk = 0.0
        self.apply_stat_multiplier()

    def level_up(self):
        self.level += 1
        # every 5 levels get more points
        self.available_point += 5 if self.level % 5 == 0 else 1

    def apply_point(self, stat_to_upgrade: str) -> bool:
        """Spend one point. Returns False if no points or unknown stat."""
        if stat_to_upgrade not in self.stats or self.available_point <= 0:
            return False
        self.stats[stat_to_upgrade] += 1
        self.available_point -= 1
        self.apply_stat_multiplier()
        return True

    def apply_stat_multiplier(self):
        m = {name: _mult(self.stats[name]) for name in STAT_NAMES}

        self.affect_equip_load = self.base_equip_load * (1 + m["strength"] + m["endurance"])

        load_ratio = (
            self.current_load / self.affect_equip_load if self.affect_equip_load > 0 else 0.0
        )
        # capped, so the penalty can never exceed MAX_OVERLOAD_PENALTY
        load_mult = 1 - min(load_ratio, 1.0) * MAX_OVERLOAD_PENALTY

        self.affect_health = self.base_health * (1 + m["strength"] / 4 + m["vigor"])
        self.affect_speed = self.base_speed * load_mult * (1 + m["agility"])
        self.affect_mana = self.base_mana * (1 + m["intelligence"])
        self.affect_atk = self.base_atk * (1 + m["agility"] / 2 + m["strength"] / 2)
        self.affect_matk = self.base_matk * (1 + m["intelligence"])

    def apply_load(self, equipment: list[Item]):
        self.current_load = sum(item.weight for item in equipment)
        self.apply_stat_multiplier()  # speed depends on load

    def to_dict(self):
        """usage for exporting stats for a save file"""
        return {
            "level": self.level,
            "base_health": self.base_health,
            "base_speed": self.base_speed,
            "base_mana": self.base_mana,
            "base_atk": self.base_atk,
            "base_matk": self.base_matk,
            "base_equip_load": self.base_equip_load,
            "stats": dict(self.stats),
            "available_point": self.available_point,
        }

    @classmethod
    def from_dict(cls, data: dict) -> EntityStat:
        """when loading a save file from JSON"""
        return cls(
            level=data["level"],
            base_health=data["base_health"],
            base_speed=data["base_speed"],
            base_mana=data["base_mana"],
            base_atk=data["base_atk"],
            base_matk=data["base_matk"],
            base_equip_load=data["base_equip_load"],
            stats=data["stats"],
            available_point=data["available_point"],
        )
