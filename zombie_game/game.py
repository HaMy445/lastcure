"""
game.py — Side-scrolling defense game loop.

Layout:
  • Parallax background scrolls automatically (Level1).
  • Player stands fixed on the left, arm rotates to aim.
  • Zombies march in from the right; player shoots them.
  • OPEN_HAND (5 fingers) → throws a grenade (AoE).
  • Boss wave at round 4; defeat all → LEVEL CLEAR.
"""

import sys
import math
import os
import pygame
import cv2
from gesture_controller import GestureController
from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS, TITLE,
    GROUND_Y, PLAYER_X,
    WHITE, BLACK, RED, GREEN, YELLOW, GRAY,
)
from entities.player import Player
from entities.weapon import Weapon
from entities.zombie import TheBrute
from levels.level1 import Level1
from levels.level2 import Level2
from levels.level3 import Level3
import save_manager

# ── Nhạc nền cho từng level ─────────────────────────────────────────────
_SOUNDS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "assets", "sounds", "sounds_level")
_LEVEL_MUSIC = {
    1: os.path.join(_SOUNDS_DIR, "villatic_music-plants-vs-zombies-halloween-spooky-orchestral-music-256814.mp3"),
    2: os.path.join(_SOUNDS_DIR, "diamond_tunes-spectral-resonance-1m30sec-286726.mp3"),
    3: os.path.join(_SOUNDS_DIR, "emmraan-cool-adventure-cinematic-dark-and-fun-242233.mp3"),
}


def _play_level_music(level_num: int):
    """Phát nhạc nền cho level tương ứng."""
    path = _LEVEL_MUSIC.get(level_num)
    if not path:
        return
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        pygame.mixer.music.load(path)
        pygame.mixer.music.set_volume(0.4)
        pygame.mixer.music.play(-1, fade_ms=2000)  # loop vô hạn, fade-in 2s
    except Exception as e:
        print(f"[Level Music] Không thể phát: {e}")


def _stop_level_music():
    """Dừng nhạc level với fade-out."""
    try:
        pygame.mixer.music.fadeout(800)
    except Exception:
        pass


# ═══════════════════════════════════════════════════════════════════════════
#  HUD helpers
# ═══════════════════════════════════════════════════════════════════════════

_font_cache: dict = {}

def _font(size: int, bold: bool = False) -> pygame.font.Font:
    key = (size, bold)
    if key not in _font_cache:
        _font_cache[key] = pygame.font.SysFont("consolas", size, bold=bold)
    return _font_cache[key]


