"""
menu.py — Main menu screen with Play, Story, Shop, Quit.
"""

import math
import os
import pygame
from settings import SCREEN_WIDTH, SCREEN_HEIGHT
import save_manager

# ── Đường dẫn nhạc nền ──────────────────────────────────────────────────────
_MUSIC_MENU = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets", "fonts", "landoftherisen-zombie-rave-446038.mp3"
)
_MUSIC_STORY = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets", "fonts", "melodyayresgriffiths-what-we-lost-tv-movie-game-theme-zombie-virus-apocalypse-143267.mp3"
)

# ── Colors ────────────────────────────────────────────────────────────────
_BG         = (8, 8, 16)
_WHITE      = (240, 240, 240)
_GRAY       = (120, 120, 130)
_GOLD       = (255, 215, 0)
_RED        = (220, 60, 60)
_GREEN      = (80, 220, 80)
_TITLE_GLOW = (100, 140, 255)

# ── Menu options ──────────────────────────────────────────────────────────
MENU_OPTIONS = ["Play", "Story", "How to Play", "Shop", "Quit"]


def _font(size, bold=False):
    return pygame.font.SysFont("consolas", size, bold=bold)


class _Particle:
    def __init__(self):
        import random
        self.x = random.randint(0, SCREEN_WIDTH)
        self.y = random.randint(0, SCREEN_HEIGHT)
        self.speed = random.uniform(0.2, 0.8)
        self.size = random.randint(1, 3)
        self.alpha = random.randint(30, 100)

    def update(self):
        self.y -= self.speed
        if self.y < -5:
            import random
            self.y = SCREEN_HEIGHT + 5
            self.x = random.randint(0, SCREEN_WIDTH)

    def draw(self, surface):
        s = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (150, 180, 255, self.alpha), (self.size, self.size), self.size)
        surface.blit(s, (int(self.x), int(self.y)))


STORY_TEXT = [
    "Năm 2031 — Virus Z-7 bùng phát toàn cầu.",
    "",
    "Một loại virus biến đổi gene bí ẩn đã biến hàng triệu",
    "người thành những xác sống khát máu. Trong vòng 72 giờ,",
    "nền văn minh sụp đổ. Các thành phố trở thành địa ngục.",
    "",
    "Bạn — một cựu binh đặc nhiệm — là một trong số ít",
    "người miễn nhiễm với virus. Máu của bạn chứa kháng thể",
    "có thể tạo ra vắc-xin cứu sống nhân loại.",
    "",
    "Nhưng trước tiên, bạn phải sống sót.",
    "",
    "Nhiệm vụ: Vượt qua Quarantine Zone, xuyên qua",
    "bệnh viện bị nhiễm, tìm đường đến phòng thí nghiệm",
    "để giao mẫu máu cho các nhà khoa học còn sống sót.",
    "",
    "Mỗi viên đạn đều quý giá. Mỗi giây đều đáng sống.",
    "",
    "                    LAST CURE",
    "            — Liệu Pháp Cuối Cùng —",
]

