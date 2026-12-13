from typing import Callable
import flet as ft


class LevelSelector(ft.Row):
    """Reusable 1..N discrete level selector row matching GestureDeterminePage button sizing."""

    def __init__(
        self,
        on_select: Callable[[int], None],
        theme: dict,
        current_level: int = 1,
        max_level: int = 20,
    ):
        super().__init__(
            wrap=True,
            spacing=8,
            run_spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        self._on_select = on_select
        self._theme = theme
        self._current_level = max(1, min(max_level, int(current_level)))
        self._buttons: list[ft.Container] = []

        for level in range(1, max_level + 1):
            btn = self._build_button(level)
            self._buttons.append(btn)

        self.controls = self._buttons

    def _make_border(self, is_selected: bool) -> ft.Border:
        width = 2 if is_selected else 1
        color = self._theme["primary"] if is_selected else self._theme["border"]
        side = ft.BorderSide(width, color)
        return ft.Border(top=side, bottom=side, left=side, right=side)

    def _build_button(self, level: int) -> ft.Container:
        is_selected = (level == self._current_level)
        return ft.Container(
            content=ft.Text(
                str(level),
                size=20 if is_selected else 16,
                color=ft.Colors.WHITE if is_selected else self._theme["text"],
                weight=ft.FontWeight.BOLD if is_selected else ft.FontWeight.W_600,
            ),
            alignment=ft.Alignment(0, 0),
            width=64 if is_selected else 52,
            height=58 if is_selected else 48,
            border_radius=10,
            ink=True,
            data=level,
            on_click=self._handle_click,
            bgcolor=self._theme["primary"] if is_selected else self._theme["bg"],
            border=self._make_border(is_selected),
        )

    def _handle_click(self, e: ft.ControlEvent) -> None:
        self._current_level = e.control.data
        for btn in self._buttons:
            is_selected = (btn.data == self._current_level)
            btn.width = 64 if is_selected else 52
            btn.height = 58 if is_selected else 48
            btn.bgcolor = self._theme["primary"] if is_selected else self._theme["bg"]
            btn.content.size = 20 if is_selected else 16
            btn.content.color = ft.Colors.WHITE if is_selected else self._theme["text"]
            btn.content.weight = ft.FontWeight.BOLD if is_selected else ft.FontWeight.W_600
            btn.border = self._make_border(is_selected)
            btn.update()

        self._on_select(self._current_level)


class CursorControlPage(ft.Container):
    """GUI view for adjusting head-tracking sensitivity, deadzone, and smoothing."""

    def __init__(self, mouse_controller, current_theme: dict | None = None):
        super().__init__()
        self.mouse_controller = mouse_controller
        self.expand = True
        self.padding = 10
        self.bgcolor = ft.Colors.TRANSPARENT

        self.current_theme = current_theme or {
            "bg": "#F8FAFC",
            "surface": "#FFFFFF",
            "primary": "#2563EB",
            "text": "#0F172A",
            "text_secondary": "#64748B",
            "border": "#E2E8F0",
        }

        self.text_sens_x = ft.Text("", size=14, weight=ft.FontWeight.BOLD)
        self.text_sens_y = ft.Text("", size=14, weight=ft.FontWeight.BOLD)
        self.text_deadzone = ft.Text("", size=14, weight=ft.FontWeight.BOLD)
        self.text_smoothing = ft.Text("", size=14, weight=ft.FontWeight.BOLD)

        self.badge_sens_x = self._make_value_badge("")
        self.badge_sens_y = self._make_value_badge("")
        self.badge_deadzone = self._make_value_badge("")
        self.badge_smoothing = self._make_value_badge("")

        self._sync_labels()
        self.build_ui()

    def _make_value_badge(self, initial_text: str) -> ft.Container:
        theme = self.current_theme
        side = ft.BorderSide(1, theme["primary"])
        return ft.Container(
            content=ft.Text(
                initial_text,
                size=14,
                weight=ft.FontWeight.BOLD,
                color=theme["primary"],
            ),
            padding=ft.Padding.symmetric(horizontal=10, vertical=3),
            bgcolor=theme["bg"],
            border_radius=8,
            border=ft.Border(top=side, bottom=side, left=side, right=side),
        )

    def _style_badges(self) -> None:
        theme = self.current_theme
        side = ft.BorderSide(1, theme["primary"])
        border = ft.Border(top=side, bottom=side, left=side, right=side)
        for badge in (self.badge_sens_x, self.badge_sens_y, self.badge_deadzone, self.badge_smoothing):
            badge.bgcolor = theme["bg"]
            badge.border = border
            badge.content.color = theme["primary"]

    def on_enter(self) -> None:
        """Refreshes active level highlights, badges, and labels when navigating to this page."""
        self._sync_labels()
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass

    def apply_theme(self, new_theme: dict) -> None:
        self.current_theme = new_theme
        self._style_badges()
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass

    def _current_levels(self) -> dict[str, int]:
        """Derives active 1..20 button levels directly from mouse_controller state."""
        sens_x = int(round(getattr(self.mouse_controller, "sensitivity_x", 90.0) / 10.0))
        sens_y = int(round(getattr(self.mouse_controller, "sensitivity_y", 60.0) / 10.0))
        deadzone = int(round(getattr(self.mouse_controller, "deadzone_yaw", 0.5) / 0.25)) + 1
        smooth_val = max(0.05, float(getattr(self.mouse_controller, "smoothing_factor", 0.20)))
        smoothing = int(round(1.0 / smooth_val))

        return {
            "sens_x": max(1, min(20, sens_x)),
            "sens_y": max(1, min(20, sens_y)),
            "deadzone": max(1, min(20, deadzone)),
            "smoothing": max(1, min(20, smoothing)),
        }

    def _sync_labels(self) -> None:
        levels = self._current_levels()
        sens_x_val = float(getattr(self.mouse_controller, "sensitivity_x", 90.0))
        sens_y_val = float(getattr(self.mouse_controller, "sensitivity_y", 60.0))
        deadzone_val = float(getattr(self.mouse_controller, "deadzone_yaw", 0.5))
        smoothing_val = float(getattr(self.mouse_controller, "smoothing_factor", 0.20))

        self.text_sens_x.value = f"Horizontal Sensitivity (X): Level {levels['sens_x']}"
        self.badge_sens_x.content.value = f"{sens_x_val:.1f} px/°"

        self.text_sens_y.value = f"Vertical Sensitivity (Y): Level {levels['sens_y']}"
        self.badge_sens_y.content.value = f"{sens_y_val:.1f} px/°"

        self.text_deadzone.value = f"Dead Zone (Stability): Level {levels['deadzone']}"
        self.badge_deadzone.content.value = f"{deadzone_val:.2f}°"

        self.text_smoothing.value = f"Smoothing: Level {levels['smoothing']}"
        self.badge_smoothing.content.value = f"{smoothing_val:.2f} α"

    def _safe_update(self, *controls: ft.Control) -> None:
        for control in controls:
            try:
                control.update()
            except Exception:
                pass

    def set_sens_x(self, level: int) -> None:
        val = level * 10.0
        if self.mouse_controller is not None:
            self.mouse_controller.sensitivity_x = val
        self.text_sens_x.value = f"Horizontal Sensitivity (X): Level {level}"
        self.badge_sens_x.content.value = f"{val:.1f} px/°"
        self._safe_update(self.text_sens_x, self.badge_sens_x)

    def set_sens_y(self, level: int) -> None:
        val = level * 10.0
        if self.mouse_controller is not None:
            self.mouse_controller.sensitivity_y = val
        self.text_sens_y.value = f"Vertical Sensitivity (Y): Level {level}"
        self.badge_sens_y.content.value = f"{val:.1f} px/°"
        self._safe_update(self.text_sens_y, self.badge_sens_y)

    def set_deadzone(self, level: int) -> None:
        val = (level - 1) * 0.25
        if self.mouse_controller is not None:
            self.mouse_controller.deadzone_yaw = val
            self.mouse_controller.deadzone_pitch = val
        self.text_deadzone.value = f"Dead Zone (Stability): Level {level}"
        self.badge_deadzone.content.value = f"{val:.2f}°"
        self._safe_update(self.text_deadzone, self.badge_deadzone)

    def set_smoothing(self, level: int) -> None:
        val = 1.0 / max(1, level)
        if self.mouse_controller is not None:
            self.mouse_controller.smoothing_factor = val
        self.text_smoothing.value = f"Smoothing: Level {level}"
        self.badge_smoothing.content.value = f"{val:.2f} α"
        self._safe_update(self.text_smoothing, self.badge_smoothing)

    def _build_header_row(self, label_ctrl: ft.Text, badge_ctrl: ft.Container) -> ft.Row:
        return ft.Row(
            [label_ctrl, badge_ctrl],
            spacing=12,
            wrap=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    def _build_card(self, title: str, controls: list[ft.Control], padding: int = 24) -> ft.Container:
        theme = self.current_theme
        card_border = ft.Border(
            top=ft.BorderSide(1, theme["border"]),
            right=ft.BorderSide(1, theme["border"]),
            bottom=ft.BorderSide(1, theme["border"]),
            left=ft.BorderSide(4, theme["primary"]),
        )
        return ft.Container(
            content=ft.Column(
                [
                    ft.Text(title, size=18, weight=ft.FontWeight.BOLD, color=theme["primary"]),
                    *controls,
                ],
                spacing=10,
            ),
            padding=padding,
            bgcolor=theme["surface"],
            border_radius=12,
            border=card_border,
            shadow=ft.BoxShadow(blur_radius=12, color=ft.Colors.BLACK_12),
        )

    def build_ui(self) -> None:
        theme = self.current_theme
        levels = self._current_levels()
        self._style_badges()

        for label in (self.text_sens_x, self.text_sens_y, self.text_deadzone, self.text_smoothing):
            label.color = theme["text"]

        sensitivity_card = self._build_card(
            "Speed and Sensitivity",
            [
                self._build_header_row(self.text_sens_x, self.badge_sens_x),
                LevelSelector(self.set_sens_x, theme, current_level=levels["sens_x"]),
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                self._build_header_row(self.text_sens_y, self.badge_sens_y),
                LevelSelector(self.set_sens_y, theme, current_level=levels["sens_y"]),
            ],
            padding=24,
        )

        filtering_card = self._build_card(
            "Filtering and Stability",
            [
                self._build_header_row(self.text_deadzone, self.badge_deadzone),
                LevelSelector(self.set_deadzone, theme, current_level=levels["deadzone"]),
                ft.Text(
                    "Prevents cursor tremor when aiming steadily. (1 = No deadzone, 20 = Maximum stability)",
                    size=13,
                    color=theme["text_secondary"],
                ),
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                self._build_header_row(self.text_smoothing, self.badge_smoothing),
                LevelSelector(self.set_smoothing, theme, current_level=levels["smoothing"]),
                ft.Text(
                    "Smoothing Factor: 1 = Instant response (rigid), 20 = Maximum smoothing.",
                    size=13,
                    color=theme["text_secondary"],
                ),
            ],
            padding=24,
        )

        self.content = ft.Column(
            [
                ft.Text("Cursor Control Settings", size=28, weight=ft.FontWeight.BOLD, color=theme["text"]),
                ft.Text(
                    "Select a level between 1 (Lowest) and 20 (Highest) to adjust cursor speed and stability.",
                    size=14,
                    color=theme["text_secondary"],
                ),
                ft.Divider(height=16, color=ft.Colors.TRANSPARENT),
                sensitivity_card,
                ft.Divider(height=14, color=ft.Colors.TRANSPARENT),
                filtering_card,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.START,
            scroll=ft.ScrollMode.AUTO,
        )