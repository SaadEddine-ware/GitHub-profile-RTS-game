#!/usr/bin/env python3
"""GitHub Profile RTS — Real-Time Strategy game in your terminal.

Fetches a GitHub profile and turns repos into buildings, stars into gold,
and waves of issues attack your codebase. Build soldiers, upgrade buildings,
survive the waves.

Usage:
  python3 github_rts.py                    Play with default (your own profile?)
  python3 github_rts.py <username>          Play as a GitHub user
  python3 github_rts.py --offline           Play with generated fake profile
"""

import json
import math
import os
import random
import sys
import time
import textwrap
import threading
import argparse
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError

try:
    import curses
except ImportError:
    print("[!] curses required (not available on Windows)")
    sys.exit(1)

CACHE_FILE = Path.home() / '.github_rts_cache.json'
WORLD_W = 120
WORLD_H = 40

LANG_COLORS = {
    'python': 4, 'javascript': 3, 'typescript': 6, 'html': 2,
    'css': 5, 'java': 3, 'go': 6, 'rust': 3, 'c': 5, 'cpp': 5,
    'ruby': 1, 'shell': 7, 'kotlin': 6, 'swift': 3, 'dart': 6,
}


class Building:
    def __init__(self, x, y, name, stars=0, lang=''):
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

    def update(self, dt):
        if not self.alive:
            return
        self.gold_acc += self.gold_rate * dt
        if self.hit_flash > 0:
            self.hit_flash -= dt

    def collect_gold(self):
        g = int(self.gold_acc)
        self.gold_acc -= g
        return g


class Soldier:
    def __init__(self, x, y):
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
        self.enemy_target = None

    def update(self, dt, enemies):
        if not self.alive:
            return
        self.phase += dt * 4
        if self.cooldown > 0:
            self.cooldown -= dt

        nearest = None
        near_d = 15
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
                    self.enemy_target.flash = 0.05
                    if self.enemy_target.hp <= 0:
                        self.enemy_target.alive = False
            else:
                a = math.atan2(self.enemy_target.y - self.y,
                               self.enemy_target.x - self.x)
                self.x += math.cos(a) * self.speed * dt
                self.y += math.sin(a) * self.speed * dt
        elif dist(self.x, self.y, self.target_x, self.target_y) > 1:
            a = math.atan2(self.target_y - self.y,
                           self.target_x - self.x)
            self.x += math.cos(a) * self.speed * dt
            self.y += math.sin(a) * self.speed * dt


class Enemy:
    def __init__(self, x, y, wave):
        self.x = x
        self.y = y
        self.r = 1 + wave * 0.15
        self.hp = 8 + wave * 3
        self.max_hp = self.hp
        self.speed = 3 + wave * 0.15
        self.damage = 2 + wave * 0.5
        self.alive = True
        self.hit_flash = 0.0
        self.target = None

    def update(self, dt, buildings):
        if not self.alive:
            return
        if self.hit_flash > 0:
            self.hit_flash -= dt
        if not self.target or not self.target.alive:
            nearest = None
            near_d = float('inf')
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
                a = math.atan2(self.target.y - self.y,
                               self.target.x - self.x)
                self.x += math.cos(a) * self.speed * dt
                self.y += math.sin(a) * self.speed * dt


def dist(x1, y1, x2, y2):
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)


def fetch_github_profile(username):
    if not username:
        return None
    headers = {'User-Agent': 'GitHubRTS/1.0'}
    try:
        req = Request(f'https://api.github.com/users/{username}',
                      headers=headers)
        with urlopen(req, timeout=10) as r:
            user = json.loads(r.read().decode())
        req2 = Request(
            f'https://api.github.com/users/{username}/repos'
            '?per_page=30&sort=updated&type=owner',
            headers=headers)
        with urlopen(req2, timeout=10) as r:
            repos = json.loads(r.read().decode())
        return user, repos
    except (HTTPError, URLError, json.JSONDecodeError, OSError) as e:
        return None


