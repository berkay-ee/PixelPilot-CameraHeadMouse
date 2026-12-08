import asyncio
import base64
import subprocess
import time
from typing import Optional

import cv2
import flet as ft

from src.gui.widget import MiniHUD
from src.core.gesture_control import FacialGestureEngine
from src.core.mode_control import InteractionModeController


class CameraDeviceManager:
    """Encapsulates Windows WMI/PowerShell camera discovery and OpenCV port probing."""

    @staticmethod
    def _query_hardware_names() -> list[str]:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            cmd = 'wmic path Win32_PnPEntity where "PNPClass=\'Camera\' OR PNPClass=\'Image\'" get Caption /value'
            result = subprocess.run(cmd, capture_output=True, text=True, shell=True, creationflags=flags)
            if "Caption=" in result.stdout:
                return [
                    line.split("=", 1)[1].strip()
                    for line in result.stdout.strip().splitlines()
                    if "Caption=" in line
                ]

            cmd2 = 'powershell -NoProfile -Command "(Get-PnpDevice -Class Camera,Image -ErrorAction SilentlyContinue).FriendlyName"'
            result2 = subprocess.run(cmd2, capture_output=True, text=True, shell=True, creationflags=flags)
            if result2.stdout:
                return [name.strip() for name in result2.stdout.strip().splitlines() if name.strip()]
        except Exception as e:
            print(f"[CameraDeviceManager] Name lookup failed: {e}")
        return []

    @classmethod
    def discover_cameras(cls, max_ports: int = 3) -> tuple[list[ft.dropdown.Option], list[str]]:
        hardware_names = cls._query_hardware_names()
        options: list[ft.dropdown.Option] = []
        valid_count = 0

        for idx in range(max_ports):
            cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
            if cap.isOpened():
                ret, _ = cap.read()
                if ret:
                    name = hardware_names[valid_count] if valid_count < len(hardware_names) else f"Camera {idx}"
                    options.append(ft.dropdown.Option(key=str(idx), text=f"{idx}: {name}"))
                    valid_count += 1
            cap.release()

        if not options:
            options.append(ft.dropdown.Option(key="0", text="0: No Camera Found"))

        return options, hardware_names


