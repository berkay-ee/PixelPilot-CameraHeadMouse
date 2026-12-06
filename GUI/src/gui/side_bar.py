from typing import Callable, Optional
import flet as ft


class Sidebar(ft.Container):
    """Camera-only navigation sidebar with in-place theme switching."""

    MENU_ITEMS = (
        ("Desktop", ft.Icons.DESKTOP_MAC, "Desktop"),
        ("Camera", ft.Icons.CAMERA_ALT, "Camera"),
        ("Cursor Control", ft.Icons.NEAR_ME, "Cursor Control"),
        ("Mouse Bindings", ft.Icons.MOUSE, "Mouse Bindings"),
        ("Apps", ft.Icons.GRID_VIEW, "Apps"),
        ("Face Gesture", ft.Icons.FACE, "Face Gesture"),
        ("Templates", ft.Icons.PALETTE, "Templates"),
    )

    def __init__(self, on_menu_click: Callable[[str], None], current_theme: Optional[dict] = None):
        super().__init__()
        self.on_menu_click = on_menu_click
        self.current_theme = current_theme or {
            "bg": "#F8FAFC",
            "surface": "#FFFFFF",
            "primary": "#2563EB",
            "text": "#0F172A",
            "text_secondary": "#64748B",
            "border": "#E2E8F0",
        }

        self.width = 250
        self.padding = 20
        self.build_ui()

    def apply_theme(self, new_theme: dict) -> None:
        self.current_theme = new_theme
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass

    def _build_nav_item(self, text: str, icon, route_name: str) -> ft.Container:
        theme = self.current_theme
        return ft.Container(
            content=ft.Row(
                [
                    ft.Icon(icon, size=20, color=theme["text_secondary"]),
                    ft.Text(text, size=14, color=theme["text"]),
                ],
                spacing=12,
            ),
            padding=12,
            border_radius=8,
            ink=True,
            on_click=lambda _e, route=route_name: self.on_menu_click(route),
        )

    def build_ui(self) -> None:
        theme = self.current_theme
        self.bgcolor = theme["surface"]
        self.content = ft.Column(
            [
                ft.Row(
                    [
                        ft.Icon(ft.Icons.NAVIGATION, color=theme["primary"], size=24),
                        ft.Text("PixelPilot", size=16, weight=ft.FontWeight.BOLD, color=theme["text"]),
                    ],
                    spacing=10,
                ),
                ft.Divider(height=20, color=theme["border"]),
                ft.Text("MENÜ", size=10, weight=ft.FontWeight.BOLD, color=theme["text_secondary"]),
                *(self._build_nav_item(label, icon, route) for label, icon, route in self.MENU_ITEMS),
            ],
            spacing=5,
        )