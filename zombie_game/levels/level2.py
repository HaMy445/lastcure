"""
level2.py — "Hospital of the Damned" — Side-scrolling version.

Level 2 mechanics:
  - 2 minutes (120s) survival
  - Boss spawns at 90s (30s remaining)
  - Harder zombie spawn schedule: faster and more numerous
  - Allowed weapons: Pistol + Shotgun
  - Background drawn with a dark hospital/red-tinted palette (procedural fallback)
"""

import random
import pygame
import os

from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT, GROUND_Y,
)
from entities.zombie import Zombie, FastZombie, TheBrute, _IMG_ZOMBIE_BOSS1
import os as _os
_ASSETS_ZOMBIE = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),
                               "assets", "images", "zombie")
_IMG_BOSS_LV2 = _os.path.join(_ASSETS_ZOMBIE, "zombie_boss_level_3.jpg")

# ── Asset paths ────────────────────────────────────────────────────────
_HERE   = os.path.dirname(os.path.abspath(__file__))
_ASSETS = os.path.join(_HERE, "..", "assets", "images")


def _load(name: str, w: int, h: int) -> pygame.Surface:
    """Load image or fall back to a coloured rectangle."""
    path = os.path.join(_ASSETS, name)
    if os.path.exists(path):
        img = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale(img, (w, h))
    surf = pygame.Surface((w, h))
    surf.fill((40, 40, 60))
    return surf


