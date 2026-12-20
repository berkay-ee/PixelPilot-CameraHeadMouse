import ctypes
import math
import sys
import time
import cv2
import mediapipe as mp
import pyautogui

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0


class _OneEuroFilter:
    """Adaptive low-pass filter: steady at rest, smooth on 1px nudges, zero lag on fast turns."""

    def __init__(self, min_cutoff: float = 0.75, beta: float = 0.007, d_cutoff: float = 1.0):
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self._x_prev: float | None = None
        self._dx_prev: float = 0.0
        self._t_prev: float | None = None

    def reset(self, value: float | None = None, now: float | None = None) -> None:
        self._x_prev = value
        self._dx_prev = 0.0
        self._t_prev = now

    @staticmethod
    def _alpha(cutoff: float, dt: float) -> float:
        tau = 1.0 / (2.0 * math.pi * max(cutoff, 1e-4))
        return 1.0 / (1.0 + tau / max(dt, 1e-4))

    def __call__(self, x: float, now: float) -> float:
        if self._x_prev is None or self._t_prev is None:
            self._x_prev = x
            self._t_prev = now
            return x

        dt = max(1.0 / 240.0, min(0.1, now - self._t_prev))
        dx = (x - self._x_prev) / dt
        a_d = self._alpha(self.d_cutoff, dt)
        edx = a_d * dx + (1.0 - a_d) * self._dx_prev

        cutoff = self.min_cutoff + self.beta * abs(edx)
        a = self._alpha(cutoff, dt)
        x_hat = a * x + (1.0 - a) * self._x_prev

        self._x_prev = x_hat
        self._dx_prev = edx
        self._t_prev = now
        return x_hat


