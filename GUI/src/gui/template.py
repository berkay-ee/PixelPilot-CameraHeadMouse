from typing import Callable, Optional
import flet as ft


def make_border(width: int = 1, color: str = "#CCCCCC") -> ft.Border:
    """Creates a uniform Flet border compatible with modern Flet versions."""
    try:
        return ft.Border.all(width, color)
    except Exception:
        side = ft.BorderSide(width, color)
        return ft.Border(top=side, right=side, bottom=side, left=side)


# =============================================================================
# 1. COLOR PALETTES (WCAG AAA & Cognitive Accessibility Standards)
# =============================================================================
COLOR_TEMPLATES = {
    "light": {
        "id": "light",
        "name": "Standart Mod",
        "description": "Bright and balanced colors for everyday use. Offers a standard brightness that is easy on the eyes.",
        "bg": "#F8FAFC",
        "surface": "#FFFFFF",
        "primary": "#2563EB",
        "text": "#0F172A",
        "text_secondary": "#64748B",
        "border": "#E2E8F0",
        "theme_mode": ft.ThemeMode.LIGHT,
    },
    "night": {
        "id": "night",
        "name": "Night Mode (Dark)",
        "description": "Deep navy and black tones prevent glare in low light. Reduces eye strain.",
        "bg": "#0B0F19",
        "surface": "#1E293B",
        "primary": "#38BDF8",
        "text": "#F8FAFC",
        "text_secondary": "#94A3B8",
        "border": "#334155",
        "theme_mode": ft.ThemeMode.DARK,
    },
    "reading": {
        "id": "reading",
        "name": "Reading Mode",
        "description": "Warm cream and coffee tones that block blue light soothe the eyes with prolonged use.",
        "bg": "#F5EFE6",
        "surface": "#E8DFCA",
        "primary": "#8D6E63",
        "text": "#3E2723",
        "text_secondary": "#5D4037",
        "border": "#D7CCC8",
        "theme_mode": ft.ThemeMode.LIGHT,
    },
    "comfort": {
        "id": "comfort",
        "name": "Eye Comfort Mode",
        "description": "Soft, matte slate grey and sage green accents. High contrast prevents glare.",
        "bg": "#22272E",
        "surface": "#2D333B",
        "primary": "#7EE787",
        "text": "#ADBAC7",
        "text_secondary": "#768390",
        "border": "#444C56",
        "theme_mode": ft.ThemeMode.DARK,
    },
    "low_vision": {
        "id": "low_vision",
        "name": "Low Vision (High Contrast)",
        "description": "Pure yellow on solid black. Accessibility gold standard for severe visual impairment. Maximum visibility, zero glare.",
        "bg": "#000000",
        "surface": "#000000",
        "primary": "#FFFF00",
        "text": "#FFFF00",
        "text_secondary": "#FFCC00",
        "border": "#FFFF00",
        "theme_mode": ft.ThemeMode.DARK,
    },
    "light_scatter": {
        "id": "light_scatter",
        "name": "Light Scatter (Dark AAA)",
        "description": "Prevents screen from acting like a flashlight for photophobia. Muted white text stops visual bleeding.",
        "bg": "#121212",
        "surface": "#1C1C1C",
        "primary": "#66B2FF",
        "text": "#E0E0E0",
        "text_secondary": "#9E9E9E",
        "border": "#424242",
        "theme_mode": ft.ThemeMode.DARK,
    },
    "okabe_ito": {
        "id": "okabe_ito",
        "name": "Colorblind (Okabe-Ito)",
        "description": "Universally safe Okabe-Ito palette. Uses distinct shifted hues (Sky Blue, Orange) for extreme clarity.",
        "bg": "#F0F0F0",
        "surface": "#FFFFFF",
        "primary": "#0072B2",
        "text": "#121212",
        "text_secondary": "#0072B2",
        "border": "#E69F00",
        "theme_mode": ft.ThemeMode.LIGHT,
    },
    "soft_contrast": {
        "id": "soft_contrast",
        "name": "Soft Contrast (Cognitive)",
        "description": "Lowers contrast ratio to prevent text vibration for perceptual processing disorders. Uses warm, soft creams.",
        "bg": "#FDF8F5",
        "surface": "#F0F4F8",
        "primary": "#3182CE",
        "text": "#2D3748",
        "text_secondary": "#4A5568",
        "border": "#CBD5E0",
        "theme_mode": ft.ThemeMode.LIGHT,
    },
}


# =============================================================================
# 2. HEAD-MOUSE USAGE PRESETS
# =============================================================================
USAGE_PRESETS = {
    "precision": {
        "name": "Hassas Çizim & Tasarım",
        "description": "Yüksek titreşim filtresi, düşük imleç hızı. Mikrometre seviyesinde tıklamalar için.",
        "speed": 2,
        "smoothing": 0.85,
        "icon": "brush",
    },
    "general": {
        "name": "Standart Ofis & Gezinme",
        "description": "Dengeli imleç hızı ve standart tıklama eşiği. Günlük Windows/Mac kullanımı içindir.",
        "speed": 5,
        "smoothing": 0.60,
        "icon": "desktop_mac",
    },
    "fast": {
        "name": "Hızlı Gezinme & Tepki",
        "description": "Geniş kafa hareketleri için yüksek hız, minimum gecikme. Oyunlar ve hızlı geçişler için.",
        "speed": 8,
        "smoothing": 0.25,
        "icon": "speed",
    },
}


