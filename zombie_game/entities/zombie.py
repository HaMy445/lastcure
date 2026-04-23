"""
zombie.py — Side-scrolling zombies.

All zombies march LEFT from spawn at the right edge of the screen.
When they reach the player X, they attack.
Hierarchy:
  _ZombieBase  (common logic)
  ├─ Zombie       (standard)
  ├─ FastZombie   (fast, fragile)
  └─ TheBrute     (boss: enrage + slam)
"""

import math
import os
import random
import pygame
from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT, GROUND_Y,
    ZOMBIE_SPEED, ZOMBIE_HEALTH, ZOMBIE_DAMAGE, ZOMBIE_ATTACK_COOLDOWN,
    FAST_ZOMBIE_SPEED, FAST_ZOMBIE_HEALTH, FAST_ZOMBIE_DAMAGE,
    BRUTE_SPEED, BRUTE_HEALTH, BRUTE_DAMAGE, BRUTE_ATTACK_COOLDOWN,
    PLAYER_X,
)

# ── Đường dẫn ảnh zombie ────────────────────────────────────────────────
_ASSETS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "assets", "images", "zombie")
_IMG_ZOMBIE_NORMAL = os.path.join(_ASSETS_DIR, "zombie_thuong.jpg")
_IMG_ZOMBIE_FAST   = os.path.join(_ASSETS_DIR, "zombie_chay_nhanh.jpg")
_IMG_ZOMBIE_BOSS1  = os.path.join(_ASSETS_DIR, "zombie_boss_level_1.jpg")

# Cache loaded & scaled images per (path, size)
_img_cache: dict = {}


def _load_zombie_image(path: str, size: int) -> pygame.Surface:
    """Load a zombie image, remove white/light background, and scale to size."""
    key = (path, size)
    if key in _img_cache:
        return _img_cache[key]

    try:
        raw = pygame.image.load(path).convert_alpha()
    except Exception:
        # Fallback: return a colored rectangle
        s = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.rect(s, (100, 150, 80), (0, 0, size, size))
        _img_cache[key] = s
        return s

    # Scale preserving aspect ratio
    w, h = raw.get_size()
    ratio = min(size / w, size / h)
    new_w = int(w * ratio)
    new_h = int(h * ratio)
    scaled = pygame.transform.smoothscale(raw, (new_w, new_h))

    # Remove white/light/gray background using numpy for speed
    try:
        import numpy as np
        result = pygame.Surface((size, size), pygame.SRCALPHA)
        # Center the image in the bounding box
        ox = (size - new_w) // 2
        oy = size - new_h  # align to bottom

        # Blit scaled image onto result at the offset
        result.blit(scaled, (ox, oy))

        # Use surfarray to batch-process alpha
        arr = pygame.surfarray.pixels3d(result)
        alpha_arr = pygame.surfarray.pixels_alpha(result)

        r = arr[:, :, 0].astype(np.int16)
        g = arr[:, :, 1].astype(np.int16)
        b = arr[:, :, 2].astype(np.int16)

        # Brightness (average of RGB)
        brightness = (r + g + b) / 3.0
        # Saturation: max - min of RGB channels
        rgb_max = np.maximum(np.maximum(r, g), b)
        rgb_min = np.minimum(np.minimum(r, g), b)
        saturation = rgb_max - rgb_min

        # Mask: bright pixels with low saturation (white, gray, light bg)
        # This catches white, light gray, medium gray backgrounds
        # while preserving colored zombie pixels (which have higher saturation)
        is_bg = (brightness > 150) & (saturation < 40)
        # Also catch very bright pixels regardless of saturation
        is_very_bright = (r > 230) & (g > 230) & (b > 230)

        alpha_arr[is_bg | is_very_bright] = 0

        del arr, alpha_arr  # release surfarray locks
    except ImportError:
        # Fallback without numpy (slower)
        result = pygame.Surface((size, size), pygame.SRCALPHA)
        ox = (size - new_w) // 2
        oy = size - new_h
        for x in range(new_w):
            for y in range(new_h):
                r, g, b, a = scaled.get_at((x, y))
                brightness = (r + g + b) / 3.0
                sat = max(r, g, b) - min(r, g, b)
                if brightness > 150 and sat < 40:
                    continue
                if r > 230 and g > 230 and b > 230:
                    continue
                result.set_at((ox + x, oy + y), (r, g, b, a))

    _img_cache[key] = result
    return result


