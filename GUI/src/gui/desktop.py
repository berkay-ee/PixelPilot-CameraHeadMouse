from typing import Callable, Optional
import flet as ft


class DesktopPage(ft.Container):
    """Camera-based head-tracking overview and active settings dashboard."""

    def __init__(
        self,
        mouse_controller,
        dwell_clicker,
        camera_page=None,
        current_theme: Optional[dict] = None,
        on_enter_mini_hud: Optional[Callable[[], None]] = None,
    ):
        super().__init__()
        self.expand = True
        self.padding = 10
        self.bgcolor = ft.Colors.TRANSPARENT

        self.mouse_controller = mouse_controller
        self.dwell_clicker = dwell_clicker
        self.on_enter_mini_hud = on_enter_mini_hud
        self._camera_page = None

        self.current_theme = current_theme or {
            "bg": "#F8FAFC",
            "surface": "#FFFFFF",
            "primary": "#2563EB",
            "text": "#0F172A",
            "text_secondary": "#64748B",
            "border": "#E2E8F0",
        }

        initial_action = getattr(camera_page, "active_radial_action_label", "Left Click")

        self.val_camera_status = ft.Text("Camera Inactive", size=14, weight=ft.FontWeight.BOLD)
        self.val_hor_speed = ft.Text("-", size=13)
        self.val_ver_speed = ft.Text("-", size=13)
        self.val_dwell_status = ft.Text("-", size=13)
        self.val_dwell_time = ft.Text("-", size=13)
        self.radial_action_text = ft.Text(
            f"Current Action: {initial_action}",
            size=20,
            weight=ft.FontWeight.BOLD,
            color=self.current_theme["primary"],
        )

        # Assign via property setter so camera_page.desktop_page links automatically
        self.camera_page = camera_page
        self.build_ui()

    @property
    def camera_page(self):
        return self._camera_page

    @camera_page.setter
    def camera_page(self, cam_page) -> None:
        self._camera_page = cam_page
        if cam_page is not None:
            cam_page.desktop_page = self
            if hasattr(self, "radial_action_text") and not getattr(cam_page, "_mouth_menu_open", False):
                active_label = getattr(cam_page, "active_radial_action_label", "Left Click")
                self.update_radial_action(active_label)

    def apply_theme(self, new_theme: dict) -> None:
        self.current_theme = new_theme
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass

    def on_enter(self) -> None:
        """Called when navigating to DesktopPage to refresh live values."""
        self.update_dashboard()

    def update_radial_action(self, action_name: str) -> None:
        """Updates 'Current Action: ...' live on the Desktop dashboard from the radial menu."""
        self.radial_action_text.value = f"Current Action: {action_name}"
        try:
            if self.radial_action_text.page is not None:
                self.radial_action_text.update()
        except Exception:
            pass

    def _handle_enter_mini_hud(self, _e=None) -> None:
        if self.on_enter_mini_hud is not None:
            self.on_enter_mini_hud()
            return

        if self.camera_page is None:
            return

        if not getattr(self.camera_page, "is_running", False):
            self.camera_page.start_camera()
            self.update_dashboard()

        if getattr(self.camera_page, "is_running", False):
            self.camera_page.toggle_hud_mode(None)
        elif self.page is not None:
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text("Camera could not be started. Check your camera connection."),
                bgcolor=ft.Colors.RED_700,
            )
            self.page.snack_bar.open = True
            self.page.update()

    def _make_border(self, color: str, width: int = 1) -> ft.Border:
        side = ft.BorderSide(width, color)
        return ft.Border(top=side, right=side, bottom=side, left=side)

    def _build_summary_card(self, icon, title: str, value_control: ft.Control) -> ft.Container:
        theme = self.current_theme
        return ft.Container(
            col={"xs": 12, "sm": 6, "lg": 3},
            content=ft.Row(
                [
                    ft.Container(
                        content=ft.Icon(icon, color=theme["primary"], size=24),
                        padding=10,
                        bgcolor=theme["bg"],
                        border_radius=8,
                    ),
                    ft.Column(
                        [
                            ft.Text(title, weight=ft.FontWeight.BOLD, size=14, color=theme["text"]),
                            value_control,
                        ],
                        spacing=2,
                        expand=True,
                    ),
                ],
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=15,
            bgcolor=theme["surface"],
            border_radius=12,
            border=self._make_border(theme["border"]),
        )

    def build_ui(self) -> None:
        theme = self.current_theme
        card_border = self._make_border(theme["border"])
        info_border = self._make_border(theme["primary"])

        self.val_hor_speed.color = theme["text_secondary"]
        self.val_ver_speed.color = theme["text_secondary"]
        self.val_dwell_time.color = theme["text_secondary"]
        self.radial_action_text.color = theme["primary"]

        header = ft.Column(
            [
                ft.Text("Desktop Overview", size=28, weight=ft.FontWeight.BOLD, color=theme["text"]),
                ft.Text(
                    "Camera-based hands-free head tracking overview",
                    size=14,
                    color=theme["text_secondary"],
                ),
            ],
            spacing=5,
        )

        camera_status_card = ft.Container(
            col={"xs": 12, "lg": 6},
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.VIDEOCAM, color=theme["primary"], size=32),
                    ft.Column(
                        [
                            ft.Text("Tracking Status", weight=ft.FontWeight.BOLD, size=15, color=theme["text"]),
                            self.val_camera_status,
                        ],
                        spacing=2,
                        expand=True,
                    ),
                ],
                spacing=15,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=18,
            bgcolor=theme["surface"],
            border_radius=12,
            border=card_border,
        )

        mini_hud_card = ft.Container(
            col={"xs": 12, "lg": 6},
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.PICTURE_IN_PICTURE_ALT, color=theme["primary"], size=32),
                    ft.Column(
                        [
                            ft.Text("Mini HUD Mode", weight=ft.FontWeight.BOLD, size=15, color=theme["text"]),
                            ft.Text(
                                "Open compact floating HUD with live camera",
                                size=13,
                                color=theme["text_secondary"],
                            ),
                        ],
                        spacing=2,
                        expand=True,
                    ),
                    ft.FilledButton(
                        "Mini HUD",
                        icon=ft.Icons.OPEN_IN_NEW,
                        on_click=self._handle_enter_mini_hud,
                        style=ft.ButtonStyle(
                            bgcolor=theme["primary"],
                            color="#FFFFFF",
                            padding=ft.Padding.symmetric(horizontal=16, vertical=14),
                            shape=ft.RoundedRectangleBorder(radius=8),
                        ),
                    ),
                ],
                spacing=15,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=18,
            bgcolor=theme["surface"],
            border_radius=12,
            border=card_border,
        )

        top_cards_row = ft.ResponsiveRow(
            [camera_status_card, mini_hud_card],
            spacing=16,
            run_spacing=16,
        )

        summary_row = ft.ResponsiveRow(
            [
                self._build_summary_card(ft.Icons.SPEED, "Hor. Sensitivity", self.val_hor_speed),
                self._build_summary_card(ft.Icons.SWAP_VERT, "Ver. Sensitivity", self.val_ver_speed),
                self._build_summary_card(ft.Icons.MOUSE, "Auto Click", self.val_dwell_status),
                self._build_summary_card(ft.Icons.TIMER, "Dwell Time", self.val_dwell_time),
            ],
            spacing=16,
            run_spacing=16,
        )

        radial_action_card = ft.Container(
            padding=24,
            bgcolor=theme["surface"],
            border_radius=12,
            border=card_border,
            shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.BLACK_12),
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Icon(ft.Icons.SYNC, color=theme["primary"], size=24),
                            ft.Text(
                                "Radial Action Menu (Open Mouth)",
                                size=18,
                                weight=ft.FontWeight.BOLD,
                                color=theme["text"],
                            ),
                        ],
                        spacing=10,
                    ),
                    ft.Text(
                        "Opening your mouth opens the radial menu around the cursor; tilt your head to select Left Click, Right Click, Double Click, or Scroll Mode.",
                        size=14,
                        color=theme["text_secondary"],
                    ),
                    self.radial_action_text,
                ],
                spacing=12,
            ),
        )

        info_box = ft.Container(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.INFO_OUTLINE, color=theme["primary"]),
                    ft.Text(
                        "Click 'Mini HUD' to start tracking and switch to the compact camera HUD, or open the 'Camera' tab for full preview controls.",
                        color=theme["text_secondary"],
                        size=13,
                        expand=True,
                    ),
                ],
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=15,
            bgcolor=theme["surface"],
            border_radius=10,
            border=info_border,
        )

        self.content = ft.Column(
            [
                header,
                ft.Divider(height=16, color=ft.Colors.TRANSPARENT),
                top_cards_row,
                ft.Divider(height=16, color=ft.Colors.TRANSPARENT),
                ft.Text("Active Settings Summary", size=18, weight=ft.FontWeight.BOLD, color=theme["text"]),
                summary_row,
                ft.Divider(height=16, color=ft.Colors.TRANSPARENT),
                radial_action_card,
                ft.Divider(height=12, color=ft.Colors.TRANSPARENT),
                info_box,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.START,
            scroll=ft.ScrollMode.AUTO,
        )

        self.update_dashboard()

    def update_live_data(self, pitch: float, yaw: float, mode: str, method: str, is_scroll: bool) -> None:
        pass

    def update_dashboard(self) -> None:
        if self.camera_page and getattr(self.camera_page, "is_running", False):
            self.val_camera_status.value = "Camera Tracking Active"
            self.val_camera_status.color = ft.Colors.GREEN_700
        else:
            self.val_camera_status.value = "Camera Inactive (Click 'Mini HUD' or open 'Camera' tab)"
            self.val_camera_status.color = ft.Colors.RED_700

        if self.camera_page is not None:
            self.camera_page.desktop_page = self
            if not getattr(self.camera_page, "_mouth_menu_open", False):
                active_label = getattr(self.camera_page, "active_radial_action_label", "Left Click")
                self.radial_action_text.value = f"Current Action: {active_label}"

        if self.mouse_controller is not None:
            level_x = int(self.mouse_controller.sensitivity_x / 10.0)
            level_y = int(self.mouse_controller.sensitivity_y / 10.0)
            self.val_hor_speed.value = f"Level {level_x} ({self.mouse_controller.sensitivity_x:.1f})"
            self.val_ver_speed.value = f"Level {level_y} ({self.mouse_controller.sensitivity_y:.1f})"

        if self.dwell_clicker is not None:
            is_on = self.dwell_clicker.enabled
            self.val_dwell_status.value = "ON (Active)" if is_on else "OFF (Inactive)"
            self.val_dwell_status.color = ft.Colors.GREEN_700 if is_on else ft.Colors.RED_700
            self.val_dwell_status.weight = ft.FontWeight.BOLD

            level_t = int(round(self.dwell_clicker.dwell_time / 0.15))
            self.val_dwell_time.value = f"Level {level_t} ({self.dwell_clicker.dwell_time:.2f} s)"

        try:
            self.update()
        except Exception:
            pass