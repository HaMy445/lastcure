"""
player.py — Side-scrolling stationary player.

The player stands at a fixed X position on screen.
Only the arm rotates to aim up/down/left based on the crosshair position.
Supports 3 weapons, OPEN_HAND grenade, and invincibility frames.
"""

import math
import pygame
from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT, GROUND_Y, PLAYER_X,
    PLAYER_HEALTH, PLAYER_MAX_HEALTH,
    WHITE, RED, YELLOW,
    WEAPONS,
)
from entities.weapon import Weapon, Bullet


class Player(pygame.sprite.Sprite):
    INVINCIBLE_MS  = 1500   # ms of invincibility after a hit
    GRENADE_DAMAGE = 120
    GRENADE_RADIUS = 220
    GRENADE_COOLDOWN = 6000  # ms

    def __init__(self, bullet_group: pygame.sprite.Group,
                 allowed_weapons: list[str] | None = None):
        super().__init__()

        self.pos = pygame.math.Vector2(PLAYER_X, GROUND_Y)
        self.health     = PLAYER_HEALTH
        self.max_health = PLAYER_MAX_HEALTH
        self.score      = 0
        self._alive     = True

        # Weapons — only create allowed ones (default: all)
        if allowed_weapons is None:
            allowed_weapons = list(WEAPONS.keys())
        self.weapons: list[Weapon] = [
            Weapon(name) for name in allowed_weapons if name in WEAPONS
        ]
        self._weapon_idx = 0
        self._bullet_group = bullet_group
        self._all_sprites  = bullet_group  # weapon.shoot needs all_sprites too; share same group

        # Invincibility
        self._inv_until  = 0
        self._blink_show = True

        # Grenade / OPEN_HAND skill
        self._grenade_until = 0

        # Aim angle (radians, 0 = right)
        self._aim_angle = 0.0

        # Build base sprite image (side-view character)
        SIZE = 96
        self.image = pygame.Surface((SIZE, SIZE), pygame.SRCALPHA)
        self._size = SIZE
        self._build_sprite()
        self.rect = self.image.get_rect(midbottom=(int(self.pos.x), int(self.pos.y)))

    # ── Sprite building ───────────────────────────────────────────

    def _build_sprite(self, aim_angle: float = 0.0):
        """Re-draw the player sprite with arm pointing at aim_angle."""
        S = self._size
        s = pygame.Surface((S, S), pygame.SRCALPHA)

        cx = S // 2
        foot_y = S - 4

        # Shadow ellipse
        pygame.draw.ellipse(s, (0, 0, 0, 60), (cx - 22, foot_y - 6, 44, 12))

        # Legs
        leg_col = (40, 40, 100)
        pygame.draw.rect(s, leg_col, (cx - 14, foot_y - 28, 10, 28), border_radius=3)
        pygame.draw.rect(s, leg_col, (cx + 4,  foot_y - 28, 10, 28), border_radius=3)
        # Boots
        pygame.draw.rect(s, (30, 20, 20), (cx - 16, foot_y - 8, 13, 8), border_radius=2)
        pygame.draw.rect(s, (30, 20, 20), (cx + 3,  foot_y - 8, 13, 8), border_radius=2)

        # Body / torso
        body_top = foot_y - 60
        pygame.draw.rect(s, (60, 80, 120), (cx - 16, body_top, 32, 32), border_radius=5)
        # Belt
        pygame.draw.rect(s, (100, 80, 30), (cx - 16, body_top + 26, 32, 5))

        # Head
        head_cy = body_top - 16
        pygame.draw.circle(s, (210, 175, 130), (cx, head_cy), 16)
        # Hair
        pygame.draw.arc(s, (40, 30, 20), (cx - 16, head_cy - 18, 32, 24), 0, math.pi, 4)
        # Eye (always faces right)
        pygame.draw.circle(s, (20, 20, 20), (cx + 8, head_cy - 2), 3)

        # Arm + Gun — rotates with aim angle
        shoulder_x = cx + 12
        shoulder_y = body_top + 10
        arm_len = 22
        gun_len = 18
        angle = aim_angle  # in radians; 0 = right

        # clamp angle so arm doesn't flip below belt (roughly)
        angle = max(-math.pi * 0.65, min(math.pi * 0.35, angle))

        arm_end_x = shoulder_x + int(arm_len * math.cos(angle))
        arm_end_y = shoulder_y + int(arm_len * math.sin(angle))
        gun_end_x = arm_end_x + int(gun_len * math.cos(angle))
        gun_end_y = arm_end_y + int(gun_len * math.sin(angle))

        # Upper arm
        pygame.draw.line(s, (190, 155, 120), (shoulder_x, shoulder_y),
                         (arm_end_x, arm_end_y), 6)
        # Gun barrel
        pygame.draw.line(s, (60, 60, 60), (arm_end_x, arm_end_y),
                         (gun_end_x, gun_end_y), 5)
        pygame.draw.circle(s, (80, 80, 80), (arm_end_x, arm_end_y), 5)  # grip

        self.image = s

    # ── Aiming ────────────────────────────────────────────────────

    def aim_at_screen(self, screen_x: int, screen_y: int):
        """Point the arm toward a screen coordinate."""
        shoulder_sx = int(self.pos.x) + (self._size // 2) + 12  # rough shoulder screen X
        shoulder_sy = int(self.pos.y) - self._size + 10 + 10      # shoulder screen Y
        dx = screen_x - shoulder_sx
        dy = screen_y - shoulder_sy
        self._aim_angle = math.atan2(dy, dx)
        self._build_sprite(self._aim_angle)
        self.rect = self.image.get_rect(midbottom=(int(self.pos.x), int(self.pos.y)))

    # ── Shooting ──────────────────────────────────────────────────

    def shoot(self, play_sound: bool = True, fire_gesture: str | None = None) -> bool:
        """Fire the current weapon using aim angle. Returns True if a shot was fired."""
        import math
        direction = pygame.math.Vector2(math.cos(self._aim_angle), math.sin(self._aim_angle))
        # Muzzle position: near gun tip
        S = self._size
        shoulder_x = self.pos.x + 12
        shoulder_y = self.pos.y - S + 10 + 10
        muzzle_x = shoulder_x + 40 * math.cos(self._aim_angle)
        muzzle_y = shoulder_y + 40 * math.sin(self._aim_angle)
        return self.weapon.shoot(
            muzzle_x,
            muzzle_y,
            direction,
            self._all_sprites,
            self._bullet_group,
            play_sound=play_sound,
            fire_gesture=fire_gesture,
        )

    def reload(self):
        self.weapon.reload()

    def throw_grenade(self, zombies: pygame.sprite.Group) -> bool:
        """AoE damage to all zombies in range. Returns True if grenade was thrown."""
        now = pygame.time.get_ticks()
        if now < self._grenade_until:
            return False  # still on cooldown
        self._grenade_until = now + self.GRENADE_COOLDOWN
        for z in zombies:
            if z.is_alive():
                dist = math.hypot(z.pos.x - self.pos.x, z.pos.y - self.pos.y)
                if dist < self.GRENADE_RADIUS:
                    z.take_damage(self.GRENADE_DAMAGE,
                                  pygame.math.Vector2(z.pos.x - self.pos.x, 0).normalize()
                                  if z.pos.x != self.pos.x else pygame.math.Vector2(1, 0))
        return True

    @property
    def grenade_cooldown_ratio(self) -> float:
        """0.0 = cooldown done, 1.0 = just used."""
        now = pygame.time.get_ticks()
        if now >= self._grenade_until:
            return 0.0
        return (self._grenade_until - now) / self.GRENADE_COOLDOWN

    # ── Damage ────────────────────────────────────────────────────

    def take_damage(self, amount: int):
        now = pygame.time.get_ticks()
        if now < self._inv_until:
            return
        self.health = max(0, self.health - amount)
        self._inv_until = now + self.INVINCIBLE_MS
        if self.health <= 0:
            self._alive = False

    def is_alive(self) -> bool:
        return self._alive

    # ── Weapon switching ──────────────────────────────────────────

    def switch_weapon(self, idx: int):
        if 0 <= idx < len(self.weapons):
            self._weapon_idx = idx

    def switch_weapon_by_name(self, weapon_name: str) -> bool:
        """Switch to a weapon by its display name. Returns True if switched."""
        for idx, weapon in enumerate(self.weapons):
            if weapon.name == weapon_name:
                self._weapon_idx = idx
                return True
        return False

    @property
    def weapon(self) -> Weapon:
        return self.weapons[self._weapon_idx]

    # ── Score ─────────────────────────────────────────────────────

    def add_score(self, amount: int):
        self.score += amount

    # ── Update ────────────────────────────────────────────────────

    def update(self):
        self.weapon.update()

        now = pygame.time.get_ticks()
        # Blink when invincible
        if now < self._inv_until:
            self._blink_show = not self._blink_show
        else:
            self._blink_show = True

        if not self._blink_show:
            blank = pygame.Surface(self.image.get_size(), pygame.SRCALPHA)
            self._draw_image = blank
        else:
            self._draw_image = self.image

    def draw(self, surface: pygame.Surface):
        """Use this instead of Group.draw to respect blink."""
        surface.blit(self._draw_image, self.rect)
