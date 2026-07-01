"""World generation and GitHub API integration."""

from __future__ import annotations

import json
import math
import random
import re
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from github_rts.entities import Building

WORLD_W = 120
WORLD_H = 40

LANG_COLORS: dict[str, int] = {
    "python": 4, "javascript": 3, "typescript": 6, "html": 2,
    "css": 5, "java": 3, "go": 6, "rust": 3, "c": 5, "cpp": 5,
    "ruby": 1, "shell": 7, "kotlin": 6, "swift": 3, "dart": 6,
}

OFFLINE_NAMES = [
    "my-project", "awesome-tool", "dotfiles", "blog",
    "api-server", "cli-app", "website", "scripts",
    "learning", "config", "docker-setup", "landing-page",
    "sdk", "plugin", "tutorial", "game", "bot",
    "scraper", "dashboard", "lib",
]


def _validate_username(username: str) -> bool:
    """Validate GitHub username format."""
    return bool(re.match(r"^[a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?$", username))


def fetch_github_profile(username: str) -> tuple[dict, list[dict]] | None:
    """Fetch a GitHub user profile and repos.

    Returns (user_data, repos_list) or None on failure.
    """
    if not username or not _validate_username(username):
        return None

    headers = {"User-Agent": "GitHubRTS/1.0"}
    try:
        req = Request(
            f"https://api.github.com/users/{username}",
            headers=headers,
        )
        with urlopen(req, timeout=10) as r:
            user = json.loads(r.read().decode())

        req2 = Request(
            f"https://api.github.com/users/{username}/repos"
            "?per_page=30&sort=updated&type=owner",
            headers=headers,
        )
        with urlopen(req2, timeout=10) as r:
            repos = json.loads(r.read().decode())

        return user, repos
    except (HTTPError, URLError, json.JSONDecodeError, OSError):
        return None


def generate_world(username: str | None = None, offline: bool = False) -> dict | None:
    """Generate a game world from a GitHub profile or random data."""
    if offline or not username:
        return _generate_offline_world()

    result = fetch_github_profile(username)
    if not result:
        return None

    user, repos = result
    buildings = []
    cols = max(4, int(math.sqrt(len(repos))) + 1)
    for i, repo in enumerate(repos[:30]):
        x = 4 + (i % cols) * ((WORLD_W - 8) // cols)
        y = 4 + (i // cols) * 5
        x += random.randint(-2, 2)
        y += random.randint(-1, 1)
        x = max(2, min(WORLD_W - 16, x))
        y = max(2, min(WORLD_H - 6, y))
        name = repo.get("name", "unknown")[:14]
        stars = min(repo.get("stargazers_count", 0) or 0, 10)
        lang = repo.get("language", "").lower() or "unknown"
        buildings.append(Building(x, y, name, stars, lang))

    return {
        "player": user.get("login", username),
        "buildings": buildings,
        "gold": max(30, user.get("public_repos", 0) * 2),
    }


def _generate_offline_world() -> dict:
    """Generate a random offline world."""
    num = random.randint(6, 15)
    buildings = []
    for _ in range(num):
        x = 5 + random.randint(0, WORLD_W - 15)
        y = 5 + random.randint(0, WORLD_H - 8)
        name = random.choice(OFFLINE_NAMES)
        stars = random.randint(0, 20)
        lang = random.choice(list(LANG_COLORS.keys()))
        buildings.append(Building(x, y, name, stars, lang))
    return {
        "player": f"player_{random.randint(1000, 9999)}",
        "buildings": buildings,
        "gold": 100,
    }