class HeadMouseController:
    """
    Camera-Mouse-style nose-bridge 2D precision cursor tracker with 1 Euro Filtering,
    while preserving yaw/pitch telemetry for RadialMenu, Scroll Mode, MiniHUD, and Face Gestures.
    """

    def __init__(self, screen_width=None, screen_height=None):
        sw, sh = pyautogui.size()
        self.screen_width = screen_width or sw
        self.screen_height = screen_height or sh
        self.center_x = self.screen_width // 2
        self.center_y = self.screen_height // 2
        self.current_x = float(self.center_x)
        self.current_y = float(self.center_y)
        self._last_sent_x = self.center_x
        self._last_sent_y = self.center_y

        self._use_win32_cursor = sys.platform == "win32"
        self._user32 = ctypes.windll.user32 if self._use_win32_cursor else None

        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )

        # Shared telemetry for CameraPage, MiniHUD, RadialMenu, and GestureDeterminePage
        self.latest_landmarks = None
        self.latest_yaw = 0.0
        self.latest_pitch = 0.0

        # Calibration state
        self.calibrated = False
        self.baseline_yaw = 0.0
        self.baseline_pitch = 0.0
        self.baseline_bridge_x = 0.0
        self.baseline_bridge_y = 0.0
        self._smooth_face_width: float | None = None
        self.is_calibrating = False
        self.calibration_start_time = 0.0

        # Default values (1:1 with CursorControlPage)
        self.sensitivity_x = 90.0
        self.sensitivity_y = 60.0
        self.deadzone_yaw = 1.50
        self.deadzone_pitch = 1.50
        self.smoothing_factor = 0.25

        # Precision filter parameters (Camera-Mouse-style fine control)
        self.fast_beta = 0.007  # Higher = snappier fast turns; lower = silkier
        self._filter_x = _OneEuroFilter(min_cutoff=0.75, beta=self.fast_beta)
        self._filter_y = _OneEuroFilter(min_cutoff=0.75, beta=self.fast_beta)

        # Scroll & App Switcher mode states
        self.is_scrolling = False
        self.scroll_baseline_pitch = None
        self.scroll_threshold = 12.0
        self.scroll_speed = 75

        self.is_app_switching = False
        self.switch_baseline_yaw = None
        self.last_switch_time = 0.0
        self.app_switch_cooldown = 1.0
        self.switch_threshold = 15.0

    def _set_os_cursor(self, x: int, y: int) -> None:
        clamped_x = max(0, min(self.screen_width - 1, int(x)))
        clamped_y = max(0, min(self.screen_height - 1, int(y)))
        try:
            if self._use_win32_cursor and self._user32 is not None:
                self._user32.SetCursorPos(clamped_x, clamped_y)
            else:
                pyautogui.moveTo(clamped_x, clamped_y, duration=0)
            self._last_sent_x = clamped_x
            self._last_sent_y = clamped_y
        except Exception:
            pass

    def process_frame(self, frame):
        try:
            frame_h, frame_w = frame.shape[:2]
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.face_mesh.process(rgb_frame)

            if results.multi_face_landmarks:
                for face_landmarks in results.multi_face_landmarks:
                    lm = face_landmarks.landmark
                    self.latest_landmarks = lm

                    # --- A. Original yaw/pitch telemetry (keeps RadialMenu, Scroll, MiniHUD intact) ---
                    nose = lm[1]
                    left_eye = lm[33]
                    right_eye = lm[263]

                    anchor_x = (left_eye.x + right_eye.x) / 2.0
                    anchor_y = (left_eye.y + right_eye.y) / 2.0

                    face_width_norm = max(abs(right_eye.x - left_eye.x), 0.01)
                    raw_yaw_offset = ((nose.x - anchor_x) / face_width_norm) * 10.0
                    raw_pitch_offset = ((nose.y - anchor_y) / face_width_norm) * 10.0

                    # --- B. Camera-Mouse-style rigid nose-bridge 2D anchor (immune to blinks/mouth) ---
                    # Weighted bony bridge cluster: #168 (between eyes), #6 (upper bridge), #197 (mid bridge)
                    bridge_x_px = (0.45 * lm[168].x + 0.35 * lm[6].x + 0.20 * lm[197].x) * frame_w
                    bridge_y_px = (0.45 * lm[168].y + 0.35 * lm[6].y + 0.20 * lm[197].y) * frame_h

                    # Isotropic pixel face-width smoothed with slow EMA so blinks never inject scale jitter
                    raw_fw_px = max(
                        math.hypot(
                            (right_eye.x - left_eye.x) * frame_w,
                            (right_eye.y - left_eye.y) * frame_h,
                        ),
                        10.0,
                    )
                    if self._smooth_face_width is None:
                        self._smooth_face_width = raw_fw_px
                    else:
                        self._smooth_face_width = (0.92 * self._smooth_face_width) + (0.08 * raw_fw_px)

                   

                    # 1. 5 SECONDS CALIBRATION COUNTDOWN (Freezes Mouse)
                    if self.is_calibrating:
                        elapsed_time = time.time() - self.calibration_start_time
                        remaining_time = 5 - int(elapsed_time)

                        if remaining_time > 0:
                            cv2.putText(
                                frame, f"CALIBRATING IN: {remaining_time}", (50, 150),
                                cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 4,
                            )
                            cv2.putText(
                                frame, "Look straight at the center of your screen!", (50, 200),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2,
                            )
                            return frame
                        else:
                            self.is_calibrating = False
                            self.calibrated = False

                    # 2. CALIBRATION / BASELINE RESET
                    now = time.perf_counter()
                    if not self.calibrated:
                        self.baseline_yaw = raw_yaw_offset
                        self.baseline_pitch = raw_pitch_offset
                        self.baseline_bridge_x = bridge_x_px
                        self.baseline_bridge_y = bridge_y_px
                        self._smooth_face_width = raw_fw_px
                        self.calibrated = True

                        self.current_x = float(self.center_x)
                        self.current_y = float(self.center_y)
                        self._filter_x.reset(self.current_x, now)
                        self._filter_y.reset(self.current_y, now)
                        self._set_os_cursor(self.center_x, self.center_y)

                        print("[CAM] System Calibrated! Head center is set to Screen Center.")
                        cv2.putText(
                            frame, "CALIBRATION COMPLETE!", (50, 150),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0), 4,
                        )

                    yaw = raw_yaw_offset - self.baseline_yaw
                    pitch = raw_pitch_offset - self.baseline_pitch
                    self.latest_yaw = yaw
                    self.latest_pitch = pitch

                    pose_text = f"Pitch:{pitch:.1f} Yaw:{yaw:.1f}"
                    cv2.putText(
                        frame, pose_text, (20, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2,
                    )

                    # App Switcher Mode
                    if self.is_app_switching:
                        current_time = time.time()
                        if self.switch_baseline_yaw is None:
                            self.switch_baseline_yaw = yaw

                        yaw_diff = yaw - self.switch_baseline_yaw
                        if current_time - self.last_switch_time > self.app_switch_cooldown:
                            if yaw_diff > self.switch_threshold:
                                pyautogui.press("right")
                                self.last_switch_time = current_time
                                self.switch_baseline_yaw = yaw
                            elif yaw_diff < -self.switch_threshold:
                                pyautogui.press("left")
                                self.last_switch_time = current_time
                                self.switch_baseline_yaw = yaw

                        cv2.putText(
                            frame, "APP SWITCHER - FROZEN", (20, 60),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2,
                        )
                        break

                    # Scroll Mode
                    if self.is_scrolling:
                        if self.scroll_baseline_pitch is None:
                            self.scroll_baseline_pitch = pitch

                        pitch_diff = pitch - self.scroll_baseline_pitch
                        if pitch_diff > self.scroll_threshold:
                            pyautogui.scroll(self.scroll_speed)
                        elif pitch_diff < -self.scroll_threshold:
                            pyautogui.scroll(-self.scroll_speed)

                        cv2.putText(
                            frame, "SCROLL - FROZEN", (20, 60),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2,
                        )
                        break

                    # Distance-invariant 2D nose-bridge offset
                    bridge_dx = (bridge_x_px - self.baseline_bridge_x) / self._smooth_face_width
                    bridge_dy = (bridge_y_px - self.baseline_bridge_y) / self._smooth_face_width

                    self.map_head_to_mouse(yaw, pitch, bridge_dx=bridge_dx, bridge_dy=bridge_dy)
                    break
            else:
                self.latest_landmarks = None

        except Exception as e:
            print(f"[ERR] Tracking error: {e}")

        return frame

    def map_head_to_mouse(self, yaw, pitch, bridge_dx=None, bridge_dy=None):
        try:
            sens_x = float(self.sensitivity_x)
            sens_y = float(self.sensitivity_y)
        except (ValueError, TypeError):
            sens_x, sens_y = 90.0, 60.0

        # Respect cursor lock (e.g., when Radial Menu zeroes sensitivity)
        if abs(sens_x) < 1e-6 and abs(sens_y) < 1e-6:
            return

        # 1. Compute raw screen target (full camera FPS, linear for predictable small-scale aiming)
        res_scale_x = self.screen_width / 1920.0
        res_scale_y = self.screen_height / 1080.0

        if bridge_dx is not None and bridge_dy is not None:
            dy = bridge_dy * 1.2 if bridge_dy > 0 else bridge_dy  # Gentle downward assist for taskbar
            target_x = self.center_x - (bridge_dx * sens_x * 24.0 * res_scale_x)
            target_y = self.center_y + (dy * sens_y * 28.0 * res_scale_y)
        else:
            dy = pitch * 1.2 if pitch > 0 else pitch
            target_x = self.center_x - (yaw * sens_x * 3.5)
            target_y = self.center_y + (dy * sens_y * 3.5)

        target_x = max(0.0, min(float(self.screen_width - 1), target_x))
        target_y = max(0.0, min(float(self.screen_height - 1), target_y))

        # 2. Tune 1 Euro Filter from GUI smoothing_factor (0.25 default -> 0.75 Hz cutoff)
        try:
            gui_smooth = float(self.smoothing_factor)
        except (ValueError, TypeError):
            gui_smooth = 0.25

        min_cutoff = max(0.30, min(2.5, gui_smooth * 3.0))
        self._filter_x.min_cutoff = min_cutoff
        self._filter_y.min_cutoff = min_cutoff
        self._filter_x.beta = self.fast_beta
        self._filter_y.beta = self.fast_beta

        now = time.perf_counter()
        self.current_x = self._filter_x(target_x, now)
        self.current_y = self._filter_y(target_y, now)

        # 3. Sub-pixel tremor guard (prevents 1px oscillation at rest without stalling small moves)
        try:
            jitter_guard = max(0.0, min(1.5, float(self.deadzone_yaw) * 0.4))
        except (ValueError, TypeError):
            jitter_guard = 0.6

        if math.hypot(self.current_x - self._last_sent_x, self.current_y - self._last_sent_y) >= jitter_guard:
            self._set_os_cursor(int(round(self.current_x)), int(round(self.current_y)))

    def trigger_calibration(self):
        self.is_calibrating = True
        self.calibration_start_time = time.time()
        print("[CAM] Calibration countdown started...")