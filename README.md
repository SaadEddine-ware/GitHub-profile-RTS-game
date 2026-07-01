# GitHub Profile RTS

**Terminal-based real-time strategy game — fetch a GitHub profile and play an RTS with repos as buildings.**

## What It Does

This is a terminal-based RTS game that fetches a GitHub user's profile and turns their repos into buildings, stars into gold, and waves of issues attack your codebase. You build soldiers, upgrade buildings, and survive enemy waves.

It's a fun way to visualize GitHub profiles and learn about a developer's work.

## Why Use It?

- **Fun** — it's a game in your terminal
- **Visualization** — see a developer's repos as a game world
- **Learning** — understand repo structure through gameplay
- **Party trick** — impress friends with a terminal RTS

## How It Works

1. **Fetch GitHub profile** — gets repos, stars, and languages
2. **Generate world** — repos become buildings, stars determine gold rate
3. **Game loop** — real-time rendering with curses
4. **Wave system** — enemies spawn periodically and attack buildings
5. **Economy** — buildings generate gold, soldiers cost gold

## Installation

```bash
pip install github-rts
```

## Quick Start

```bash
# Play with a GitHub profile
github-rts torvalds

# Play offline with a generated world
github-rts --offline
```

## Controls

| Key | Action |
|-----|--------|
| `1`-`9` | Select building (by number) |
| `Space` | Recruit soldier at selected building (cost: 10 gold) |
| `B` | Upgrade selected building (max Lv.5) |
| `S` | Send soldiers to a random building |
| `M` | Move soldiers to view center |
| `A` | Attack-move to nearest enemy |
| `Arrow keys` | Move camera |
| `P` | Pause/unpause |
| `Q` | Quit |
| `R` | Restart with new world |

## Gameplay

### Buildings
- Each repo becomes a building
- Buildings generate gold over time (based on stars)
- Higher-level buildings generate more gold and have more HP
- If all buildings are destroyed, game over

### Soldiers
- Recruit soldiers at buildings (cost: 10 gold)
- Soldiers automatically attack nearby enemies
- Soldiers can be moved to defend buildings

### Enemies
- Waves of enemies spawn periodically
- Each wave is harder than the last
- Enemies attack the nearest building
- Kill enemies to earn time

### Upgrades
- Upgrade buildings with B (cost: level × 15 gold)
- Max level: 5
- Each upgrade increases gold rate by 1.4x and adds 15 HP

## World Generation

### Online Mode
```bash
github-rts torvalds
```
Fetches the user's repos and creates a world based on their profile.

### Offline Mode
```bash
github-rts --offline
```
Generates a random world with fake repos and languages.

## Language Colors

| Language | Color |
|----------|-------|
| Python | Cyan |
| JavaScript | Red |
| TypeScript | Blue |
| Go | Blue |
| Rust | Red |
| Java | Red |
| C/C++ | Magenta |
| Ruby | Green |
| Shell | White |

## Python API

```python
from github_rts.world import generate_world
from github_rts.entities import Building, Soldier, Enemy

# Generate a world
world = generate_world(username="torvalds")
# or
world = generate_world(offline=True)

# Access world data
print(world["player"])       # Username
print(len(world["buildings"]))  # Number of repos
print(world["gold"])         # Starting gold
```

## Architecture

```
src/github_rts/
  __init__.py    Version info
  entities.py    Building, Soldier, Enemy classes
  world.py       World generation, GitHub API, username validation
  game.py        Game loop, rendering, input handling
  cli.py         CLI entry point
tests/
  test_entities.py  Entity behavior tests
  test_world.py     World generation tests
```

## Requirements

- Python 3.9+
- curses (Unix/macOS — not available on Windows)
- Network access (for online mode)

## License

GPLv3