# ── Nội dung How to Play ─────────────────────────────────────────────────
HOWTOPLAY_SECTIONS = [
    {
        "title": "🎯 MỤC TIÊU",
        "lines": [
            "Tiêu diệt tất cả zombie qua từng đợt (wave).",
            "Sống sót đến cuối level để mở khóa level tiếp theo.",
            "Thu thập Gold để mua vũ khí mới trong Shop.",
        ],
    },
    {
        "title": "🖐️ ĐIỀU KHIỂN BẰNG CỬ CHỈ TAY (Camera)",
        "lines": [
            "✋ Di chuyển tay  →  Di chuyển tâm ngắm",
            "👆 Ngón trỏ + ngón cái giơ  →  Bắn (Pistol)",
            "✌️ Ngón trỏ + giữa + ngón cái  →  Bắn (Shotgun)",
            "✊ Nắm tay (Fist)  →  Nạp đạn (Reload)",
        ],
    },
    {
        "title": "⌨️ ĐIỀU KHIỂN BÀN PHÍM / CHUỘT",
        "lines": [
            "Chuột trái  →  Bắn",
            "Phím 1, 2, 3  →  Đổi vũ khí",
            "Phím R  →  Nạp đạn",
            "Phím G  →  Ném lựu đạn",
            "ESC  →  Thoát về Menu",
        ],
    },
    {
        "title": "🔫 VŨ KHÍ",
        "lines": [
            "Pistol  — Chính xác, đạn vô hạn khi reload.",
            "Shotgun — 5 viên/phát, sát thương gần cực mạnh.",
            "AK      — Tốc độ bắn cao, băng đạn lớn.",
            "→ Mua vũ khí mới tại Shop bằng Gold!",
        ],
    },
    {
        "title": "💡 MẸO CHƠI",
        "lines": [
            "• Auto-aim sẽ hỗ trợ ngắm zombie gần nhất.",
            "• Nạp đạn khi có khoảng trống giữa các đợt.",
            "• Lựu đạn có cooldown — dùng khi bị áp đảo!",
            "• Boss xuất hiện ở đợt cuối — tập trung hỏa lực!",
        ],
    },
]


def run_story(screen: pygame.Surface):
    """Display the story / lore screen."""
    clock = pygame.time.Clock()
    scroll_y = SCREEN_HEIGHT

    _play_music(_MUSIC_STORY, volume=0.6, fade_ms=2000)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                _stop_music()
                pygame.quit()
                raise SystemExit
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                    _stop_music(fade_ms=800)
                    return

        scroll_y -= 0.8
        screen.fill((5, 5, 10))

        y = scroll_y
        for line in STORY_TEXT:
            if -40 < y < SCREEN_HEIGHT + 40:
                alpha = 255
                if y < 80:
                    alpha = max(0, int(255 * (y / 80)))
                elif y > SCREEN_HEIGHT - 80:
                    alpha = max(0, int(255 * ((SCREEN_HEIGHT - y) / 80)))

                col = (180, 200, 160) if line.strip() else (100, 100, 100)
                if "LAST CURE" in line:
                    col = (255, 80, 60)
                    surf = _font(32, True).render(line, True, col)
                elif "Liệu Pháp" in line:
                    col = (200, 180, 120)
                    surf = _font(18, True).render(line, True, col)
                else:
                    surf = _font(18).render(line, True, col)

                surf.set_alpha(max(0, alpha))
                rect = surf.get_rect(center=(SCREEN_WIDTH // 2, int(y)))
                screen.blit(surf, rect)
            y += 34

        if y < -50:
            scroll_y = SCREEN_HEIGHT

        hint = _font(13).render("ESC / ENTER — Back to Menu", True, _GRAY)
        hint.set_alpha(120)
        screen.blit(hint, hint.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 24)))

        pygame.display.flip()
        clock.tick(60)


