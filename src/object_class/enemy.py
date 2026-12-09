import math
from enum import Enum, auto

import pygame
from pygame import Vector2

from src.object_class.entity import Entity
from src.object_class.stats import EntityStat


class EnemyState(Enum):
    """Enemy action states enum"""
    IDLE = auto()
    CHASE = auto()
    WINDUP = auto()
    COOLDOWN = auto()
    HURT = auto()  # staggered by a hit; interrupts an attack
    DEAD = auto()


class Enemy(Entity):
    """Enemy class"""
    def __init__(
        self,
        row,
        col,
        base_health=50,
        speed=1.5,
        damage=10,
        aggro_range=250,
        attack_range=36,
        windup_ms=400,
        cooldown_ms=1000,
        hurt_ms=0,
        death_ms=0,
    ):
        super().__init__(row, col, EntityStat(base_health=base_health))
        self.speed = speed
        self.damage = damage
        self.aggro_range = aggro_range
        self.attack_range = attack_range
        self.windup_ms = windup_ms
        self.cooldown_ms = cooldown_ms
        self.hurt_ms = hurt_ms  # stagger time after a hit (0 = never staggers)
        self.death_ms = death_ms  # how long the body lingers before it can be removed

        self.state = EnemyState.IDLE
        self.state_start = 0
        self._now = 0  # last time passed to update(), so damage can stamp state changes
        self.projectiles = []  # fired this frame, waiting for the scene to take them

    @property
    def removable(self):
        """True once the enemy is dead and its death animation/linger time is over."""
        return (
            self.state == EnemyState.DEAD
            and self._now - self.state_start >= self.death_ms
        )

    def take_damage(self, damage):
        """apply damage to enemy object method"""
        if self.state == EnemyState.DEAD:
            return
        super().take_damage(damage)
        self.velocity.update(0, 0)  # a hit stops the enemy's movement basically stagger
        if not self.is_alive():
            self._set_state(EnemyState.DEAD, self._now)
        elif self.hurt_ms > 0:
            self._set_state(EnemyState.HURT, self._now)

    def draw(self, surface, offset=(0, 0)):
        pygame.draw.rect(
            surface,
            (200, 50, 50),
            self.hurtbox.move(*offset),
            width=2
        )

    # Enemy AI
    def update(self, player, now):
        prev, self._now = self._now, now
        dt = min(max(now - prev, 0), 50) / 1000

        if not self.is_alive():
            self.velocity.update(0, 0)
            return

        dist = self._distance_to(player)

        if self.state == EnemyState.IDLE:
            if dist <= self.aggro_range:
                self._set_state(EnemyState.CHASE, now)



        elif self.state == EnemyState.CHASE:
            if dist > self.aggro_range * 1.5:  # lose interest (leash)
                self._set_state(EnemyState.IDLE, now)
            elif dist <= self.attack_range and self._can_attack(player):
                self._set_state(EnemyState.WINDUP, now)
            else:
                self._step_toward(player)

        elif self.state == EnemyState.WINDUP:
            if now - self.state_start >= self.windup_ms:
                self._perform_attack(player)
                self._set_state(EnemyState.COOLDOWN, now)

        elif self.state == EnemyState.HURT:
            if now - self.state_start >= self.hurt_ms:
                self._set_state(EnemyState.CHASE, now)

        elif (
            self.state == EnemyState.COOLDOWN
            and now - self.state_start >= self.cooldown_ms
        ):
            self._set_state(EnemyState.CHASE, now)

        if self.state != EnemyState.CHASE:
            self.velocity.update(0, 0)  # only chasing enemies move
        self.apply_velocity(dt)

    def _can_attack(self, player):
        """Whether an attack may start now (in range). Ranged enemies check their aim."""
        return True

    def _perform_attack(self, player):
        """The moment the wind-up ends. Melee by default; ranged enemies fire a projectile."""
        # Re-check range at the moment of impact so the player can dodge.
        if player.is_alive() and self._distance_to(player) <= self.attack_range * 1.25:
            player.take_damage(self.damage)

    def take_projectiles(self):
        """Hand over the projectiles fired since the last call (the scene owns them after)."""
        fired, self.projectiles = self.projectiles, []
        return fired

    def _set_state(self, state, now):
        self.state = state
        self.state_start = now

    def _distance_to(self, other):
        ex, ey = self.hurtbox.center
        ox, oy = other.hurtbox.center
        return math.hypot(ox - ex, oy - ey)

    # ---------- movement ----------
    def _step_toward(self, target):
        """move towards the player on the iso-grid plane"""
        direction = Vector2(target.row - self.row, target.col - self.col)
        if direction.length_squared():
            self.velocity = direction.normalize() * self.speed  # tiles per second