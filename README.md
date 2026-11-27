<p align="center">
  <img src="./assets/github-profile-rts-game-banner.svg" alt="GitHub Profile RTS: turn a GitHub profile into a terminal real-time strategy game" width="100%">
</p>

<p align="center">
  <strong>Repos become buildings. Stars fund your army. Waves attack your codebase.</strong>
</p>

<p align="center">
  <a href="https://github.com/SaadEddine-ware/GitHub-profile-RTS-game"><img alt="Repository" src="https://img.shields.io/badge/repo-GitHub--profile--RTS--game-0d1117?style=for-the-badge&labelColor=161b22"></a>
  <a href="https://www.python.org/downloads/"><img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-00ffcc?style=for-the-badge&labelColor=0d1117"></a>
  <a href="https://github.com/SaadEddine-ware/GitHub-profile-RTS-game/blob/main/pyproject.toml"><img alt="Version 1.0.0" src="https://img.shields.io/badge/version-1.0.0-28c840?style=for-the-badge&labelColor=0d1117"></a>
  <a href="https://github.com/SaadEddine-ware/GitHub-profile-RTS-game/blob/main/pyproject.toml"><img alt="License GPL-3.0-or-later" src="https://img.shields.io/badge/license-GPL--3.0--or--later-ff2e88?style=for-the-badge&labelColor=0d1117"></a>
  <a href="https://en.wikipedia.org/wiki/Curses_(programming_library)"><img alt="Terminal curses UI" src="https://img.shields.io/badge/ui-curses-febc2e?style=for-the-badge&labelColor=0d1117"></a>
</p>

<p align="center">
  <a href="#what-it-does">What it does</a> •
  <a href="#why">Why</a> •
  <a href="#install">Install</a> •
  <a href="#controls">Controls</a> •
  <a href="#gameplay">Gameplay</a> •
  <a href="#python-api">Python API</a> •
  <a href="#development">Development</a> •
  <a href="#license">License</a>
</p>

---

**GitHub Profile RTS** is a terminal strategy game that reads a GitHub user's public profile and turns their repositories into a playable world. It runs with `curses`, works offline with generated data, and needs no game engine or browser.

> **Platform note:** the CLI requires `curses`. It exits early on Windows, where the module is not available.

<p align="center">
  <img src="./assets/github-profile-rts-game-demo.svg" alt="Terminal demo of a GitHub Profile RTS session" width="900">
</p>

<details>
<summary><strong>Text transcript</strong></summary>

```text
$ github-rts torvalds
[*] Fetching GitHub profile: torvalds ...
[ok] World generated: torvalds - 12 buildings, 30 starting gold
[*] Launching terminal RTS...

Wave:03  Gold:47  HP:88/120  Units:6
..B....B...S..e....B...S...e..
```

</details>

## What it does

- **Fetches a profile** - reads up to 30 recently updated, owner-owned repositories from the GitHub API.
- **Builds a world** - each repository becomes a building; stars set its HP and gold rate; public repository count sets starting gold.
- **Runs a real-time loop** - `curses` renders the map, buildings, soldiers, enemies, and HUD.
- **Spawns waves** - enemies get stronger each wave and target the nearest living building.
- **Falls back offline** - if the fetch fails, or no username is given, a random world is generated instead.
- **Restarts cleanly** - `R` generates a new world and returns to the game loop.

## Why

- **Fun** - a strategy game that lives in your terminal.
- **Visualization** - see a developer's repository set as a game world.
- **Learning** - explore profile data through gameplay instead of a plain API dump.
- **Party trick** - a quick, self-contained demo for a terminal session.

## How a profile becomes a world

```mermaid
%%{init: {"theme": "base", "themeVariables": {"background": "#0d1117", "primaryColor": "#11171d", "primaryTextColor": "#e6edf3", "primaryBorderColor": "#00ffcc", "lineColor": "#8b949e", "secondaryColor": "#1b242c", "tertiaryColor": "#0f171c"}}}%%
flowchart LR
    A["GitHub username"] --> B["GET /users/:user"]
    B --> C["GET /users/:user/repos"]
    C --> D["Repository to Building"]
    D --> E["Stars to HP and gold rate"]
    E --> F["curses game loop"]
    A -. missing or failed .-> G["Random offline world"]
    G --> F
    F --> H["Wave attacks"]
    H --> I["Win by surviving and upgrading"]
```

