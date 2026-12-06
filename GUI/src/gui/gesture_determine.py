from typing import Callable, Optional
import flet as ft


class AxisThresholdCard(ft.Container):
    """Reusable live angle gauge and 1..17 threshold selector card for a single head axis."""

    def __init__(
        self,
        title: str,
        icon,
        axis_label: str,
        neg_label: str,
        pos_label: str,
        initial_threshold: float,
        on_threshold_change: Callable[[float], None],
        theme: dict,
        max_angle: float = 18.0,
        bar_width: int = 400,
    ):
        super().__init__()
        self._title = title
        self._icon = icon
        self._axis_label = axis_label
        self._neg_label = neg_label
        self._pos_label = pos_label
        self._on_threshold_change = on_threshold_change
        self._theme = theme
        self._max_angle = max_angle
        self._bar_width = bar_width

        self.threshold_val: float = float(initial_threshold)
        self._buttons: list[tuple[int, ft.Button]] = []

        # Live indicator controls
        self.angle_text = ft.Text(f"Current {axis_label}: 0.0°", size=16, weight=ft.FontWeight.BOLD)
        self.status_text = ft.Text("IDLE", weight=ft.FontWeight.BOLD)
        self.thresh_text = ft.Text(
            f"{axis_label} Threshold: Current Value ({self.threshold_val:.1f}°)",
            size=14,
            weight=ft.FontWeight.BOLD,
        )

        self.dot = ft.Container(width=16, height=16, border_radius=8, left=bar_width / 2 - 8, top=2)
        self.left_thresh = ft.Container(
            width=2, height=20, bgcolor=ft.Colors.RED, left=self._calc_pos(-self.threshold_val), top=0
        )
        self.right_thresh = ft.Container(
            width=2, height=20, bgcolor=ft.Colors.RED, left=self._calc_pos(self.threshold_val), top=0
        )
        self.center_line = ft.Container(width=2, height=20, left=bar_width / 2 - 1, top=0)
        self.bar_bg = ft.Container(width=bar_width, height=20, border_radius=10)
        self.bar = ft.Stack(
            [self.bar_bg, self.center_line, self.left_thresh, self.right_thresh, self.dot],
            width=bar_width,
            height=20,
        )

        self.padding = 24
        self.border_radius = 12
        self.shadow = ft.BoxShadow(blur_radius=12, color=ft.Colors.BLACK_12)
        self.apply_theme(theme)

    def _calc_pos(self, angle: float) -> float:
        clamped = max(-self._max_angle, min(self._max_angle, angle))
        return (self._bar_width / 2) + (clamped * (self._bar_width / (self._max_angle * 2)))

    def apply_theme(self, theme: dict) -> None:
        self._theme = theme
        side = ft.BorderSide(1, theme["border"])
        self.bgcolor = theme["surface"]
        self.border = ft.Border(top=side, right=side, bottom=side, left=side)

        self.angle_text.color = theme["text"]
        self.thresh_text.color = theme["text"]
        self.status_text.color = theme["text_secondary"]
        self.dot.bgcolor = theme["primary"]
        self.bar_bg.bgcolor = theme["border"]
        self.center_line.bgcolor = theme["text_secondary"]

        self._buttons.clear()
        btn_controls = []
        active_lvl = int(round(self.threshold_val))
        for lvl in range(1, 18):
            is_active = (lvl == active_lvl)
            btn = ft.Button(
                str(lvl),
                width=38,
                height=36,
                style=ft.ButtonStyle(padding=0, shape=ft.RoundedRectangleBorder(radius=8)),
                bgcolor=theme["primary"] if is_active else theme["bg"],
                color=ft.Colors.WHITE if is_active else theme["text"],
                on_click=lambda _e, level=lvl: self.set_threshold(level),
            )
            self._buttons.append((lvl, btn))
            btn_controls.append(btn)

        self.content = ft.Column([
            ft.Row([
                ft.Icon(self._icon, color=theme["primary"]),
                ft.Text(self._title, size=18, weight=ft.FontWeight.BOLD, color=theme["text"]),
            ]),
            ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
            ft.Row(
                [self.angle_text, self.status_text],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                width=self._bar_width,
            ),
            ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
            self.bar,
            ft.Row(
                [
                    ft.Text(self._neg_label, size=12, color=theme["text_secondary"]),
                    ft.Text("Center", size=12, color=theme["text_secondary"]),
                    ft.Text(self._pos_label, size=12, color=theme["text_secondary"]),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                width=self._bar_width,
            ),
            ft.Divider(height=5, color=ft.Colors.TRANSPARENT),
            self.thresh_text,
            ft.Row(btn_controls, spacing=5, scroll=ft.ScrollMode.AUTO),
        ])

    def set_threshold(self, level: int) -> None:
        self.threshold_val = float(level)
        self._on_threshold_change(self.threshold_val)

        self.thresh_text.value = f"{self._axis_label} Threshold: Current Value ({self.threshold_val:.1f}°)"
        self.left_thresh.left = self._calc_pos(-self.threshold_val)
        self.right_thresh.left = self._calc_pos(self.threshold_val)

        theme = self._theme
        for lvl, btn in self._buttons:
            is_active = (lvl == level)
            btn.bgcolor = theme["primary"] if is_active else theme["bg"]
            btn.color = ft.Colors.WHITE if is_active else theme["text"]
            try:
                btn.update()
            except Exception:
                pass

        for ctrl in (self.thresh_text, self.bar):
            try:
                ctrl.update()
            except Exception:
                pass

    def update_live_angle(self, angle: float) -> None:
        self.dot.left = self._calc_pos(angle) - 8
        self.angle_text.value = f"Current {self._axis_label}: {angle:.1f}°"

        if angle > self.threshold_val:
            self.status_text.value = f"EXECUTING {self._pos_label.upper()}!"
            self.status_text.color = ft.Colors.GREEN
        elif angle < -self.threshold_val:
            self.status_text.value = f"EXECUTING {self._neg_label.upper()}!"
            self.status_text.color = ft.Colors.GREEN
        else:
            self.status_text.value = "IDLE"
            self.status_text.color = self._theme["text_secondary"]

        for ctrl in (self.angle_text, self.status_text, self.bar):
            try:
                ctrl.update()
            except Exception:
                pass


class GestureDeterminePage(ft.Container):
    """GUI view for calibrating head pitch (scroll) and yaw (app-switch) trigger thresholds."""

    def __init__(self, mouse_controller, current_theme: Optional[dict] = None):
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

        initial_pitch = float(getattr(self.mouse_controller, "scroll_threshold", 5.0))
        initial_yaw = float(getattr(self.mouse_controller, "switch_threshold", 5.0))

        self.pitch_card = AxisThresholdCard(
            title="Pitch / Vertical (Used for Scrolling Up & Down)",
            icon=ft.Icons.SWAP_VERT,
            axis_label="Pitch",
            neg_label="Down",
            pos_label="Up",
            initial_threshold=initial_pitch,
            on_threshold_change=self._apply_pitch_threshold,
            theme=self.current_theme,
        )
        self.yaw_card = AxisThresholdCard(
            title="Yaw / Horizontal (Used for Left & Right)",
            icon=ft.Icons.SWAP_HORIZ,
            axis_label="Yaw",
            neg_label="Left",
            pos_label="Right",
            initial_threshold=initial_yaw,
            on_threshold_change=self._apply_yaw_threshold,
            theme=self.current_theme,
        )

        self.build_ui()

    def _apply_pitch_threshold(self, value: float) -> None:
        if self.mouse_controller is not None:
            self.mouse_controller.scroll_threshold = value

    def _apply_yaw_threshold(self, value: float) -> None:
        if self.mouse_controller is not None:
            self.mouse_controller.switch_threshold = value

    def apply_theme(self, new_theme: dict) -> None:
        self.current_theme = new_theme
        self.pitch_card.apply_theme(new_theme)
        self.yaw_card.apply_theme(new_theme)
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass

    def build_ui(self) -> None:
        theme = self.current_theme
        self.content = ft.Column(
            [
                ft.Text("Head Movement Thresholds", size=28, weight=ft.FontWeight.BOLD, color=theme["text"]),
                ft.Text(
                    "Select a threshold value (1-17). When the blue dot passes the red line, the event triggers.",
                    color=theme["text_secondary"],
                ),
                ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
                self.pitch_card,
                ft.Divider(height=15, color=ft.Colors.TRANSPARENT),
                self.yaw_card,
            ],
            scroll=ft.ScrollMode.AUTO,
        )

    def update_live_data(self, pitch: float, yaw: float) -> None:
        if not self.page:
            return

        baseline_pitch = getattr(self.mouse_controller, "scroll_baseline_pitch", None)
        display_pitch = (pitch - baseline_pitch) if baseline_pitch is not None else pitch

        self.pitch_card.update_live_angle(display_pitch)
        self.yaw_card.update_live_angle(yaw)