def _make_hospital_bg(w: int, h: int) -> pygame.Surface:
    """Procedurally drawn hospital corridor background layer."""
    surf = pygame.Surface((w, h))
    # Dirty wall gradient
    for y in range(h):
        ratio = y / h
        r = int(30 + 20 * ratio)
        g = int(25 + 15 * ratio)
        b = int(30 + 10 * ratio)
        pygame.draw.line(surf, (r, g, b), (0, y), (w, y))

    # Flickering tiles on ceiling
    tile_w, tile_h = 120, 20
    for tx in range(0, w, tile_w):
        col = (60, 60, 65) if (tx // tile_w) % 2 == 0 else (50, 50, 54)
        pygame.draw.rect(surf, col, (tx, 0, tile_w, tile_h))
        pygame.draw.rect(surf, (40, 40, 44), (tx, 0, tile_w, tile_h), 1)

    # Cracked tiles on floor strip near bottom
    for tx in range(0, w, 80):
        col = (38, 30, 30) if (tx // 80) % 2 == 0 else (45, 36, 36)
        pygame.draw.rect(surf, col, (tx, h - 40, 80, 40))
        pygame.draw.rect(surf, (30, 22, 22), (tx, h - 40, 80, 40), 1)

    # Dark windows / gurneys silhouettes
    for wx in [160, 360, 600, 820, 1050]:
        if wx < w - 100:
            # window frame
            pygame.draw.rect(surf, (20, 18, 22), (wx, h // 4, 90, 110))
            pygame.draw.rect(surf, (60, 30, 30, 180), (wx + 4, h // 4 + 4, 82, 102))
            pygame.draw.rect(surf, (80, 40, 40), (wx, h // 4, 90, 110), 3)
            # Bloodstain suggestion
            pygame.draw.circle(surf, (100, 20, 20), (wx + 45, h // 4 + 125), 12)

    # Gurney silhouettes
    for gx in [280, 680, 990]:
        if gx < w - 120:
            pygame.draw.rect(surf, (25, 20, 20), (gx, h - 90, 110, 20))  # bed frame
            pygame.draw.rect(surf, (20, 20, 18), (gx + 10, h - 110, 90, 20))  # mattress
            pygame.draw.ellipse(surf, (180, 160, 140, 80), (gx + 30, h - 125, 40, 25))  # head

    # Red emergency strip at top
    pygame.draw.rect(surf, (120, 0, 0), (0, 0, w, 6))

    # Hanging IV bags silhouette
    for ivx in [100, 450, 750, 1100]:
        if ivx < w - 30:
            pygame.draw.line(surf, (70, 60, 60), (ivx, 0), (ivx, 60), 2)
            pygame.draw.ellipse(surf, (40, 50, 40), (ivx - 10, 55, 20, 30))

    return surf


def _make_hospital_ground(w: int, h: int) -> pygame.Surface:
    """Dirty hospital floor strip."""
    surf = pygame.Surface((w, h))
    for y in range(h):
        ratio = y / h
        r = int(35 + 15 * ratio)
        g = int(28 + 10 * ratio)
        b = int(28 + 8 * ratio)
        pygame.draw.line(surf, (r, g, b), (0, y), (w, y))

    # Cracked tiles
    for tx in range(0, w, 80):
        col = (42, 32, 32) if (tx // 80) % 2 == 0 else (50, 38, 38)
        pygame.draw.rect(surf, col, (tx, 0, 80, h))
        pygame.draw.rect(surf, (28, 20, 20), (tx, 0, 80, h), 1)

    # Blood pool decals
    for bx in [200, 550, 900, 1150]:
        if bx < w - 60:
            pygame.draw.ellipse(surf, (90, 10, 10), (bx, h // 2 - 10, 60, 18))

    return surf


# ═══════════════════════════════════════════════════════════════════════════
#  Parallax layer
# ═══════════════════════════════════════════════════════════════════════════

class _ParallaxLayer:
    """A horizontally-looping background layer."""

    def __init__(self, image: pygame.Surface, speed: float, y: int):
        self.img    = image
        self.speed  = speed
        self.y      = y
        self.w      = image.get_width()
        self._offset = 0.0

    def update(self):
        self._offset = (self._offset + self.speed) % self.w

    def draw(self, surface: pygame.Surface):
        x = -int(self._offset)
        while x < SCREEN_WIDTH:
            surface.blit(self.img, (x, self.y))
            x += self.w


# ═══════════════════════════════════════════════════════════════════════════
#  Level2 Boss: The Warden — faster, harder slam
# ═══════════════════════════════════════════════════════════════════════════

class TheWarden(TheBrute):
    """Level 2 boss — faster and hits harder than TheBrute."""
    SPEED  = 1.3
    HEALTH = 400
    DAMAGE = 45
    ATK_CD = 1600
    SIZE   = 130
    SLAM_CD     = 3500
    SLAM_RADIUS = 200
    SLAM_DAMAGE = 65
    _score_value = 1500
    _IMG_PATH = _IMG_BOSS_LV2

    ENRAGE_THRESHOLD = 0.4  # enrages earlier

    def _body_color(self):
        return (180, 20, 20) if self._enraged else (80, 20, 60)


# ═══════════════════════════════════════════════════════════════════════════
#  Level2
# ═══════════════════════════════════════════════════════════════════════════

class Level2:
    LEVEL_DURATION = 120000   # 2 minutes
    BOSS_SPAWN_TIME = 90000   # Boss at 90s (30s remaining)

    def __init__(self):
        self.name = "Hospital of the Damned"
        self.allowed_weapons = ["Shotgun"]  # Level 2: shotgun only (hide pistol in HUD/interface)

        # ── Procedural background layers ──────────────────────────────────
        sw, sh   = SCREEN_WIDTH, SCREEN_HEIGHT
        ground_h = sh - GROUND_Y + 80

        # Try loading assets or fall back to procedural
        bg_img     = _load("sky.png", sw * 2, GROUND_Y)
        mid_img    = _load("city.png", sw * 2, GROUND_Y)
        ground_img = _load("ground.png", sw * 2, ground_h)

        # Tint stock images dark red if they loaded; otherwise use procedural
        if bg_img.get_at((0, 0)) != (40, 40, 60, 255):
            tint = pygame.Surface(bg_img.get_size(), pygame.SRCALPHA)
            tint.fill((80, 0, 0, 90))
            bg_img.blit(tint, (0, 0))
        else:
            bg_img = _make_hospital_bg(sw * 2, GROUND_Y)

        if ground_img.get_at((0, 0)) != (40, 40, 60, 255):
            tint2 = pygame.Surface(ground_img.get_size(), pygame.SRCALPHA)
            tint2.fill((50, 0, 0, 80))
            ground_img.blit(tint2, (0, 0))
        else:
            ground_img = _make_hospital_ground(sw * 2, ground_h)

        # Apply heavy red fog across middle layer
        mid_tint = pygame.Surface(mid_img.get_size(), pygame.SRCALPHA)
        mid_tint.fill((100, 0, 0, 110))
        mid_img.blit(mid_tint, (0, 0))

        self._layers = [
            _ParallaxLayer(bg_img,     0.3, 0),
            _ParallaxLayer(mid_img,    0.8, 0),
            _ParallaxLayer(ground_img, 1.6, GROUND_Y),
        ]

        # Time state
        self._level_start_time = 0
        self._next_spawn_time  = 0
        self.wave_active       = False
        self.level_complete    = False

        # Boss state
        self.boss_spawned = False
        self.boss_ref     = None

        # UI messages
        self._wave_msg     = ""
        self._wave_msg_end = 0

    # ── Public API ──────────────────────────────────────────────────────────

    def get_status_text(self) -> str:
        if self.level_complete:
            return "LEVEL CLEAR!"
        if not self.wave_active:
            return "Preparing…"
        elapsed   = pygame.time.get_ticks() - self._level_start_time
        remaining = max(0, self.LEVEL_DURATION - elapsed) // 1000
        mins = remaining // 60
        secs = remaining % 60
        return f"Time Left: {mins:02d}:{secs:02d}"

    def start_next_wave(self, all_sprites, zombies):
        if self._level_start_time == 0:
            self._level_start_time = pygame.time.get_ticks()
            self._next_spawn_time  = self._level_start_time + 1500
            self.wave_active = True

            # Initial wave — slightly bigger than Level 1
            self._spawn(2, 1, all_sprites, zombies)

            self._wave_msg     = "Hospital of the Damned — Survive 2:00!"
            self._wave_msg_end = self._level_start_time + 4500
            return True
        return False

    def check_wave_clear(self, zombies) -> bool:
        if not self.wave_active:
            return False
        elapsed = pygame.time.get_ticks() - self._level_start_time
        if elapsed >= self.LEVEL_DURATION:
            if self.boss_spawned:
                if self.boss_ref is None or not self.boss_ref.is_alive():
                    self.level_complete = True
                    self.wave_active    = False
                    return True
            else:
                self.level_complete = True
                self.wave_active    = False
                return True
        return False

    def maybe_start_next_wave(self, all_sprites, zombies) -> bool:
        if not self.wave_active or self.level_complete:
            return False

        now     = pygame.time.get_ticks()
        elapsed = now - self._level_start_time

        # Spawn boss at 90s
        if elapsed >= self.BOSS_SPAWN_TIME and not self.boss_spawned:
            self.boss_spawned = True
            bx    = SCREEN_WIDTH + 80
            boss  = TheWarden(bx, GROUND_Y)
            self.boss_ref = boss
            all_sprites.add(boss)
            zombies.add(boss)

            self._wave_msg     = "⚠ THE WARDEN APPROACHES ⚠"
            self._wave_msg_end = now + 4000
            return True

        # Periodic spawning — slightly harder than Level 1 but not overwhelming
        if now >= self._next_spawn_time and elapsed < self.LEVEL_DURATION:
            if elapsed < 20000:
                # 0-20s: slow start, mostly normal zombies
                self._spawn(1, 0, all_sprites, zombies)
                self._next_spawn_time = now + random.randint(3500, 5000)
            elif elapsed < 45000:
                # 20-45s: add occasional fast zombie
                self._spawn(1, random.randint(0, 1), all_sprites, zombies)
                self._next_spawn_time = now + random.randint(3000, 4500)
            elif elapsed < 90000:
                # 45-90s: ramp up a bit, still manageable
                self._spawn(random.randint(1, 2), random.randint(0, 1), all_sprites, zombies)
                self._next_spawn_time = now + random.randint(3000, 4000)
            else:
                # 90-120s (boss phase): sparse normal zombies
                self._spawn(1, 0, all_sprites, zombies)
                self._next_spawn_time = now + random.randint(8000, 12000)

        return False

    # ── Spawn helpers ────────────────────────────────────────────────────────

    def _spawn(self, n_reg: int, n_fast: int,
               all_sprites, zombies, extra_offset: int = 0):
        for i in range(n_reg):
            x = SCREEN_WIDTH + 60 + extra_offset + i * 90 + random.randint(-20, 20)
            z = Zombie(x, GROUND_Y)
            all_sprites.add(z)
            zombies.add(z)
        for i in range(n_fast):
            x = SCREEN_WIDTH + 60 + extra_offset + i * 70 + random.randint(-20, 20)
            z = FastZombie(x, GROUND_Y)
            all_sprites.add(z)
            zombies.add(z)

    # ── Drawing ──────────────────────────────────────────────────────────────

    def update_background(self):
        for layer in self._layers:
            layer.update()

    def draw_background(self, surface: pygame.Surface):
        for layer in self._layers:
            layer.draw(surface)

        # Animated red emergency light flicker overlay
        now = pygame.time.get_ticks()
        flicker_alpha = int(20 + 15 * math.sin(now / 200.0))
        flicker_surf  = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        flicker_surf.fill((120, 0, 0, max(0, flicker_alpha)))
        surface.blit(flicker_surf, (0, 0))

    def draw_ground_line(self, surface: pygame.Surface):
        pygame.draw.line(surface, (100, 30, 30), (0, GROUND_Y), (SCREEN_WIDTH, GROUND_Y), 3)

    def draw_wave_message(self, surface: pygame.Surface):
        now = pygame.time.get_ticks()
        if now < self._wave_msg_end and self._wave_msg:
            elapsed  = now - (self._wave_msg_end - 4500)
            progress = elapsed / 4500
            alpha    = int(255 * (1 - max(0.0, (progress - 0.6) / 0.4)))
            font     = pygame.font.SysFont("consolas", 44, bold=True)
            txt      = font.render(self._wave_msg, True, (255, 60, 60))
            txt.set_alpha(max(0, alpha))
            r = txt.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3))
            surface.blit(txt, r)

    def draw_boss_bar(self, surface: pygame.Surface):
        if self.boss_ref is None or not self.boss_ref.is_alive():
            return
        sw = SCREEN_WIDTH
        bar_w, bar_h = 520, 22
        x = (sw - bar_w) // 2
        y = 56
        ratio = max(0, self.boss_ref.health / self.boss_ref.max_health)
        col   = (200, 20, 20) if ratio > 0.4 else (255, 80, 180)
        pygame.draw.rect(surface, (60, 0, 0),      (x - 2, y - 2, bar_w + 4, bar_h + 4), border_radius=4)
        pygame.draw.rect(surface, col,             (x, y, int(bar_w * ratio), bar_h),    border_radius=3)
        pygame.draw.rect(surface, (200, 100, 100), (x - 2, y - 2, bar_w + 4, bar_h + 4), 2, border_radius=4)
        font  = pygame.font.SysFont("consolas", 16, bold=True)
        label = font.render("THE WARDEN", True, (255, 160, 160))
        surface.blit(label, (x, y - 22))


# math needed for draw_background sin flicker
import math