## Install

### Requirements

| Requirement | Details |
|---|---|
| Python | 3.9+ |
| `curses` | Unix/macOS terminal support; not available on Windows |
| Network | Only for online profile mode; offline mode is local |

From PyPI:

```bash
pip install github-rts
```

From source:

```bash
git clone https://github.com/SaadEddine-ware/GitHub-profile-RTS-game.git
cd GitHub-profile-RTS-game
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
github-rts --help
```

## Quick start

```bash
# Play with a GitHub profile
github-rts torvalds

# Play with a generated world
github-rts --offline

# Show the CLI help and control summary
github-rts --help
```

If the profile request fails, the CLI prints a warning and starts an offline world instead.

## Controls

| Key | Action |
|---|---|
| `1`-`9` | Select building by number |
| `Space` | Recruit soldier at selected building (10 gold) |
| `B` | Upgrade selected building (level x 15 gold) |
| `S` | Send soldiers to a random building |
| `M` | Move soldiers to view center |
| `A` | Attack-move to nearest enemy |
| `Arrow keys` | Move camera |
| `P` | Pause/unpause |
| `Q` | Quit |
| `R` | Restart with a new world |

## Gameplay

### Buildings

- Each repository becomes a building with a name and language color.
- Buildings generate gold over time based on stars; higher levels generate more.
- Losing every building ends the run.

### Soldiers

- Recruit at a building for 10 gold.
- Soldiers auto-attack nearby enemies and move toward ordered positions.

### Enemies

- Waves spawn on a timer and scale with the wave number.
- Enemies target the nearest living building.

### Upgrades

- Upgrade cost is `level x 15` gold.
- Maximum level is 5.
- Each upgrade increases gold generation and adds HP.

## Language colors

The renderer maps common languages to terminal colors, including Python, JavaScript, TypeScript, Go, Rust, Java, C/C++, Ruby, Shell, Kotlin, Swift, and Dart. Unknown languages use the default color.

## Python API

```python
from github_rts.world import generate_world

world = generate_world(username="torvalds")
# or
world = generate_world(offline=True)

# Access world data
print(world["player"])
print(len(world["buildings"]))
print(world["gold"])
```

## Behavior notes

- Online mode requests up to 30 repositories sorted by update time.
- Star counts are capped at 10 when creating buildings.
- Starting gold is `max(30, public_repos * 2)` for online worlds and 100 for generated worlds.
- The CLI validates usernames before calling GitHub and falls back offline on invalid or failed requests.
- Keyboard input is read by `curses`; run the game in a real terminal rather than a non-interactive pipe.

## Troubleshooting

<details>
<summary><strong>"curses required (not available on Windows)"</strong></summary>

Run the game on Linux or macOS, or inside a POSIX-compatible terminal environment that provides `curses`. Windows native Python is not supported by this CLI.

</details>

<details>
<summary><strong>"Failed to fetch username, falling back to offline"</strong></summary>

Check the username, network access to `api.github.com`, and any proxy/firewall rules. The game still starts with a generated world.

</details>

<details>
<summary><strong>Display looks wrong or keys do nothing</strong></summary>

Use a terminal with a reasonably large window, enable arrow-key input, and avoid running the command through a non-interactive shell.

</details>

## Development

```bash
git clone https://github.com/SaadEddine-ware/GitHub-profile-RTS-game.git
cd GitHub-profile-RTS-game
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m pytest -q
```

Layout:

```text
src/github_rts/
  entities.py  Building, Soldier, Enemy
  world.py     GitHub API and world generation
  game.py      Game loop, rendering, input
  cli.py       Command-line entry point
tests/         Entity and world tests
```

## License

GPL-3.0-or-later. See the license declaration in [pyproject.toml](pyproject.toml).
