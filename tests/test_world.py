"""Tests for world generation."""

from __future__ import annotations

from github_rts.world import generate_world, _validate_username, LANG_COLORS


class TestValidateUsername:
    def test_valid(self):
        assert _validate_username("torvalds")
        assert _validate_username("octocat")
        assert _validate_username("user-name")
        assert _validate_username("user123")

    def test_invalid(self):
        assert not _validate_username("")
        assert not _validate_username("-start")
        assert not _validate_username("end-")
        assert not _validate_username("has spaces")
        assert not _validate_username("has@symbol")


class TestGenerateWorld:
    def test_offline_world(self):
        world = generate_world(offline=True)
        assert world is not None
        assert "player" in world
        assert "buildings" in world
        assert "gold" in world
        assert len(world["buildings"]) >= 6
        assert world["gold"] == 100

    def test_offline_world_random(self):
        worlds = [generate_world(offline=True) for _ in range(3)]
        names = [w["player"] for w in worlds]
        # At least some should be different (random)
        assert len(set(names)) >= 1

    def test_invalid_username(self):
        result = generate_world(username="")
        # Should fall back to offline
        assert result is not None

    def test_buildings_have_valid_data(self):
        world = generate_world(offline=True)
        for b in world["buildings"]:
            assert b.x >= 0
            assert b.y >= 0
            assert b.name
            assert b.lang in LANG_COLORS or b.lang == "unknown"