def generate_world(username=None, offline=False):
    if offline or not username:
        num = random.randint(6, 15)
        buildings = []
        for i in range(num):
            x = 5 + random.randint(0, WORLD_W - 15)
            y = 5 + random.randint(0, WORLD_H - 8)
            name = random.choice([
                'my-project', 'awesome-tool', 'dotfiles', 'blog',
                'api-server', 'cli-app', 'website', 'scripts',
                'learning', 'config', 'docker-setup', 'landing-page',
                'sdk', 'plugin', 'tutorial', 'game', 'bot',
                'scraper', 'dashboard', 'lib'
            ])
            stars = random.randint(0, 20)
            lang = random.choice(list(LANG_COLORS.keys()))
            buildings.append(Building(x, y, name, stars, lang))
        return {
            'player': f'player_{random.randint(1000, 9999)}',
            'buildings': buildings,
            'gold': 100,
        }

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
        name = repo.get('name', 'unknown')[:14]
        stars = min(repo.get('stargazers_count', 0) or 0, 10)
        lang = repo.get('language', '').lower() or 'unknown'
        buildings.append(Building(x, y, name, stars, lang))
    return {
        'player': user.get('login', username),
        'buildings': buildings,
        'gold': max(30, user.get('public_repos', 0) * 2),
    }