def _build_sprite_from_image(zombie, dying: bool = False):
    """Build sprite from image file for Zombie/FastZombie."""
    S = zombie.SIZE
    base = _load_zombie_image(zombie._IMG_PATH, S)

    if dying:
        progress = min(1.0, (pygame.time.get_ticks() - zombie._die_start) / zombie.DIE_FADE_MS)
        alpha = max(0, int(255 * (1 - progress)))
        s = base.copy()
        s.set_alpha(alpha)
        zombie.image = s
    else:
        zombie.image = base.copy()


class _ZombieBase(pygame.sprite.Sprite):
    """Side-view zombie: walks left, attacks player on contact."""

    # Subclasses override these
    SPEED    = 1.5
    HEALTH   = 50
    DAMAGE   = 10
    ATK_CD   = 1200    # ms between attacks
    SIZE     = 72      # sprite bounding box
    _score_value = 100

    KNOCKBACK   = 12
    DIE_FADE_MS = 700

    def __init__(self, x: float, y: float):
        super().__init__()
        self.pos = pygame.math.Vector2(x, y)
        self.health     = self.HEALTH
        self.max_health = self.HEALTH
        self._alive     = True
        self._dying     = False
        self._die_start = 0
        self._atk_until = 0
        self._vel_x     = 0.0   # knockback velocity
        self._vel_y     = 0.0
        self.show_boss_bar = False

        self.image = pygame.Surface((self.SIZE, self.SIZE), pygame.SRCALPHA)
        self._build_sprite()
        self.rect = self.image.get_rect(midbottom=(int(self.pos.x), int(self.pos.y)))

    # ── Sprite drawing ────────────────────────────────────────────

    def _build_sprite(self, dying: bool = False):
        S = self.SIZE
        s = pygame.Surface((S, S), pygame.SRCALPHA)
        cx = S // 2
        foot_y = S - 4

        alpha = 255
        if dying:
            progress = min(1.0, (pygame.time.get_ticks() - self._die_start) / self.DIE_FADE_MS)
            alpha = max(0, int(255 * (1 - progress)))

        # Shadow
        pygame.draw.ellipse(s, (0, 0, 0, 50), (cx - 20, foot_y - 6, 40, 12))

        # Legs — shambling
        leg_col = (50, 60, 40)
        pygame.draw.rect(s, leg_col, (cx - 14, foot_y - 26, 9, 26), border_radius=3)
        pygame.draw.rect(s, leg_col, (cx + 5,  foot_y - 22, 9, 22), border_radius=3)

        # Body
        body_col = self._body_color()
        body_top = foot_y - 56
        pygame.draw.rect(s, body_col, (cx - 15, body_top, 30, 30), border_radius=5)

        # Torn shirt detail
        pygame.draw.line(s, (20, 30, 15), (cx - 8, body_top + 6), (cx + 4, body_top + 22), 2)

        # Head
        head_cy = body_top - 15
        head_col = (150, 180, 130)
        pygame.draw.circle(s, head_col, (cx, head_cy), 15)
        # Wound / gore detail
        pygame.draw.circle(s, (180, 30, 30), (cx + 5, head_cy - 3), 4)
        # Glowing red eyes (both)
        pygame.draw.circle(s, (255, 0, 0), (cx - 5, head_cy - 1), 3)
        pygame.draw.circle(s, (255, 0, 0), (cx + 6, head_cy - 1), 3)
        pygame.draw.circle(s, (255, 140, 0), (cx - 5, head_cy - 1), 1)
        pygame.draw.circle(s, (255, 140, 0), (cx + 6, head_cy - 1), 1)

        # Arm reaching left (toward player)
        arm_col = (140, 170, 120)
        # Forearm pointing left and slightly up
        pygame.draw.line(s, arm_col, (cx - 14, body_top + 8), (cx - 30, body_top + 2), 6)
        pygame.draw.circle(s, arm_col, (cx - 30, body_top + 2), 5)  # fist

        s.set_alpha(alpha)
        self.image = s

    def _body_color(self):
        return (55, 70, 45)

    # ── Life check ────────────────────────────────────────────────

    def is_alive(self) -> bool:
        return self._alive

    # ── Damage ────────────────────────────────────────────────────

    def take_damage(self, amount: int, direction: pygame.math.Vector2 = None):
        if not self._alive or self._dying:
            return
        self.health -= amount
        if direction:
            self._vel_x = direction.normalize().x * self.KNOCKBACK
        if self.health <= 0:
            self.health = 0
            self._dying   = True
            self._alive   = False
            self._die_start = pygame.time.get_ticks()

    # ── Update ────────────────────────────────────────────────────

    def update(self, player, walls=None):
        if self._dying:
            self._build_sprite(dying=True)
            progress = (pygame.time.get_ticks() - self._die_start) / self.DIE_FADE_MS
            if progress >= 1.0:
                self.kill()
            return

        # March LEFT toward the player
        speed = self._effective_speed()
        self.pos.x -= speed

        # Knockback decay
        self.pos.x += self._vel_x
        self._vel_x *= 0.75

        # Attack when reached player
        now = pygame.time.get_ticks()
        if self.pos.x <= player.pos.x + 60 and now >= self._atk_until:
            player.take_damage(self.DAMAGE)
            self._atk_until = now + self.ATK_CD

        self.rect.midbottom = (int(self.pos.x), int(self.pos.y))

    def _effective_speed(self) -> float:
        return self.SPEED