class CameraPage(ft.Container):
    """Camera-only live preview, device control, calibration, and MiniHUD view."""

    def __init__(
        self,
        main_page: ft.Page,
        mouse_controller=None,
        mouse_bindings_page=None,
        current_theme: Optional[dict] = None,
    ):
        super().__init__()
        self.main_page = main_page
        self.mouse_bindings_page = mouse_bindings_page
        self.gesture_determine_page = None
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

        # Core dependencies (supports Dependency Injection from main.py)
        self.mouse_controller = mouse_controller
        self.gesture_engine = FacialGestureEngine()
        dwell_clicker = getattr(mouse_bindings_page, "dwell_clicker", None)
        self.executor = InteractionModeController(
            mouse_controller=self.mouse_controller,
            dwell_clicker=dwell_clicker,
            on_mode_changed=self._on_mode_changed,
        )

        # Camera & HUD state
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_running: bool = False
        self.is_hud_mode: bool = False
        self.hud_widget: Optional[MiniHUD] = None
        self.normal_width: int = 1000
        self.normal_height: int = 700
        self.current_cam_index: int = 0

        # UI controls
        self.cam_image = ft.Image(
            src="", width=640, height=480, fit="cover", border_radius=10, gapless_playback=True
        )
        self.camera_card = ft.Container(
            content=self.cam_image,
            padding=10,
            border_radius=15,
            shadow=ft.BoxShadow(spread_radius=1, blur_radius=15, color=ft.Colors.BLACK_12),
        )

        options, self.hardware_names = CameraDeviceManager.discover_cameras()
        self.camera_dropdown = ft.Dropdown(
            label="Camera Selection",
            options=options,
            value="0",
            width=280,
            on_select=self.change_camera,
        )
        self.switch_cam_btn = ft.Button(
            self._get_cam_button_text(self.current_cam_index),
            icon=ft.Icons.CAMERASWITCH,
            bgcolor=ft.Colors.BLUE_GREY_700,
            color=ft.Colors.WHITE,
            on_click=self.switch_camera_click,
        )
        self.start_btn = ft.Button(
            "Start", icon=ft.Icons.PLAY_ARROW, bgcolor=ft.Colors.GREEN, color=ft.Colors.WHITE,
            on_click=self.start_camera_click,
        )
        self.stop_btn = ft.Button(
            "Stop", icon=ft.Icons.STOP, bgcolor=ft.Colors.RED, color=ft.Colors.WHITE,
            on_click=self.stop_camera_click, disabled=True,
        )
        self.hud_btn = ft.Button(
            "Mini HUD Mode", icon=ft.Icons.PICTURE_IN_PICTURE_ALT, bgcolor=ft.Colors.BLUE_ACCENT,
            color=ft.Colors.WHITE, on_click=self.toggle_hud_mode, disabled=True,
        )
        self.recalibrate_btn = ft.Button(
            "Cursor Calibrate", icon=ft.Icons.CENTER_FOCUS_STRONG, bgcolor=ft.Colors.ORANGE_700,
            color=ft.Colors.WHITE, on_click=self.recalibrate_click, disabled=True,
        )

        self.build_ui()

    @staticmethod
    def _is_control_mounted(control: Optional[ft.Control]) -> bool:
        """Safely checks whether a Flet control is currently attached to a Page."""
        if control is None:
            return False
        try:
            return control.page is not None
        except RuntimeError:
            return False

    def _on_mode_changed(self, mode_name: str) -> None:
        """Callback invoked by InteractionModeController when the user cycles modes."""
        if self.mouse_bindings_page and hasattr(self.mouse_bindings_page, "update_active_mode_text"):
            self.mouse_bindings_page.update_active_mode_text(mode_name)

    def _get_cam_button_text(self, index: int) -> str:
        if index < len(self.hardware_names):
            name = self.hardware_names[index]
            short_name = name[:14] + "..." if len(name) > 14 else name
            return f"Cam {index}: {short_name}"
        return f"Camera {index}"

    def _set_controls_state(self, running: bool) -> None:
        self.start_btn.disabled = running
        self.stop_btn.disabled = not running
        self.hud_btn.disabled = not running
        self.recalibrate_btn.disabled = not running
        try:
            self.update()
        except Exception:
            pass

    def apply_theme(self, new_theme: dict) -> None:
        self.current_theme = new_theme
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass

    def build_ui(self) -> None:
        theme = self.current_theme
        side = ft.BorderSide(1, theme["border"])
        self.camera_card.bgcolor = theme["surface"]
        self.camera_card.border = ft.Border(top=side, right=side, bottom=side, left=side)

        self.content = ft.Column(
            [
                ft.Text("Camera", size=24, weight=ft.FontWeight.BOLD, color=theme["text"]),
                ft.Text("Live feed and gesture recognition status", color=theme["text_secondary"]),
                ft.Container(height=10),
                self.camera_dropdown,
                ft.Container(height=5),
                ft.Row(
                    [self.start_btn, self.stop_btn, self.switch_cam_btn, self.hud_btn, self.recalibrate_btn],
                    wrap=True,
                ),
                ft.Container(height=10),
                self.camera_card,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.START,
        )

    def change_camera(self, _e) -> None:
        self.current_cam_index = int(self.camera_dropdown.value)
        self.switch_cam_btn.text = self._get_cam_button_text(self.current_cam_index)
        self.switch_cam_btn.update()

        if self.is_running:
            self.stop_camera()
            time.sleep(0.3)
            self.start_camera()

    def switch_camera_click(self, _e) -> None:
        num_cams = max(1, len(self.camera_dropdown.options))
        self.current_cam_index = (self.current_cam_index + 1) % num_cams
        self.switch_cam_btn.text = self._get_cam_button_text(self.current_cam_index)
        self.switch_cam_btn.update()
        self.camera_dropdown.value = str(self.current_cam_index)
        self.camera_dropdown.update()

        if self.is_running:
            self.stop_camera()
            time.sleep(0.3)
            self.start_camera()

    def recalibrate_click(self, _e) -> None:
        if self.mouse_controller and hasattr(self.mouse_controller, "trigger_calibration"):
            self.mouse_controller.trigger_calibration()

        self.main_page.snack_bar = ft.SnackBar(
            content=ft.Text("Calibrating...", color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
            bgcolor=ft.Colors.ORANGE_700,
            duration=3000,
        )
        self.main_page.snack_bar.open = True
        self.main_page.update()

    def start_camera_click(self, _e) -> None:
        self.start_camera()

    def stop_camera_click(self, _e) -> None:
        if self.is_hud_mode:
            self.restore_from_hud()
        self.stop_camera()

    def start_camera(self) -> None:
        if self.is_running:
            return

        cap = cv2.VideoCapture(self.current_cam_index, cv2.CAP_MSMF)
        if not cap.isOpened():
            cap = cv2.VideoCapture(self.current_cam_index, cv2.CAP_DSHOW)

        if not cap.isOpened():
            print(f"[CAM] Failed to open camera index {self.current_cam_index}!")
            return

        self.cap = cap
        self.is_running = True
        self._set_controls_state(running=True)
        self.main_page.run_task(self.update_frame)

    def stop_camera(self) -> None:
        self.is_running = False
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self._set_controls_state(running=False)

    def toggle_hud_mode(self, _e) -> None:
        if self.is_hud_mode:
            return

        self.is_hud_mode = True
        self.normal_width = self.main_page.window.width
        self.normal_height = self.main_page.window.height

        for control in self.main_page.controls:
            control.visible = False

        self.hud_widget = MiniHUD(on_restore=self.restore_from_hud)
        self.main_page.add(self.hud_widget)

        self.main_page.window.width = 250
        self.main_page.window.height = 320
        self.main_page.window.frameless = False
        self.main_page.window.always_on_top = True
        self.main_page.window.bgcolor = ft.Colors.TRANSPARENT
        self.main_page.bgcolor = ft.Colors.TRANSPARENT
        self.main_page.update()

    def restore_from_hud(self) -> None:
        self.is_hud_mode = False
        if self.hud_widget and self.hud_widget in self.main_page.controls:
            self.main_page.controls.remove(self.hud_widget)

        for control in self.main_page.controls:
            control.visible = True

        self.main_page.window.width = self.normal_width
        self.main_page.window.height = self.normal_height
        self.main_page.window.frameless = False
        self.main_page.window.always_on_top = False
        self.main_page.bgcolor = self.current_theme["bg"]
        self.main_page.update()

    async def update_frame(self) -> None:
        while self.is_running:
            if self.cap is None or not self.cap.isOpened():
                break

            ret, frame = self.cap.read()
            if not ret or frame is None:
                await asyncio.sleep(0.05)
                continue

            # 1. Head tracking & single-pass facial gesture detection
            if self.mouse_controller is not None:
                frame = self.mouse_controller.process_frame(frame)
                landmarks = getattr(self.mouse_controller, "latest_landmarks", None)
                if landmarks is not None:
                    gesture = self.gesture_engine.detect(landmarks)
                    if gesture:
                        self.executor.handle_gesture(gesture)

                # Safely update live Pitch / Yaw / Blink EAR gauges only when Face Gesture page is mounted
                if self._is_control_mounted(self.gesture_determine_page):
                    p = getattr(self.mouse_controller, "latest_pitch", 0.0)
                    y = getattr(self.mouse_controller, "latest_yaw", 0.0)
                    self.gesture_determine_page.update_live_data(p, y)

            # 2. Render preview frame only when CameraPage or MiniHUD is actually visible
            preview_needed = self.is_hud_mode or self._is_control_mounted(self.cam_image)
            base64_str = ""
            if preview_needed:
                small_frame = cv2.resize(frame, (480, 360))
                _, buffer = cv2.imencode(".jpg", small_frame, [cv2.IMWRITE_JPEG_QUALITY, 50])
                base64_str = base64.b64encode(buffer).decode("utf-8")

                if self._is_control_mounted(self.cam_image):
                    self.cam_image.src = f"data:image/jpeg;base64,{base64_str}"
                    try:
                        self.cam_image.update()
                    except Exception:
                        pass

            # 3. Camera-only MiniHUD telemetry update
            if self.is_hud_mode and self.hud_widget is not None:
                p = getattr(self.mouse_controller, "latest_pitch", 0.0)
                y = getattr(self.mouse_controller, "latest_yaw", 0.0)
                mode_display = self.executor.get_current_mode_name()
                cam_stat = f"Cam {self.current_cam_index}"
                x_val = str(getattr(self.mouse_controller, "sensitivity_x", "-"))
                y_val = str(getattr(self.mouse_controller, "sensitivity_y", "-"))

                dwell_stat, dwell_time_val = "OFF", "-"
                dc = getattr(self.mouse_bindings_page, "dwell_clicker", None)
                if dc is not None:
                    dwell_stat = "ON" if dc.enabled else "OFF"
                    dwell_time_val = f"{dc.dwell_time:.2f}s"

                self.hud_widget.update_hud(
                    base64_str, p, y, mode_display,
                    cam_stat, x_val, y_val, dwell_stat, dwell_time_val,
                )

            await asyncio.sleep(0.03)

        if self.cap is not None:
            self.cap.release()
            self.cap = None