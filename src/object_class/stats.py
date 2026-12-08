import math

from object_class.item import Item


class EntityStat:
    """ Entity Stat class """
    def __init__(
            self,
            level: int = 1,
            base_health: int = 100,
            base_speed: int = 3,
            base_mana: int = 100,
            base_atk: int = 30,
            base_matk: int = 30,
            base_equip_load:float = 20.0,

            stats=None,

            available_point: int = 0,

    ):
        if stats is None:
            stats = {
                "strength": 1,
                "agility": 1,
                "intelligence": 1,
                "vigor": 1,
                "endurance": 1,
            }

        self.level = level

        self.base_health = base_health
        self.base_speed = base_speed     # Note that this is tiles per seconds
        self.base_mana = base_mana
        self.base_atk = base_atk
        self.base_matk = base_matk
        self.base_equip_load = base_equip_load

        self.current_load: float = 0

        self.affect_equip_load: float = 0.0
        self.affect_health = 0
        self.affect_speed = 0
        self.affect_mana = 0
        self.affect_atk = 0
        self.affect_matk = 0

        self.stats = stats

        self.available_point = available_point

    def level_up(self):
        self.level += 1

        # every 5 levels get more points
        if self.level % 5 == 0:
            self.available_point += 5
        else:
            self.available_point += 1

    def apply_point(self, stat_to_upgrade: str | None = None):
        for stat in self.stats:
            if stat == stat_to_upgrade:
                if self.available_point > 0:
                    self.stats[stat] += 1
                    self.available_point -= 1
                    self.apply_stat_multiplier()
                else:
                    break

    def apply_stat_multiplier(self):
        strength_mult = math.log(self.stats["strength"]) * 0.1 if self.stats["strength"] > 1 else 0.0
        agility_mult = math.log(self.stats["agility"]) * 0.1 if self.stats["agility"] > 1 else 0.0
        intelligence_mult = math.log(self.stats["intelligence"]) * 0.1 if self.stats["intelligence"] > 1 else 0.0
        vigor_mult = math.log(self.stats["vigor"]) * 0.1 if self.stats["vigor"] > 1 else 0.0
        endurance_mult = math.log(self.stats["endurance"]) * 0.1 if self.stats["endurance"] > 1 else 0.0

        self.affect_equip_load = self.base_equip_load * (1 + strength_mult + endurance_mult)

        # at most, you will lose 25% of speed if you are overloaded
        load_mult = 1 - ((self.current_load / self.affect_equip_load) / 4) if self.current_load > 0 else 1


        self.affect_health = self.base_health * (1 + (strength_mult/4) + vigor_mult)

        self.affect_speed = self.base_speed * load_mult * (1 + agility_mult)

        self.affect_mana = self.base_mana * (1 + intelligence_mult)

        self.affect_atk = self.base_atk * (1 + (agility_mult/2) + (strength_mult/2))

        self.affect_matk = self.base_matk * (1 + intelligence_mult)


    def apply_load(self, equipment: list[Item]):
        self.current_load = 0.0
        for item in equipment:
            self.current_load += item.weight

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

            "stats": self.stats,

            "available_point": self.available_point,
        }

    @classmethod
    def from_dict(cls, data: dict):
        """when loading a save file from JSON"""
        stats = cls(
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