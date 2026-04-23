"""
weapon.py — Weapon and Bullet entities.
Each Weapon drives its own fire-rate, spread, ammo and reload cycle.
Bullets are self-managing sprites that expire after a set lifetime.
"""

import pygame
import math
import random
import os
from settings import WEAPONS


# ---------------------------------------------------------------------------
# Bullet
# ---------------------------------------------------------------------------

class Bullet(pygame.sprite.Sprite):
    """A single projectile fired by a Weapon."""

    def __init__(self, x: float, y: float,
                 direction: pygame.math.Vector2,
                 damage: int,
                 speed: float = 12,
                 color=(255, 220, 50),
                 lifetime_ms: int = 1400):
        super().__init__()

        # Build a small ellipse and rotate it to face direction
        w, h = 12, 5
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.ellipse(surf, color, (0, 0, w, h))
        # Glow outline
        pygame.draw.ellipse(surf, (255, 255, 200, 120), (0, 0, w, h), 1)

        angle = math.degrees(math.atan2(-direction.y, direction.x))
        self.image = pygame.transform.rotate(surf, angle)
        self.rect = self.image.get_rect()

        self.pos = pygame.math.Vector2(x, y)
        self.rect.center = self.pos
        self.direction = direction
        self.damage = damage
        self.speed = speed
        self._spawn_time = pygame.time.get_ticks()
        self._lifetime = lifetime_ms

    def update(self):
        self.pos += self.direction * self.speed
        self.rect.center = self.pos
        if pygame.time.get_ticks() - self._spawn_time > self._lifetime:
            self.kill()


# ---------------------------------------------------------------------------
# Weapon
# ---------------------------------------------------------------------------

