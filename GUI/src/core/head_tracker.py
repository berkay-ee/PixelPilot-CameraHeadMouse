import math
import time
from typing import Optional

import cv2
import mediapipe as mp
import numpy as np
import pyautogui

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0


class HeadMouseController:
    """
    Single-pass OOP head-tracking controller preserving the exact responsive
    nose-to-eye mapping and velocity-based dynamic filter of the original system.
    """

    def __init__(self, screen_width: Optional[int] = None, screen_height: Optional[int] = None):
        sw, sh = pyautogui.size()
        self.screen_width = screen_width or sw
        self.screen_height = screen_height or sh
        self.center_x = self.screen_width // 2
        self.center_y = self.screen_height // 2
        self.current_x = float(self.center_x)
        self.current_y = float(self.center_y)

        # Single shared FaceMesh (refine_landmarks=True so FacialGestureEngine reuses it)
        self._face_mesh = mp.solutions.face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.6,
        )

        # Shared telemetry for CameraPage, MiniHUD, and GestureDeterminePage
        self.latest_landmarks = None
        self.latest_yaw: float = 0.0
        self.latest_pitch: float = 0.0

        # Calibration state
        self.calibrated: bool = False
        self.baseline_yaw: float = 0.0
        self.baseline_pitch: float = 0.0
        self._is_calibrating: bool = False
        self._calibration_start_t: float = 0.0
        self._calibration_duration_s: float = 5.0

        # GUI-controlled parameters (1:1 with CursorControlPage sliders)
        self.sensitivity_x: float = 90.0
        self.sensitivity_y: float = 60.0
        self.deadzone_yaw: float = 1.50
        self.deadzone_pitch: float = 1.50
        self.smoothing_factor: float = 0.25

        # Mode states (controlled by InteractionModeController)
        self.is_scrolling: bool = False
        self.scroll_baseline_pitch: Optional[float] = None
        self.scroll_threshold: float = 12.0
        self.scroll_speed: int = 75

        self.is_app_switching: bool = False
        self.switch_baseline_yaw: Optional[float] = None
        self._last_switch_t: float = 0.0
        self.app_switch_cooldown: float = 1.0
        self.switch_threshold: float = 15.0

    def trigger_calibration(self) -> None:
        self._is_calibrating = True
        self._calibration_start_t = time.monotonic()
        print("[CAM] Calibration countdown started...")

    @staticmethod
    def _extract_raw_offsets(landmarks) -> tuple[float, float]:
        nose = landmarks[1]
        left_eye = landmarks[33]
        right_eye = landmarks[263]

        anchor_x = (left_eye.x + right_eye.x) / 2.0
        anchor_y = (left_eye.y + right_eye.y) / 2.0
        face_width = max(0.01, abs(right_eye.x - left_eye.x))

        raw_yaw = ((nose.x - anchor_x) / face_width) * 10.0
        raw_pitch = ((nose.y - anchor_y) / face_width) * 10.0
        return raw_yaw, raw_pitch

    def process_frame(self, frame: np.ndarray) -> np.ndarray:
        try:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self._face_mesh.process(rgb_frame)

            if not results.multi_face_landmarks:
                self.latest_landmarks = None
                return frame

            landmarks = results.multi_face_landmarks[0].landmark
            self.latest_landmarks = landmarks
            raw_yaw, raw_pitch = self._extract_raw_offsets(landmarks)

            # 1. Calibration countdown (freezes cursor)
            if self._is_calibrating:
                remaining = int(self._calibration_duration_s - (time.monotonic() - self._calibration_start_t))
                if remaining > 0:
                    cv2.putText(
                        frame, f"CALIBRATING IN: {remaining}", (50, 150),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 4,
                    )
                    cv2.putText(
                        frame, "Look straight at the center of your screen!", (50, 200),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2,
                    )
                    return frame
                self._is_calibrating = False
                self.calibrated = False

            # 2. Baseline reset
            if not self.calibrated:
                self.baseline_yaw = raw_yaw
                self.baseline_pitch = raw_pitch
                self.calibrated = True
                self.current_x = float(self.center_x)
                self.current_y = float(self.center_y)
                try:
                    pyautogui.moveTo(self.center_x, self.center_y, duration=0)
                except Exception:
                    pass
                cv2.putText(
                    frame, "CALIBRATION COMPLETE!", (50, 150),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0), 4,
                )

            yaw = raw_yaw - self.baseline_yaw
            pitch = raw_pitch - self.baseline_pitch
            self.latest_yaw = yaw
            self.latest_pitch = pitch

            cv2.putText(frame, f"Pitch:{pitch:.1f} Yaw:{yaw:.1f}", (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

            # 3. Special modes
            if self.is_app_switching:
                self._handle_app_switching(yaw)
                cv2.putText(frame, "APP SWITCHER - FROZEN", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                return frame

            if self.is_scrolling:
                self._handle_scrolling(pitch)
                cv2.putText(frame, "SCROLL - FROZEN", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                return frame

            # 4. Cursor movement
            self._map_head_to_mouse(yaw, pitch)

        except Exception as e:
            print(f"[ERR] Tracking error: {e}")

        return frame

    def _handle_app_switching(self, yaw: float) -> None:
        now = time.monotonic()
        if self.switch_baseline_yaw is None:
            self.switch_baseline_yaw = yaw

        yaw_diff = yaw - self.switch_baseline_yaw
        if (now - self._last_switch_t) > self.app_switch_cooldown:
            if yaw_diff > self.switch_threshold:
                pyautogui.press("right")
                self._last_switch_t = now
                self.switch_baseline_yaw = yaw
            elif yaw_diff < -self.switch_threshold:
                pyautogui.press("left")
                self._last_switch_t = now
                self.switch_baseline_yaw = yaw

    def _handle_scrolling(self, pitch: float) -> None:
        if self.scroll_baseline_pitch is None:
            self.scroll_baseline_pitch = pitch

        pitch_diff = pitch - self.scroll_baseline_pitch
        if pitch_diff > self.scroll_threshold:
            pyautogui.scroll(self.scroll_speed)
        elif pitch_diff < -self.scroll_threshold:
            pyautogui.scroll(-self.scroll_speed)

    def _map_head_to_mouse(self, yaw: float, pitch: float) -> None:
        # 1. Downward boost
        if pitch > 0:
            pitch *= 1.3

        # 2. Nonlinear acceleration
        magnitude = math.hypot(yaw, pitch)
        if magnitude > 0:
            curve_scale = (magnitude ** 1.15) / magnitude
            yaw *= curve_scale
            pitch *= curve_scale

        # 3. Raw target mapping (exact original scale)
        target_x = self.center_x - (yaw * float(self.sensitivity_x) * 3.5)
        target_y = self.center_y + (pitch * float(self.sensitivity_y) * 3.5)
        target_x = max(0.0, min(float(self.screen_width), target_x))
        target_y = max(0.0, min(float(self.screen_height), target_y))

        # 4. Velocity-based dynamic filter
        pixel_velocity = math.hypot(target_x - self.current_x, target_y - self.current_y)
        velocity_factor = min(1.0, (pixel_velocity / 40.0) ** 2)

        try:
            gui_smooth = float(self.smoothing_factor)
        except (ValueError, TypeError):
            gui_smooth = 0.25

        max_alpha = max(0.2, gui_smooth)
        alpha = 0.01 + (velocity_factor * (max_alpha - 0.01))

        # 5. Apply smoothing & move cursor
        self.current_x = (target_x * alpha) + (self.current_x * (1.0 - alpha))
        self.current_y = (target_y * alpha) + (self.current_y * (1.0 - alpha))

        try:
            pyautogui.moveTo(int(self.current_x), int(self.current_y), duration=0)
        except Exception:
            pass