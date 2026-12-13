from typing import Callable, Optional
import flet as ft


class Sidebar(ft.Container):
    """Left navigation sidebar with uniform button/text sizing and bottom version footer."""

    MENU_ITEMS = (
        ("Desktop", ft.Icons.DASHBOARD),
        ("Camera", ft.Icons.VIDEOCAM),
        ("Cursor Control", ft.Icons.MOUSE),
        ("Mouse Bindings", ft.Icons.TOUCH_APP),
        ("Radial Menu", ft.Icons.RADAR),
        ("Apps", ft.Icons.APPS),
        ("Face Gesture", ft.Icons.FACE),
        ("Templates", ft.Icons.PALETTE),
    )

    def __init__(
        self,
        on_menu_click: Callable[[str], None],
        current_theme: Optional[dict] = None,
        app_version: str = "v1.0.0",
        release_date: str = "2026-12-12",
    ):
        super().__init__()
        self.on_menu_click = on_menu_click
        self.app_version = app_version
        self.release_date = release_date
        self.selected_route = "Desktop"
        self.width = 250
        self.padding = ft.Padding.symmetric(horizontal=14, vertical=18)

        self.current_theme = current_theme or {
            "bg": "#F8FAFC",
            "surface": "#FFFFFF",
            "primary": "#2563EB",
            "text": "#0F172A",
            "text_secondary": "#64748B",
            "border": "#E2E8F0",
        }

        self.build_ui()

    def apply_theme(self, new_theme: dict) -> None:
        self.current_theme = new_theme
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass

    def _handle_click(self, route_name: str) -> None:
        self.selected_route = route_name
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass
        self.on_menu_click(route_name)

    def build_ui(self) -> None:
        theme = self.current_theme
        self.bgcolor = theme["surface"]
        self.border = ft.Border(right=ft.BorderSide(1, theme["border"]))

        brand_header = ft.Row(
            [
                ft.Icon(ft.Icons.NAVIGATION, color=theme["primary"], size=26),
                ft.Text("PixelPilot", size=20, weight=ft.FontWeight.BOLD, color=theme["text"]),
            ],
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        nav_buttons = []
        for label, icon in self.MENU_ITEMS:
            is_selected = label == self.selected_route
            nav_buttons.append(
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(
                                icon,
                                size=22,
                                color="#FFFFFF" if is_selected else theme["text_secondary"],
                            ),
                            ft.Text(
                                label,
                                size=16,
                                weight=ft.FontWeight.BOLD if is_selected else ft.FontWeight.W_600,
                                color="#FFFFFF" if is_selected else theme["text"],
                            ),
                        ],
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    height=52,
                    padding=ft.Padding.symmetric(horizontal=14, vertical=0),
                    border_radius=10,
                    bgcolor=theme["primary"] if is_selected else ft.Colors.TRANSPARENT,
                    ink=True,
                    on_click=lambda _e, r=label: self._handle_click(r),
                )
            )

        top_section = ft.Column(
            [
                brand_header,
                ft.Divider(height=16, color=theme["border"]),
                ft.Column(nav_buttons, spacing=8, scroll=ft.ScrollMode.AUTO, expand=True),
            ],
            spacing=8,
            expand=True,
        )

        bottom_version_box = ft.Container(
            content=ft.Column(
                [
                    ft.Divider(height=1, color=theme["border"]),
                    ft.Row(
                        [
                            ft.Icon(ft.Icons.NEW_RELEASES_OUTLINED, size=16, color=theme["primary"]),
                            ft.Text(
                                f"Version: {self.app_version}",
                                size=12,
                                weight=ft.FontWeight.BOLD,
                                color=theme["text"],
                            ),
                        ],
                        spacing=6,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    ft.Text(
                        f"Release Date: {self.release_date}",
                        size=12,
                        color=theme["text_secondary"],
                    ),
                ],
                spacing=4,
            ),
            padding=ft.Padding.only(top=8),
        )

        self.content = ft.Column(
            [top_section, bottom_version_box],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            expand=True,
        )