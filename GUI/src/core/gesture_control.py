import math
import time
from typing import Optional


class FacialGestureEngine:
    """
    Pure landmark-based gesture detector (no camera, no MediaPipe instance, no GUI).
    Uses aspect-ratio-corrected EAR (Eye Aspect Ratio) and MAR (Mouth Aspect Ratio).
    """

    def __init__(
        self,
        blink_threshold: float = 0.18,
        mar_threshold: float = 0.35,
        cooldown_s: float = 0.60,
        blink_eye_mode: str = "both",  # "both", "left", or "right"
    ):
        self.blink_threshold = blink_threshold
        self.mar_threshold = mar_threshold
        self.cooldown_s = cooldown_s
        self.blink_eye_mode = blink_eye_mode
        self._last_trigger_t: float = 0.0

        # Live telemetry shared with GestureDeterminePage
        self.last_left_ear: float = 0.0
        self.last_right_ear: float = 0.0

    @staticmethod
    def _eye_aspect_ratio(landmarks, side: str, frame_shape: tuple[int, ...] = (480, 640)) -> float:
        h, w = frame_shape[0], frame_shape[1]
        if side == "left":
            upper, lower = landmarks[159], landmarks[145]
            outer, inner = landmarks[33], landmarks[133]
        else:
            upper, lower = landmarks[386], landmarks[374]
            outer, inner = landmarks[263], landmarks[362]

        v_dist = math.hypot((upper.x - lower.x) * w, (upper.y - lower.y) * h)
        h_dist = math.hypot((outer.x - inner.x) * w, (outer.y - inner.y) * h)
        return 1.0 if h_dist < 1e-6 else (v_dist / h_dist)

    @staticmethod
    def _mouth_aspect_ratio(landmarks, frame_shape: tuple[int, ...] = (480, 640)) -> float:
        h, w = frame_shape[0], frame_shape[1]
        upper_lip, lower_lip = landmarks[13], landmarks[14]
        left_corner, right_corner = landmarks[61], landmarks[291]

        v_dist = math.hypot((upper_lip.x - lower_lip.x) * w, (upper_lip.y - lower_lip.y) * h)
        h_dist = math.hypot((right_corner.x - left_corner.x) * w, (right_corner.y - left_corner.y) * h)
        return 0.0 if h_dist < 1e-6 else (v_dist / h_dist)

    def detect(
        self,
        landmarks,
        now: Optional[float] = None,
        frame_shape: tuple[int, ...] = (480, 640),
    ) -> Optional[str]:
        """Evaluates shared MediaPipe landmarks and returns a gesture name or None."""
        left_ear = self._eye_aspect_ratio(landmarks, "left", frame_shape)
        right_ear = self._eye_aspect_ratio(landmarks, "right", frame_shape)
        self.last_left_ear = left_ear
        self.last_right_ear = right_ear

        t = time.monotonic() if now is None else now
        if (t - self._last_trigger_t) < self.cooldown_s:
            return None

        left_closed = left_ear < self.blink_threshold
        right_closed = right_ear < self.blink_threshold
        avg_closed = ((left_ear + right_ear) / 2.0) < self.blink_threshold
        mouth_open = self._mouth_aspect_ratio(landmarks, frame_shape) > self.mar_threshold

        gesture = None
        if self.blink_eye_mode == "left":
            if left_closed and not right_closed:
                gesture = "left_wink"
        elif self.blink_eye_mode == "right":
            if right_closed and not left_closed:
                gesture = "right_wink"
        else:  # "both"
            if avg_closed:
                gesture = "both_blink"

        if gesture is None and mouth_open:
            gesture = "mouth_open"

        if gesture is not None:
            self._last_trigger_t = t
            print(f"[Gesture] Triggered: {gesture} (L={left_ear:.2f}, R={right_ear:.2f}, thresh={self.blink_threshold:.2f})")
        return gesture