def play(stdscr, world):
    curses.curs_set(0)
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_GREEN, -1)
    curses.init_pair(2, curses.COLOR_RED, -1)
    curses.init_pair(3, curses.COLOR_YELLOW, -1)
    curses.init_pair(4, curses.COLOR_CYAN, -1)
    curses.init_pair(5, curses.COLOR_MAGENTA, -1)
    curses.init_pair(6, curses.COLOR_BLUE, -1)
    curses.init_pair(7, curses.COLOR_WHITE, -1)

    h, w = stdscr.getmaxyx()
    view_w = min(WORLD_W, w - 2)
    view_h = min(WORLD_H, h - 5)
    cam_x, cam_y = 0, 0
    gold = world['gold']
    soldiers = []
    enemies = []
    wave = 0
    wave_timer = 0.0
    selected_building = None
    selected_soldiers = []
    paused = False
    game_over = False
    running = True
    particles = []

    for _ in range(min(len(world['buildings']), 5)):
        b = random.choice(world['buildings'])
        soldiers.append(Soldier(b.x + random.randint(-5, 5),
                                b.y + 3 + random.randint(0, 3)))

    def spawn_enemy_wave():
        nonlocal wave
        wave += 1
        count = min(2 + wave * 2, 25)
        cx = cam_x + view_w // 2
        cy = cam_y + view_h // 2
        spawned = 0
        attempts = 0
        while spawned < count and attempts < 200:
            attempts += 1
            a = random.random() * 6.28
            d = 12 + random.random() * 8
            ex = cx + math.cos(a) * d
            ey = cy + math.sin(a) * d
            if 1 < ex < WORLD_W - 1 and 1 < ey < WORLD_H - 1:
                enemies.append(Enemy(ex, ey, wave))
                spawned += 1
        return count

    def spawn_particles(x, y, color, count):
        for _ in range(count):
            particles.append({
                'x': x, 'y': y,
                'vx': (random.random() - 0.5) * 6,
                'vy': (random.random() - 0.5) * 6 - 2,
                'life': 0.3 + random.random() * 0.3,
                'max_life': 0.6,
                'color': color,
            })

    last_time = time.monotonic()

    while running:
        now = time.monotonic()
        dt = min(now - last_time, 0.05)
        last_time = now

        if dt > 0.1:
            dt = 0.016

        if not paused and not game_over:
            wave_timer += dt
            if wave_timer > 15 - min(wave * 0.5, 10):
                wave_timer = 0
                count = spawn_enemy_wave()

            for b in world['buildings']:
                b.update(dt)
                gold += b.collect_gold()

            for s in soldiers:
                s.update(dt, enemies)

            for e in enemies:
                e.update(dt, world['buildings'])

            for p in particles[:]:
                p['x'] += p['vx'] * dt
                p['y'] += p['vy'] * dt
                p['life'] -= dt
                p['vy'] += 3 * dt
                if p['life'] <= 0:
                    particles.remove(p)

            enemies[:] = [e for e in enemies if e.alive]
            soldiers[:] = [s for s in soldiers if s.alive]
            alive_buildings = [b for b in world['buildings'] if b.alive]
            if not alive_buildings:
                game_over = True

        stdscr.erase()
        h, w = stdscr.getmaxyx()
        view_w = min(WORLD_W, w - 2)
        view_h = min(WORLD_H, h - 5)

        # --- Render game world ---
        for by in range(view_h):
            for bx in range(view_w):
                wx = bx + cam_x
                wy = by + cam_y
                if 0 <= wx < WORLD_W and 0 <= wy < WORLD_H:
                    stdscr.addch(by, bx, ord(' '))
                else:
                    stdscr.addch(by, bx, ord('·'),
                                 curses.color_pair(7) | curses.A_DIM)

        # Draw buildings
        for b in world['buildings']:
            sx = b.x - cam_x
            sy = b.y - cam_y
            if 0 <= sx < view_w and 0 <= sy < view_h:
                color = LANG_COLORS.get(b.lang, 7) if curses.has_colors() else 7
                if b.hit_flash > 0:
                    color = 2
                icon = '■'
                try:
                    stdscr.addstr(sy, sx, icon,
                                  curses.color_pair(color) | curses.A_BOLD)
                except curses.error:
                    pass
                if b == selected_building:
                    try:
                        stdscr.addstr(sy, sx, '♦',
                                      curses.color_pair(3) | curses.A_BOLD)
                    except curses.error:
                        pass

        # Draw enemies
        for e in enemies:
            sx = int(e.x) - cam_x
            sy = int(e.y) - cam_y
            if 0 <= sx < view_w and 0 <= sy < view_h:
                ch = '◉'
                try:
                    stdscr.addstr(sy, sx, ch,
                                  curses.color_pair(2) | curses.A_BOLD)
                except curses.error:
                    pass
                # HP bar
                if e.hp < e.max_hp:
                    bar = '█' * max(0, min(view_w - sx, int(3 * e.hp / e.max_hp)))
                    if bar:
                        try:
                            stdscr.addstr(sy - 1, sx, bar,
                                          curses.color_pair(2))
                        except curses.error:
                            pass

        # Draw soldiers
        for s in soldiers:
            sx = int(s.x) - cam_x
            sy = int(s.y) - cam_y
            if 0 <= sx < view_w and 0 <= sy < view_h:
                ch = '●'
                color = 4 if s.enemy_target else 7
                try:
                    stdscr.addstr(sy, sx, ch,
                                  curses.color_pair(color) | curses.A_BOLD)
                except curses.error:
                    pass

        # Draw particles
        for p in particles:
            sx = int(p['x']) - cam_x
            sy = int(p['y']) - cam_y
            if 0 <= sx < view_w and 0 <= sy < view_h:
                alpha = max(0, p['life'] / p['max_life'])
                ch = '·'
                try:
                    stdscr.addstr(sy, sx, ch,
                                  curses.color_pair(3) | curses.A_DIM)
                except curses.error:
                    pass

        # --- HUD ---
        hud_y = view_h
        info = (f"  {world['player']}  "
                f"Gold:{int(gold)}  "
                f"Soldiers:{len(soldiers)}  "
                f"Buildings:{len([b for b in world['buildings'] if b.alive])}  "
                f"Wave:{wave}  "
                f"Enemies:{len(enemies)}  "
                f"{'PAUSED' if paused else ''}  "
                f"{'GAME OVER' if game_over else ''}")
        stdscr.addstr(hud_y, 0, f"  {'─' * min(w - 4, len(info) + 4)}")
        stdscr.addstr(hud_y + 1, 0, info, curses.color_pair(7) | curses.A_BOLD)

        # Building info
        if selected_building and selected_building.alive:
            b = selected_building
            info_text = (f"  {b.name}  Lv.{b.level}  ★{b.stars}  "
                         f"HP:{int(b.hp)}/{int(b.max_hp)}  "
                         f"Gold/s:{b.gold_rate:.1f}  "
                         f"[Space=recruit B=upgrade]")
            stdscr.addstr(hud_y + 2, 0, info_text[:w - 1],
                          curses.color_pair(3))
        else:
            stdscr.addstr(hud_y + 2, 0, "  [Click=select  Arrows=move  Space=recruit  B=upgrade  P=pause  Q=quit]",
                          curses.color_pair(7) | curses.A_DIM)

        # Controls hint at bottom
        stdscr.refresh()

        # --- Input ---
        key = stdscr.getch()

        if key == ord('q') or key == ord('Q'):
            running = False
            break
        if key == ord('p') or key == ord('P'):
            paused = not paused
            continue
        if game_over:
            if key == ord('r') or key == ord('R'):
                return True
            continue

        # Arrow key camera movement
        if key == curses.KEY_LEFT:
            cam_x = max(0, cam_x - 3)
        elif key == curses.KEY_RIGHT:
            cam_x = min(WORLD_W - view_w, cam_x + 3)
        elif key == curses.KEY_UP:
            cam_y = max(0, cam_y - 3)
        elif key == curses.KEY_DOWN:
            cam_y = min(WORLD_H - view_h, cam_y + 3)

        # Number keys to select buildings
        if ord('1') <= key <= ord('9'):
            idx = key - ord('1')
            buildings = [b for b in world['buildings'] if b.alive]
            if idx < len(buildings):
                selected_building = buildings[idx]
                cx = selected_building.x - view_w // 2
                cy = selected_building.y - view_h // 2
                cam_x = max(0, min(WORLD_W - view_w, cx))
                cam_y = max(0, min(WORLD_H - view_h, cy))

        # Space: recruit at selected building
        if key == ord(' '):
            if selected_building and selected_building.alive:
                cost = 10
                if gold >= cost:
                    gold -= cost
                    s = Soldier(selected_building.x + random.randint(-3, 3),
                                selected_building.y - 3)
                    soldiers.append(s)

        # B: upgrade selected building
        if key == ord('b') or key == ord('B'):
            if selected_building and selected_building.alive and selected_building.level < 5:
                cost = selected_building.level * 15
                if gold >= cost:
                    gold -= cost
                    selected_building.level += 1
                    selected_building.gold_rate *= 1.4
                    selected_building.max_hp += 15
                    selected_building.hp = selected_building.max_hp
                    spawn_particles(selected_building.x, selected_building.y, 3, 8)

        # S: select all soldiers and send to cursor area
        if key == ord('s') or key == ord('S'):
            buildings_alive = [b for b in world['buildings'] if b.alive]
            if buildings_alive:
                target = random.choice(buildings_alive)
                for s in soldiers:
                    s.target_x = target.x + random.randint(-5, 5)
                    s.target_y = target.y + random.randint(-3, 3)
                    s.enemy_target = None

        # M: move soldiers to view center
        if key == ord('m') or key == ord('M'):
            center_x = cam_x + view_w // 2
            center_y = cam_y + view_h // 2
            for s in soldiers:
                s.target_x = center_x + random.randint(-5, 5)
                s.target_y = center_y + random.randint(-3, 3)
                s.enemy_target = None

        # A: attack move — send soldiers to nearest enemy
        if key == ord('a') or key == ord('A'):
            if enemies:
                target = random.choice(enemies)
                for s in soldiers:
                    s.target_x = target.x
                    s.target_y = target.y

        # R: restart
        if key == ord('r') or key == ord('R'):
            return True

    return False


