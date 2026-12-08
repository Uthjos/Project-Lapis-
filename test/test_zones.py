from src.ux.zones import AreaZone


class Spy:
    """Entity stand-in that records the damage it takes."""

    def __init__(self, row, col, alive=True):
        self.row, self.col = row, col
        self.alive = alive
        self.damage_taken = []

    def is_alive(self):
        return self.alive

    def take_damage(self, damage):
        self.damage_taken.append(damage)


def make_zone(**kwargs):
    defaults = {"tiles": {(2, 3)}, "start": 1000, "duration_ms": 2000, "tick_ms": 500, "damage": 5}
    return AreaZone(**{**defaults, **kwargs})


def test_zone_expires_after_its_duration():
    zone = make_zone()

    assert not zone.expired(1000)
    assert not zone.expired(2999)
    assert zone.expired(3000)


def test_first_tick_lands_on_cast():
    zone = make_zone()
    target = Spy(2, 3)

    zone.update(1000, [target])

    assert target.damage_taken == [5]


def test_entity_is_matched_by_its_nearest_tile():
    zone = make_zone()
    inside = Spy(2.4, 3.4)    # rounds to (2, 3)
    outside = Spy(2.6, 3.0)   # rounds to (3, 3)

    zone.update(1000, [inside, outside])

    assert inside.damage_taken == [5]
    assert outside.damage_taken == []


def test_same_moment_never_ticks_twice():
    zone = make_zone()
    target = Spy(2, 3)

    zone.update(1000, [target])
    zone.update(1000, [target])
    zone.update(1200, [target])

    assert target.damage_taken == [5]


def test_ticks_every_tick_ms():
    zone = make_zone()
    target = Spy(2, 3)

    for now in (1000, 1499, 1500, 1999, 2000):
        zone.update(now, [target])

    assert target.damage_taken == [5, 5, 5]   # at 1000, 1500 and 2000


def test_total_damage_over_the_lifetime_is_four_ticks():
    zone = make_zone()
    target = Spy(2, 3)

    for now in range(1000, 3500, 16):
        zone.update(now, [target])

    assert len(target.damage_taken) == 4      # 0, 500, 1000, 1500 ms after the cast


def test_a_long_frame_catches_up_on_missed_ticks():
    zone = make_zone()
    target = Spy(2, 3)

    zone.update(5000, [target])               # way past the end in one frame

    assert len(target.damage_taken) == 4      # still capped at the lifetime


def test_leaving_the_zone_stops_the_damage():
    zone = make_zone()
    target = Spy(2, 3)
    zone.update(1000, [target])

    target.row, target.col = 9, 9
    zone.update(1500, [target])

    assert target.damage_taken == [5]


def test_dead_entities_are_skipped():
    zone = make_zone()
    corpse = Spy(2, 3, alive=False)

    zone.update(1000, [corpse])

    assert corpse.damage_taken == []


def test_every_entity_on_the_tiles_is_hit():
    zone = make_zone(tiles={(2, 3), (2, 4)})
    a, b = Spy(2, 3), Spy(2, 4)

    zone.update(1000, [a, b])

    assert a.damage_taken == b.damage_taken == [5]
