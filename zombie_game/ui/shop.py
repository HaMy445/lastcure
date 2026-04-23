"""
shop.py — In-game weapon shop screen.
Players spend gold to unlock weapons permanently.
"""

import os
import pygame
import save_manager
from settings import SCREEN_WIDTH, SCREEN_HEIGHT, WEAPONS

# ── Nhạc nền Shop ───────────────────────────────────────────────────────
_MUSIC_SHOP = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets", "fonts", "landoftherisen-zombie-rave-446038.mp3"
)


def _play_shop_music():
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        pygame.mixer.music.load(_MUSIC_SHOP)
        pygame.mixer.music.set_volume(0.5)
        pygame.mixer.music.play(-1, fade_ms=1200)
    except Exception as e:
        print(f"[Shop] Không thể phát nhạc: {e}")


def _stop_shop_music():
    try:
        pygame.mixer.music.fadeout(600)
    except Exception:
        pass

SHOP_ITEMS = [
    {
        "name": "Pistol",
        "price": 0,
        "desc": "Standard sidearm. Reliable and accurate.",
        "icon_color": (200, 200, 100),
    },
    {
        "name": "Shotgun",
        "price": 300,
        "desc": "5 pellets per blast. Devastating at close range.",
        "icon_color": (255, 150, 50),
    },
    {
        "name": "AK",
        "price": 600,
        "desc": "Full-auto assault rifle. High fire rate.",
        "icon_color": (100, 255, 100),
    },
]

_BG       = (12, 12, 20)
_PANEL    = (25, 28, 38)
_BORDER   = (60, 65, 80)
_GOLD_COL = (255, 215, 0)
_GREEN    = (80, 220, 80)
_RED      = (220, 60, 60)
_WHITE    = (240, 240, 240)
_GRAY     = (120, 120, 130)
_TITLE_COL = (180, 200, 255)


def _font(size, bold=False):
    return pygame.font.SysFont("consolas", size, bold=bold)


def _draw_weapon_card(surface, item, x, y, w, h, owned, can_afford, selected):
    bg = (35, 45, 35) if owned else (_PANEL if can_afford else (30, 20, 20))
    border = _GOLD_COL if selected else (_GREEN if owned else _BORDER)
    pygame.draw.rect(surface, bg, (x, y, w, h), border_radius=12)
    pygame.draw.rect(surface, border, (x, y, w, h), 2, border_radius=12)

    icon_cx = x + 50
    icon_cy = y + h // 2
    pygame.draw.circle(surface, item["icon_color"], (icon_cx, icon_cy), 28)
    pygame.draw.circle(surface, (255, 255, 255, 80), (icon_cx, icon_cy), 28, 2)

    pygame.draw.rect(surface, (40, 40, 40), (icon_cx - 16, icon_cy - 4, 32, 8), border_radius=3)
    pygame.draw.rect(surface, (50, 50, 50), (icon_cx - 4, icon_cy + 2, 8, 14), border_radius=2)

    name_surf = _font(22, True).render(item["name"], True, _WHITE)
    surface.blit(name_surf, (x + 95, y + 14))
    desc_surf = _font(13).render(item["desc"], True, _GRAY)
    surface.blit(desc_surf, (x + 95, y + 42))

    if owned:
        status = _font(16, True).render("✓ OWNED", True, _GREEN)
        surface.blit(status, (x + 95, y + h - 34))
    else:
        price_str = f"🪙 {item['price']} Gold"
        col = _GOLD_COL if can_afford else _RED
        price_surf = _font(16, True).render(price_str, True, col)
        surface.blit(price_surf, (x + 95, y + h - 34))

    if item["name"] in WEAPONS:
        stats = WEAPONS[item["name"]]
        stat_str = f"DMG: {stats['damage']}  |  Ammo: {stats['ammo_capacity']}  |  Reload: {stats['reload_time']}ms"
        stat_surf = _font(11).render(stat_str, True, (140, 150, 170))
        surface.blit(stat_surf, (x + 95, y + 62))


def run_shop(screen: pygame.Surface) -> str:
    clock = pygame.time.Clock()
    selected = 0

    _play_shop_music()

    while True:
        save_data = save_manager.load()
        gold = save_data["gold"]
        unlocked = save_data["unlocked_weapons"]

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                _stop_shop_music()
                pygame.quit()
                raise SystemExit
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    _stop_shop_music()
                    return "menu"
                if event.key == pygame.K_UP:
                    selected = (selected - 1) % len(SHOP_ITEMS)
                if event.key == pygame.K_DOWN:
                    selected = (selected + 1) % len(SHOP_ITEMS)
                if event.key == pygame.K_RETURN:
                    item = SHOP_ITEMS[selected]
                    if item["name"] not in unlocked and gold >= item["price"]:
                        save_data["gold"] -= item["price"]
                        save_data["unlocked_weapons"].append(item["name"])
                        save_manager.save(save_data)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = event.pos
                card_w, card_h = 500, 110
                card_x = (SCREEN_WIDTH - card_w) // 2
                for i, item in enumerate(SHOP_ITEMS):
                    card_y = 180 + i * (card_h + 16)
                    if card_x <= mx <= card_x + card_w and card_y <= my <= card_y + card_h:
                        selected = i
                        if item["name"] not in unlocked and gold >= item["price"]:
                            save_data["gold"] -= item["price"]
                            save_data["unlocked_weapons"].append(item["name"])
                            save_manager.save(save_data)

        screen.fill(_BG)
        title = _font(40, True).render("WEAPON SHOP", True, _TITLE_COL)
        screen.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 60)))
        gold_surf = _font(24, True).render(f"🪙 Gold: {gold}", True, _GOLD_COL)
        screen.blit(gold_surf, gold_surf.get_rect(center=(SCREEN_WIDTH // 2, 110)))

        card_w, card_h = 500, 110
        card_x = (SCREEN_WIDTH - card_w) // 2
        for i, item in enumerate(SHOP_ITEMS):
            card_y = 180 + i * (card_h + 16)
            owned = item["name"] in unlocked
            can_afford = gold >= item["price"]
            _draw_weapon_card(screen, item, card_x, card_y, card_w, card_h, owned, can_afford, i == selected)

        hint = _font(14).render("↑↓ Select  |  ENTER Buy  |  ESC Back to Menu", True, _GRAY)
        screen.blit(hint, hint.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 40)))

        pygame.display.flip()
        clock.tick(30)

