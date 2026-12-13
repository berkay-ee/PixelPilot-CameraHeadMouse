import asyncio
import base64
import math
import subprocess
import threading
import time
from typing import Optional

import cv2
import flet as ft

from src.gui.widget import MiniHUD
from src.gui.radial_menu import CrysisRadialMenu, get_cursor_pos, execute_windows_mouse_action, set_cursor_pos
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
    """Camera-only live preview, device control, calibration, MiniHUD, and Crysis-style radial menu."""

    ACTION_LABELS = {
        "left_click": "Left Click",
        "double_click": "Double Click",
        "right_click": "Right Click",
        "scroll_toggle": "Scroll Mode",
    }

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
        self.desktop_page = None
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
        self._mouse_controller = mouse_controller
        self.gesture_engine = FacialGestureEngine()
        dwell_clicker = getattr(mouse_bindings_page, "dwell_clicker", None)
        self.executor = InteractionModeController(
            mouse_controller=self._mouse_controller,
            dwell_clicker=dwell_clicker,
            on_mode_changed=self._on_mode_changed,
        )

        # Radial menu & cursor-lock state
        self._mouth_menu_open: bool = False
        self._mouth_open_frames: int = 0
        self._mouth_close_frames: int = 0
        self._locked_cursor_pos: Optional[tuple[int, int]] = None
        self._saved_sens: Optional[tuple[float, float]] = None
        self.active_radial_action_label: str = "Left Click"
        self.radial_menu = CrysisRadialMenu(
            on_action_selected=self._handle_radial_action,
            on_selection_changed=self._on_radial_selection_changed,
        )

        # Camera & HUD state
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_running: bool = False
        self.is_hud_mode: bool = False
        self.hud_widget: Optional[MiniHUD] = None
        self.normal_width: int = 1000
        self.normal_height: int = 700
        self.current_cam_index: int = 0
        self.hardware_names: list[str] = []

        # UI controls (populated immediately without blocking on DirectShow probes)
        self.cam_image = ft.Image(
            src="", width=640, height=480, fit="cover", border_radius=10, gapless_playback=True
        )
        self.camera_card = ft.Container(
            content=self.cam_image,
            padding=10,
            border_radius=15,
            shadow=ft.BoxShadow(spread_radius=1, blur_radius=15, color=ft.Colors.BLACK_12),
        )

        self.camera_dropdown = ft.Dropdown(
            label="Camera Selection",
            options=[ft.dropdown.Option(key="0", text="0: Detecting cameras...")],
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
        self._discover_cameras_async()

    @property
    def mouse_controller(self):
        return self._mouse_controller

    @mouse_controller.setter
    def mouse_controller(self, controller) -> None:
        self._mouse_controller = controller
        if hasattr(self, "executor") and self.executor is not None:
            self.executor.mouse_controller = controller

    @staticmethod
    def _calc_mar_from_landmarks(
        landmarks,
        frame_shape: tuple[int, ...] = (480, 640),
        pitch: float = 0.0,
    ) -> float:
        """Computes 3D pitch-compensated Mouth Aspect Ratio (MAR) from MediaPipe FaceMesh landmarks."""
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
        if abs(pitch) > 0.0:
            # Counteract foreshortening whether tilting up (pitch < 0) or down (pitch > 0)
            tilt_rad = math.radians(min(35.0, abs(pitch)))
            mar /= max(0.75, math.cos(tilt_rad))
        return mar

    def _is_scroll_mode_active(self) -> bool:
        return (
            "scroll" in self.executor.get_current_mode_name().lower()
            or bool(getattr(self.mouse_controller, "scroll_mode", False))
            or bool(getattr(self.mouse_controller, "is_scroll_mode", False))
        )

    def _lock_cursor_for_menu(self) -> tuple[int, int]:
        """Freezes OS cursor movement and deactivates click/drag/edit events while the radial menu is open."""
        cx, cy = get_cursor_pos()
        self._locked_cursor_pos = (cx, cy)

        if self.executor is not None:
            self.executor.set_radial_menu_open(True)

        if self.mouse_controller is not None:
            sx = float(getattr(self.mouse_controller, "sensitivity_x", 90.0))
            sy = float(getattr(self.mouse_controller, "sensitivity_y", 60.0))
            if sx > 0.0 or sy > 0.0:
                self._saved_sens = (sx, sy)
            self.mouse_controller.sensitivity_x = 0.0
            self.mouse_controller.sensitivity_y = 0.0

        return cx, cy

    def _unlock_cursor_from_menu(self) -> None:
        """Restores normal cursor speed and re-enables the selected action after the radial menu closes."""
        if self.mouse_controller is not None and self._saved_sens is not None:
            self.mouse_controller.sensitivity_x, self.mouse_controller.sensitivity_y = self._saved_sens

        self._saved_sens = None
        self._locked_cursor_pos = None

        if self.executor is not None:
            self.executor.set_radial_menu_open(False)

    def _set_scroll_mode(self, enable: bool) -> None:
        """Switches between normal Cursor Mode and Head-Tilt Scroll Mode across executor and mouse_controller."""
        # 1. Sync InteractionModeController (self.executor)
        if hasattr(self.executor, "set_mode"):
            try:
                self.executor.set_mode("Scroll Mode" if enable else "Left Click")
            except Exception:
                self.executor.set_mode("scroll" if enable else "cursor")
        elif hasattr(self.executor, "cycle_mode"):
            for _ in range(8):
                cur = self.executor.get_current_mode_name().lower()
                if ("scroll" in cur) == enable:
                    break
                self.executor.cycle_mode()

        # 2. Directly configure HeadMouseController so cursor freezes and pitch scrolls up/down
        mc = self.mouse_controller
        if mc is not None:
            if enable:
                sx = float(getattr(mc, "sensitivity_x", 90.0))
                sy = float(getattr(mc, "sensitivity_y", 60.0))
                if sx > 0.0 or sy > 0.0:
                    self._saved_sens = (sx, sy)
                mc.sensitivity_x = 0.0
                mc.sensitivity_y = 0.0
                mc.scroll_mode = True
                mc.is_scroll_mode = True
                mc.scroll_baseline_pitch = float(getattr(mc, "latest_pitch", 0.0))
            else:
                mc.scroll_mode = False
                mc.is_scroll_mode = False
                mc.scroll_baseline_pitch = None
                if self._saved_sens is not None:
                    mc.sensitivity_x, mc.sensitivity_y = self._saved_sens
                    self._saved_sens = None
                elif float(getattr(mc, "sensitivity_x", 0.0)) == 0.0:
                    mc.sensitivity_x = 90.0
                    mc.sensitivity_y = 60.0

        # 3. Disable dwell clicks while scrolling; restore configured method when exiting scroll mode
        dc = getattr(self.mouse_bindings_page, "dwell_clicker", None)
        if dc is not None:
            if enable:
                dc.enabled = False
            else:
                active_method = getattr(self.mouse_bindings_page, "active_click_method", "dwell")
                dc.enabled = (active_method == "dwell")

    def _sync_desktop_action_label(self, label: str) -> None:
        if self.desktop_page is not None and hasattr(self.desktop_page, "update_radial_action"):
            self.desktop_page.update_radial_action(label)

    def _on_radial_selection_changed(self, selected_label: Optional[str]) -> None:
        """Updates the Desktop Current Action card live while tilting across the radial menu."""
        display_text = (
            f"{selected_label} (Selecting...)"
            if selected_label
            else self.active_radial_action_label
        )
        self._sync_desktop_action_label(display_text)

    def _handle_radial_action(self, action: str, x: int, y: int) -> None:
        """Executes the chosen radial HUD action when the user closes their mouth."""
        currently_scrolling = self._is_scroll_mode_active()

        if action == "scroll_toggle":
            enable_scroll = not currently_scrolling
            set_cursor_pos(x, y)
            self._set_scroll_mode(enable_scroll)
            label = "Scroll Mode" if enable_scroll else "Cursor Mode"
        else:
            if currently_scrolling:
                self._set_scroll_mode(False)
            execute_windows_mouse_action(action, x, y)
            label = self.ACTION_LABELS.get(action, "Left Click")

        self.active_radial_action_label = label
        self._sync_desktop_action_label(label)

    def _discover_cameras_async(self) -> None:
        """Probes cameras in a background thread so GUI startup never stalls."""
        def _worker() -> None:
            options, hardware_names = CameraDeviceManager.discover_cameras()
            self.hardware_names = hardware_names
            self.camera_dropdown.options = options
            self.camera_dropdown.value = options[0].key if options else "0"
            self.switch_cam_btn.text = self._get_cam_button_text(self.current_cam_index)

            for ctrl in (self.camera_dropdown, self.switch_cam_btn):
                if self._is_control_mounted(ctrl):
                    try:
                        ctrl.update()
                    except Exception:
                        pass

        threading.Thread(target=_worker, daemon=True).start()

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
        """Syncs DesktopPage and MiniHUD whenever the persistent mode or drag state changes."""
        self.active_radial_action_label = mode_name
        self._sync_desktop_action_label(mode_name)
        if self.mouse_bindings_page and hasattr(self.mouse_bindings_page, "update_active_mode_text"):
            self.mouse_bindings_page.update_active_mode_text(mode_name)

    def _handle_radial_action(self, action: str, x: int, y: int) -> None:
        """Applies the chosen radial HUD action as the persistent cursor mode."""
        set_cursor_pos(x, y)
        label = self.executor.set_radial_action(action)
        self.active_radial_action_label = label
        self._sync_desktop_action_label(label)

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
        self._mouth_open_frames = 0
        self._mouth_close_frames = 0
        self.executor.release_drag()
        if self._mouth_menu_open:
            self._mouth_menu_open = False
            self.radial_menu.cancel()
        self._unlock_cursor_from_menu()
        if self.executor.current_mode == "Scroll Mode":
            self.executor.set_mode("Left Click")

        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self._set_controls_state(running=False)

    def toggle_hud_mode(self, _e) -> None:
        if self.is_hud_mode:
            self.hud_widget = MiniHUD(on_restore=self.restore_from_hud)
            self.hud_widget.update_action(self.hud_live_action_label, refresh=False)
            self.main_page.add(self.hud_widget)

            self.main_page.window.width = 260
            self.main_page.window.height = 360
            return

        self.is_hud_mode = True
        self.normal_width = self.main_page.window.width
        self.normal_height = self.main_page.window.height

        for control in self.main_page.controls:
            control.visible = False

        self.hud_widget = MiniHUD(on_restore=self.restore_from_hud)
        self.main_page.add(self.hud_widget)

        self.main_page.window.width = 260
        self.main_page.window.height = 340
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

            # 1. Head tracking, locked-cursor radial menu on open mouth, and blink detection
            if self.mouse_controller is not None:
                frame = self.mouse_controller.process_frame(frame)
                if self._mouth_menu_open and self._locked_cursor_pos is not None:
                    set_cursor_pos(*self._locked_cursor_pos)

                p = float(getattr(self.mouse_controller, "latest_pitch", 0.0))
                y = float(getattr(self.mouse_controller, "latest_yaw", 0.0))
                landmarks = getattr(self.mouse_controller, "latest_landmarks", None)

                if landmarks is not None:
                    mar_val = self._calc_mar_from_landmarks(landmarks, frame.shape, pitch=p)
                    open_thresh = float(getattr(self.gesture_engine, "mar_threshold", 0.35))
                    close_thresh = open_thresh * 0.62

                    mouth_is_open = (
                        mar_val > close_thresh if self._mouth_menu_open else mar_val > open_thresh
                    )

                    if mouth_is_open:
                        self._mouth_open_frames += 1
                        self._mouth_close_frames = 0
                        if not self._mouth_menu_open and self._mouth_open_frames >= 2:
                            self._mouth_menu_open = True
                            cx, cy = self._lock_cursor_for_menu()
                            self.radial_menu.open_at(cx, cy, pitch=p, yaw=y)
                        elif self._mouth_menu_open:
                            self.radial_menu.update_head_angle(p, y)
                    else:
                        self._mouth_open_frames = 0
                        if self._mouth_menu_open:
                            # Freeze sector selection while jaw is closing so closing motion doesn't slip off the option
                            self._mouth_close_frames += 1
                            if self._mouth_close_frames >= 2:
                                was_scrolling = self._is_scroll_mode_active()
                                self._mouth_menu_open = False
                                self._mouth_close_frames = 0
                                self._unlock_cursor_from_menu()
                                executed = self.radial_menu.close_and_execute()
                                if executed is None and was_scrolling:
                                    self._set_scroll_mode(True)

                    if not self._mouth_menu_open:
                        gesture = self.gesture_engine.detect(landmarks)
                        if gesture and "mouth" not in str(gesture).lower():
                            self.executor.handle_gesture(gesture)

                # Safely update live Pitch / Yaw / Blink / Mouth gauges when Face Gesture page is mounted
                if self._is_control_mounted(self.gesture_determine_page):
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