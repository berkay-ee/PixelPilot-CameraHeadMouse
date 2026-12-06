from typing import Callable, Optional
import flet as ft


class MiniHUD(ft.WindowDragArea):
    """
    Compact, draggable always-on-top HUD widget for camera-based head tracking.
    Displays live preview, pitch/yaw/mode telemetry, camera status, and active settings.
    """

    def __init__(self, on_restore: Optional[Callable[[], None]] = None):
        self.on_restore = on_restore

        self.hud_image = ft.Image(
            src="", width=210, height=140, fit="cover", border_radius=8, gapless_playback=True
        )
        self.hud_values = ft.Text(
            "Starting...", color=ft.Colors.WHITE, size=11, weight=ft.FontWeight.BOLD
        )
        self.restore_btn = ft.IconButton(
            ft.Icons.FULLSCREEN_EXIT,
            icon_size=18,
            icon_color=ft.Colors.WHITE,
            on_click=self._handle_restore,
            tooltip="Return to Main Screen",
            padding=0,
            width=25,
            height=25,
        )

        self.camera_status = ft.Text("Waiting...", size=10, weight=ft.FontWeight.BOLD, color=ft.Colors.ORANGE_400)
        self.val_x = ft.Text("-", size=10, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
        self.val_y = ft.Text("-", size=10, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
        self.val_dwell = ft.Text("-", size=10, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
        self.val_time = ft.Text("-", size=10, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)

        side = ft.BorderSide(2, ft.Colors.CYAN_400)
        hud_container = ft.Container(
            width=230,
            height=280,
            bgcolor=ft.Colors.BLUE_GREY_900,
            border_radius=12,
            padding=10,
            border=ft.Border(top=side, right=side, bottom=side, left=side),
            content=ft.Column(
                [
                    self.hud_image,
                    ft.Row(
                        [self.hud_values, self.restore_btn],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Divider(height=1, color=ft.Colors.CYAN_800),
                    self._build_info_row(ft.Icons.VIDEOCAM, "Camera:", self.camera_status),
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    self._build_info_row(ft.Icons.SPEED, "X Speed:", self.val_x),
                                    self._build_info_row(ft.Icons.SWAP_VERT, "Y Speed:", self.val_y),
                                ],
                                spacing=2,
                                expand=1,
                            ),
                            ft.Column(
                                [
                                    self._build_info_row(ft.Icons.MOUSE, "Dwell:", self.val_dwell),
                                    self._build_info_row(ft.Icons.TIMER, "Time:", self.val_time),
                                ],
                                spacing=2,
                                expand=1,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                ],
                spacing=6,
            ),
        )

        super().__init__(content=hud_container)

    @staticmethod
    def _build_info_row(icon, label: str, text_obj: ft.Text) -> ft.Row:
        return ft.Row(
            [
                ft.Icon(icon, size=12, color=ft.Colors.CYAN_300),
                ft.Text(label, size=10, color=ft.Colors.WHITE_70),
                text_obj,
            ],
            spacing=2,
        )

    def _handle_restore(self, _e) -> None:
        if self.on_restore is not None:
            self.on_restore()

    def update_hud(
        self,
        base64_img: str,
        pitch: float,
        yaw: float,
        mode: str,
        cam_stat: str,
        x_val: str,
        y_val: str,
        dwell_stat: str,
        dwell_time_val: str,
    ) -> None:
        """Updates live preview image and camera-tracking telemetry."""
        self.hud_image.src = f"data:image/jpeg;base64,{base64_img}"

        short_mode = str(mode).replace(" Click", "")
        self.hud_values.value = f"P:{int(pitch)} | Y:{int(yaw)} | M: {short_mode}"

        self.camera_status.value = cam_stat
        self.val_x.value = x_val
        self.val_y.value = y_val
        self.val_dwell.value = dwell_stat
        self.val_time.value = dwell_time_val

        is_cam_active = ("Cam" in cam_stat) or ("Active" in cam_stat)
        self.camera_status.color = ft.Colors.GREEN_400 if is_cam_active else ft.Colors.ORANGE_400
        self.val_dwell.color = (
            ft.Colors.GREEN_400 if ("ON" in dwell_stat or "AÇIK" in dwell_stat) else ft.Colors.RED_400
        )

        try:
            for ctrl in (
                self.hud_image,
                self.hud_values,
                self.camera_status,
                self.val_x,
                self.val_y,
                self.val_dwell,
                self.val_time,
            ):
                ctrl.update()
        except Exception as e:
            print(f"[MiniHUD] Update error: {e}")