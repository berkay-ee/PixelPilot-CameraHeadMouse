from typing import Callable, Optional
import flet as ft

from src.gui.CamCursor_control import LevelSelector


def _tint(color: str, opacity: float, fallback: str) -> str:
    """Returns a softly tinted version of the theme primary color."""
    try:
        return ft.Colors.with_opacity(opacity, color)
    except Exception:
        return fallback


class MouseBindingsPage(ft.Container):
    """GUI view for configuring click execution methods (dwell/blink) and dwell timing."""

    DWELL_STEP_S = 0.15

    CLICK_METHODS = [
        ("dwell", "Use Dwell Click (Hover to click)", None),
        ("blink", "Use Eye Blink (Blink to click)", "Do not use with glasses"),
        ("none", "None (Disable Clicks)", None),
    ]

    def __init__(
        self,
        dwell_clicker,
        on_click_method_changed: Optional[Callable[[str], None]] = None,
        current_theme: Optional[dict] = None,
    ):
        super().__init__()
        self.dwell_clicker = dwell_clicker
        self.on_click_method_changed = on_click_method_changed
        self.expand = True
        self.padding = 30
        self.bgcolor = ft.Colors.TRANSPARENT

        self.current_theme = current_theme or {
            "bg": "#F8FAFC",
            "surface": "#FFFFFF",
            "primary": "#2563EB",
            "text": "#0F172A",
            "text_secondary": "#64748B",
            "border": "#E2E8F0",
        }

        self.active_click_method: str = "dwell"
        if self.dwell_clicker is not None:
            self.dwell_clicker.enabled = True

        self.mode_display = ft.Text("Current Action: Left Click", size=22, weight=ft.FontWeight.BOLD)
        self.dwell_time_label = ft.Text("", size=14, weight=ft.FontWeight.BOLD)
        self._method_rows: dict[str, tuple[ft.Container, ft.Text]] = {}

        self.build_ui()

    def apply_theme(self, new_theme: dict) -> None:
        self.current_theme = new_theme
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass

    def _build_card(self, title: str, icon, content: ft.Control) -> ft.Container:
        theme = self.current_theme
        side = ft.BorderSide(1, theme["border"])
        return ft.Container(
            content=ft.Column(
                [
                    ft.Row([
                        ft.Icon(icon, color=theme["primary"]),
                        ft.Text(title, size=18, weight=ft.FontWeight.BOLD, color=theme["text"]),
                    ]),
                    ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                    content,
                ],
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            padding=24,
            bgcolor=theme["surface"],
            border_radius=12,
            border=ft.Border(top=side, right=side, bottom=side, left=side),
            shadow=ft.BoxShadow(blur_radius=12, color=ft.Colors.BLACK_12),
        )

    def _build_method_selector(self) -> ft.Column:
        theme = self.current_theme
        self._method_rows.clear()
        rows: list[ft.Control] = []

        for key, label, warning in self.CLICK_METHODS:
            is_selected = (key == self.active_click_method)

            label_text = ft.Text(
                label,
                size=15,
                weight=ft.FontWeight.BOLD if is_selected else ft.FontWeight.NORMAL,
                color=theme["primary"] if is_selected else theme["text"],
            )

            row_controls: list[ft.Control] = [label_text]
            if warning:
                row_controls.extend([
                    ft.Icon(ft.Icons.WARNING, color=ft.Colors.RED, size=16),
                    ft.Text(
                        warning,
                        color=ft.Colors.RED,
                        size=12,
                        weight=ft.FontWeight.BOLD,
                    ),
                ])

            side = ft.BorderSide(2, theme["primary"]) if is_selected else ft.BorderSide(1, theme["border"])
            row_container = ft.Container(
                content=ft.Row(
                    row_controls,
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    wrap=True,
                ),
                padding=ft.Padding.symmetric(horizontal=18, vertical=16),
                border_radius=10,
                bgcolor=_tint(theme["primary"], 0.14, theme["bg"]) if is_selected else theme["bg"],
                border=ft.Border(top=side, right=side, bottom=side, left=side),
                ink=True,
                on_click=lambda _e, method=key: self.select_click_method(method),
            )

            self._method_rows[key] = (row_container, label_text)
            rows.append(row_container)

        return ft.Column(
            rows,
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def select_click_method(self, method: str) -> None:
        self.active_click_method = method
        print(f"[MouseBindings] Active click method changed -> {self.active_click_method}")

        theme = self.current_theme
        for key, (container, label_text) in self._method_rows.items():
            is_selected = (key == method)
            side = ft.BorderSide(2, theme["primary"]) if is_selected else ft.BorderSide(1, theme["border"])

            container.bgcolor = _tint(theme["primary"], 0.14, theme["bg"]) if is_selected else theme["bg"]
            container.border = ft.Border(top=side, right=side, bottom=side, left=side)
            label_text.weight = ft.FontWeight.BOLD if is_selected else ft.FontWeight.NORMAL
            label_text.color = theme["primary"] if is_selected else theme["text"]

            try:
                container.update()
            except Exception:
                pass

        if self.dwell_clicker is not None:
            self.dwell_clicker.enabled = (self.active_click_method == "dwell")
        if self.on_click_method_changed is not None:
            self.on_click_method_changed(self.active_click_method)

    def build_ui(self) -> None:
        theme = self.current_theme
        self.mode_display.color = theme["primary"]
        self.dwell_time_label.color = theme["text"]

        dwell_s = self.dwell_clicker.dwell_time if self.dwell_clicker is not None else 1.50
        self.dwell_time_label.value = f"Dwell Time: Current Value ({dwell_s:.2f} Seconds)"

        mode_card = self._build_card(
            title="Action Cycler (Open Mouth)",
            icon=ft.Icons.SYNC,
            content=ft.Column([
                ft.Text(
                    "Opening your mouth cycles through Left Click, Right Click, Double Click, Scroll Mode, and App Switcher.",
                    color=theme["text_secondary"],
                ),
                ft.Divider(height=5, color=ft.Colors.TRANSPARENT),
                self.mode_display,
            ]),
        )

        method_card = self._build_card(
            title="Click Execution Method",
            icon=ft.Icons.ADS_CLICK,
            content=ft.Column(
                [
                    ft.Text(
                        "Choose ONE method. The other will be disabled automatically.",
                        color=theme["text_secondary"],
                    ),
                    ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                    self._build_method_selector(),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
        )

        dwell_card = self._build_card(
            title="Dwell Click Speed (Seconds)",
            icon=ft.Icons.TIMER,
            content=ft.Column([
                self.dwell_time_label,
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                LevelSelector(
                    on_select=self.set_dwell_level,
                    theme=theme,
                    current_level=self.get_current_level(),
                    max_level=20,
                ),
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                ft.Text(
                    "1 = Fastest (0.15 s) | 20 = Slowest (3.00 s)",
                    size=12,
                    weight=ft.FontWeight.BOLD,
                    color=theme["primary"],
                ),
            ]),
        )

        self.content = ft.Column(
            [
                ft.Text("Mouse & Gesture Settings", size=28, weight=ft.FontWeight.BOLD, color=theme["text"]),
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                mode_card,
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                method_card,
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                dwell_card,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.START,
            scroll=ft.ScrollMode.AUTO,
        )

    def update_active_mode_text(self, mode_name: str) -> None:
        self.mode_display.value = f"Current Action: {mode_name}"
        try:
            self.mode_display.update()
        except Exception:
            pass

    def get_current_level(self) -> int:
        if self.dwell_clicker is None:
            return 10
        return max(1, min(20, int(round(self.dwell_clicker.dwell_time / self.DWELL_STEP_S))))

    def set_dwell_level(self, level: int) -> None:
        if self.dwell_clicker is not None:
            self.dwell_clicker.dwell_time = level * self.DWELL_STEP_S
            self.dwell_time_label.value = (
                f"Dwell Time: Current Value ({self.dwell_clicker.dwell_time:.2f} Seconds)"
            )
            try:
                self.dwell_time_label.update()
            except Exception:
                pass