def draw_hud(surface: pygame.Surface, player: Player, level: Level1,
             mx: int, my: int, grenade_ready: bool):
    sw, sh = surface.get_size()

    # ── Health bar (bottom-left) ──────────────────────────────────
    bar_w, bar_h = 240, 22
    bx, by = 20, sh - 54
    ratio = max(0.0, player.health / player.max_health)
    col = (60, 220, 80) if ratio > 0.5 else (240, 200, 20) if ratio > 0.25 else (220, 40, 30)
    pygame.draw.rect(surface, (25, 25, 25), (bx-2, by-2, bar_w+4, bar_h+4), border_radius=4)
    pygame.draw.rect(surface, col,         (bx,   by,   int(bar_w*ratio), bar_h), border_radius=3)
    pygame.draw.rect(surface, (160,160,160),(bx-2, by-2, bar_w+4, bar_h+4), 2, border_radius=4)
    surface.blit(_font(14, True).render(f"HP  {player.health}/{player.max_health}", True, WHITE),
                 (bx+4, by+2))

    # ── Weapon / Ammo (bottom-right) ──────────────────────────────
    wpn = player.weapon
    surface.blit(_font(18, True).render(wpn.name, True, (180, 200, 255)), (sw-210, sh-68))
    surface.blit(_font(16).render(wpn.ammo_display, True, YELLOW),         (sw-210, sh-44))
    if wpn.is_reloading:
        rb_w = 170
        pygame.draw.rect(surface, (50,50,50),   (sw-210, sh-24, rb_w, 6), border_radius=2)
        pygame.draw.rect(surface, (80,180,255), (sw-210, sh-24, int(rb_w*wpn.reload_progress), 6), border_radius=2)

    # ── Grenade / OPEN_HAND skill ─────────────────────────────────
    cd_ratio = player.grenade_cooldown_ratio
    gx, gy = 20, by - 48
    pygame.draw.rect(surface, (40, 30, 20), (gx, gy, 48, 36), border_radius=6)
    fill_col   = (80, 200, 80) if cd_ratio == 0.0 else (80, 80, 80)
    pygame.draw.rect(surface, fill_col, (gx+2, gy+2, int(44*(1-cd_ratio)), 32), border_radius=5)
    pygame.draw.rect(surface, (200,140,60), (gx, gy, 48, 36), 2, border_radius=6)
    surface.blit(_font(11, True).render("GRENADE", True, WHITE), (gx+1, gy+11))
    if cd_ratio > 0.0:
        cd_s = player.GRENADE_COOLDOWN // 1000
        remaining = int(cd_ratio * cd_s) + 1
        surface.blit(_font(11).render(f"{remaining}s", True, (200,200,200)), (gx+14, gy+22))

    # ── Weapon slots (bottom-centre) ──────────────────────────────
    slot_y = sh - 66
    total_slot_w = len(player.weapons) * 58
    slot_x_start = (sw - total_slot_w) // 2
    for i, w in enumerate(player.weapons):
        rx = slot_x_start + i * 58
        sel = (i == player._weapon_idx)
        border_col = (255, 215, 60) if sel else (90, 90, 90)
        pygame.draw.rect(surface, (45,45,55) if sel else (25,25,32), (rx, slot_y, 52, 52), border_radius=7)
        pygame.draw.rect(surface, border_col,                         (rx, slot_y, 52, 52), 2, border_radius=7)
        surface.blit(_font(11).render(w.name[:5], True, WHITE), (rx+4, slot_y+4))
        surface.blit(_font(20, True).render(str(i+1), True, border_col), (rx+17, slot_y+24))

    # ── Score + Wave (top) ────────────────────────────────────────
    surface.blit(_font(20, True).render(f"Score: {player.score}", True, (255,215,0)), (sw-220, 14))
    if hasattr(level, 'get_status_text'):
        wave_str = level.get_status_text()
    else:
        wave_str = f"Wave {level.current_wave}" if level.wave_active else (
                   "LEVEL CLEAR!" if level.level_complete else "Preparing…")
    surface.blit(_font(18, True).render(wave_str, True, (180,255,180)), (20, 14))

    # ── Crosshair ─────────────────────────────────────────────────
    pygame.draw.circle(surface, (255,255,255), (mx, my), 13, 1)
    pygame.draw.circle(surface, (255,60,60),   (mx, my), 3)
    for dx, dy in [(-18,0),(18,0),(0,-18),(0,18)]:
        ex = mx + dx; ey = my + dy
        pygame.draw.line(surface, (255,255,255), (mx+dx//3, my+dy//3), (ex, ey))


def draw_zombie_bars(surface: pygame.Surface, zombies: pygame.sprite.Group):
    """Mini health bar floating above each zombie's head."""
    for z in zombies:
        if not getattr(z, '_alive', False) or getattr(z, '_dying', False):
            continue
        if getattr(z, 'show_boss_bar', False):
            continue
        bar_w = 38
        bar_h = 5
        ratio = max(0.0, z.health / z.max_health)
        zx = z.rect.centerx - bar_w // 2
        zy = z.rect.top - 10
        pygame.draw.rect(surface, (60, 10, 10), (zx, zy, bar_w, bar_h))
        pygame.draw.rect(surface, (30, 200, 40), (zx, zy, int(bar_w * ratio), bar_h))


def draw_grenade_shockwave(surface: pygame.Surface, cx: int, cy: int, radius: int):
    """Flash ring showing grenade explosion."""
    if radius > 0:
        r = max(1, min(radius, 220))
        s = pygame.Surface((r*2, r*2), pygame.SRCALPHA)
        pygame.draw.circle(s, (255, 200, 80, max(0, 180 - r)), (r, r), r, 4)
        surface.blit(s, (cx - r, cy - r))


def _overlay(surface: pygame.Surface, title: str, sub: str, color):
    ov = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    ov.fill((0, 0, 0, 185))
    surface.blit(ov, (0, 0))
    cx = surface.get_width() // 2
    tf = _font(60, True).render(title, True, color)
    sf = _font(22).render(sub,   True, WHITE)
    surface.blit(tf, tf.get_rect(center=(cx, surface.get_height() // 2 - 32)))
    surface.blit(sf, sf.get_rect(center=(cx, surface.get_height() // 2 + 44)))


def draw_camera_pip(surface: pygame.Surface, frame_bgr, gesture: str, font_fn):
    """Draw webcam PIP in the bottom-left corner (below player)."""
    frame_rgb  = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    fh, fw     = frame_rgb.shape[:2]
    pip_w      = 220
    pip_h      = int(fh * pip_w / fw)
    frame_small = cv2.resize(frame_rgb, (pip_w, pip_h))
    surf = pygame.image.frombuffer(frame_small.flatten(), (pip_w, pip_h), 'RGB')
    px = 16
    py = SCREEN_HEIGHT - pip_h - 90
    surface.blit(surf, (px, py))
    pygame.draw.rect(surface, (200, 200, 200), (px, py, pip_w, pip_h), 2)
    if gesture not in ("NONE", ""):
        g_col = {
            "FINGER_GUN":  (255, 80, 80),
            "SHOTGUN_SHOOT": (255, 140, 80),
            "TWO_FINGERS": (80, 200, 255),
            "ONE_FINGER":  (80, 200, 255),
            "FIST":        (80, 160, 255),
        }.get(gesture, (200, 200, 200))
        surface.blit(font_fn(14, True).render(f"✦ {gesture}", True, g_col), (px, py - 22))


# ═══════════════════════════════════════════════════════════════════════════
#  Main
# ═══════════════════════════════════════════════════════════════════════════

def main(start_level: int = 1):
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN)
    pygame.display.set_caption(TITLE)
    clock  = pygame.time.Clock()
    pygame.mouse.set_visible(False)

    # ── Level ─────────────────────────────────────────────────────
    if start_level == 3:
        level = Level3()
        next_level = None  # no level 4 yet
    elif start_level == 2:
        level = Level2()
        next_level = 3
    else:
        level = Level1()
        next_level = 2

    # ── Sprite groups ─────────────────────────────────────────────
    all_sprites = pygame.sprite.Group()
    bullets     = pygame.sprite.Group()
    zombies     = pygame.sprite.Group()

    # ── Player ────────────────────────────────────────────────────
    # Use unlocked weapons from save, filtered by level's allowed list
    save_data = save_manager.load()
    unlocked = save_data["unlocked_weapons"]
    if start_level == 3:
        weapons_for_level = ["AK"]  # enforce AK-only for level 3
    else:
        weapons_for_level = [w for w in level.allowed_weapons if w in unlocked]
    if not weapons_for_level:
        weapons_for_level = ["Pistol"]  # Always have at least pistol
    player = Player(bullets, allowed_weapons=weapons_for_level)
    if start_level == 2:
        # Level 2 gameplay: start directly with shotgun.
        player.switch_weapon_by_name("Shotgun")
    elif start_level == 3:
        # Level 3: AK-only — chọn AK rõ ràng (giống màn 2 chọn shotgun).
        player.switch_weapon_by_name("AK")
    all_sprites.add(player)
    
    # Gold earned this round
    gold_earned = 0

    # ── Gesture / Webcam ──────────────────────────────────────────
    cap = cv2.VideoCapture(0)
    use_gesture = cap.isOpened()
    controller  = GestureController() if use_gesture else None
    last_switch_time = 0
    _frame = None   # last captured webcam frame

    # ── State ─────────────────────────────────────────────────────
    game_over   = False
    victory     = False
    gesture     = "NONE"
    mx, my      = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2

    # Grenade FX
    _grenade_fx_pos    = None
    _grenade_fx_start  = 0
    GRENADE_FX_DURATION = 400  # ms

    # Start first wave
    level.start_next_wave(all_sprites, zombies)

    # ── Phát nhạc nền level ─────────────────────────────────────────
    _play_level_music(start_level)

    # ══════════════════════════════════════════════════════════════
    running = True
    while running:
        dt = clock.tick(FPS)

        # ── Events ────────────────────────────────────────────────
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                if event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    player.switch_weapon(event.key - pygame.K_1)
                if event.key == pygame.K_r:
                    player.reload()
                if event.key == pygame.K_g:
                    thrown = player.throw_grenade(zombies)
                    if thrown:
                        _grenade_fx_pos   = (int(player.pos.x + 150), int(player.pos.y - 40))
                        _grenade_fx_start = pygame.time.get_ticks()
                if event.key == pygame.K_RETURN and (game_over or victory):
                    cap.release()
                    if game_over:
                        return main(start_level=start_level)  # Retry same level
                    if victory and next_level is not None:
                        return main(start_level=next_level)
                    return "menu"
                if event.key == pygame.K_ESCAPE and (game_over or victory):
                    cap.release()
                    return "menu"

        if game_over or victory:
            # Draw frozen frame then overlay
            screen.fill(BLACK)
            level.draw_background(screen)
            level.draw_ground_line(screen)
            for spr in sorted(all_sprites, key=lambda s: s.rect.centery):
                if hasattr(spr, 'draw'):
                    spr.draw(screen)
                else:
                    screen.blit(spr.image, spr.rect)
            if game_over:
                msg = f"Score: {player.score}  |  Gold: +{gold_earned}"
                msg2 = "ENTER: Retry  |  ESC: Menu"
            elif next_level is not None:
                msg = f"Score: {player.score}  |  Gold: +{gold_earned}"
                msg2 = f"ENTER: Level {next_level}  |  ESC: Menu (Shop)"
            else:
                msg = f"Score: {player.score}  |  Gold: +{gold_earned}"
                msg2 = "ENTER / ESC: Menu"
            _overlay(screen, "YOU DIED" if game_over else "LEVEL CLEAR!",
                     msg, RED if game_over else GREEN)
            # Second line hint
            hint = _font(18).render(msg2, True, (200, 200, 200))
            screen.blit(hint, hint.get_rect(center=(screen.get_width() // 2,
                                                     screen.get_height() // 2 + 80)))
            pygame.mouse.set_visible(True)
            pygame.display.flip()
            continue

        # ── Gesture input ─────────────────────────────────────────
        is_shooting = pygame.mouse.get_pressed()[0]
        shot_from_gesture = False
        gesture     = "NONE"

        if use_gesture:
            ok, _frame = cap.read()
            if ok:
                _frame = cv2.flip(_frame, 1)
                _frame, gesture, hand_center = controller.get_gesture(_frame)

                # Move crosshair with palm position
                if hand_center:
                    mx = int(hand_center[0] * SCREEN_WIDTH)
                    my = int(hand_center[1] * SCREEN_HEIGHT)

                if gesture == "FIST":
                    player.reload()
                    # Chặn chuột vẫn bắn khi nạp; dừng SFX súng (clip dài / AK) ngay khi nắm tay.
                    Weapon.stop_gun_sfx()
                    is_shooting = False
                    shot_from_gesture = False
                elif gesture in ("SHOTGUN_SHOOT", "TWO_FINGERS", "FINGER_GUN"):
                    # Unified fire gestures for all levels:
                    # - two-finger pose (with/without thumb-up) and finger-gun.
                    is_shooting = True
                    shot_from_gesture = True
                # Gesture-based weapon switching removed to avoid conflicts with
                # fire gestures across levels.

        # Keyboard fallbacks
        keys = pygame.key.get_pressed()
        if not use_gesture:
            mx, my = pygame.mouse.get_pos()

        # ── Auto-aim: snap crosshair to nearest zombie head ───────
        snap_range = 120
        best_z, best_dist = None, snap_range
        for z in zombies:
            if z.is_alive() and not getattr(z, '_dying', False):
                cx_z = z.rect.centerx
                cy_z = z.rect.top + 14
                dist = math.hypot(cx_z - mx, cy_z - my)
                if dist < best_dist:
                    best_dist = dist
                    best_z    = z
        if best_z:
            mx = best_z.rect.centerx
            my = best_z.rect.top + 14
            if not use_gesture:
                is_shooting = True  # Keep legacy auto-shoot for non-gesture mode

        # Aim player arm
        player.aim_at_screen(mx, my)

        # Shoot
        if is_shooting:
            should_play_sound = (shot_from_gesture if use_gesture else True)
            fire_gesture = gesture if shot_from_gesture else None
            fired = player.shoot(play_sound=should_play_sound, fire_gesture=fire_gesture)
            # Hết đạn + vẫn cố bắn (camera): không phát mới; cắt tail clip nếu còn trên kênh súng.
            if (
                use_gesture
                and not fired
                and player.weapon.current_ammo <= 0
                and not player.weapon.is_reloading
            ):
                Weapon.stop_gun_sfx()

        # ── Update ────────────────────────────────────────────────
        player.update()
        level.update_background()

        for z in list(zombies):
            z.update(player)

        bullets.update()

        # Bullet ↔ zombie collision
        for bullet in list(bullets):
            hits = pygame.sprite.spritecollide(bullet, zombies, False)
            for z in hits:
                if z.is_alive() and not getattr(z, '_dying', False):
                    direction = bullet.direction if hasattr(bullet, 'direction') else pygame.math.Vector2(-1, 0)
                    z.take_damage(bullet.damage, direction)
                    bullet.kill()
                    if not z.is_alive():
                        player.add_score(z._score_value)
                        # Gold drop: 10 per normal, 50 per boss
                        gold_drop = 50 if z._score_value >= 1000 else 10
                        gold_earned += gold_drop
                        save_manager.add_gold(gold_drop)
                    break

        # Wave management
        if level.check_wave_clear(zombies):
            if level.level_complete:
                victory = True
                # Update highest level
                if start_level == 1:
                    save_manager.set_highest_level(2)
                elif start_level == 2:
                    save_manager.set_highest_level(3)
                elif start_level == 3:
                    save_manager.set_highest_level(4)
        level.maybe_start_next_wave(all_sprites, zombies)

        # Death check
        if not player.is_alive():
            game_over = True

        # ── Draw ──────────────────────────────────────────────────
        screen.fill((8, 8, 16))

        # Background parallax layers
        level.draw_background(screen)
        level.draw_ground_line(screen)

        # Sprites sorted by y-depth
        for spr in sorted(all_sprites, key=lambda s: s.rect.centery):
            if hasattr(spr, 'draw'):
                spr.draw(screen)
            else:
                screen.blit(spr.image, spr.rect)
                
        # Draw bullets
        bullets.draw(screen)

        # Zombie health bars
        draw_zombie_bars(screen, zombies)

        # Grenade FX ring
        if _grenade_fx_pos:
            elapsed = pygame.time.get_ticks() - _grenade_fx_start
            if elapsed < GRENADE_FX_DURATION:
                r = int((elapsed / GRENADE_FX_DURATION) * player.GRENADE_RADIUS)
                draw_grenade_shockwave(screen, *_grenade_fx_pos, r)
            else:
                _grenade_fx_pos = None

        # HUD & overlays
        draw_hud(screen, player, level, mx, my,
                 player.grenade_cooldown_ratio == 0.0)
        level.draw_wave_message(screen)
        level.draw_boss_bar(screen)

        # Camera PIP
        if use_gesture and _frame is not None:
            draw_camera_pip(screen, _frame, gesture, _font)

        pygame.display.flip()

    cap.release()
    _stop_level_music()
    return "menu"  # Return to menu after game ends


def app():
    """Top-level app loop: Menu → Play/Story/Shop/Quit."""
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN)
    pygame.display.set_caption(TITLE)

    from ui.menu import run_menu, run_story, run_howtoplay
    from ui.shop import run_shop

    while True:
        choice = run_menu(screen)

        if choice == "play":
            from ui.level_select import run_level_select
            selected_level = run_level_select(screen)
            if selected_level != "menu":
                main(start_level=selected_level)
        elif choice == "story":
            run_story(screen)
        elif choice == "how to play":
            run_howtoplay(screen)
        elif choice == "shop":
            run_shop(screen)
        elif choice == "quit":
            pygame.quit()
            sys.exit()


if __name__ == "__main__":
    app()
