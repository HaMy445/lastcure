"""
level1.py — "Quarantine Zone" — Side-scrolling version.

Draws 3 parallax background layers (sky / city / ground) then
manages zombie waves that spawn from the right edge.

Waves:
  1: 4 regular zombies
  2: 5 regular + 2 fast
  3: 4 regular + 4 fast
  4 (boss): TheBrute + 3 regular + 2 fast
"""

import random
import pygame
import os

from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT, GROUND_Y,
)
from entities.zombie import Zombie, FastZombie, TheBrute

# ── Asset paths ────────────────────────────────────────────────────────
_HERE = os.path.dirname(os.path.abspath(__file__))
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


# ═══════════════════════════════════════════════════════════════════════════
#  Parallax layer
# ═══════════════════════════════════════════════════════════════════════════

class _ParallaxLayer:
    """A horizontally-looping background layer."""

    def __init__(self, image: pygame.Surface, speed: float, y: int):
        self.img    = image
        self.speed  = speed   # pixels per frame (auto-scroll speed)
        self.y      = y       # top-left Y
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
#  Level1
# ═══════════════════════════════════════════════════════════════════════════

class Level1:
    LEVEL_DURATION = 90000  # 90 seconds
    BOSS_SPAWN_TIME = 60000 # 60 seconds

    def __init__(self):
        self.name = "Quarantine Zone"
        self.allowed_weapons = ["Pistol"]  # Level 1: only pistol

        # Parallax layers (loaded after pygame.init)
        sw, sh = SCREEN_WIDTH, SCREEN_HEIGHT
        ground_h = sh - GROUND_Y + 80

        sky_img    = _load("sky.png",    sw * 2, GROUND_Y)
        city_img   = _load("city.png",   sw * 2, GROUND_Y)
        ground_img = _load("ground.png", sw * 2, ground_h)

        self._layers = [
            _ParallaxLayer(sky_img,    0.2, 0),
            _ParallaxLayer(city_img,   0.6, 0),
            _ParallaxLayer(ground_img, 1.2, GROUND_Y),
        ]

        # Time state
        self._level_start_time = 0
        self._next_spawn_time  = 0
        self.wave_active       = False
        self.level_complete    = False

        # Boss state
        self.boss_spawned = False
        self.boss_ref     = None

        # UI Messages
        self._wave_msg     = ""
        self._wave_msg_end = 0

    # ── Public API ─────────────────────────────────────────────────

    def get_status_text(self) -> str:
        if self.level_complete:
            return "LEVEL CLEAR!"
        if not self.wave_active:
            return "Preparing…"
            
        elapsed = pygame.time.get_ticks() - self._level_start_time
        remaining = max(0, self.LEVEL_DURATION - elapsed) // 1000
        mins = remaining // 60
        secs = remaining % 60
        return f"Time Left: {mins:02d}:{secs:02d}"

    def start_next_wave(self, all_sprites, zombies):
        if self._level_start_time == 0:
            self._level_start_time = pygame.time.get_ticks()
            self._next_spawn_time = self._level_start_time + 2000
            self.wave_active = True
            
            # Initial spawn
            self._spawn(1, 0, all_sprites, zombies)
            
            self._wave_msg = "Survive for 1:30!"
            self._wave_msg_end = self._level_start_time + 4000
            return True
        return False

    def check_wave_clear(self, zombies) -> bool:
        if not self.wave_active:
            return False

        elapsed = pygame.time.get_ticks() - self._level_start_time
        
        # Win condition: 90s have passed AND boss is dead
        if elapsed >= self.LEVEL_DURATION:
            if self.boss_spawned:
                if self.boss_ref is None or not self.boss_ref.is_alive():
                    self.level_complete = True
                    self.wave_active = False
                    return True
            else:
                self.level_complete = True
                self.wave_active = False
                return True
                
        return False

    def maybe_start_next_wave(self, all_sprites, zombies) -> bool:
        if not self.wave_active or self.level_complete:
            return False

        now = pygame.time.get_ticks()
        elapsed = now - self._level_start_time

        # Spawn boss at 60s
        if elapsed >= self.BOSS_SPAWN_TIME and not self.boss_spawned:
            self.boss_spawned = True
            bx = SCREEN_WIDTH + 60
            boss = TheBrute(bx, GROUND_Y)
            self.boss_ref = boss
            all_sprites.add(boss)
            zombies.add(boss)
            
            # Chỉ spawn Boss, không gọi thêm đệ ban đầu
            
            self._wave_msg = "⚠ THE BRUTE HAS ARRIVED ⚠"
            self._wave_msg_end = now + 4000
            return True

        # Periodic Spawning
        if now >= self._next_spawn_time and elapsed < self.LEVEL_DURATION:
            if elapsed < 20000:
                self._spawn(1, 0, all_sprites, zombies)
                self._next_spawn_time = now + random.randint(3500, 5000)
            elif elapsed < 40000:
                self._spawn(random.randint(1, 2), 0, all_sprites, zombies)
                self._next_spawn_time = now + random.randint(3000, 4500)
            elif elapsed < 60000:
                self._spawn(random.randint(1, 2), random.randint(0, 1), all_sprites, zombies)
                self._next_spawn_time = now + random.randint(2500, 4000)
            else:
                # Giai đoạn Boss: Lác đác 1 con zombie thường cho đỡ trống
                self._spawn(1, 0, all_sprites, zombies)
                self._next_spawn_time = now + random.randint(8000, 12000)

        return False

    # ── Spawn helpers ──────────────────────────────────────────────

    def _spawn(self, n_reg: int, n_fast: int,
               all_sprites, zombies, extra_offset: int = 0):
        # Stagger zombies across different depths of right edge
        for i in range(n_reg):
            x = SCREEN_WIDTH + 60 + extra_offset + i * 90 + random.randint(-20, 20)
            z = Zombie(x, GROUND_Y)
            all_sprites.add(z); zombies.add(z)
        for i in range(n_fast):
            x = SCREEN_WIDTH + 60 + extra_offset + i * 70 + random.randint(-20, 20)
            z = FastZombie(x, GROUND_Y)
            all_sprites.add(z); zombies.add(z)

    # ── Drawing ────────────────────────────────────────────────────

    def update_background(self):
        for layer in self._layers:
            layer.update()

    def draw_background(self, surface: pygame.Surface):
        """Draw all parallax layers (sky + city + ground strip)."""
        for layer in self._layers:
            layer.draw(surface)

    def draw_ground_line(self, surface: pygame.Surface):
        """Draw a subtle ground edge line."""
        pygame.draw.line(surface, (80, 70, 60), (0, GROUND_Y), (SCREEN_WIDTH, GROUND_Y), 3)

    def draw_wave_message(self, surface: pygame.Surface):
        now = pygame.time.get_ticks()
        if now < self._wave_msg_end and self._wave_msg:
            elapsed = now - (self._wave_msg_end - 4000)
            progress = elapsed / 4000
            # Fade out in the last 40% of duration
            alpha = int(255 * (1 - max(0.0, (progress - 0.6) / 0.4)))
            font = pygame.font.SysFont("consolas", 52, bold=True)
            txt = font.render(self._wave_msg, True, (255, 80, 60))
            txt.set_alpha(max(0, alpha))
            r = txt.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3))
            surface.blit(txt, r)

    def draw_boss_bar(self, surface: pygame.Surface):
        if self.boss_ref is None or not self.boss_ref.is_alive():
            return
        sw = SCREEN_WIDTH
        bar_w, bar_h = 500, 20
        x = (sw - bar_w) // 2
        y = 56  # Moved down slightly so it doesn't overlap timer
        ratio = max(0, self.boss_ref.health / self.boss_ref.max_health)
        col = (220, 40, 30) if ratio > 0.3 else (255, 80, 20)
        pygame.draw.rect(surface, (40, 0, 0),     (x - 2, y - 2, bar_w + 4, bar_h + 4), border_radius=4)
        pygame.draw.rect(surface, col,            (x, y, int(bar_w * ratio), bar_h),    border_radius=3)
        pygame.draw.rect(surface, (180, 180, 180),(x - 2, y - 2, bar_w + 4, bar_h + 4), 2, border_radius=4)
        font = pygame.font.SysFont("consolas", 16, bold=True)
        label = font.render("THE BRUTE", True, (255, 200, 200))
        surface.blit(label, (x, y - 22))
