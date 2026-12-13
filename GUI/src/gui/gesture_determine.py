import math
from typing import Callable, Optional
import flet as ft


def _make_value_badge(initial_text: str, theme: dict) -> ft.Container:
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


def _style_value_badge(badge: ft.Container, theme: dict) -> None:
    side = ft.BorderSide(1, theme["primary"])
    badge.bgcolor = theme["bg"]
    badge.border = ft.Border(top=side, bottom=side, left=side, right=side)
    badge.content.color = theme["primary"]


class AxisThresholdCard(ft.Container):
    """Reusable live angle gauge and 1..20 threshold selector card for a single head axis."""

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
        max_angle: float = 20.0,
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
        self.angle_text = ft.Text(f"Current Head Angle ({axis_label}): 0.0°", size=16, weight=ft.FontWeight.BOLD)
        self.status_text = ft.Text("IDLE", weight=ft.FontWeight.BOLD)
        self.thresh_text = ft.Text(
            f"Required {axis_label} Tilt Angle: Level {int(round(self.threshold_val))}",
            size=14,
            weight=ft.FontWeight.BOLD,
        )
        self.thresh_badge = _make_value_badge(f"Head Tilt: {self.threshold_val:.1f}°", theme)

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

    @staticmethod
    def _make_btn_style(is_active: bool) -> ft.ButtonStyle:
        return ft.ButtonStyle(
            padding=0,
            shape=ft.RoundedRectangleBorder(radius=10),
            text_style=ft.TextStyle(
                size=20 if is_active else 16,
                weight=ft.FontWeight.BOLD if is_active else ft.FontWeight.W_600,
            ),
        )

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
        _style_value_badge(self.thresh_badge, theme)

        self._buttons.clear()
        btn_controls = []
        active_lvl = int(round(self.threshold_val))
        for lvl in range(1, 21):
            is_active = (lvl == active_lvl)
            btn = ft.Button(
                str(lvl),
                width=64 if is_active else 52,
                height=58 if is_active else 48,
                style=self._make_btn_style(is_active),
                bgcolor=theme["primary"] if is_active else theme["bg"],
                color=theme["bg"] if is_active else theme["text"],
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
                    ft.Text(f"{self._neg_label} (-{int(self._max_angle)}°)", size=12, color=theme["text_secondary"]),
                    ft.Text("Center (0°)", size=12, color=theme["text_secondary"]),
                    ft.Text(f"{self._pos_label} (+{int(self._max_angle)}°)", size=12, color=theme["text_secondary"]),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                width=self._bar_width,
            ),
            ft.Divider(height=8, color=ft.Colors.TRANSPARENT),
            ft.Row(
                [self.thresh_text, self.thresh_badge],
                spacing=12,
                wrap=True,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            ft.Text(
                "Degree (°) = Head movement angle from center. Lower (°) triggers with a small tilt; higher (°) requires a wider movement.",
                size=13,
                color=theme["text_secondary"],
            ),
            ft.Row(
                btn_controls,
                wrap=True,
                spacing=8,
                run_spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        ])

    def set_threshold(self, level: int) -> None:
        self.threshold_val = float(level)
        self._on_threshold_change(self.threshold_val)

        self.thresh_text.value = f"Required {self._axis_label} Tilt Angle: Level {level}"
        self.thresh_badge.content.value = f"Head Tilt: {self.threshold_val:.1f}°"
        self.left_thresh.left = self._calc_pos(-self.threshold_val)
        self.right_thresh.left = self._calc_pos(self.threshold_val)

        theme = self._theme
        for lvl, btn in self._buttons:
            is_active = (lvl == level)
            btn.width = 64 if is_active else 52
            btn.height = 58 if is_active else 48
            btn.style = self._make_btn_style(is_active)
            btn.bgcolor = theme["primary"] if is_active else theme["bg"]
            btn.color = theme["bg"] if is_active else theme["text"]
            try:
                btn.update()
            except Exception:
                pass

        for ctrl in (self.thresh_text, self.thresh_badge, self.bar):
            try:
                ctrl.update()
            except Exception:
                pass

    def update_live_angle(self, angle: float) -> None:
        self.dot.left = self._calc_pos(angle) - 8
        self.angle_text.value = f"Current Head Angle ({self._axis_label}): {angle:.1f}°"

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


