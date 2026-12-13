from typing import Callable, Optional
import flet as ft


class MiniHUD(ft.Container):
    """Compact always-on-top HUD with live camera feed, active radial mode badge, telemetry, and return button."""

    MODE_STYLES = {
        "Left Click": (ft.Icons.MOUSE, "#22D3EE"),
        "Right Click": (ft.Icons.MENU_OPEN, "#22D3EE"),
        "Double Click": (ft.Icons.ADS_CLICK, "#22D3EE"),
        "Drag & Drop": (ft.Icons.OPEN_WITH, "#A78BFA"),
        "Drag & Drop (Ready)": (ft.Icons.OPEN_WITH, "#A78BFA"),
        "Drag & Drop (Holding)": (ft.Icons.PAN_TOOL, "#4ADE80"),
        "Scroll Mode": (ft.Icons.SWAP_VERT, "#38BDF8"),
        "Copy": (ft.Icons.CONTENT_COPY, "#2DD4BF"),
        "Paste": (ft.Icons.CONTENT_PASTE, "#2DD4BF"),
        "Cut": (ft.Icons.CONTENT_CUT, "#FB923C"),
        "Delete": (ft.Icons.DELETE_OUTLINE, "#F87171"),
    }

    def __init__(self, on_restore: Optional[Callable[[], None]] = None):
        super().__init__()
        self.on_restore = on_restore
        self.expand = True
        self.padding = 12
        self.bgcolor = "#1E293B"
        self.border_radius = 14
        side = ft.BorderSide(2, "#22D3EE")
        self.border = ft.Border(top=side, right=side, bottom=side, left=side)

        self.cam_preview = ft.Image(
            src="",
            height=95,
            fit=ft.BoxFit.COVER,
            border_radius=10,
            gapless_playback=True,
        )

        self.action_icon = ft.Icon(ft.Icons.MOUSE, size=16, color="#22D3EE")
        self.active_action_text = ft.Text(
            "Left Click",
            size=13,
            weight=ft.FontWeight.BOLD,
            color="#22D3EE",
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
            expand=True,
        )

        action_side = ft.BorderSide(1, "#334155")
        self.action_badge = ft.Container(
            padding=ft.Padding.symmetric(horizontal=10, vertical=6),
            bgcolor="#0F172A",
            border_radius=8,
            border=ft.Border(top=action_side, right=action_side, bottom=action_side, left=action_side),
            content=ft.Row(
                [
                    self.action_icon,
                    ft.Text("Mode:", size=12, color="#94A3B8"),
                    self.active_action_text,
                ],
                spacing=6,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

        self.telemetry_header = ft.Text(
            "P: 0° | Y: 0°",
            size=12,
            weight=ft.FontWeight.BOLD,
            color="#F8FAFC",
        )
        self.cam_status_text = ft.Text("Cam 0", size=12, weight=ft.FontWeight.BOLD, color="#4ADE80")
        self.x_speed_text = ft.Text("-", size=12, weight=ft.FontWeight.BOLD, color="#F8FAFC")
        self.y_speed_text = ft.Text("-", size=12, weight=ft.FontWeight.BOLD, color="#F8FAFC")
        self.dwell_status_text = ft.Text("OFF", size=12, weight=ft.FontWeight.BOLD, color="#F87171")
        self.dwell_time_text = ft.Text("-", size=12, weight=ft.FontWeight.BOLD, color="#F8FAFC")

        self.return_button = ft.Container(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.FULLSCREEN_EXIT, size=24, color="#0F172A"),
                    ft.Text("Return", size=15, weight=ft.FontWeight.BOLD, color="#0F172A"),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
            ),
            height=42,
            bgcolor="#22D3EE",
            border_radius=10,
            ink=True,
            on_click=self._handle_restore,
        )

        self.content = ft.Column(
            [
                self.cam_preview,
                self.action_badge,
                self.telemetry_header,
                ft.Divider(height=1, color="#334155"),
                ft.Row(
                    [
                        ft.Icon(ft.Icons.VIDEOCAM, size=15, color="#22D3EE"),
                        ft.Text("Camera:", size=12, color="#94A3B8"),
                        self.cam_status_text,
                    ],
                    spacing=5,
                ),
                ft.Row(
                    [
                        ft.Row(
                            [
                                ft.Icon(ft.Icons.SPEED, size=14, color="#22D3EE"),
                                ft.Text("X:", size=12, color="#94A3B8"),
                                self.x_speed_text,
                            ],
                            spacing=4,
                            expand=True,
                        ),
                        ft.Row(
                            [
                                ft.Icon(ft.Icons.MOUSE, size=14, color="#22D3EE"),
                                ft.Text("Dwell:", size=12, color="#94A3B8"),
                                self.dwell_status_text,
                            ],
                            spacing=4,
                            expand=True,
                        ),
                    ],
                ),
                ft.Row(
                    [
                        ft.Row(
                            [
                                ft.Icon(ft.Icons.SWAP_VERT, size=14, color="#22D3EE"),
                                ft.Text("Y:", size=12, color="#94A3B8"),
                                self.y_speed_text,
                            ],
                            spacing=4,
                            expand=True,
                        ),
                        ft.Row(
                            [
                                ft.Icon(ft.Icons.TIMER, size=14, color="#22D3EE"),
                                ft.Text("Time:", size=12, color="#94A3B8"),
                                self.dwell_time_text,
                            ],
                            spacing=4,
                            expand=True,
                        ),
                    ],
                ),
                ft.Container(height=2),
                self.return_button,
            ],
            spacing=5,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def _handle_restore(self, _e=None) -> None:
        if self.on_restore is not None:
            self.on_restore()

    def _resolve_style(self, label: str) -> tuple[str, str]:
        if label in self.MODE_STYLES:
            return self.MODE_STYLES[label]

        base = label.split(" (", 1)[0].strip()
        icon, base_color = self.MODE_STYLES.get(base, (ft.Icons.TOUCH_APP, "#22D3EE"))

        if "Hold 2s" in label or "Selecting" in label:
            return icon, "#FBBF24"
        if "Selected" in label or "Holding" in label:
            return icon, "#4ADE80"
        return icon, base_color

    def update_action(self, action_name: str, refresh: bool = True) -> None:
        """Displays any active radial mode (Clicks, Drag & Drop, Scroll Mode, Copy, Paste, Cut, Delete)."""
        label = action_name.strip() if action_name else "Left Click"
        icon, color = self._resolve_style(label)

        self.active_action_text.value = label
        self.active_action_text.color = color
        self.action_icon.name = icon
        self.action_icon.color = color

        if refresh:
            try:
                if self.action_badge.page is not None:
                    self.action_badge.update()
            except Exception:
                pass

    def update_hud(
        self,
        base64_str: str,
        pitch: float,
        yaw: float,
        mode: str,
        cam_status: str,
        x_speed: str,
        y_speed: str,
        dwell_status: str,
        dwell_time: str,
    ) -> None:
        if base64_str:
            self.cam_preview.src = f"data:image/jpeg;base64,{base64_str}"

        self.update_action(mode, refresh=False)
        self.telemetry_header.value = f"Pitch: {int(round(pitch))}° | Yaw: {int(round(yaw))}°"
        self.cam_status_text.value = cam_status
        self.x_speed_text.value = x_speed
        self.y_speed_text.value = y_speed
        self.dwell_status_text.value = dwell_status
        self.dwell_status_text.color = "#4ADE80" if dwell_status == "ON" else "#F87171"
        self.dwell_time_text.value = dwell_time

        try:
            self.update()
        except Exception:
            pass