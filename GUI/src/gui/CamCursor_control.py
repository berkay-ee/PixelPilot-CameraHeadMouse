from typing import Callable
import flet as ft


class LevelSelector(ft.Row):
    """Reusable 1..N discrete level selector row with theme-aware active styling."""

    def __init__(
        self,
        on_select: Callable[[int], None],
        theme: dict,
        current_level: int = 1,
        max_level: int = 20,
    ):
        super().__init__(wrap=True, spacing=5, run_spacing=5)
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
                color=ft.Colors.WHITE if is_selected else self._theme["text"],
                weight=ft.FontWeight.BOLD,
            ),
            alignment=ft.Alignment(0, 0),
            width=40,
            height=40,
            border_radius=5,
            ink=True,
            data=level,
            on_click=self._handle_click,
            bgcolor=self._theme["primary"] if is_selected else self._theme["surface"],
            border=self._make_border(is_selected),
        )

    def _handle_click(self, e: ft.ControlEvent) -> None:
        self._current_level = e.control.data
        for btn in self._buttons:
            is_selected = (btn.data == self._current_level)
            btn.bgcolor = self._theme["primary"] if is_selected else self._theme["surface"]
            btn.content.color = ft.Colors.WHITE if is_selected else self._theme["text"]
            btn.border = self._make_border(is_selected)
            btn.update()

        self._on_select(self._current_level)


class CursorControlPage(ft.Container):
    """GUI view for adjusting head-tracking sensitivity, deadzone, and smoothing."""

    def __init__(self, mouse_controller, current_theme: dict | None = None):
        super().__init__()
        self.mouse_controller = mouse_controller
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

        self.text_sens_x = ft.Text("", weight=ft.FontWeight.BOLD)
        self.text_sens_y = ft.Text("", weight=ft.FontWeight.BOLD)
        self.text_deadzone = ft.Text("", weight=ft.FontWeight.BOLD)
        self.text_smoothing = ft.Text("", weight=ft.FontWeight.BOLD)

        self._sync_labels()
        self.build_ui()

    def apply_theme(self, new_theme: dict) -> None:
        self.current_theme = new_theme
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
        self.text_sens_x.value = (
            f"Horizontal Sensitivity (X): Level {levels['sens_x']} "
            f"(Value: {self.mouse_controller.sensitivity_x:.1f})"
        )
        self.text_sens_y.value = (
            f"Vertical Sensitivity (Y): Level {levels['sens_y']} "
            f"(Value: {self.mouse_controller.sensitivity_y:.1f})"
        )
        self.text_deadzone.value = (
            f"Dead Zone (Stability): Level {levels['deadzone']} "
            f"(Value: {self.mouse_controller.deadzone_yaw:.2f}°)"
        )
        self.text_smoothing.value = (
            f"Smoothing: Level {levels['smoothing']} "
            f"(Alpha: {self.mouse_controller.smoothing_factor:.2f})"
        )

    def _safe_update(self, control: ft.Control) -> None:
        try:
            control.update()
        except Exception:
            pass

    def set_sens_x(self, level: int) -> None:
        val = level * 10.0
        self.mouse_controller.sensitivity_x = val
        self.text_sens_x.value = f"Horizontal Sensitivity (X): Level {level} (Value: {val:.1f})"
        self._safe_update(self.text_sens_x)

    def set_sens_y(self, level: int) -> None:
        val = level * 10.0
        self.mouse_controller.sensitivity_y = val
        self.text_sens_y.value = f"Vertical Sensitivity (Y): Level {level} (Value: {val:.1f})"
        self._safe_update(self.text_sens_y)

    def set_deadzone(self, level: int) -> None:
        val = (level - 1) * 0.25
        self.mouse_controller.deadzone_yaw = val
        self.mouse_controller.deadzone_pitch = val
        self.text_deadzone.value = f"Dead Zone (Stability): Level {level} (Value: {val:.2f}°)"
        self._safe_update(self.text_deadzone)

    def set_smoothing(self, level: int) -> None:
        val = 1.0 / max(1, level)
        self.mouse_controller.smoothing_factor = val
        self.text_smoothing.value = f"Smoothing: Level {level} (Alpha: {val:.2f})"
        self._safe_update(self.text_smoothing)

    def _build_card(self, title: str, controls: list[ft.Control], padding: int = 20) -> ft.Container:
        theme = self.current_theme
        card_border = ft.Border(
            top=ft.BorderSide(1, theme["border"]),
            right=ft.BorderSide(1, theme["border"]),
            bottom=ft.BorderSide(1, theme["border"]),
            left=ft.BorderSide(4, theme["primary"]),
        )
        return ft.Container(
            content=ft.Column([
                ft.Text(title, size=18, weight=ft.FontWeight.BOLD, color=theme["primary"]),
                *controls,
            ]),
            padding=padding,
            bgcolor=theme["surface"],
            border_radius=10,
            border=card_border,
            shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.BLACK_12),
        )

    def build_ui(self) -> None:
        theme = self.current_theme
        levels = self._current_levels()

        for label in (self.text_sens_x, self.text_sens_y, self.text_deadzone, self.text_smoothing):
            label.color = theme["text"]

        sensitivity_card = self._build_card(
            "Speed and Sensitivity",
            [
                self.text_sens_x,
                LevelSelector(self.set_sens_x, theme, current_level=levels["sens_x"]),
                ft.Divider(height=15, color=ft.Colors.TRANSPARENT),
                self.text_sens_y,
                LevelSelector(self.set_sens_y, theme, current_level=levels["sens_y"]),
            ],
            padding=25,
        )

        filtering_card = self._build_card(
            "Filtering and Stability",
            [
                self.text_deadzone,
                LevelSelector(self.set_deadzone, theme, current_level=levels["deadzone"]),
                ft.Text(
                    "Prevents cursor tremor when aiming steadily. (1 = No deadzone, 20 = Maximum stability)",
                    size=12,
                    color=theme["text_secondary"],
                ),
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                self.text_smoothing,
                LevelSelector(self.set_smoothing, theme, current_level=levels["smoothing"]),
                ft.Text(
                    "Smoothing Factor: 1 = Instant response (rigid), 20 = Maximum smoothing.",
                    size=12,
                    color=theme["text_secondary"],
                ),
            ],
            padding=20,
        )

        self.content = ft.Column(
            [
                ft.Text("Cursor Control Settings", size=28, weight=ft.FontWeight.BOLD, color=theme["text"]),
                ft.Text(
                    "Select a level between 1 (Lowest) and 20 (Highest) to adjust sensitivity and stability.",
                    color=theme["text_secondary"],
                ),
                ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
                sensitivity_card,
                ft.Divider(height=15, color=ft.Colors.TRANSPARENT),
                filtering_card,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.START,
            scroll=ft.ScrollMode.AUTO,
        )