class Weapon:
    """
    Data + behaviour for a single weapon.
    Call `update()` each frame; call `shoot()` when the player fires.
    """

    # Fire-rates in ms (lower = faster)
    _FIRE_RATES = {"Pistol": 420, "Shotgun": 950, "AK": 110}
    _BULLET_SPEED = {"Pistol": 100, "Shotgun": 120, "AK": 140}
    _BULLET_COLOR = {
        "Pistol": (255, 230, 60),
        "Shotgun": (255, 150, 50),
        "AK":     (180, 255, 100),
    }
    _SOUND_FILES = {
        "Pistol": "tieng_sung_ban_1_phat-www_tiengdong_com.mp3",
        "Shotgun": "dragon-studio-cinematic-shotgun-with-reload-467480.mp3",
        "AK": "microsammy-ak-47-firing-8760.mp3",
    }
    _SOUNDS: dict[str, pygame.mixer.Sound | None] = {}
    _SOUNDS_LOADED = False
    # Một kênh cố định cho SFX súng để có thể dừng hẳn (nạp đạn / hết đạn / clip dài).
    _GUN_SFX_CHANNEL_INDEX = 6

    def __init__(self, name: str):
        if name not in WEAPONS:
            raise ValueError(f"Unknown weapon: '{name}'")
        self.name = name
        data = WEAPONS[name]
        self.damage: int        = data["damage"]
        self.ammo_capacity: int = data["ammo_capacity"]
        self.reload_time: int   = data["reload_time"]      # ms
        self.current_ammo: int  = self.ammo_capacity
        self.fire_rate: int     = self._FIRE_RATES.get(name, 500)
        self.is_reloading: bool = False
        self._reload_start: int = 0
        self._last_shot: int    = 0

    @classmethod
    def _load_sounds_once(cls):
        if cls._SOUNDS_LOADED:
            return
        cls._SOUNDS_LOADED = True
        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init()
        except pygame.error:
            return

        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        sound_dir = os.path.join(base_dir, "assets", "sounds")
        for weapon_name, filename in cls._SOUND_FILES.items():
            sound_path = os.path.join(sound_dir, filename)
            if os.path.exists(sound_path):
                try:
                    cls._SOUNDS[weapon_name] = pygame.mixer.Sound(sound_path)
                except pygame.error:
                    cls._SOUNDS[weapon_name] = None
            else:
                cls._SOUNDS[weapon_name] = None

    @classmethod
    def _gun_sfx_channel(cls) -> pygame.mixer.Channel | None:
        if pygame.mixer.get_init() is None:
            return None
        try:
            n = max(16, cls._GUN_SFX_CHANNEL_INDEX + 1)
            pygame.mixer.set_num_channels(n)
            return pygame.mixer.Channel(cls._GUN_SFX_CHANNEL_INDEX)
        except pygame.error:
            return None

    @classmethod
    def stop_gun_sfx(cls):
        """Dừng tiếng súng đang phát (nắm tay nạp đạn, cắt tail clip dài, v.v.)."""
        ch = cls._gun_sfx_channel()
        if ch:
            ch.stop()

    def _play_shot_sound(self):
        self._load_sounds_once()
        snd = self._SOUNDS.get(self.name)
        if snd is None:
            return
        ch = self._gun_sfx_channel()
        if ch:
            ch.play(snd)
        else:
            snd.play()

    # ---- Queries -------------------------------------------------------

    def can_shoot(self) -> bool:
        now = pygame.time.get_ticks()
        return (
            not self.is_reloading
            and self.current_ammo > 0
            and now - self._last_shot >= self.fire_rate
        )

    @property
    def ammo_display(self) -> str:
        if self.is_reloading:
            return "RELOADING..."
        return f"{self.current_ammo} / {self.ammo_capacity}"

    @property
    def reload_progress(self) -> float:
        """0.0 → 1.0 fraction of reload completed."""
        if not self.is_reloading:
            return 1.0
        elapsed = pygame.time.get_ticks() - self._reload_start
        return min(elapsed / self.reload_time, 1.0)

    # ---- Actions -------------------------------------------------------

    def shoot(self, x: float, y: float,
              direction: pygame.math.Vector2,
              all_sprites: pygame.sprite.Group,
              bullets: pygame.sprite.Group,
              play_sound: bool = True,
              fire_gesture: str | None = None) -> bool:
        """Spawn bullet(s); returns True if a shot was fired."""
        if not self.can_shoot():
            return False

        self._last_shot = pygame.time.get_ticks()
        self.current_ammo -= 1
        spd   = self._BULLET_SPEED.get(self.name, 13)
        color = self._BULLET_COLOR.get(self.name, (255, 230, 60))

        if self.name == "Shotgun":
            # 5 pellets with angular spread
            base_angle = math.atan2(direction.y, direction.x)
            for i in range(5):
                spread = (i - 2) * 0.14  # -0.28 … +0.28 rad
                a = base_angle + spread
                d = pygame.math.Vector2(math.cos(a), math.sin(a))
                b = Bullet(x, y, d, self.damage, spd, color, 800)
                all_sprites.add(b); bullets.add(b)

        elif self.name == "AK":
            # Minor random spread (recoil feel)
            spread = random.uniform(-0.04, 0.04)
            base = math.atan2(direction.y, direction.x) + spread
            d = pygame.math.Vector2(math.cos(base), math.sin(base))
            b = Bullet(x, y, d, self.damage, spd, color)
            all_sprites.add(b); bullets.add(b)

        else:  # Pistol — tight accurate shot
            b = Bullet(x, y, direction, self.damage, spd, color)
            all_sprites.add(b); bullets.add(b)

        # Âm thanh chỉ khi bắn thật (đã qua can_shoot: còn đạn, không đang reload, đủ fire rate).
        # Hết đạn / đang nạp → không vào đây → không có tiếng.
        if play_sound:
            if self.name in ("Shotgun", "AK"):
                # Cùng pose: thumb up + trỏ + giữa (màn 2 shotgun & màn 3 AK).
                if fire_gesture == "SHOTGUN_SHOOT":
                    self._play_shot_sound()
            else:
                self._play_shot_sound()
        return True

    def reload(self):
        if not self.is_reloading and self.current_ammo < self.ammo_capacity:
            self.is_reloading = True
            self._reload_start = pygame.time.get_ticks()

    def update(self):
        if self.is_reloading:
            if pygame.time.get_ticks() - self._reload_start >= self.reload_time:
                self.current_ammo = self.ammo_capacity
                self.is_reloading = False