def run_howtoplay(screen: pygame.Surface):
    """Display the How to Play / game rules screen."""
    clock = pygame.time.Clock()
    scroll_offset = 0
    max_scroll = max(0, len(HOWTOPLAY_SECTIONS) * 180 - SCREEN_HEIGHT + 200)

    _play_music(_MUSIC_MENU, volume=0.4, fade_ms=1000)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                _stop_music()
                pygame.quit()
                raise SystemExit
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                    _stop_music(fade_ms=600)
                    return
                if event.key == pygame.K_DOWN:
                    scroll_offset = min(scroll_offset + 40, max_scroll)
                if event.key == pygame.K_UP:
                    scroll_offset = max(scroll_offset - 40, 0)
            if event.type == pygame.MOUSEWHEEL:
                scroll_offset = max(0, min(scroll_offset - event.y * 40, max_scroll))

        now = pygame.time.get_ticks()
        screen.fill((5, 8, 18))

        # Title
        glow_a = int(30 + 15 * math.sin(now / 500.0))
        glow_s = pygame.Surface((500, 60), pygame.SRCALPHA)
        pygame.draw.ellipse(glow_s, (80, 120, 220, glow_a), (0, 0, 500, 60))
        screen.blit(glow_s, (SCREEN_WIDTH // 2 - 250, 15))

        title = _font(36, True).render("HƯỚNG DẪN CHƠI", True, (200, 220, 255))
        screen.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 44)))

        # Sections
        cy = 100 - scroll_offset
        for sec in HOWTOPLAY_SECTIONS:
            if -200 < cy < SCREEN_HEIGHT + 50:
                # Section title bar
                bar_w = 560
                bar_x = SCREEN_WIDTH // 2 - bar_w // 2
                pygame.draw.rect(screen, (20, 30, 50), (bar_x, cy, bar_w, 32), border_radius=8)
                pygame.draw.rect(screen, (60, 80, 130), (bar_x, cy, bar_w, 32), 1, border_radius=8)
                st = _font(18, True).render(sec["title"], True, _GOLD)
                screen.blit(st, (bar_x + 16, cy + 6))

                # Lines
                ly = cy + 42
                for line in sec["lines"]:
                    if -30 < ly < SCREEN_HEIGHT + 30:
                        col = (180, 200, 170)
                        if line.startswith("→") or line.startswith("•"):
                            col = (140, 180, 140)
                        ls = _font(15).render(line, True, col)
                        screen.blit(ls, (bar_x + 24, ly))
                    ly += 26
                cy = ly + 16
            else:
                cy += 42 + len(sec["lines"]) * 26 + 16

        # Scroll indicator
        if max_scroll > 0:
            ratio = scroll_offset / max_scroll
            track_h = SCREEN_HEIGHT - 120
            thumb_h = max(30, int(track_h * (SCREEN_HEIGHT / (max_scroll + SCREEN_HEIGHT))))
            thumb_y = 80 + int(ratio * (track_h - thumb_h))
            pygame.draw.rect(screen, (30, 30, 40), (SCREEN_WIDTH - 14, 80, 8, track_h), border_radius=4)
            pygame.draw.rect(screen, (80, 100, 150), (SCREEN_WIDTH - 14, thumb_y, 8, thumb_h), border_radius=4)

        # Hint
        hint = _font(13).render("↑↓ / Scroll — Cuộn  |  ESC / ENTER — Quay lại", True, _GRAY)
        hint.set_alpha(140)
        screen.blit(hint, hint.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 22)))

        pygame.display.flip()
        clock.tick(60)


def _play_music(path: str, volume: float = 0.5, fade_ms: int = 1500):
    """Load và phát nhạc nền vòng lặp vô hạn."""
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        pygame.mixer.music.load(path)
        pygame.mixer.music.set_volume(volume)
        pygame.mixer.music.play(-1, fade_ms=fade_ms)
    except Exception as e:
        print(f"[Music] Không thể phát: {e}")


def _stop_music(fade_ms: int = 600):
    """Dừng nhạc đang phát với fade-out."""
    try:
        pygame.mixer.music.fadeout(fade_ms)
    except Exception:
        pass


def _play_menu_music():
    _play_music(_MUSIC_MENU, volume=0.5, fade_ms=1500)


def _stop_menu_music():
    _stop_music(fade_ms=600)