# ════════════════════════════════════════════════════════════════════════════════
#  Zombie — Standard
# ════════════════════════════════════════════════════════════════════════════════

class Zombie(_ZombieBase):
    SPEED  = ZOMBIE_SPEED
    HEALTH = ZOMBIE_HEALTH
    DAMAGE = ZOMBIE_DAMAGE
    ATK_CD = ZOMBIE_ATTACK_COOLDOWN
    SIZE   = 72
    _score_value = 100
    _IMG_PATH = _IMG_ZOMBIE_NORMAL

    def _build_sprite(self, dying: bool = False):
        _build_sprite_from_image(self, dying)


# ════════════════════════════════════════════════════════════════════════════════
#  FastZombie — Quick but fragile
# ════════════════════════════════════════════════════════════════════════════════

class FastZombie(_ZombieBase):
    SPEED  = FAST_ZOMBIE_SPEED
    HEALTH = FAST_ZOMBIE_HEALTH
    DAMAGE = FAST_ZOMBIE_DAMAGE
    ATK_CD = 800
    SIZE   = 60
    _score_value = 150
    _IMG_PATH = _IMG_ZOMBIE_FAST

    def _body_color(self):
        return (80, 50, 40)

    def _build_sprite(self, dying: bool = False):
        _build_sprite_from_image(self, dying)


# ════════════════════════════════════════════════════════════════════════════════
#  TheBrute — Boss
# ════════════════════════════════════════════════════════════════════════════════

class TheBrute(_ZombieBase):
    SPEED  = BRUTE_SPEED
    HEALTH = BRUTE_HEALTH
    DAMAGE = BRUTE_DAMAGE
    ATK_CD = BRUTE_ATTACK_COOLDOWN
    SIZE   = 120
    KNOCKBACK = 6
    _score_value = 1000
    show_boss_bar = True
    _IMG_PATH = _IMG_ZOMBIE_BOSS1

    ENRAGE_THRESHOLD = 0.3

    # Ground slam AoE
    SLAM_CD     = 5000
    SLAM_RADIUS = 180
    SLAM_DAMAGE = 50

    def __init__(self, x: float, y: float):
        self._enraged   = False
        self._slam_until = 0
        super().__init__(x, y)

    def _effective_speed(self) -> float:
        if self._enraged:
            return self.SPEED * 2.2
        return self.SPEED

    def _body_color(self):
        return (160, 40, 40) if self._enraged else (60, 70, 50)

    def _build_sprite(self, dying: bool = False):
        _build_sprite_from_image(self, dying)
        # If enraged, draw a red aura overlay on top of the image
        if not dying and self._enraged:
            S = self.SIZE
            s = self.image.copy()
            # Red tint overlay
            tint = pygame.Surface((S, S), pygame.SRCALPHA)
            tint.fill((255, 40, 0, 35))
            s.blit(tint, (0, 0))
            # Enrage aura rings
            cx = S // 2
            for r in range(3):
                pygame.draw.circle(s, (255, 80, 0, 30 - r * 8), (cx, cx),
                                   S // 2 - 2 + r * 4, 2)
            self.image = s

    def update(self, player, walls=None):
        if not self._dying:
            # Check enrage
            ratio = self.health / self.max_health
            was_enraged = self._enraged
            self._enraged = ratio <= self.ENRAGE_THRESHOLD
            if self._enraged and not was_enraged:
                pass  # could play a sound cue here

            # Ground Slam — AoE shockwave when close enough
            now = pygame.time.get_ticks()
            if self.pos.x <= player.pos.x + 250 and now >= self._slam_until:
                self._slam_until = now + self.SLAM_CD
                # Damage dealt to player if within radius
                dist = abs(self.pos.x - player.pos.x)
                if dist < self.SLAM_RADIUS:
                    player.take_damage(self.SLAM_DAMAGE)

        super().update(player, walls)
