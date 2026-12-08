import math
from dataclasses import dataclass, field


@dataclass
class AreaZone:
    """A lingering tile area that damages whatever stands on it."""

    tiles: set  # {(row, col)}
    start: int  # scene.now when cast
    duration_ms: int = 2000
    tick_ms: int = 500
    damage: int = 5
    _next_tick: int = field(init=False)

    def __post_init__(self):
        self._next_tick = self.start  # first tick lands on cast

    def expired(self, now):
        return now - self.start >= self.duration_ms

    def update(self, now, entities):
        end = self.start + self.duration_ms
        while self._next_tick <= now and self._next_tick < end:
            for e in entities:
                tile = (math.floor(e.row + 0.5), math.floor(e.col + 0.5))
                if e.is_alive() and tile in self.tiles:
                    e.take_damage(self.damage)
            self._next_tick += self.tick_ms