def run_menu(screen: pygame.Surface) -> str:
    """Run the main menu loop."""
    clock = pygame.time.Clock()
    selected = 0
    particles = [_Particle() for _ in range(60)]
    pygame.mouse.set_visible(True)

    _play_menu_music()

    while True:
        save_data = save_manager.load()
        gold = save_data["gold"]
        highest_level = save_data["highest_level"]

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                _stop_menu_music()
                return "quit"
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    selected = (selected - 1) % len(MENU_OPTIONS)
                if event.key == pygame.K_DOWN:
                    selected = (selected + 1) % len(MENU_OPTIONS)
                if event.key == pygame.K_RETURN:
                    _stop_menu_music()
                    return MENU_OPTIONS[selected].lower()
                if event.key == pygame.K_ESCAPE:
                    _stop_menu_music()
                    return "quit"
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = event.pos
                for i, opt in enumerate(MENU_OPTIONS):
                    btn_y = 310 + i * 52
                    btn_rect = pygame.Rect(SCREEN_WIDTH // 2 - 140, btn_y, 280, 44)
                    if btn_rect.collidepoint(mx, my):
                        _stop_menu_music()
                        return opt.lower()
            if event.type == pygame.MOUSEMOTION:
                mx, my = event.pos
                for i, _opt in enumerate(MENU_OPTIONS):
                    btn_y = 310 + i * 52
                    btn_rect = pygame.Rect(SCREEN_WIDTH // 2 - 140, btn_y, 280, 44)
                    if btn_rect.collidepoint(mx, my):
                        selected = i

        for p in particles:
            p.update()
        now = pygame.time.get_ticks()

        screen.fill(_BG)
        for p in particles:
            p.draw(screen)

        glow_alpha = int(40 + 20 * math.sin(now / 400.0))
        glow_surf = pygame.Surface((600, 120), pygame.SRCALPHA)
        pygame.draw.ellipse(glow_surf, (60, 80, 180, glow_alpha), (0, 0, 600, 120))
        screen.blit(glow_surf, (SCREEN_WIDTH // 2 - 300, 80))

        title1 = _font(64, True).render("LAST", True, (200, 220, 255))
        title2 = _font(64, True).render("CURE", True, (255, 80, 60))
        screen.blit(title1, title1.get_rect(center=(SCREEN_WIDTH // 2 - 80, 140)))
        screen.blit(title2, title2.get_rect(center=(SCREEN_WIDTH // 2 + 80, 140)))

        sub = _font(16).render("— Liệu Pháp Cuối Cùng —", True, (160, 150, 120))
        screen.blit(sub, sub.get_rect(center=(SCREEN_WIDTH // 2, 195)))

        gold_txt = _font(18, True).render(f"🪙 Gold: {gold}", True, _GOLD)
        screen.blit(gold_txt, gold_txt.get_rect(center=(SCREEN_WIDTH // 2, 240)))

        lvl_txt = _font(14).render(f"Highest Level: {highest_level}", True, _GRAY)
        screen.blit(lvl_txt, lvl_txt.get_rect(center=(SCREEN_WIDTH // 2, 268)))

        btn_spacing = 52
        btn_start_y = 310
        for i, opt in enumerate(MENU_OPTIONS):
            btn_y = btn_start_y + i * btn_spacing
            is_sel = (i == selected)
            btn_w, btn_h = 280, 44
            btn_x = SCREEN_WIDTH // 2 - btn_w // 2

            if is_sel:
                pulse = int(6 * math.sin(now / 150.0))
                pygame.draw.rect(
                    screen,
                    (40, 50, 70),
                    (btn_x - 4 - pulse, btn_y - 4 - pulse, btn_w + 8 + pulse * 2, btn_h + 8 + pulse * 2),
                    border_radius=14,
                )

            bg_col = (30, 40, 60) if is_sel else (20, 22, 30)
            border_col = _GOLD if is_sel else (50, 55, 65)
            pygame.draw.rect(screen, bg_col, (btn_x, btn_y, btn_w, btn_h), border_radius=10)
            pygame.draw.rect(screen, border_col, (btn_x, btn_y, btn_w, btn_h), 2, border_radius=10)

            icons = {"Play": "▶", "Story": "📖", "How to Play": "❓", "Shop": "🛒", "Quit": "✕"}
            icon_txt = _font(18).render(icons.get(opt, ""), True, _GOLD if is_sel else _GRAY)
            screen.blit(icon_txt, (btn_x + 18, btn_y + 8))

            txt_col = _WHITE if is_sel else _GRAY
            txt = _font(20, True).render(opt, True, txt_col)
            screen.blit(txt, txt.get_rect(center=(SCREEN_WIDTH // 2 + 10, btn_y + btn_h // 2)))

        ver = _font(12).render("v1.0  |  Z-Hand Survival", True, (50, 50, 60))
        screen.blit(ver, ver.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 20)))

        pygame.display.flip()
        clock.tick(60)

