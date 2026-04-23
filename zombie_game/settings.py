# settings.py
import os

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Game Constants — detect monitor resolution for fullscreen
import pygame as _pg
_pg.init()
_info = _pg.display.Info()
SCREEN_WIDTH = _info.current_w
SCREEN_HEIGHT = _info.current_h
_pg.quit()  # Reset so game can re-init later

FPS = 60
TITLE = "Last Signal"

# Colors (R, G, B)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
GRAY = (128, 128, 128)
YELLOW = (255, 255, 0)

# Gesture Confidence
CONFIDENCE_THRESHOLD = 0.7

# Side-scrolling layout
GROUND_Y = int(SCREEN_HEIGHT * 0.78)   # ~78% from top (was 560/720)
PLAYER_X = int(SCREEN_WIDTH * 0.15)    # ~15% from left (was 200/1280)

# Player
PLAYER_HEALTH = 150
PLAYER_MAX_HEALTH = 150
PLAYER_SPEED = 0        # Player is stationary — no movement

# Regular Zombie
ZOMBIE_SPEED = 1.5
ZOMBIE_HEALTH = 20
ZOMBIE_DAMAGE = 5
ZOMBIE_ATTACK_COOLDOWN = 1200  # ms

# Fast Zombie
FAST_ZOMBIE_SPEED = 3.2
FAST_ZOMBIE_HEALTH = 15
FAST_ZOMBIE_DAMAGE = 5

# Boss: The Brute
BRUTE_HEALTH = 300
BRUTE_SPEED = 0.9
BRUTE_DAMAGE = 35
BRUTE_ATTACK_COOLDOWN = 2000  # ms

# Weapon Setup (Name -> Stats)
WEAPONS = {
    "Pistol": {
        "price": 0,
        "damage": 10,
        "ammo_capacity": 15,
        "reload_time": 1000 # ms
    },
    "Shotgun": {
        "price": 500,
        "damage": 30, # per pellet
        "ammo_capacity": 5,
        "reload_time": 2000 # ms
    },
    "AK": {
        "price": 1000,
        "damage": 20,
        "ammo_capacity": 30,
        "reload_time": 1500 # ms
    }
}
