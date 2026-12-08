


class EntityStat:
    """ Entity Stat class """
    def __init__(
            self,
            base_health,
            base_speed,
            base_mana
    ):
        self.level = 1

        self.base_health = base_health
        self.base_speed = base_speed     # Note that this is tiles per seconds
        self.base_mana = base_mana
        self.equip_load: float = 20.0

        self.base_atk = 30
        self.base_health_multiplier: float = 1
        self.base_speed_multiplier: float = 1
        self.base_mana_multiplier: float = 1

        self.strength = 1
        self.agility = 1
        self.intelligence = 1
        self.vigor = 1
        self.endurance = 1

        self.available_point = 0

    def level_up(self):
        self.level += 1
