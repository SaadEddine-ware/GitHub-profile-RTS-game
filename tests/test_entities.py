"""Tests for game entities."""

from __future__ import annotations

from github_rts.entities import Building, Soldier, Enemy, dist


class TestBuilding:
    def test_init(self):
        b = Building(10, 20, "my-repo", stars=5, lang="python")
        assert b.x == 10
        assert b.y == 20
        assert b.name == "my-repo"
        assert b.stars == 5
        assert b.level == 1
        assert b.alive is True

    def test_update_gold(self):
        b = Building(0, 0, "test", stars=5)
        b.update(1.0)
        gold = b.collect_gold()
        assert gold >= 0

    def test_update_dead(self):
        b = Building(0, 0, "test")
        b.alive = False
        b.update(1.0)
        assert b.gold_acc == 0.0

    def test_max_name_length(self):
        b = Building(0, 0, "a" * 20)
        assert len(b.name) == 14

    def test_stars_capped(self):
        b = Building(0, 0, "test", stars=100)
        assert b.stars == 10


class TestSoldier:
    def test_init(self):
        s = Soldier(5.0, 10.0)
        assert s.x == 5.0
        assert s.y == 10.0
        assert s.alive is True
        assert s.hp == 10

    def test_update_moves_toward_target(self):
        s = Soldier(0.0, 0.0)
        s.target_x = 10.0
        s.target_y = 0.0
        s.update(0.1, [])
        assert s.x > 0.0

    def test_update_finds_enemy(self):
        s = Soldier(0.0, 0.0)
        e = Enemy(5.0, 0.0, 1)
        s.update(0.1, [e])
        assert s.enemy_target is e

    def test_update_dead(self):
        s = Soldier(0.0, 0.0)
        s.alive = False
        s.update(0.1, [])
        assert s.x == 0.0


class TestEnemy:
    def test_init(self):
        e = Enemy(10.0, 20.0, 3)
        assert e.x == 10.0
        assert e.hp > 8
        assert e.alive is True

    def test_update_moves_toward_building(self):
        b = Building(20, 0, "target")
        e = Enemy(0.0, 0.0, 1)
        e.update(0.1, [b])
        assert e.x > 0.0

    def test_update_kills_building(self):
        b = Building(0, 0, "weak", stars=0)
        b.hp = 0.1
        e = Enemy(0.5, 0.0, 5)
        e.update(1.0, [b])
        assert not b.alive

    def test_update_dead(self):
        e = Enemy(0.0, 0.0, 1)
        e.alive = False
        e.update(0.1, [])
        assert e.x == 0.0


class TestDist:
    def test_same_point(self):
        assert dist(0, 0, 0, 0) == 0.0

    def test_known_distance(self):
        assert dist(0, 0, 3, 4) == 5.0

    def test_negative_coords(self):
        assert dist(-1, -1, 2, 3) == 5.0
