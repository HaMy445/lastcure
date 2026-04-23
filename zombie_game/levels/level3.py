"""
level3.py — "Bio Lab Zero" — Endgame side-scrolling level.

Level 3 mechanics:
  - 2 minutes 30 seconds survival
  - Boss spawns at 1:50
  - Dense fast-zombie pressure
  - Allowed weapon: AK only
"""

import random
import math
import pygame

from settings import SCREEN_WIDTH, SCREEN_HEIGHT, GROUND_Y
from entities.zombie import Zombie, FastZombie, TheBrute
import os as _os
_ASSETS_ZOMBIE = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),
                               "assets", "images", "zombie")
_IMG_BOSS_LV3 = _os.path.join(_ASSETS_ZOMBIE, "zombie_boss_level_2.jpg")


class _ParallaxLayer:
    """A horizontally-looping background layer."""

    def __init__(self, image: pygame.Surface, speed: float, y: int):
        self.img = image
        self.speed = speed
        self.y = y
        self.w = image.get_width()
        self._offset = 0.0

    def update(self):
        self._offset = (self._offset + self.speed) % self.w

    def draw(self, surface: pygame.Surface):
        x = -int(self._offset)
        while x < SCREEN_WIDTH:
            surface.blit(self.img, (x, self.y))
            x += self.w


