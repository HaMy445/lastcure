"""
level_select.py — UI for choosing which level to play.
Levels unlock based on save data.
"""

import pygame
import save_manager
from settings import SCREEN_WIDTH, SCREEN_HEIGHT

_BG         = (10, 10, 15)
_PANEL      = (30, 30, 40)
_PANEL_SEL  = (50, 50, 70)
_LOCKED     = (20, 20, 25)
_BORDER     = (60, 60, 80)
_GOLD       = (255, 215, 0)
_WHITE      = (240, 240, 240)
_GRAY       = (100, 100, 110)
_RED        = (220, 60, 60)

LEVELS = [
    {"id": 1, "name": "Level 1: Quarantine Zone", "desc": "Survive the initial outbreak. Boss at 60s."},
    {"id": 2, "name": "Level 2: Hospital of the Damned", "desc": "Harder. Survive 2 minutes. Boss at 90s."},
    {"id": 3, "name": "Level 3: Bio Lab Zero", "desc": "Endgame. AK only. Survive 2:30. Boss at 1:50."},
]


def _font(size, bold=False):
    return pygame.font.SysFont("consolas", size, bold=bold)


def run_level_select(screen: pygame.Surface):
    clock = pygame.time.Clock()
    selected = 0
    pygame.mouse.set_visible(True)

    while True:
        save_data = save_manager.load()
        highest_level = save_data["highest_level"]

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return "menu"
                if event.key == pygame.K_UP:
                    selected = (selected - 1) % len(LEVELS)
                if event.key == pygame.K_DOWN:
                    selected = (selected + 1) % len(LEVELS)
                if event.key == pygame.K_RETURN:
                    lvl_id = LEVELS[selected]["id"]
                    if lvl_id <= highest_level:
                        return lvl_id
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = event.pos
                card_w, card_h = 500, 100
                card_x = (SCREEN_WIDTH - card_w) // 2
                for i, lvl in enumerate(LEVELS):
                    card_y = 180 + i * (card_h + 20)
                    rect = pygame.Rect(card_x, card_y, card_w, card_h)
                    if rect.collidepoint(mx, my):
                        selected = i
                        lvl_id = lvl["id"]
                        if lvl_id <= highest_level:
                            return lvl_id
            if event.type == pygame.MOUSEMOTION:
                mx, my = event.pos
                card_w, card_h = 500, 100
                card_x = (SCREEN_WIDTH - card_w) // 2
                for i, _lvl in enumerate(LEVELS):
                    card_y = 180 + i * (card_h + 20)
                    rect = pygame.Rect(card_x, card_y, card_w, card_h)
                    if rect.collidepoint(mx, my):
                        selected = i

        screen.fill(_BG)
        title = _font(40, True).render("SELECT LEVEL", True, _WHITE)
        screen.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 70)))

        card_w, card_h = 500, 100
        card_x = (SCREEN_WIDTH - card_w) // 2
        for i, lvl in enumerate(LEVELS):
            card_y = 180 + i * (card_h + 20)
            is_sel = (i == selected)
            lvl_id = lvl["id"]
            unlocked = (lvl_id <= highest_level)

            bg_col = _PANEL_SEL if is_sel else _PANEL
            if not unlocked:
                bg_col = _LOCKED
            border_col = _GOLD if is_sel else _BORDER

            pygame.draw.rect(screen, bg_col, (card_x, card_y, card_w, card_h), border_radius=10)
            pygame.draw.rect(screen, border_col, (card_x, card_y, card_w, card_h), 2, border_radius=10)

            title_col = _WHITE if unlocked else _GRAY
            title_surf = _font(24, True).render(lvl["name"], True, title_col)
            screen.blit(title_surf, (card_x + 20, card_y + 15))

            desc_col = (180, 180, 190) if unlocked else (80, 80, 90)
            desc_surf = _font(15).render(lvl["desc"], True, desc_col)
            screen.blit(desc_surf, (card_x + 20, card_y + 55))

            if not unlocked:
                lock_surf = _font(20, True).render("LOCKED", True, _RED)
                screen.blit(lock_surf, (card_x + card_w - 90, card_y + 35))
            elif is_sel:
                arr = _font(20, True).render("PRESS ENTER", True, _GOLD)
                screen.blit(arr, (card_x + card_w - 140, card_y + 35))

        hint = _font(14).render("↑↓ Select  |  ENTER Play  |  ESC Back to Menu", True, _GRAY)
        screen.blit(hint, hint.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 40)))

        pygame.display.flip()
        clock.tick(30)

