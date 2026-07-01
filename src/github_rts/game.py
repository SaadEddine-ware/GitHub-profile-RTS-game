"""Game loop, rendering, and input handling."""

from __future__ import annotations

import math
import random
import time

try:
    import curses
except ImportError:
    curses = None  # type: ignore

from github_rts.entities import Building, Enemy, Soldier, dist
from github_rts.world import LANG_COLORS, WORLD_W, WORLD_H


def play(stdscr: "curses.window", world: dict) -> bool:
    """Main game loop. Returns True if player wants to restart."""
    if not curses:
        return False

    curses.curs_set(0)
    curses.use_default_colors()
    for i, color in enumerate([
        curses.COLOR_GREEN, curses.COLOR_RED, curses.COLOR_YELLOW,
        curses.COLOR_CYAN, curses.COLOR_MAGENTA, curses.COLOR_BLUE,
        curses.COLOR_WHITE,
    ], 1):
        curses.init_pair(i, color, -1)

    h, w = stdscr.getmaxyx()
    view_w = min(WORLD_W, w - 2)
    view_h = min(WORLD_H, h - 5)
    cam_x, cam_y = 0, 0
    gold = world["gold"]
    soldiers: list[Soldier] = []
    enemies: list[Enemy] = []
    wave = 0
    wave_timer = 0.0
    selected_building: Building | None = None
    paused = False
    game_over = False
    running = True
    particles: list[dict] = []

    for _ in range(min(len(world["buildings"]), 5)):
        b = random.choice(world["buildings"])
        soldiers.append(Soldier(b.x + random.randint(-5, 5), b.y + 3 + random.randint(0, 3)))

    def spawn_enemy_wave() -> int:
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

    def spawn_particles(x: float, y: float, color: int, count: int) -> None:
        for _ in range(count):
            particles.append({
                "x": x, "y": y,
                "vx": (random.random() - 0.5) * 6,
                "vy": (random.random() - 0.5) * 6 - 2,
                "life": 0.3 + random.random() * 0.3,
                "max_life": 0.6,
                "color": color,
            })

    def safe_addstr(y: int, x: int, s: str, attr: int = 0) -> None:
        try:
            stdscr.addstr(y, x, s, attr)
        except curses.error:
            pass

    last_time = time.monotonic()

    while running:
        now = time.monotonic()
        dt = min(now - last_time, 0.05)
        last_time = now
        if dt > 0.1:
            dt = 0.016

        # --- Update ---
        if not paused and not game_over:
            wave_timer += dt
            if wave_timer > 15 - min(wave * 0.5, 10):
                wave_timer = 0
                spawn_enemy_wave()

            for b in world["buildings"]:
                b.update(dt)
                gold += b.collect_gold()

            for s in soldiers:
                s.update(dt, enemies)

            for e in enemies:
                e.update(dt, world["buildings"])

            for p in particles[:]:
                p["x"] += p["vx"] * dt
                p["y"] += p["vy"] * dt
                p["life"] -= dt
                p["vy"] += 3 * dt
                if p["life"] <= 0:
                    particles.remove(p)

            enemies[:] = [e for e in enemies if e.alive]
            soldiers[:] = [s for s in soldiers if s.alive]
            if not any(b.alive for b in world["buildings"]):
                game_over = True

        # --- Render ---
        stdscr.erase()
        h, w = stdscr.getmaxyx()
        view_w = min(WORLD_W, w - 2)
        view_h = min(WORLD_H, h - 5)

        for by in range(view_h):
            for bx in range(view_w):
                wx, wy = bx + cam_x, by + cam_y
                if 0 <= wx < WORLD_W and 0 <= wy < WORLD_H:
                    stdscr.addch(by, bx, ord(" "))
                else:
                    stdscr.addch(by, bx, ord("."), curses.color_pair(7) | curses.A_DIM)

        for b in world["buildings"]:
            sx, sy = b.x - cam_x, b.y - cam_y
            if 0 <= sx < view_w and 0 <= sy < view_h:
                color = LANG_COLORS.get(b.lang, 7) if curses.has_colors() else 7
                if b.hit_flash > 0:
                    color = 2
                safe_addstr(sy, sx, "\u25a0", curses.color_pair(color) | curses.A_BOLD)
                if b is selected_building:
                    safe_addstr(sy, sx, "\u2666", curses.color_pair(3) | curses.A_BOLD)

        for e in enemies:
            sx, sy = int(e.x) - cam_x, int(e.y) - cam_y
            if 0 <= sx < view_w and 0 <= sy < view_h:
                safe_addstr(sy, sx, "\u25c9", curses.color_pair(2) | curses.A_BOLD)
                if e.hp < e.max_hp:
                    bar_len = max(0, min(view_w - sx, int(3 * e.hp / e.max_hp)))
                    if bar_len:
                        safe_addstr(sy - 1, sx, "\u2588" * bar_len, curses.color_pair(2))

        for s in soldiers:
            sx, sy = int(s.x) - cam_x, int(s.y) - cam_y
            if 0 <= sx < view_w and 0 <= sy < view_h:
                color = 4 if s.enemy_target else 7
                safe_addstr(sy, sx, "\u25cf", curses.color_pair(color) | curses.A_BOLD)

        for p in particles:
            sx, sy = int(p["x"]) - cam_x, int(p["y"]) - cam_y
            if 0 <= sx < view_w and 0 <= sy < view_h:
                safe_addstr(sy, sx, ".", curses.color_pair(3) | curses.A_DIM)

        # --- HUD ---
        hud_y = view_h
        alive_b = sum(1 for b in world["buildings"] if b.alive)
        info = (f"  {world['player']}  "
                f"Gold:{int(gold)}  "
                f"Soldiers:{len(soldiers)}  "
                f"Buildings:{alive_b}  "
                f"Wave:{wave}  "
                f"Enemies:{len(enemies)}  "
                f"{'PAUSED' if paused else ''}  "
                f"{'GAME OVER' if game_over else ''}")
        safe_addstr(hud_y, 0, f"  {'─' * min(w - 4, len(info) + 4)}")
        safe_addstr(hud_y + 1, 0, info, curses.color_pair(7) | curses.A_BOLD)

        if selected_building and selected_building.alive:
            b = selected_building
            info_text = (f"  {b.name}  Lv.{b.level}  *{b.stars}  "
                         f"HP:{int(b.hp)}/{int(b.max_hp)}  "
                         f"Gold/s:{b.gold_rate:.1f}  "
                         f"[Space=recruit B=upgrade]")
            safe_addstr(hud_y + 2, 0, info_text[:w - 1], curses.color_pair(3))
        else:
            safe_addstr(hud_y + 2, 0,
                        "  [1-9=select  Space=recruit  B=upgrade  Arrows=move  P=pause  Q=quit]",
                        curses.color_pair(7) | curses.A_DIM)

        stdscr.refresh()

        # --- Input ---
        key = stdscr.getch()

        if key in (ord("q"), ord("Q")):
            running = False
            break
        if key in (ord("p"), ord("P")):
            paused = not paused
            continue
        if game_over:
            if key in (ord("r"), ord("R")):
                return True
            continue

        if key == curses.KEY_LEFT:
            cam_x = max(0, cam_x - 3)
        elif key == curses.KEY_RIGHT:
            cam_x = min(WORLD_W - view_w, cam_x + 3)
        elif key == curses.KEY_UP:
            cam_y = max(0, cam_y - 3)
        elif key == curses.KEY_DOWN:
            cam_y = min(WORLD_H - view_h, cam_y + 3)

        if ord("1") <= key <= ord("9"):
            idx = key - ord("1")
            alive = [b for b in world["buildings"] if b.alive]
            if idx < len(alive):
                selected_building = alive[idx]
                cx = selected_building.x - view_w // 2
                cy = selected_building.y - view_h // 2
                cam_x = max(0, min(WORLD_W - view_w, cx))
                cam_y = max(0, min(WORLD_H - view_h, cy))

        if key == ord(" "):
            if selected_building and selected_building.alive:
                cost = 10
                if gold >= cost:
                    gold -= cost
                    soldiers.append(Soldier(
                        selected_building.x + random.randint(-3, 3),
                        selected_building.y - 3,
                    ))

        if key in (ord("b"), ord("B")):
            if selected_building and selected_building.alive and selected_building.level < 5:
                cost = selected_building.level * 15
                if gold >= cost:
                    gold -= cost
                    selected_building.level += 1
                    selected_building.gold_rate *= 1.4
                    selected_building.max_hp += 15
                    selected_building.hp = selected_building.max_hp
                    spawn_particles(selected_building.x, selected_building.y, 3, 8)

        if key in (ord("s"), ord("S")):
            alive = [b for b in world["buildings"] if b.alive]
            if alive:
                target = random.choice(alive)
                for s in soldiers:
                    s.target_x = target.x + random.randint(-5, 5)
                    s.target_y = target.y + random.randint(-3, 3)
                    s.enemy_target = None

        if key in (ord("m"), ord("M")):
            center_x = cam_x + view_w // 2
            center_y = cam_y + view_h // 2
            for s in soldiers:
                s.target_x = center_x + random.randint(-5, 5)
                s.target_y = center_y + random.randint(-3, 3)
                s.enemy_target = None

        if key in (ord("a"), ord("A")):
            if enemies:
                target = random.choice(enemies)
                for s in soldiers:
                    s.target_x = target.x
                    s.target_y = target.y

        if key in (ord("r"), ord("R")):
            return True

    return False
