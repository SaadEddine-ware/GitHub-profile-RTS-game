"""Game entities: Building, Soldier, Enemy."""

from __future__ import annotations

import math
import random


def dist(x1: float, y1: float, x2: float, y2: float) -> float:
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)


class Building:
    def __init__(self, x: int, y: int, name: str, stars: int = 0, lang: str = "") -> None:
        self.x = x
        self.y = y
        self.name = name[:14]
        self.stars = min(stars, 10)
        self.lang = lang
        self.hp = 30 + stars * 4
        self.max_hp = self.hp
        self.level = 1
        self.gold_rate = max(0.3, stars * 0.15)
        self.gold_acc = 0.0
        self.alive = True
        self.hit_flash = 0.0

    def update(self, dt: float) -> None:
        if not self.alive:
            return
        self.gold_acc += self.gold_rate * dt
        if self.hit_flash > 0:
            self.hit_flash -= dt

    def collect_gold(self) -> int:
        g = int(self.gold_acc)
        self.gold_acc -= g
        return g


class Soldier:
    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y
        self.target_x = x
        self.target_y = y
        self.speed = 8 + random.random() * 2
        self.hp = 10
        self.max_hp = 10
        self.damage = 3
        self.cooldown = 0.0
        self.alive = True
        self.phase = random.random() * 6.28
        self.enemy_target: Enemy | None = None

    def update(self, dt: float, enemies: list[Enemy]) -> None:
        if not self.alive:
            return
        self.phase += dt * 4
        if self.cooldown > 0:
            self.cooldown -= dt

        nearest = None
        near_d = 15.0
        for e in enemies:
            if not e.alive:
                continue
            d = dist(self.x, self.y, e.x, e.y)
            if d < near_d:
                near_d = d
                nearest = e
        self.enemy_target = nearest

        if self.enemy_target:
            if near_d < 2:
                if self.cooldown <= 0:
                    self.enemy_target.hp -= self.damage
                    self.cooldown = 0.3
                    self.enemy_target.hit_flash = 0.05
                    if self.enemy_target.hp <= 0:
                        self.enemy_target.alive = False
            else:
                a = math.atan2(self.enemy_target.y - self.y, self.enemy_target.x - self.x)
                self.x += math.cos(a) * self.speed * dt
                self.y += math.sin(a) * self.speed * dt
        elif dist(self.x, self.y, self.target_x, self.target_y) > 1:
            a = math.atan2(self.target_y - self.y, self.target_x - self.x)
            self.x += math.cos(a) * self.speed * dt
            self.y += math.sin(a) * self.speed * dt


class Enemy:
    def __init__(self, x: float, y: float, wave: int) -> None:
        self.x = x
        self.y = y
        self.r = 1 + wave * 0.15
        self.hp = 8 + wave * 3
        self.max_hp = self.hp
        self.speed = 3 + wave * 0.15
        self.damage = 2 + wave * 0.5
        self.alive = True
        self.hit_flash = 0.0
        self.target: Building | None = None

    def update(self, dt: float, buildings: list[Building]) -> None:
        if not self.alive:
            return
        if self.hit_flash > 0:
            self.hit_flash -= dt
        if not self.target or not self.target.alive:
            nearest = None
            near_d = float("inf")
            for b in buildings:
                if not b.alive:
                    continue
                d = dist(self.x, self.y, b.x, b.y)
                if d < near_d:
                    near_d = d
                    nearest = b
            self.target = nearest
        if self.target and self.target.alive:
            d = dist(self.x, self.y, self.target.x, self.target.y)
            if d < 2:
                self.target.hp -= self.damage * dt
                self.target.hit_flash = 0.05
                if self.target.hp <= 0:
                    self.target.alive = False
                    self.target = None
            else:
                a = math.atan2(self.target.y - self.y, self.target.x - self.x)
                self.x += math.cos(a) * self.speed * dt
                self.y += math.sin(a) * self.speed * dt
