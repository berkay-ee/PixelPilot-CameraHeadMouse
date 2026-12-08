import math
import time
import cv2
import mediapipe as mp
import pyautogui

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0  # Removes the 100ms Windows delay limit


class HeadMouseController:
    """
    Exact port of the original GestureMouseController into src/core/head_tracker.py,
    with ~20 Hz cursor cadence throttling to match the original smoothing feel
    while exposing latest_landmarks, latest_yaw, and latest_pitch for the OOP GUI layer.
    """

    def __init__(self, screen_width=None, screen_height=None):
        sw, sh = pyautogui.size()
        self.screen_width = screen_width or sw
        self.screen_height = screen_height or sh
        self.center_x = self.screen_width // 2
        self.center_y = self.screen_height // 2
        self.current_x = self.center_x
        self.current_y = self.center_y

        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )

        # Shared telemetry for CameraPage, MiniHUD, and GestureDeterminePage
        self.latest_landmarks = None
        self.latest_yaw = 0.0
        self.latest_pitch = 0.0

        # Calibration state
        self.calibrated = False
        self.baseline_yaw = 0.0
        self.baseline_pitch = 0.0
        self.is_calibrating = False
        self.calibration_start_time = 0.0

        # Default values (1:1 with CursorControlPage)
        self.sensitivity_x = 90.0
        self.sensitivity_y = 60.0
        self.deadzone_yaw = 1.50
        self.deadzone_pitch = 1.50
        self.smoothing_factor = 0.25

        # Cadence throttle to match original ~20 FPS cursor feel
        self._last_move_time = 0.0
        self._move_interval = 0.05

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

    def process_frame(self, frame):
        try:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.face_mesh.process(rgb_frame)

            if results.multi_face_landmarks:
                for face_landmarks in results.multi_face_landmarks:
                    self.latest_landmarks = face_landmarks.landmark

                    nose = face_landmarks.landmark[1]
                    left_eye = face_landmarks.landmark[33]
                    right_eye = face_landmarks.landmark[263]

                    anchor_x = (left_eye.x + right_eye.x) / 2.0
                    anchor_y = (left_eye.y + right_eye.y) / 2.0

                    face_width = abs(right_eye.x - left_eye.x)
                    if face_width < 0.01:
                        face_width = 0.01

                    raw_yaw_offset = ((nose.x - anchor_x) / face_width) * 10.0
                    raw_pitch_offset = ((nose.y - anchor_y) / face_width) * 10.0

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
                    if not self.calibrated:
                        self.baseline_yaw = raw_yaw_offset
                        self.baseline_pitch = raw_pitch_offset
                        self.calibrated = True
                        print("[CAM] System Calibrated! Head center is set to Screen Center.")
                        try:
                            pyautogui.moveTo(self.center_x, self.center_y)
                        except Exception:
                            pass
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

                    self.map_head_to_mouse(yaw, pitch)
                    break
            else:
                self.latest_landmarks = None

        except Exception as e:
            print(f"[ERR] Tracking error: {e}")

        return frame

    def map_head_to_mouse(self, yaw, pitch):
        now = time.time()
        if now - self._last_move_time < self._move_interval:
            return
        self._last_move_time = now

        # 1. DOWNWARD BOOST
        if pitch > 0:
            pitch *= 1.3

        # 2. NON-LINEAR ACCELERATION (Ensures straight diagonal lines)
        magnitude = math.hypot(yaw, pitch)
        if magnitude > 0:
            curved_magnitude = magnitude ** 1.15
            curve_scale = curved_magnitude / magnitude
            yaw *= curve_scale
            pitch *= curve_scale

        # 3. RAW TARGET MAPPING
        target_x = self.center_x - (yaw * float(self.sensitivity_x) * 3.5)
        target_y = self.center_y + (pitch * float(self.sensitivity_y) * 3.5)

        target_x = max(0, min(self.screen_width, target_x))
        target_y = max(0, min(self.screen_height, target_y))

        # 4. VELOCITY-BASED DYNAMIC FILTER (The Deadzone Replacement)
        pixel_velocity = math.hypot(target_x - self.current_x, target_y - self.current_y)
        velocity_factor = min(1.0, (pixel_velocity / 40.0) ** 2)

        try:
            gui_smooth = float(self.smoothing_factor)
        except (ValueError, TypeError):
            gui_smooth = 0.25

        max_alpha = max(0.2, gui_smooth)
        alpha = 0.01 + (velocity_factor * (max_alpha - 0.01))

        # 5. APPLY THE SMOOTHING
        self.current_x = (target_x * alpha) + (self.current_x * (1.0 - alpha))
        self.current_y = (target_y * alpha) + (self.current_y * (1.0 - alpha))

        try:
            pyautogui.moveTo(int(self.current_x), int(self.current_y), duration=0)
        except Exception:
            pass

    def trigger_calibration(self):
        self.is_calibrating = True
        self.calibration_start_time = time.time()
        print("[CAM] Calibration countdown started...")