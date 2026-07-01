"""Command-line interface for github-rts."""

from __future__ import annotations

import argparse
import sys
import time

try:
    import curses
except ImportError:
    curses = None  # type: ignore

from github_rts import __version__
from github_rts.game import play
from github_rts.world import generate_world


def main(argv: list[str] | None = None) -> int:
    """Main entry point for the `github-rts` CLI command."""
    if not curses:
        print("[!] curses required (not available on Windows)")
        return 1

    parser = argparse.ArgumentParser(
        prog="github-rts",
        description="GitHub Profile RTS — Terminal strategy game",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
Controls:
  1-9    Select building (by number)
  Space  Recruit soldier at selected building
  B      Upgrade selected building
  Arrows Move camera
  S      Send soldiers to random building
  M      Move soldiers to view center
  A      Attack-move to nearest enemy
  P      Pause
  Q      Quit
  R      Restart
""",
    )
    parser.add_argument("username", nargs="?", default=None, help="GitHub username")
    parser.add_argument("--offline", action="store_true", help="Play with generated world")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    args = parser.parse_args(argv)

    if not args.offline and args.username:
        print(f"[*] Fetching GitHub profile: {args.username} ...")
        world = generate_world(username=args.username)
        if not world:
            print(f"[!] Failed to fetch {args.username}, falling back to offline")
            world = generate_world(offline=True)
    else:
        world = generate_world(offline=True)
        if world:
            print(f"[*] Generated offline world for {world['player']}")

    if not world:
        print("[!] Could not generate world")
        return 1

    print(
        f"[✓] World generated: {world['player']} — "
        f"{len(world['buildings'])} buildings, "
        f"{int(world['gold'])} starting gold"
    )
    print("[*] Launching terminal RTS...")
    time.sleep(1)

    restart = True
    while restart:
        restart = curses.wrapper(lambda s: play(s, world))
        if restart:
            world = generate_world(offline=True)
            if world:
                print(f"[*] New world: {world['player']}")
            time.sleep(0.5)

    return 0


if __name__ == "__main__":
    sys.exit(main())