# =============================================================================
# 3. TEMPLATE & THEME SELECTION PAGE
# =============================================================================
class TemplatePage(ft.Container):
    """GUI view for selecting accessibility color palettes and cursor sensitivity presets."""

    def __init__(
        self,
        on_theme_select: Optional[Callable[[dict], None]] = None,
        on_preset_select: Optional[Callable[[dict], None]] = None,
        current_theme_key: str = "light",
    ):
        super().__init__(expand=True, padding=20)
        self.on_theme_select = on_theme_select
        self.on_preset_select = on_preset_select
        self.current_theme = COLOR_TEMPLATES.get(current_theme_key, COLOR_TEMPLATES["light"])
        self.build_ui()

    def apply_theme(self, new_theme: dict) -> None:
        """Rebuilds the page in place when a new theme is applied."""
        self.current_theme = new_theme
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass

    @staticmethod
    def _build_outlined_button(text: str, icon: str, fg_color: str) -> ft.Container:
        return ft.Container(
            content=ft.Row(
                [
                    ft.Icon(icon, size=16, color=fg_color),
                    ft.Text(text, size=13, weight=ft.FontWeight.BOLD, color=fg_color),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            border=make_border(1, fg_color),
            height=42,
            border_radius=8,
        )

    def build_ui(self) -> None:
        theme = self.current_theme
        self.content = ft.ListView(
            expand=True,
            spacing=20,
            controls=[
                ft.Text("Color Templates", size=24, weight=ft.FontWeight.BOLD, color=theme["text"]),
                ft.Text(
                    "Choose the color theme that best fits your workspace and visual sensitivity:",
                    size=14,
                    color=theme["text_secondary"],
                ),
                self._build_theme_cards(),
                ft.Divider(height=30, color="transparent"),
                ft.Text(
                    "Primary Mouse Sensitivity Profiles",
                    size=24,
                    weight=ft.FontWeight.BOLD,
                    color=theme["text"],
                ),
                ft.Text(
                    "Pre-designed cursor and filtering templates for different scenarios:",
                    size=14,
                    color=theme["text_secondary"],
                ),
                self._build_preset_cards(),
            ],
        )

    def _build_theme_cards(self) -> ft.ResponsiveRow:
        cards = []
        for key, t in COLOR_TEMPLATES.items():
            is_active = (key == self.current_theme["id"])
            border_color = t["primary"] if is_active else t["border"]

            palette_strip = ft.Container(
                height=35,
                border_radius=8,
                border=make_border(1, t["border"]),
                clip_behavior=ft.ClipBehavior.HARD_EDGE,
                content=ft.Row(
                    [
                        ft.Container(expand=1, bgcolor=t["primary"], tooltip="Primary"),
                        ft.Container(expand=1, bgcolor=t["bg"], tooltip="Background"),
                        ft.Container(expand=1, bgcolor=t["surface"], tooltip="Surface"),
                        ft.Container(expand=1, bgcolor=t["text"], tooltip="Text"),
                    ],
                    spacing=0,
                ),
            )

            cards.append(
                ft.Container(
                    height=220,
                    padding=20,
                    border_radius=12,
                    bgcolor=t["surface"],
                    border=make_border(2, border_color),
                    on_click=lambda _e, k=key: self._handle_theme_change(k),
                    content=ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.Container(
                                        width=18,
                                        height=18,
                                        border_radius=9,
                                        bgcolor=t["primary"] if is_active else "transparent",
                                        border=make_border(2, t["primary"]),
                                    ),
                                    ft.Text(t["name"], weight=ft.FontWeight.BOLD, size=15, color=t["text"]),
                                ],
                                alignment=ft.MainAxisAlignment.START,
                                spacing=10,
                            ),
                            ft.Text(t["description"], size=13, color=t["text_secondary"]),
                            ft.Container(expand=True),
                            palette_strip,
                        ],
                        spacing=12,
                    ),
                    col={"sm": 12, "md": 6, "lg": 4},
                )
            )
        return ft.ResponsiveRow(controls=cards, spacing=15)

    def _build_preset_cards(self) -> ft.ResponsiveRow:
        theme = self.current_theme
        cards = []
        for p in USAGE_PRESETS.values():
            cards.append(
                ft.Container(
                    height=230,
                    padding=20,
                    border_radius=12,
                    bgcolor=theme["surface"],
                    border=make_border(2, theme["border"]),
                    on_click=lambda _e, preset=p: self._handle_preset_change(preset),
                    content=ft.Column(
                        [
                            ft.Row([
                                ft.Icon(p["icon"], size=22, color=theme["text"]),
                                ft.Text(p["name"], weight=ft.FontWeight.BOLD, size=16, color=theme["text"]),
                            ]),
                            ft.Text(p["description"], size=13, color=theme["text_secondary"]),
                            ft.Text(
                                f"Hız Çarpanı: {p['speed']}x\nFiltreleme: %{int(p['smoothing'] * 100)}",
                                size=12,
                                weight=ft.FontWeight.BOLD,
                                color=theme["primary"],
                            ),
                            ft.Container(expand=True),
                            self._build_outlined_button(
                                text="Şablonu Yükle",
                                icon="bolt",
                                fg_color=theme["text"],
                            ),
                        ],
                        spacing=12,
                    ),
                    col={"sm": 12, "md": 4},
                )
            )
        return ft.ResponsiveRow(controls=cards, spacing=15)

    def _handle_theme_change(self, theme_key: str) -> None:
        new_theme = COLOR_TEMPLATES[theme_key]
        self.apply_theme(new_theme)
        if self.on_theme_select:
            self.on_theme_select(new_theme)

    def _handle_preset_change(self, preset: dict) -> None:
        if self.on_preset_select:
            self.on_preset_select(preset)