class BlinkThresholdCard(ft.Container):
    """Live eye openness gauge and threshold selector card for Blink-to-Click."""

    EAR_PRESETS = [0.06, 0.08, 0.10, 0.12, 0.14, 0.16, 0.18, 0.20, 0.22, 0.24]
    EYE_MODES = [("both", "Both Eyes"), ("left", "Left Wink"), ("right", "Right Wink")]

    def __init__(
        self,
        initial_threshold: float,
        initial_eye_mode: str,
        on_threshold_change: Callable[[float], None],
        on_eye_mode_change: Callable[[str], None],
        theme: dict,
        max_ear: float = 0.35,
        bar_width: int = 400,
    ):
        super().__init__()
        self._on_threshold_change = on_threshold_change
        self._on_eye_mode_change = on_eye_mode_change
        self._theme = theme
        self._max_ear = max_ear
        self._bar_width = bar_width

        self.threshold_val: float = float(initial_threshold)
        self.eye_mode: str = initial_eye_mode
        self._thresh_buttons: list[tuple[float, ft.Button]] = []
        self._mode_buttons: list[tuple[str, ft.Button]] = []

        # Live indicator controls
        self.ear_text = ft.Text("Current Eye Openness: 0.00 (Left: 0.00 | Right: 0.00)", size=16, weight=ft.FontWeight.BOLD)
        self.status_text = ft.Text("OPEN", weight=ft.FontWeight.BOLD)
        self.thresh_text = ft.Text(
            "Required Eye Closure Level:",
            size=14,
            weight=ft.FontWeight.BOLD,
        )
        self.thresh_badge = _make_value_badge(f"Eye Closure: {self.threshold_val:.2f}", theme)

        self.dot = ft.Container(width=16, height=16, border_radius=8, left=0, top=2)
        self.thresh_line = ft.Container(
            width=3, height=20, bgcolor=ft.Colors.RED, left=self._calc_pos(self.threshold_val), top=0
        )
        self.bar_bg = ft.Container(width=bar_width, height=20, border_radius=10)
        self.bar = ft.Stack(
            [self.bar_bg, self.thresh_line, self.dot],
            width=bar_width,
            height=20,
        )

        self.padding = 24
        self.border_radius = 12
        self.shadow = ft.BoxShadow(blur_radius=12, color=ft.Colors.BLACK_12)
        self.apply_theme(theme)

    def _calc_pos(self, ear: float) -> float:
        clamped = max(0.0, min(self._max_ear, ear))
        return (clamped / self._max_ear) * self._bar_width

    @staticmethod
    def _make_mode_btn_style(is_active: bool) -> ft.ButtonStyle:
        return ft.ButtonStyle(
            padding=ft.Padding.symmetric(horizontal=18 if is_active else 14, vertical=10),
            shape=ft.RoundedRectangleBorder(radius=10),
            text_style=ft.TextStyle(
                size=17 if is_active else 15,
                weight=ft.FontWeight.BOLD if is_active else ft.FontWeight.W_600,
            ),
        )

    @staticmethod
    def _make_preset_btn_style(is_active: bool) -> ft.ButtonStyle:
        return ft.ButtonStyle(
            padding=0,
            shape=ft.RoundedRectangleBorder(radius=10),
            text_style=ft.TextStyle(
                size=18 if is_active else 15,
                weight=ft.FontWeight.BOLD if is_active else ft.FontWeight.W_600,
            ),
        )

    def apply_theme(self, theme: dict) -> None:
        self._theme = theme
        side = ft.BorderSide(1, theme["border"])
        self.bgcolor = theme["surface"]
        self.border = ft.Border(top=side, right=side, bottom=side, left=side)

        self.ear_text.color = theme["text"]
        self.thresh_text.color = theme["text"]
        self.status_text.color = theme["text_secondary"]
        self.dot.bgcolor = theme["primary"]
        self.bar_bg.bgcolor = theme["border"]
        _style_value_badge(self.thresh_badge, theme)

        # Eye trigger mode selector buttons
        self._mode_buttons.clear()
        mode_controls = []
        for mode_key, label in self.EYE_MODES:
            is_active = (mode_key == self.eye_mode)
            btn = ft.Button(
                label,
                height=54 if is_active else 46,
                style=self._make_mode_btn_style(is_active),
                bgcolor=theme["primary"] if is_active else theme["bg"],
                color=theme["bg"] if is_active else theme["text"],
                on_click=lambda _e, m=mode_key: self.set_eye_mode(m),
            )
            self._mode_buttons.append((mode_key, btn))
            mode_controls.append(btn)

        # Eye closure threshold selector buttons
        self._thresh_buttons.clear()
        thresh_controls = []
        closest_val = min(self.EAR_PRESETS, key=lambda v: abs(v - self.threshold_val))
        for val in self.EAR_PRESETS:
            is_active = abs(val - closest_val) < 1e-6
            btn = ft.Button(
                f"{val:.2f}",
                width=78 if is_active else 66,
                height=58 if is_active else 48,
                style=self._make_preset_btn_style(is_active),
                bgcolor=theme["primary"] if is_active else theme["bg"],
                color=theme["bg"] if is_active else theme["text"],
                on_click=lambda _e, v=val: self.set_threshold(v),
            )
            self._thresh_buttons.append((val, btn))
            thresh_controls.append(btn)

        self.content = ft.Column([
            ft.Row([
                ft.Icon(ft.Icons.VISIBILITY, color=theme["primary"]),
                ft.Text("Eye Blink (Used for Blink-to-Click)", size=18, weight=ft.FontWeight.BOLD, color=theme["text"]),
            ]),
            ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
            ft.Row(
                [self.ear_text, self.status_text],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                width=self._bar_width,
            ),
            ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
            self.bar,
            ft.Row(
                [
                    ft.Text("Closed (0.00)", size=12, color=theme["text_secondary"]),
                    ft.Text("Click Zone", size=12, color=ft.Colors.RED),
                    ft.Text(f"Wide Open ({self._max_ear:.2f})", size=12, color=theme["text_secondary"]),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                width=self._bar_width,
            ),
            ft.Divider(height=8, color=ft.Colors.TRANSPARENT),
            ft.Text("Trigger Eye:", size=14, weight=ft.FontWeight.BOLD, color=theme["text"]),
            ft.Row(
                mode_controls,
                wrap=True,
                spacing=10,
                run_spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            ft.Divider(height=8, color=ft.Colors.TRANSPARENT),
            ft.Row(
                [self.thresh_text, self.thresh_badge],
                spacing=12,
                wrap=True,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            ft.Text(
                "Eye Openness Ratio (0.00 = fully closed, 0.35 = wide open). Triggers a click when your eye closes below the red line.",
                size=13,
                color=theme["text_secondary"],
            ),
            ft.Row(
                thresh_controls,
                wrap=True,
                spacing=8,
                run_spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        ])

    def set_eye_mode(self, mode: str) -> None:
        self.eye_mode = mode
        self._on_eye_mode_change(mode)

        theme = self._theme
        for mode_key, btn in self._mode_buttons:
            is_active = (mode_key == mode)
            btn.height = 54 if is_active else 46
            btn.style = self._make_mode_btn_style(is_active)
            btn.bgcolor = theme["primary"] if is_active else theme["bg"]
            btn.color = theme["bg"] if is_active else theme["text"]
            try:
                btn.update()
            except Exception:
                pass

    def set_threshold(self, value: float) -> None:
        self.threshold_val = float(value)
        self._on_threshold_change(self.threshold_val)

        self.thresh_badge.content.value = f"Eye Closure: {self.threshold_val:.2f}"
        self.thresh_line.left = self._calc_pos(self.threshold_val)

        theme = self._theme
        for val, btn in self._thresh_buttons:
            is_active = abs(val - value) < 1e-6
            btn.width = 78 if is_active else 66
            btn.height = 58 if is_active else 48
            btn.style = self._make_preset_btn_style(is_active)
            btn.bgcolor = theme["primary"] if is_active else theme["bg"]
            btn.color = theme["bg"] if is_active else theme["text"]
            try:
                btn.update()
            except Exception:
                pass

        for ctrl in (self.thresh_badge, self.bar):
            try:
                ctrl.update()
            except Exception:
                pass

    def update_live_ear(self, left_ear: float, right_ear: float) -> None:
        if self.eye_mode == "left":
            active_ear = left_ear
        elif self.eye_mode == "right":
            active_ear = right_ear
        else:
            active_ear = (left_ear + right_ear) / 2.0

        dot_x = max(0.0, min(self._bar_width - 16, self._calc_pos(active_ear) - 8))
        self.dot.left = dot_x
        self.ear_text.value = f"Current Eye Openness: {active_ear:.2f} (Left: {left_ear:.2f} | Right: {right_ear:.2f})"

        if active_ear < self.threshold_val:
            self.status_text.value = "BLINK CLICK!"
            self.status_text.color = ft.Colors.GREEN
        else:
            self.status_text.value = "OPEN"
            self.status_text.color = self._theme["text_secondary"]

        for ctrl in (self.ear_text, self.status_text, self.bar):
            try:
                ctrl.update()
            except Exception:
                pass


class MouthThresholdCard(ft.Container):
    """Live mouth opening gauge and threshold selector card for the Radial Action Menu."""

    MAR_PRESETS = [0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70]

    def __init__(
        self,
        initial_threshold: float,
        on_threshold_change: Callable[[float], None],
        theme: dict,
        max_mar: float = 0.85,
        bar_width: int = 400,
    ):
        super().__init__()
        self._on_threshold_change = on_threshold_change
        self._theme = theme
        self._max_mar = max_mar
        self._bar_width = bar_width

        self.threshold_val: float = float(initial_threshold)
        self._thresh_buttons: list[tuple[float, ft.Button]] = []

        # Live indicator controls
        self.mar_text = ft.Text("Current Mouth Opening: 0.00", size=16, weight=ft.FontWeight.BOLD)
        self.status_text = ft.Text("CLOSED", weight=ft.FontWeight.BOLD)
        self.thresh_text = ft.Text(
            "Required Mouth Opening Level:",
            size=14,
            weight=ft.FontWeight.BOLD,
        )
        self.thresh_badge = _make_value_badge(f"Mouth Opening: {self.threshold_val:.2f}", theme)

        self.dot = ft.Container(width=16, height=16, border_radius=8, left=0, top=2)
        self.thresh_line = ft.Container(
            width=3, height=20, bgcolor=ft.Colors.RED, left=self._calc_pos(self.threshold_val), top=0
        )
        self.bar_bg = ft.Container(width=bar_width, height=20, border_radius=10)
        self.bar = ft.Stack(
            [self.bar_bg, self.thresh_line, self.dot],
            width=bar_width,
            height=20,
        )

        self.padding = 24
        self.border_radius = 12
        self.shadow = ft.BoxShadow(blur_radius=12, color=ft.Colors.BLACK_12)
        self.apply_theme(theme)

    def _calc_pos(self, mar: float) -> float:
        clamped = max(0.0, min(self._max_mar, mar))
        return (clamped / self._max_mar) * self._bar_width

    @staticmethod
    def _make_preset_btn_style(is_active: bool) -> ft.ButtonStyle:
        return ft.ButtonStyle(
            padding=0,
            shape=ft.RoundedRectangleBorder(radius=10),
            text_style=ft.TextStyle(
                size=18 if is_active else 15,
                weight=ft.FontWeight.BOLD if is_active else ft.FontWeight.W_600,
            ),
        )

    def apply_theme(self, theme: dict) -> None:
        self._theme = theme
        side = ft.BorderSide(1, theme["border"])
        self.bgcolor = theme["surface"]
        self.border = ft.Border(top=side, right=side, bottom=side, left=side)

        self.mar_text.color = theme["text"]
        self.thresh_text.color = theme["text"]
        self.status_text.color = theme["text_secondary"]
        self.dot.bgcolor = theme["primary"]
        self.bar_bg.bgcolor = theme["border"]
        _style_value_badge(self.thresh_badge, theme)

        self._thresh_buttons.clear()
        thresh_controls = []
        closest_val = min(self.MAR_PRESETS, key=lambda v: abs(v - self.threshold_val))
        for val in self.MAR_PRESETS:
            is_active = abs(val - closest_val) < 1e-6
            btn = ft.Button(
                f"{val:.2f}",
                width=78 if is_active else 66,
                height=58 if is_active else 48,
                style=self._make_preset_btn_style(is_active),
                bgcolor=theme["primary"] if is_active else theme["bg"],
                color=theme["bg"] if is_active else theme["text"],
                on_click=lambda _e, v=val: self.set_threshold(v),
            )
            self._thresh_buttons.append((val, btn))
            thresh_controls.append(btn)

        self.content = ft.Column([
            ft.Row([
                ft.Icon(ft.Icons.RECORD_VOICE_OVER, color=theme["primary"]),
                ft.Text("Open Mouth (Used for Radial Action Menu)", size=18, weight=ft.FontWeight.BOLD, color=theme["text"]),
            ]),
            ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
            ft.Row(
                [self.mar_text, self.status_text],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                width=self._bar_width,
            ),
            ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
            self.bar,
            ft.Row(
                [
                    ft.Text("Closed (0.00)", size=12, color=theme["text_secondary"]),
                    ft.Text("Menu Trigger Zone", size=12, color=ft.Colors.RED),
                    ft.Text(f"Wide Open ({self._max_mar:.2f})", size=12, color=theme["text_secondary"]),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                width=self._bar_width,
            ),
            ft.Divider(height=8, color=ft.Colors.TRANSPARENT),
            ft.Row(
                [self.thresh_text, self.thresh_badge],
                spacing=12,
                wrap=True,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            ft.Text(
                "Opens the radial action menu around the cursor when mouth opening crosses the red line; close your mouth to trigger the selected action.",
                size=13,
                color=theme["text_secondary"],
            ),
            ft.Row(
                thresh_controls,
                wrap=True,
                spacing=8,
                run_spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        ])

    def set_threshold(self, value: float) -> None:
        self.threshold_val = float(value)
        self._on_threshold_change(self.threshold_val)

        self.thresh_badge.content.value = f"Mouth Opening: {self.threshold_val:.2f}"
        self.thresh_line.left = self._calc_pos(self.threshold_val)

        theme = self._theme
        for val, btn in self._thresh_buttons:
            is_active = abs(val - value) < 1e-6
            btn.width = 78 if is_active else 66
            btn.height = 58 if is_active else 48
            btn.style = self._make_preset_btn_style(is_active)
            btn.bgcolor = theme["primary"] if is_active else theme["bg"]
            btn.color = theme["bg"] if is_active else theme["text"]
            try:
                btn.update()
            except Exception:
                pass

        for ctrl in (self.thresh_badge, self.bar):
            try:
                ctrl.update()
            except Exception:
                pass

    def update_live_mar(self, mar: float) -> None:
        dot_x = max(0.0, min(self._bar_width - 16, self._calc_pos(mar) - 8))
        self.dot.left = dot_x
        self.mar_text.value = f"Current Mouth Opening: {mar:.2f}"

        if mar > self.threshold_val:
            self.status_text.value = "RADIAL MENU!"
            self.status_text.color = ft.Colors.GREEN
        else:
            self.status_text.value = "CLOSED"
            self.status_text.color = self._theme["text_secondary"]

        for ctrl in (self.mar_text, self.status_text, self.bar):
            try:
                ctrl.update()
            except Exception:
                pass


class GestureDeterminePage(ft.Container):
    """GUI view for calibrating head pitch (scroll), yaw (app-switch), eye blink (click), and mouth (radial action menu) thresholds."""

    def __init__(self, mouse_controller, current_theme: Optional[dict] = None, gesture_engine=None):
        super().__init__()
        self.mouse_controller = mouse_controller
        self.gesture_engine = gesture_engine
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

        initial_pitch = float(getattr(self.mouse_controller, "scroll_threshold", 5.0))
        initial_yaw = float(getattr(self.mouse_controller, "switch_threshold", 5.0))
        initial_blink = float(
            getattr(
                self.gesture_engine,
                "blink_threshold",
                getattr(self.mouse_controller, "blink_threshold", 0.18),
            )
        )
        initial_eye_mode = str(
            getattr(
                self.gesture_engine,
                "blink_eye_mode",
                getattr(self.mouse_controller, "blink_eye_mode", "both"),
            )
        )
        initial_mar = float(
            getattr(
                self.gesture_engine,
                "mar_threshold",
                getattr(self.mouse_controller, "mar_threshold", 0.35),
            )
        )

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
        self.blink_card = BlinkThresholdCard(
            initial_threshold=initial_blink,
            initial_eye_mode=initial_eye_mode,
            on_threshold_change=self._apply_blink_threshold,
            on_eye_mode_change=self._apply_blink_eye_mode,
            theme=self.current_theme,
        )
        self.mouth_card = MouthThresholdCard(
            initial_threshold=initial_mar,
            on_threshold_change=self._apply_mar_threshold,
            theme=self.current_theme,
        )

        self.build_ui()

    def _apply_pitch_threshold(self, value: float) -> None:
        if self.mouse_controller is not None:
            self.mouse_controller.scroll_threshold = value

    def _apply_yaw_threshold(self, value: float) -> None:
        if self.mouse_controller is not None:
            self.mouse_controller.switch_threshold = value

    def _apply_blink_threshold(self, value: float) -> None:
        if self.mouse_controller is not None:
            self.mouse_controller.blink_threshold = value
        if self.gesture_engine is not None:
            self.gesture_engine.blink_threshold = value

    def _apply_blink_eye_mode(self, mode: str) -> None:
        if self.mouse_controller is not None:
            self.mouse_controller.blink_eye_mode = mode
        if self.gesture_engine is not None:
            self.gesture_engine.blink_eye_mode = mode

    def _apply_mar_threshold(self, value: float) -> None:
        if self.mouse_controller is not None:
            self.mouse_controller.mar_threshold = value
        if self.gesture_engine is not None:
            self.gesture_engine.mar_threshold = value

    @staticmethod
    def _calc_ear_from_landmarks(landmarks, frame_shape: tuple[int, ...] = (480, 640)) -> tuple[float, float]:
        """Computes aspect-ratio-corrected (left_ear, right_ear) from MediaPipe FaceMesh landmarks."""
        h, w = frame_shape[0], frame_shape[1]

        def _eye_ratio(upper: int, lower: int, outer: int, inner: int) -> float:
            p_u, p_l = landmarks[upper], landmarks[lower]
            p_o, p_i = landmarks[outer], landmarks[inner]
            vertical = math.hypot((p_u.x - p_l.x) * w, (p_u.y - p_l.y) * h)
            horizontal = max(1e-6, math.hypot((p_o.x - p_i.x) * w, (p_o.y - p_i.y) * h))
            return vertical / horizontal

        left_ear = _eye_ratio(159, 145, 33, 133)
        right_ear = _eye_ratio(386, 374, 263, 362)
        return left_ear, right_ear

    @staticmethod
    def _calc_mar_from_landmarks(
        landmarks,
        frame_shape: tuple[int, ...] = (480, 640),
        pitch: float = 0.0,
    ) -> float:
        """Computes 3D pitch-compensated MAR from MediaPipe FaceMesh landmarks."""
        h, w = frame_shape[0], frame_shape[1]
        upper_lip, lower_lip = landmarks[13], landmarks[14]
        left_corner, right_corner = landmarks[61], landmarks[291]

        v_dist = math.hypot(
            (upper_lip.x - lower_lip.x) * w,
            (upper_lip.y - lower_lip.y) * h,
            (upper_lip.z - lower_lip.z) * w,
        )
        h_dist = math.hypot(
            (right_corner.x - left_corner.x) * w,
            (right_corner.y - left_corner.y) * h,
            (right_corner.z - left_corner.z) * w,
        )
        if h_dist < 1e-6:
            return 0.0

        mar = v_dist / h_dist
        if pitch > 0.0:
            tilt_rad = math.radians(min(35.0, pitch))
            mar /= max(0.75, math.cos(tilt_rad))
        return mar

    def apply_theme(self, new_theme: dict) -> None:
        self.current_theme = new_theme
        self.pitch_card.apply_theme(new_theme)
        self.yaw_card.apply_theme(new_theme)
        self.blink_card.apply_theme(new_theme)
        self.mouth_card.apply_theme(new_theme)
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass

    def build_ui(self) -> None:
        theme = self.current_theme
        self.content = ft.Column(
            [
                ft.Text("Head & Facial Gesture Thresholds", size=28, weight=ft.FontWeight.BOLD, color=theme["text"]),
                ft.Text(
                    "Set how far you tilt your head (°), close your eyes, or open your mouth to trigger actions.",
                    color=theme["text_secondary"],
                ),
                ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
                self.pitch_card,
                ft.Divider(height=15, color=ft.Colors.TRANSPARENT),
                self.yaw_card,
                ft.Divider(height=15, color=ft.Colors.TRANSPARENT),
                self.blink_card,
                ft.Divider(height=15, color=ft.Colors.TRANSPARENT),
                self.mouth_card,
            ],
            scroll=ft.ScrollMode.AUTO,
        )

    def update_live_data(
        self,
        pitch: float,
        yaw: float,
        left_ear: Optional[float] = None,
        right_ear: Optional[float] = None,
        mar: Optional[float] = None,
    ) -> None:
        try:
            if not self.page:
                return
        except RuntimeError:
            return

        baseline_pitch = getattr(self.mouse_controller, "scroll_baseline_pitch", None)
        display_pitch = (pitch - baseline_pitch) if baseline_pitch is not None else pitch

        self.pitch_card.update_live_angle(display_pitch)
        self.yaw_card.update_live_angle(yaw)

        landmarks = getattr(self.mouse_controller, "latest_landmarks", None)
        if (left_ear is None or right_ear is None) and landmarks:
            left_ear, right_ear = self._calc_ear_from_landmarks(landmarks)
        if left_ear is not None and right_ear is not None:
            self.blink_card.update_live_ear(left_ear, right_ear)

        if mar is None and landmarks:
            mar = self._calc_mar_from_landmarks(landmarks)
        if mar is not None:
            self.mouth_card.update_live_mar(mar)