def main():
    parser = argparse.ArgumentParser(
        description='GitHub Profile RTS — Terminal strategy game',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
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
        """))
    parser.add_argument('username', nargs='?', default=None,
                        help='GitHub username to generate world from')
    parser.add_argument('--offline', action='store_true',
                        help='Generate a fake world without network')
    args = parser.parse_args()

    if not args.offline and args.username:
        print(f"[*] Fetching GitHub profile: {args.username} ...")
        world = generate_world(username=args.username)
        if not world:
            print(f"[!] Failed to fetch {args.username}, falling back to offline")
            world = generate_world(offline=True)
    elif args.offline or not args.username:
        world = generate_world(offline=True)
        print(f"[*] Generated offline world for {world['player']}")

    if not world:
        print("[!] Could not generate world")
        sys.exit(1)

    print(f"[✓] World generated: {world['player']} — "
          f"{len(world['buildings'])} buildings, "
          f"{int(world['gold'])} starting gold")
    print(f"[*] Launching terminal RTS...")
    time.sleep(1)

    restart = True
    while restart:
        restart = curses.wrapper(lambda s: play(s, world))
        if restart:
            world = generate_world(offline=True)
            print(f"[*] New world: {world['player']}")
            time.sleep(0.5)


if __name__ == '__main__':
    main()