def _make_lab_bg(w: int, h: int) -> pygame.Surface:
    surf = pygame.Surface((w, h))
    for y in range(h):
        t = y / h
        r = int(8 + 12 * t)
        g = int(16 + 20 * t)
        b = int(24 + 28 * t)
        pygame.draw.line(surf, (r, g, b), (0, y), (w, y))

    for x in range(0, w, 120):
        pygame.draw.rect(surf, (20, 35, 45), (x, 0, 120, 14))
        pygame.draw.rect(surf, (12, 24, 30), (x, 14, 120, 2))

    for x in [180, 420, 760, 980, 1240]:
        if x < w - 90:
            pygame.draw.rect(surf, (12, 26, 32), (x, h // 4, 84, 105))
            pygame.draw.rect(surf, (50, 180, 190), (x + 8, h // 4 + 8, 68, 89), 2)

    return surf


def _make_lab_ground(w: int, h: int) -> pygame.Surface:
    surf = pygame.Surface((w, h))
    for y in range(h):
        t = y / h
        col = (int(20 + 15 * t), int(24 + 18 * t), int(26 + 20 * t))
        pygame.draw.line(surf, col, (0, y), (w, y))
    for x in range(0, w, 72):
        pygame.draw.rect(surf, (28, 34, 38), (x, 0, 72, h), 1)
    return surf


class TheOverseer(TheBrute):
    """Level 3 boss — stronger/faster brute variant."""

    SPEED = 1.45
    HEALTH = 520
    DAMAGE = 55
    ATK_CD = 1400
    SIZE = 140
    SLAM_CD = 2800
    SLAM_RADIUS = 230
    SLAM_DAMAGE = 75
    _score_value = 2200
    ENRAGE_THRESHOLD = 0.5
    _IMG_PATH = _IMG_BOSS_LV3

    def _body_color(self):
        return (40, 170, 170) if self._enraged else (35, 90, 130)


class Level3:
    LEVEL_DURATION = 150000   # 2:30
    BOSS_SPAWN_TIME = 110000  # 1:50

    def __init__(self):
        self.name = "Bio Lab Zero"
        self.allowed_weapons = ["AK"]  # Level 3: AK only

        sw, sh = SCREEN_WIDTH, SCREEN_HEIGHT
        ground_h = sh - GROUND_Y + 80
        bg_img = _make_lab_bg(sw * 2, GROUND_Y)
        mid_img = _make_lab_bg(sw * 2, GROUND_Y)
        mid_tint = pygame.Surface(mid_img.get_size(), pygame.SRCALPHA)
        mid_tint.fill((0, 35, 45, 95))
        mid_img.blit(mid_tint, (0, 0))
        ground_img = _make_lab_ground(sw * 2, ground_h)

        self._layers = [
            _ParallaxLayer(bg_img, 0.35, 0),
            _ParallaxLayer(mid_img, 1.0, 0),
            _ParallaxLayer(ground_img, 1.9, GROUND_Y),
        ]

        self._level_start_time = 0
        self._next_spawn_time = 0
        self.wave_active = False
        self.level_complete = False

        self.boss_spawned = False
        self.boss_ref = None

        self._wave_msg = ""
        self._wave_msg_end = 0

    def get_status_text(self) -> str:
        if self.level_complete:
            return "LEVEL CLEAR!"
        if not self.wave_active:
            return "Preparing..."
        elapsed = pygame.time.get_ticks() - self._level_start_time
        remaining = max(0, self.LEVEL_DURATION - elapsed) // 1000
        mins = remaining // 60
        secs = remaining % 60
        return f"Time Left: {mins:02d}:{secs:02d}"

    def start_next_wave(self, all_sprites, zombies):
        if self._level_start_time == 0:
            self._level_start_time = pygame.time.get_ticks()
            self._next_spawn_time = self._level_start_time + 1200
            self.wave_active = True
            self._spawn(2, 1, all_sprites, zombies)
            self._wave_msg = "Bio Lab Zero - AK protocol engaged!"
            self._wave_msg_end = self._level_start_time + 4200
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

        if elapsed >= self.BOSS_SPAWN_TIME and not self.boss_spawned:
            self.boss_spawned = True
            boss = TheOverseer(SCREEN_WIDTH + 100, GROUND_Y)
            self.boss_ref = boss
            all_sprites.add(boss)
            zombies.add(boss)
            self._wave_msg = "!! THE OVERSEER HAS AWAKENED !!"
            self._wave_msg_end = now + 4200
            return True

        if now >= self._next_spawn_time and elapsed < self.LEVEL_DURATION:
            if elapsed < 30000:
                self._spawn(2, 1, all_sprites, zombies)
                self._next_spawn_time = now + random.randint(2600, 3600)
            elif elapsed < 70000:
                self._spawn(random.randint(2, 3), random.randint(1, 2), all_sprites, zombies)
                self._next_spawn_time = now + random.randint(2200, 3300)
            elif elapsed < 110000:
                self._spawn(random.randint(3, 4), random.randint(1, 2), all_sprites, zombies)
                self._next_spawn_time = now + random.randint(1900, 2900)
            else:
                self._spawn(1, 1, all_sprites, zombies)
                self._next_spawn_time = now + random.randint(5000, 8000)

        return False

    def _spawn(self, n_reg: int, n_fast: int, all_sprites, zombies):
        for i in range(n_reg):
            x = SCREEN_WIDTH + 80 + i * 82 + random.randint(-24, 24)
            z = Zombie(x, GROUND_Y)
            all_sprites.add(z)
            zombies.add(z)
        for i in range(n_fast):
            x = SCREEN_WIDTH + 80 + i * 68 + random.randint(-24, 24)
            z = FastZombie(x, GROUND_Y)
            all_sprites.add(z)
            zombies.add(z)

    def update_background(self):
        for layer in self._layers:
            layer.update()

    def draw_background(self, surface: pygame.Surface):
        for layer in self._layers:
            layer.draw(surface)
        now = pygame.time.get_ticks()
        pulse = int(20 + 20 * math.sin(now / 170.0))
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 80, 100, max(0, pulse)))
        surface.blit(overlay, (0, 0))

    def draw_ground_line(self, surface: pygame.Surface):
        pygame.draw.line(surface, (70, 170, 180), (0, GROUND_Y), (SCREEN_WIDTH, GROUND_Y), 3)

    def draw_wave_message(self, surface: pygame.Surface):
        now = pygame.time.get_ticks()
        if now < self._wave_msg_end and self._wave_msg:
            elapsed = now - (self._wave_msg_end - 4200)
            progress = elapsed / 4200
            alpha = int(255 * (1 - max(0.0, (progress - 0.6) / 0.4)))
            font = pygame.font.SysFont("consolas", 42, bold=True)
            txt = font.render(self._wave_msg, True, (110, 240, 255))
            txt.set_alpha(max(0, alpha))
            rect = txt.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3))
            surface.blit(txt, rect)

    def draw_boss_bar(self, surface: pygame.Surface):
        if self.boss_ref is None or not self.boss_ref.is_alive():
            return
        bar_w, bar_h = 560, 22
        x = (SCREEN_WIDTH - bar_w) // 2
        y = 56
        ratio = max(0, self.boss_ref.health / self.boss_ref.max_health)
        col = (50, 200, 220) if ratio > 0.45 else (130, 250, 255)
        pygame.draw.rect(surface, (0, 30, 35), (x - 2, y - 2, bar_w + 4, bar_h + 4), border_radius=4)
        pygame.draw.rect(surface, col, (x, y, int(bar_w * ratio), bar_h), border_radius=3)
        pygame.draw.rect(surface, (130, 230, 240), (x - 2, y - 2, bar_w + 4, bar_h + 4), 2, border_radius=4)
        font = pygame.font.SysFont("consolas", 16, bold=True)
        label = font.render("THE OVERSEER", True, (170, 250, 255))
        surface.blit(label, (x, y - 22))
